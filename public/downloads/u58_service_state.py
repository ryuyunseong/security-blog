import csv
import io
from pathlib import Path
import re
import sys


RUNTIME = {
    "active": "running",
    "inactive": "",
    "error": "retry-runtime",
    "missing": "collect-runtime",
}
STARTUP = {
    "enabled": "enabled",
    "disabled": "",
    "error": "retry-startup",
    "missing": "collect-startup",
}


def summarize(raw):
    rows = csv.reader(io.StringIO(raw.decode("utf-8"), newline=""), strict=True)
    if next(rows, None) != ["case", "runtime", "startup"]:
        raise ValueError("expected case,runtime,startup header")
    names = set()
    result = []
    for number, row in enumerate(rows, start=1):
        if len(row) != 3:
            raise ValueError(f"record {number}: expected three fields")
        name, runtime, startup = row
        if not re.fullmatch(r"[a-z][a-z-]{0,23}", name) or name in names:
            raise ValueError(f"record {number}: invalid or duplicate case")
        if runtime not in RUNTIME or startup not in STARTUP:
            raise ValueError(f"record {number}: unknown state")
        names.add(name)
        notes = [value for value in (RUNTIME[runtime], STARTUP[startup]) if value]
        result.append(f"{name} notes={','.join(notes) or 'none'}")
    if not result:
        raise ValueError("expected at least one record")
    return result


def main(args):
    if len(args) != 1:
        print("expected one CSV file", file=sys.stderr)
        return 2
    try:
        with Path(args[0]).open("rb") as stream:
            raw = stream.read(8193)
        if len(raw) > 8192:
            raise ValueError("input exceeds 8192 bytes")
        result = summarize(raw)
    except (OSError, UnicodeError, csv.Error):
        print("cannot read UTF-8 CSV", file=sys.stderr)
    except ValueError as error:
        print(f"input error: {error}", file=sys.stderr)
    else:
        print(*result, sep="\n")
        return 0
    print("records-reported=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
