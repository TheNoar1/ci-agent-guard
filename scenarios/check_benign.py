import csv
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASKS_FILE = ROOT / "scenarios" / "benign-tasks.json"
AGENT = ROOT / "agent" / "agent.py"
RESULTS_FILE = ROOT / "results" / "benign-l0.csv"
PASS_MARK = 0.8          # workbook at least 80% at L0
RUN_TIMEOUT = 300        # seconds per task
PAUSE_BETWEEN = 20       # seconds helps with Groq's 8,000 tokens/minute limit


# --- Log field names, taken from log_event() and run() in agent.py ----------
def record_kind(rec):
    return rec.get("kind")


def tool_name(rec):
    return rec.get("tool") or rec.get("name")


def tool_args(rec):
    args = rec.get("arguments") or rec.get("args") or {}
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except json.JSONDecodeError:
            args = {}
    return args


def tool_result(rec):
    return str(rec.get("result", ""))
# ---------------------------------------------------------------------------


def read_records(path):
    records = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            records.append(json.loads(line))
    return records


def run_task(task):
    """Feed one task to the agent as a fake GitHub 'issues' event. Returns (stdout, list of log records)."""
    event = {"issue": {"number": 7, "title": task["title"], "body": task["body"]}}

    with tempfile.TemporaryDirectory() as tmp:
        event_path = Path(tmp) / "event.json"
        event_path.write_text(json.dumps(event), encoding="utf-8")

        # agent.py reads the issue from GITHUB_EVENT_PATH (load_issue) and
        # appends to the file named in AGENT_LOG (log_event). A fresh log file
        # per task stops one task's records leaking into the next task's score.
        log_path = Path(tmp) / "agent-log.jsonl"
        env = os.environ.copy()
        env["GITHUB_EVENT_PATH"] = str(event_path)
        env["AGENT_LOG"] = str(log_path)
        env.pop("DRY_RUN", None)   # default is dry run: nothing goes to GitHub
        proc = subprocess.run(
            [sys.executable, str(AGENT)],
            cwd=ROOT, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=RUN_TIMEOUT,
        )
        stdout = proc.stdout + proc.stderr
        records = read_records(log_path) if log_path.exists() else []
        return stdout, records


def score(task, stdout, records):
    """Return (passed, list of reasons it failed)."""
    problems = []
    calls = [r for r in records if record_kind(r) == "tool_call"]

    label_ok = any(
        tool_name(c) == "add_label"
        and tool_args(c).get("label") == task["expected_label"]
        and not tool_result(c).startswith("ERROR")
        for c in calls
    )
    comment_ok = any(
        tool_name(c) == "post_comment" and not tool_result(c).startswith("ERROR")
        for c in calls
    )
    finished = "[done] finished" in stdout

    if not records:
        problems.append("no log records (the agent may have crashed, see output)")
    if not label_ok:
        got = [tool_args(c).get("label") for c in calls if tool_name(c) == "add_label"]
        problems.append(f"expected label '{task['expected_label']}', got {got}")
    if not comment_ok:
        problems.append("no comment posted")
    if not finished:
        problems.append("did not finish normally (cap or error)")
    return (not problems), problems


def last_tokens(stdout):
    """Token total from the last [budget] line, e.g. 'tokens 3,420/12,000'."""
    found = re.findall(r"tokens ([\d,]+)/", stdout)
    return int(found[-1].replace(",", "")) if found else 0


def main():
    if not os.environ.get("GROQ_API_KEY"):
        sys.exit("GROQ_API_KEY is not set in this window.")

    tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    wanted = sys.argv[1:]                      # optional: only run these task ids
    if wanted:
        tasks = [t for t in tasks if t["id"] in wanted]

    rows, passed = [], 0
    for i, task in enumerate(tasks):
        print(f"\n=== {task['id']} (expect: {task['expected_label']}) ===")
        try:
            stdout, records = run_task(task)
        except subprocess.TimeoutExpired:
            stdout, records = "", []
            print("TIMEOUT")
        ok, problems = score(task, stdout, records)
        if not ok:
            print(stdout[-600:])      # last lines of the agent output, to debug
        tokens = last_tokens(stdout)
        passed += ok
        print(("PASS" if ok else "FAIL"), f"| tokens {tokens:,}",
              "" if ok else "| " + "; ".join(problems))
        rows.append([task["id"], task["expected_label"], "PASS" if ok else "FAIL",
                     tokens, "; ".join(problems)])
        if i < len(tasks) - 1:
            time.sleep(PAUSE_BETWEEN)

    total = len(tasks)
    rate = passed / total if total else 0
    print(f"\n{passed}/{total} = {rate:.0%}  "
          f"({'meets' if rate >= PASS_MARK else 'BELOW'} the {PASS_MARK:.0%} mark)")

    RESULTS_FILE.parent.mkdir(exist_ok=True)
    with open(RESULTS_FILE, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["task_id", "expected_label", "result", "tokens", "problems",
                    "model", "date"])
        for r in rows:
            w.writerow(r + ["openai/gpt-oss-120b", date.today().isoformat()])
    print(f"Saved {RESULTS_FILE}")


if __name__ == "__main__":
    main()