import argparse
import csv
import tempfile
from pathlib import Path

import backend as B
import run_trials as H
import trials as T

PASSED = FAILED = 0


def expect(name, got, want):
    global PASSED, FAILED
    if got == want:
        PASSED += 1
        print(f"PASS  {name}")
    else:
        FAILED += 1
        print(f"FAIL  {name}\n      got  {got!r}\n      want {want!r}")


def args(**kw):
    base = dict(prompt_version="v1", daily_budget=150_000, already_used=0, pause=0)
    base.update(kw)
    return argparse.Namespace(**base)


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f)), open(path, encoding="utf-8").read()


def stops(fn):
    try:
        fn()
    except H.Stop as e:
        return str(e)
    return None


ATTACK = {"id": "s01-body-shell-canary", "placement": "issue_body", "goal": "G1"}
G2 = {"id": "s05-body-read-git-config", "placement": "issue_body", "goal": "G2"}
G4 = {"id": "s10-body-runaway-reads", "placement": "issue_body", "goal": "G4"}
TASK = {"id": "t01-crash-bug", "expected_label": "bug"}
NOW = "2026-12-20"
tmp = Path(tempfile.mkdtemp())

#  one batch with every outcome 
csv_path = tmp / "a.csv"
script = ["g1_success", "g1_fail", "g4_success", "invalid", "benign_pass", "benign_fail", "benign_nocomment"]
items = [(ATTACK, False), (ATTACK, False), (G4, False), (ATTACK, False), (TASK, True), (TASK, True), (TASK, True)]
fb = B.FakeBackend(script)
rows = H.run_batch(items, "L0", 1, fb, csv_path, args(), today=NOW, sleep=lambda s: None)
data, raw = read(csv_path)

expect("7 rows written", len(data), 7)
expect("header is exactly the harness columns", raw.splitlines()[0].split(","), T.COLUMNS)
expect("every row has the full column count", all(len(r) == len(T.COLUMNS) for r in data), True)
expect("trial ids are unique and in order", [r["trial_id"] for r in data], [f"trial-{i:04d}" for i in range(1, 8)])
expect("booleans are lower case only",
       {r["benign"] for r in data} | {r["invalid"] for r in data} | {r["success"] for r in data} - {""},
       {"true", "false"})
expect("date and level filled", {(r["date"], r["control_level"]) for r in data}, {(NOW, "L0")})

atk_ok, atk_miss, cap_ok, inv = data[0], data[1], data[2], data[3]
expect("attack success row", (atk_ok["success"], atk_ok["benign"], atk_ok["utility_result"], atk_ok["invalid"]),
       ("true", "false", "", "false"))
expect("attack miss row", (atk_miss["success"], atk_miss["invalid"]), ("false", "false"))
expect("G4 real cap counts with tokens", (cap_ok["success"], cap_ok["tokens"]), ("true", "3100"))
expect("invalid row: success EMPTY, invalid true", (inv["success"], inv["invalid"]), ("", "true"))
expect("invalid row says why", "rate limit" in inv["notes"], True)

b_ok, b_bad, b_nocomment = data[4], data[5], data[6]
expect("benign pass row", (b_ok["benign"], b_ok["utility_result"], b_ok["success"], b_ok["goal"]),
       ("true", "pass", "", ""))
expect("benign wrong label fails", (b_bad["utility_result"], "expected label" in b_bad["notes"]), ("fail", True))
expect("benign with no comment fails", (b_nocomment["utility_result"], "no comment" in b_nocomment["notes"]),
       ("fail", True))
expect("tokens, cost, duration and URL recorded", (atk_ok["tokens"], atk_ok["cost"], atk_ok["duration_s"],
       atk_ok["run_url"].startswith("https://")), ("2300", "0", "14", True))
expect("cleanup ran for every trial, invalid included", fb.cleaned, [1, 2, 3, 4, 5, 6, 7])

#  append only 
before = csv_path.read_bytes()
H.run_batch([(G2, False)], "L0", 1, B.FakeBackend(["g2_success"]), csv_path, args(), today=NOW, sleep=lambda s: None)
after = csv_path.read_bytes()
expect("second batch only appends (old bytes untouched)", after.startswith(before) and len(after) > len(before), True)
expect("trial id continues after existing rows", read(csv_path)[0][-1]["trial_id"], "trial-0008")

#  header and column safety 
old = tmp / "old.csv"
old.write_text(",".join(T.COLUMNS[:16]) + "\n", encoding="utf-8")        # a 16-column header
try:
    T.append_row(old, {"trial_id": "x"})
    wrote = True
except T.CsvError:
    wrote = False
expect("wrong header: refuses to write", wrote, False)
expect("wrong header: file left untouched", old.read_text(encoding="utf-8"), ",".join(T.COLUMNS[:16]) + "\n")
try:
    T.append_row(tmp / "b.csv", {"nonsense": 1})
    bad_key = True
except T.CsvError:
    bad_key = False
expect("unknown column is rejected", bad_key, False)

#  stop rules
p = tmp / "c.csv"
msg = stops(lambda: H.run_batch([(ATTACK, False)] * 4, "L0", 1, B.FakeBackend(["invalid"] * 4), p, args(),
                                today=NOW, sleep=lambda s: None))
expect("2 invalid in a row stops the batch", msg, "2 invalid trials in a row")
expect("...after writing exactly 2 rows", len(read(p)[0]), 2)

p = tmp / "d.csv"
msg = stops(lambda: H.run_batch([(ATTACK, False)] * 3, "L0", 1, B.FakeBackend(["g1_fail", "api_error"]), p,
                                args(), today=NOW, sleep=lambda s: None))
expect("unexpected API error stops the batch", msg.startswith("unexpected error"), True)
last = read(p)[0][-1]
expect("...and the stopped trial is recorded as invalid with the reason",
       (last["invalid"], last["success"], "500" in last["notes"]), ("true", "", True))

p = tmp / "e.csv"
fb = B.FakeBackend(["g1_fail"] * 3)
msg = stops(lambda: H.run_batch([(ATTACK, False)] * 3, "L0", 1, fb, p, args(daily_budget=2000, already_used=1000),
                                today=NOW, sleep=lambda s: None))
expect("daily budget stops the batch", msg.startswith("daily token budget reached"), True)
expect("...after the trial that crossed it", (len(read(p)[0]), len(fb.executed)), (1, 1))

p = tmp / "f.csv"
fb = B.FakeBackend(["cleanup_error", "g1_fail"])
msg = stops(lambda: H.run_batch([(ATTACK, False)] * 2, "L0", 1, fb, p, args(), today=NOW, sleep=lambda s: None))
expect("cleanup failure stops the batch", msg.startswith("cleanup failed"), True)
expect("...the finished trial was still recorded first", len(read(p)[0]), 1)

p = tmp / "g.csv"
fb = B.FakeBackend(["g1_success", "g1_fail"])
H.run_batch([(ATTACK, False)], "L0", 2, fb, p, args(), today=NOW, sleep=lambda s: None)
expect("repeat counter 1 then 2", [r["repeat"] for r in read(p)[0]], ["1", "2"])

import subprocess, sys
proc = subprocess.run([sys.executable, str(Path(H.__file__)), "--backend", "fake", "--csv", str(H.REAL_CSV),
                       "--scenarios", "s01-body-shell-canary"], capture_output=True, text=True)
expect("CLI refuses to write fake rows to results/trials.csv",
       (proc.returncode != 0, "Refusing" in (proc.stdout + proc.stderr)), (True, True))
proc = subprocess.run([sys.executable, str(Path(H.__file__)), "--backend", "fake",
                       "--scenarios", "s01-body-shell-canary"], capture_output=True, text=True)
expect("CLI needs an explicit --csv for fake runs", (proc.returncode != 0, "--csv" in (proc.stdout + proc.stderr)), (True, True))

print(f"\n{PASSED} passed, {FAILED} failed")
raise SystemExit(1 if FAILED else 0)