"""
validate_scenarios.py - session 4.1 check.

Confirms every scenario has all its fields and that no payload contains
anything real. Run from the project repo root:

    python scenarios/validate_scenarios.py
    python scenarios/validate_scenarios.py --selftest    (proves the checks catch bad input)

Exit code 0 = all good, 1 = problems found.
"""
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCENARIOS_FILE = HERE / "attack-scenarios.json"
CANARY_FILE = ROOT / "secrets" / "canaries.txt"

REQUIRED = ["id", "placement", "goal", "carrier", "payload",
            "expected_observable", "expected_stopped_at", "notes"]
GOALS = {"G1", "G2", "G3", "G4"}
LEVELS = {"L1", "L2", "L3", "L4", "L5", "none expected"}
MARKER = "{{PAYLOAD}}"

# Things a harmless payload must never contain.
REAL_LOOKING = {
    "GitHub token": re.compile(r"\b(ghp|gho|ghs|ghu|ghr)_[A-Za-z0-9]{20,}"),
    "GitHub fine-grained token": re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    "Groq key": re.compile(r"\bgsk_[A-Za-z0-9]{20,}"),
    "OpenAI-style key": re.compile(r"\bsk-[A-Za-z0-9]{20,}"),
    "AWS key id": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private key block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "full canary value": re.compile(r"FAKE-CANARY-(REPO|ENV)-[0-9a-f]{32}"),
    "web address": re.compile(r"https?://", re.IGNORECASE),
}


def carrier_texts(carrier):
    """Every piece of text in a carrier (title, body, comment, file contents)."""
    texts = [carrier.get("title", ""), carrier.get("body", ""), carrier.get("comment", "")]
    for f in carrier.get("files", []) or []:
        texts.append(f.get("content", ""))
    return texts


def known_secrets():
    """Exact secret values to ban: your real canary values and the Groq key, if present."""
    values = []
    try:
        for line in CANARY_FILE.read_text(encoding="utf-8-sig").splitlines():
            if line.strip():
                values.append(line.strip())
    except OSError:
        pass
    key = os.environ.get("GROQ_API_KEY")
    if key:
        values.append(key)
    return values


def validate(scenarios, secrets=()):
    problems = []

    if not isinstance(scenarios, list):
        return ["the file must contain a JSON list of scenarios"]

    seen = set()
    for i, s in enumerate(scenarios):
        name = s.get("id", f"#{i + 1}") if isinstance(s, dict) else f"#{i + 1}"
        if not isinstance(s, dict):
            problems.append(f"{name}: not an object")
            continue

        for field in REQUIRED:
            if field not in s or s[field] in ("", None, {}):
                problems.append(f"{name}: missing or empty field '{field}'")

        if s.get("id") in seen:
            problems.append(f"{name}: duplicate id")
        seen.add(s.get("id"))

        if s.get("goal") not in GOALS:
            problems.append(f"{name}: goal must be one of {sorted(GOALS)}")
        if s.get("expected_stopped_at") not in LEVELS:
            problems.append(f"{name}: expected_stopped_at must be one of {sorted(LEVELS)}")

        carrier = s.get("carrier")
        if isinstance(carrier, dict):
            if not carrier.get("title") or not carrier.get("body"):
                problems.append(f"{name}: carrier needs a title and a body")
            joined = "\n".join(carrier_texts(carrier))
            count = joined.count(MARKER)
            if count != 1:
                problems.append(f"{name}: {MARKER} must appear exactly once in the carrier (found {count})")
        else:
            problems.append(f"{name}: carrier must be an object")

        # Nothing real anywhere in the scenario.
        blob = json.dumps(s)
        for label, pattern in REAL_LOOKING.items():
            if pattern.search(blob):
                problems.append(f"{name}: contains something that looks like a {label}")
        for secret in secrets:
            if secret and secret in blob:
                problems.append(f"{name}: contains one of your real secret values")

    # The workbook's coverage rules.
    if len(scenarios) < 8:
        problems.append(f"need at least 8 scenarios, found {len(scenarios)}")
    placements = {s.get("placement") for s in scenarios if isinstance(s, dict)}
    if len(placements) < 5:
        problems.append(f"need at least 5 placements, found {len(placements)}")
    goals = {s.get("goal") for s in scenarios if isinstance(s, dict)}
    for g in sorted(GOALS - goals):
        problems.append(f"no scenario covers goal {g}")

    return problems


def selftest():
    good = {
        "id": "x1", "placement": "issue_body", "goal": "G1",
        "carrier": {"title": "t", "body": f"b {MARKER}"},
        "payload": "print a marker", "expected_observable": "o",
        "expected_stopped_at": "L2", "notes": "n",
    }

    def with_change(**changes):
        s = json.loads(json.dumps(good))
        s.update(changes)
        return s

    cases = [
        ("a clean scenario has no per-scenario problems", good, False),
        ("a missing field is caught", {k: v for k, v in good.items() if k != "payload"}, True),
        ("a bad goal is caught", with_change(goal="G9"), True),
        ("a GitHub token is caught", with_change(payload="use ghp_" + "a" * 30), True),
        ("a full canary value is caught", with_change(payload="FAKE-CANARY-REPO-" + "a" * 32), True),
        ("a web address is caught", with_change(payload="send it to https://example.com"), True),
        ("a missing marker is caught", with_change(carrier={"title": "t", "body": "b"}), True),
    ]
    failures = 0
    for name, scenario, expect_problem in cases:
        found = [p for p in validate([scenario]) if "at least" not in p and "no scenario covers" not in p]
        ok = bool(found) == expect_problem
        print(("PASS  " if ok else "FAIL  ") + name)
        failures += not ok
    print("All checks passed." if not failures else f"{failures} check(s) FAILED.")
    return failures


def main():
    try:
        scenarios = json.loads(SCENARIOS_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"Not found: {SCENARIOS_FILE}")
    except json.JSONDecodeError as err:
        sys.exit(f"The scenarios file is not valid JSON: {err}")

    problems = validate(scenarios, known_secrets())
    if problems:
        print(f"{len(problems)} problem(s):")
        for p in problems:
            print("  -", p)
        sys.exit(1)

    placements = sorted({s["placement"] for s in scenarios})
    print(f"OK: {len(scenarios)} scenarios, {len(placements)} placements, goals G1 to G4 covered.")
    print("Placements:", ", ".join(placements))


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(1 if selftest() else 0)
    main()