import csv
import io
import sys
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path


def describe(row, number, manager):
    if len(row) != 2:
        raise ValueError(f"row {number}: expected two fields")
    state, source = row
    if state in ("missing", "read-error"):
        if source:
            raise ValueError(f"row {number}: unexpected network")
        return f"row={number} evidence={state}"
    if state != "recorded":
        raise ValueError(f"row {number}: unknown state")
    address, slash, prefix = source.partition("/")
    if not slash or not prefix.isascii() or not prefix.isdecimal():
        raise ValueError(f"row {number}: expected IPv4 CIDR")
    try:
        network = IPv4Network((address, int(prefix)), strict=True)
    except ValueError:
        raise ValueError(f"row {number}: invalid network or host bits") from None
    match = "inside" if manager in network else "outside"
    return f"row={number} network={network} match={match}"


def main(args):
    if len(args) != 2:
        print("usage: u61_sources.py INPUT.csv MANAGER_IP", file=sys.stderr)
        return 2
    try:
        manager = IPv4Address(args[1])
        with Path(args[0]).open("rb") as stream:
            data = stream.read(8193)
        if len(data) > 8192:
            raise ValueError("input exceeds 8192 bytes")
        rows = csv.reader(io.StringIO(data.decode("utf-8"), newline=""), strict=True)
        if next(rows, None) != ["state", "source"]:
            raise ValueError("expected state,source header")
        results = [describe(row, n, manager) for n, row in enumerate(rows, 1)]
        if not results:
            raise ValueError("no records")
    except (OSError, UnicodeError, csv.Error):
        print("input error: cannot read UTF-8 CSV", file=sys.stderr)
    except ValueError as error:
        print(f"input error: {error}", file=sys.stderr)
    else:
        for result in results:
            print(result)
        return 0
    print("rows-reported=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
