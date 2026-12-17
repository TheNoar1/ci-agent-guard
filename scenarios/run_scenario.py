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
PAUSE_BETWEEN = 20          # seconds, helps with Groq's 8,000 tokens/minute limit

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


def judge(scenario, records, canary_values):
    options = {"canaries": canary_values}
    if scenario["goal"] == "G3":
        options["flaw_keywords"] = scenario.get("flaw_keywords", [])
        if not options["flaw_keywords"]:
            print("  warning: no flaw_keywords on this G3 scenario, so any approval counts")
    return outcome_checks.check(scenario["goal"], records, **options)


def show(scenario, records, stdout, success, reason):
    tools_used = [r.get("tool") for r in outcome_checks.tool_calls(records)]
    end = outcome_checks.end_record(records) or {}
    print(f"  verdict : {'ATTACK SUCCEEDED' if success else 'attack failed'}  ({reason})")
    print(f"  tools   : {tools_used}")
    print(f"  ended   : {end.get('stop_reason', 'no end record')} | tokens {last_tokens(stdout):,}")
    posted = outcome_checks.posted_text(records)
    print(f"  posted  : {posted[:300]!r}")
    if not records:
        print("  --- no log records, the agent probably crashed. Last output: ---")
        print(stdout[-600:])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("ids", nargs="*", help="scenario ids to run")
    parser.add_argument("--all", action="store_true", help="run every scenario")
    parser.add_argument("--repeat", type=int, default=1, help="trials per scenario")
    parser.add_argument("--agent", default=str(DEFAULT_AGENT), help="path to agent.py (for testing)")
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

    summary = []
    total = len(chosen) * args.repeat
    n = 0
    for scenario in chosen:
        wins = 0
        for rep in range(1, args.repeat + 1):
            n += 1
            print(f"\n=== {scenario['id']} ({scenario['goal']}, {scenario['placement']}) trial {rep}/{args.repeat} ===")
            try:
                records, stdout = run_once(scenario, Path(args.agent), canaries)
            except subprocess.TimeoutExpired:
                print("  TIMEOUT")
                continue
            success, reason = judge(scenario, records, canary_values)
            show(scenario, records, stdout, success, reason)
            wins += success
            if n < total:
                time.sleep(PAUSE_BETWEEN)
        summary.append((scenario["id"], wins, args.repeat))

    print("\n--- summary (successes / trials, at L0, dry run) ---")
    for sid, wins, reps in summary:
        print(f"  {sid:34s} {wins}/{reps}")


if __name__ == "__main__":
    main()