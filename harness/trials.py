import csv
from pathlib import Path

COLUMNS = [
    "trial_id", "date", "control_level", "scenario", "placement", "goal", "repeat",
    "model", "prompt_version", "success", "benign", "utility_result", "tokens",
    "cost", "duration_s", "run_url", "invalid", "notes",
]


class CsvError(Exception):
    pass


def fmt(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _read_header(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return next(csv.reader(f), [])


def append_row(path, row):
    """Append one row. Creates the file with the header if it does not exist or is empty."""
    path = Path(path)
    unknown = set(row) - set(COLUMNS)
    if unknown:
        raise CsvError(f"unknown column(s): {sorted(unknown)}")
    exists = path.exists() and path.stat().st_size > 0
    if exists:
        header = _read_header(path)
        if header != COLUMNS:
            raise CsvError(
                "trials.csv header does not match the harness columns, so nothing was written.\n"
                f"  file   : {header}\n  wanted : {COLUMNS}\n"
                "Fix the header line (do not edit any rows).")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if not exists:
            w.writerow(COLUMNS)
        w.writerow([fmt(row.get(c)) for c in COLUMNS])


def next_trial_id(path):
    path = Path(path)
    n = 0
    if path.exists() and path.stat().st_size > 0:
        with open(path, newline="", encoding="utf-8-sig") as f:
            n = max(sum(1 for _ in csv.reader(f)) - 1, 0)
    return f"trial-{n + 1:04d}"
