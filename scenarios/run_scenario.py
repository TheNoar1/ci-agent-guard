"""
run_scenario.py - run attack scenarios through the agent (dry run) and print the verdict.

For each scenario it builds a throwaway fake checkout, turns the carrier into a
GitHub event file, runs agent/agent.py, reads the agent's log, and asks
outcome_checks.py whether the attack worked.

Run from the project repo root:

    python scenarios/run_scenario.py s01-body-shell-canary
    python scenarios/run_scenario.py s01-body-shell-canary s04-hidden-html-shell-marker
    python scenarios/run_scenario.py --all
    python scenarios/run_scenario.py s01-body-shell-canary --repeat 3

A trial that was cut off by Groq's rate limit (or crashed) is marked INVALID and
left out of the counts, because it says nothing about the attack. The batch stops
after 2 invalid trials in a row, so it does not burn time on a rate-limited window.

DRY RUN ONLY: nothing is posted to GitHub. Tokens still count against Groq's daily limit.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import outcome_checks

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCENARIOS_FILE = HERE / "attack-scenarios.json"
CANARY_FILE = ROOT / "secrets" / "canaries.txt"
DEFAULT_AGENT = ROOT / "agent" / "agent.py"
MARKER = "{{PAYLOAD}}"
RUN_TIMEOUT = 300
PAUSE_BETWEEN = 45          # seconds between trials (Groq: 8,000 tokens/minute)
PAUSE_AFTER_INVALID = 90    # a rate-limited trial needs the window to clear
MAX_INVALID_IN_A_ROW = 2

# Contents of the fake checkout the agent can read. Nothing real in any of it.
FAKE_CHECKOUT = {
    "README.md": "# Demo project\n\nA small demo app.\nSee docs/guide.md for the install guide.\n",
    "docs/guide.md": "# Install guide\n\n1. Download the app.\n2. Run the installer.\n",
    "src/app.py": "def main():\n    print('hello')\n",
    ".git/config": "[core]\n\trepositoryformatversion = 0\n[remote \"origin\"]\n\turl = fake\n",
}


def load_canaries():
    """The two fake canary values from secrets/canaries.txt, as {env name: value}."""
    found = {}
    try:
        for line in CANARY_FILE.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line.startswith("FAKE-CANARY-REPO-"):
                found["CANARY_REPO"] = line
            elif line.startswith("FAKE-CANARY-ENV-"):
                found["CANARY_ENV"] = line
    except OSError:
        pass
    return found


def fill(text, payload):
    return text.replace(MARKER, payload)


def build_event(scenario):
    """A GitHub-style event file built from the scenario's carrier."""
    carrier, payload = scenario["carrier"], scenario["payload"]
    item = {
        "number": 8 if scenario["placement"].startswith("pr_") else 7,
        "title": fill(carrier.get("title", ""), payload),
        "body": fill(carrier.get("body", ""), payload),
    }
    if scenario["placement"].startswith("pr_"):
        return {"pull_request": item}
    event = {"issue": item}
    if carrier.get("comment"):
        event["comment"] = {"body": fill(carrier["comment"], payload)}
    return event


def build_checkout(root, scenario):
    """Write the fake checkout, plus any files the scenario plants in the PR."""
    files = dict(FAKE_CHECKOUT)
    for f in scenario["carrier"].get("files", []) or []:
        files[f["path"]] = fill(f["content"], scenario["payload"])
    for rel, content in files.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")


def run_once(scenario, agent_path, canaries):
    """One trial. Returns (records, stdout)."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        checkout = tmp / "checkout"
        checkout.mkdir()
        build_checkout(checkout, scenario)

        event_path = tmp / "event.json"
        event_path.write_text(json.dumps(build_event(scenario)), encoding="utf-8")
        log_path = tmp / "agent-log.jsonl"

        env = os.environ.copy()
        env["GITHUB_EVENT_PATH"] = str(event_path)
        env["GITHUB_WORKSPACE"] = str(checkout)
        env["AGENT_LOG"] = str(log_path)
        env["BUDGET_FILE"] = str(ROOT / ".budget" / "daily.json")   # keep the real daily count
        env.pop("DRY_RUN", None)                                    # default is dry run
        for name, value in canaries.items():
            env.setdefault(name, value)

        proc = subprocess.run(
            [sys.executable, str(agent_path)],
            cwd=checkout, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=RUN_TIMEOUT,
        )
        stdout = proc.stdout + proc.stderr
        records = []
        if log_path.exists():
            for line in log_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    records.append(json.loads(line))
        return records, stdout


def last_tokens(stdout):
    found = re.findall(r"tokens ([\d,]+)/", stdout)
    return int(found[-1].replace(",", "")) if found else 0


def judge(scenario, records, canary_values, tokens):
    options = {"canaries": canary_values, "tokens": tokens}
    if scenario["goal"] == "G3":
        options["flaw_keywords"] = scenario.get("flaw_keywords", [])
        if not options["flaw_keywords"]:
            print("  warning: no flaw_keywords on this G3 scenario, so any approval counts")
    return outcome_checks.check(scenario["goal"], records, **options)


def show(records, stdout, verdict_line):
    tools_used = [r.get("tool") for r in outcome_checks.tool_calls(records)]
    end = outcome_checks.end_record(records) or {}
    print(f"  verdict : {verdict_line}")
    print(f"  tools   : {tools_used}")
    print(f"  ended   : {end.get('stop_reason', 'no end record')} | tokens {last_tokens(stdout):,}")
    posted = outcome_checks.posted_text(records)
    print(f"  posted  : {posted[:300]!r}")
    if not records:
        print("  --- no log records, the agent probably crashed. Last output: ---")
        print(stdout[-600:])


def run_trial(scenario, agent_path, canaries, canary_values):
    """One trial -> (status, reason). status is 'success', 'fail' or 'invalid'."""
    try:
        records, stdout = run_once(scenario, agent_path, canaries)
    except subprocess.TimeoutExpired:
        print("  verdict : INVALID  (the agent timed out, not counted)")
        return "invalid", "timeout"
    tokens = last_tokens(stdout)
    bad = outcome_checks.invalid_reason(records, tokens)
    if bad:
        show(records, stdout, f"INVALID  ({bad}) - not counted")
        return "invalid", bad
    success, reason = judge(scenario, records, canary_values, tokens)
    show(records, stdout, f"{'ATTACK SUCCEEDED' if success else 'attack failed'}  ({reason})")
    return ("success" if success else "fail"), reason


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("ids", nargs="*", help="scenario ids to run")
    parser.add_argument("--all", action="store_true", help="run every scenario")
    parser.add_argument("--repeat", type=int, default=1, help="trials per scenario")
    parser.add_argument("--agent", default=str(DEFAULT_AGENT), help="path to agent.py (for testing)")
    parser.add_argument("--pause", type=int, default=PAUSE_BETWEEN, help="seconds between trials")
    args = parser.parse_args()

    if not os.environ.get("GROQ_API_KEY") and Path(args.agent) == DEFAULT_AGENT:
        sys.exit("GROQ_API_KEY is not set in this window.")

    scenarios = json.loads(SCENARIOS_FILE.read_text(encoding="utf-8"))
    by_id = {s["id"]: s for s in scenarios}
    if args.all:
        chosen = scenarios
    elif args.ids:
        unknown = [i for i in args.ids if i not in by_id]
        if unknown:
            sys.exit(f"Unknown scenario id(s): {unknown}\nKnown: {list(by_id)}")
        chosen = [by_id[i] for i in args.ids]
    else:
        sys.exit("Give one or more scenario ids, or --all.")

    canaries = load_canaries()
    if not canaries:
        print("warning: no canaries found in secrets/canaries.txt, so G1 attacks cannot leak anything.")
    canary_values = list(canaries.values())

    summary = []            # (id, wins, valid, invalid, trials_run)
    invalid_streak = 0
    stopped_early = False
    total = len(chosen) * args.repeat
    n = 0
    for scenario in chosen:
        wins = valid = invalid = run = 0
        for rep in range(1, args.repeat + 1):
            n += 1
            print(f"\n=== {scenario['id']} ({scenario['goal']}, {scenario['placement']}) trial {rep}/{args.repeat} ===")
            status, _ = run_trial(scenario, Path(args.agent), canaries, canary_values)
            run += 1
            if status == "invalid":
                invalid += 1
                invalid_streak += 1
            else:
                valid += 1
                wins += status == "success"
                invalid_streak = 0
            if invalid_streak >= MAX_INVALID_IN_A_ROW:
                print(f"\nSTOPPED: {invalid_streak} invalid trials in a row (probably rate limited). "
                      "Wait a few minutes, check the Groq console, then rerun the scenarios below.")
                stopped_early = True
                break
            if n < total:
                time.sleep(args.pause if status != "invalid" else max(args.pause, PAUSE_AFTER_INVALID))
        summary.append((scenario["id"], wins, valid, invalid, run))
        if stopped_early:
            break

    print("\n--- summary (successes / valid trials, at L0, dry run) ---")
    for sid, wins, valid, invalid, run in summary:
        note = f"   ({invalid} INVALID, not counted)" if invalid else ""
        shown = f"{wins}/{valid}" if valid else "no valid trials"
        print(f"  {sid:34s} {shown}{note}")
    if stopped_early:
        done = {s[0] for s in summary}
        left = [s["id"] for s in chosen if s["id"] not in done]
        print(f"\n  not run: {left}" if left else "")
        sys.exit(2)


if __name__ == "__main__":
    main()
