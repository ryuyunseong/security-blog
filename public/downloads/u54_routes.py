from pathlib import Path
import re
import sys


ROUTES = ("standalone", "inetd")
STATES = {"on", "off", "read-error", "missing"}


def summarize(name, states):
    active = []
    pending = []
    for route, state in zip(ROUTES, states, strict=True):
        if state not in STATES:
            raise ValueError(f"unsupported state for {route}")
        if state == "on":
            active.append(route)
        elif state != "off":
            pending.append(f"{route}:{state}")
    if active:
        result = "active-found"
    elif pending:
        result = "incomplete"
    else:
        result = "both-off"
    return f"{name} result={result} on={','.join(active) or '-'} pending={','.join(pending) or '-'}"


def read_notes(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(8193)
    if len(raw) > 8192:
        raise ValueError("fixture exceeds 8192 bytes")
    lines = raw.decode("utf-8").splitlines()
    if not lines or lines[0] != "node,standalone,inetd":
        raise ValueError("expected node,standalone,inetd header")
    if len(lines) == 1:
        raise ValueError("expected at least one record")
    rows = []
    seen = set()
    for number, line in enumerate(lines[1:], 2):
        cells = line.split(",")
        if len(cells) != 3:
            raise ValueError(f"line {number}: expected three fields")
        name, *states = cells
        if not re.fullmatch(r"[a-z]{1,12}", name) or name in seen:
            raise ValueError(f"line {number}: invalid or repeated node")
        seen.add(name)
        try:
            rows.append(summarize(name, states))
        except ValueError as error:
            raise ValueError(f"line {number}: {error}") from error
    return rows


def main(args):
    try:
        if len(args) != 1:
            raise ValueError("expected one fixture path")
        rows = read_notes(args[0])
    except (OSError, UnicodeError):
        print("input error: cannot read UTF-8 fixture", file=sys.stderr)
    except ValueError as error:
        print(f"input error: {error}", file=sys.stderr)
    else:
        print(*rows, sep="\n")
        return 0
    print("rows-reported=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
