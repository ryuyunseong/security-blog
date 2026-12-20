import csv
import io
import re
import sys
from pathlib import Path

MINIMUM = {"alpha-digit": 10, "alpha-digit-symbol": 8}


def compare(row, number):
    if len(row) != 3:
        raise ValueError(f"row {number}: expected three fields")
    state, group, count = row
    if state in ("missing", "read-error"):
        if group or count:
            raise ValueError(f"row {number}: unavailable record has values")
        return f"row={number} evidence={state}"
    if state != "observed" or group not in MINIMUM:
        raise ValueError(f"row {number}: unknown state or composition")
    if not re.fullmatch(r"[1-9][0-9]{0,3}", count):
        raise ValueError(f"row {number}: invalid length")
    length = int(count)
    if length < len(group.split("-")):
        raise ValueError(f"row {number}: length conflicts with composition")
    minimum = MINIMUM[group]
    result = "short" if length < minimum else "meets-length"
    return f"row={number} length={length} minimum={minimum} result={result}"


def read_rows(path):
    with path.open("rb") as stream:
        data = stream.read(8193)
    if len(data) > 8192:
        raise ValueError("fixture exceeds 8192 bytes")
    rows = csv.reader(io.StringIO(data.decode("utf-8"), newline=""), strict=True)
    if next(rows, None) != ["state", "composition", "length"]:
        raise ValueError("invalid header")
    lines = [compare(row, n) for n, row in enumerate(rows, start=1)]
    if not lines:
        raise ValueError("no data rows")
    return lines


def main(args):
    if len(args) != 1:
        print("usage: u60_lengths.py INPUT.csv", file=sys.stderr)
        return 2
    try:
        lines = read_rows(Path(args[0]))
    except (OSError, UnicodeError, csv.Error):
        message = "cannot read UTF-8 CSV"
    except ValueError as error:
        message = str(error)
    else:
        for line in lines:
            print(line)
        return 0
    print("rows-reported=0")
    print(f"input error: {message}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
