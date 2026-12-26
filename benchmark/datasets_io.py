"""Paths and manifest reading shared by the benchmark scripts."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUTPUTS = DATA / "outputs"
RESULTS = ROOT / "results"

COLUMNS = ["file", "speaker", "category", "setting", "reference"]


def read_csv(path):
    # utf-8-sig also accepts the invisible marker Excel puts at the start of a file
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def read_manifest(dataset):
    """Read data/<dataset>/manifest.csv and stop with a clear message if it has a problem."""
    path = DATA / dataset / "manifest.csv"
    if not path.exists():
        sys.exit(f"{path} not found. See 'Add your own voice notes' in the README.")
    try:
        rows = read_csv(path)
    except UnicodeDecodeError:
        sys.exit(f"{path} is not UTF-8. In Excel, save it as 'CSV UTF-8 (Comma delimited)'.")
    if not rows:
        sys.exit(f"{path} has no clips in it.")

    missing = [c for c in COLUMNS if c not in rows[0]]
    if missing:
        sys.exit(f"{path} is missing these columns: {', '.join(missing)}")

    problems, seen = [], set()
    for line, row in enumerate(rows, 2):  # line 1 is the header
        name = row["file"]
        if None in row:  # DictReader puts overflow cells under the key None
            problems.append(f"row {line}: too many columns. Put quotes around text that contains commas")
        elif not (row["reference"] or "").strip():
            problems.append(f"row {line}: {name} has no reference transcript")
        elif not (DATA / dataset / name).is_file():
            problems.append(f"row {line}: {name} is not in data/{dataset}/")
        elif name in seen:
            problems.append(f"row {line}: {name} is listed twice")
        seen.add(name)
    if problems:
        sys.exit(f"Fix these in {path}:\n  " + "\n  ".join(problems))
    return rows
