from pathlib import Path
import json
import re
import sys


def describe(snapshot):
    if not isinstance(snapshot, dict) or set(snapshot) != {"sample", "state", "rows"}:
        raise ValueError("expected sample, state and rows")
    sample, state, rows = (snapshot[key] for key in ("sample", "state", "rows"))
    if not isinstance(sample, str) or not re.fullmatch(r"[a-z][a-z-]{0,19}", sample):
        raise ValueError("invalid sample name")
    if not isinstance(rows, list):
        raise ValueError(f"{sample}: rows must be a list")
    if state in ("missing", "read-error"):
        if rows:
            raise ValueError(f"{sample}: unavailable source has rows")
        return f"{sample} evidence={state}"
    if state != "collected":
        raise ValueError(f"{sample}: invalid collection state")

    shells = []
    for row in rows:
        if not isinstance(row, str):
            raise ValueError(f"{sample}: expected a text row")
        fields = row.split(":")
        if len(fields) != 7 or not fields[0]:
            raise ValueError(f"{sample}: expected seven fields and a name")
        if fields[0] == "ftp":
            shells.append(fields[6])
    if len(shells) > 1:
        raise ValueError(f"{sample}: multiple ftp entries")
    if not shells:
        return f"{sample} evidence=no-ftp-row"

    shell = shells[0]
    if shell in ("/bin/false", "/sbin/nologin"):
        result = "criteria-path"
    elif shell == "/usr/sbin/nologin":
        result = "example-path"
    else:
        result = "review-shell"
    return f"{sample} evidence={result}"


def main(args):
    try:
        if len(args) != 1:
            raise ValueError("expected one JSON file")
        with Path(args[0]).open("rb") as stream:
            raw = stream.read(16385)
        if len(raw) > 16384:
            raise ValueError("file exceeds 16384 bytes")
        snapshots = json.loads(raw.decode("utf-8"))
        if not isinstance(snapshots, list) or not snapshots:
            raise ValueError("expected a nonempty list")
        lines = [describe(item) for item in snapshots]
    except (OSError, UnicodeError, json.JSONDecodeError):
        print("input error: cannot read UTF-8 JSON", file=sys.stderr)
    except ValueError as error:
        print(f"input error: {error}", file=sys.stderr)
    else:
        print(*lines, sep="\n")
        return 0
    print("samples-reported=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
