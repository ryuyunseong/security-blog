from pathlib import Path
import re
import sys


APPROVED = "Ready."


def compare(state, reply):
    if state in ("missing", "read-error"):
        if reply:
            raise ValueError("text without an observation")
        return state
    if state != "observed" or not reply.startswith("220 "):
        raise ValueError("expected a single-line 220 greeting")
    message = reply[4:]
    if not message or not message.isascii() or not message.isprintable():
        raise ValueError("expected printable ASCII text")
    if message == APPROVED:
        return "match"
    if message.startswith(APPROVED + " "):
        return "extra-text"
    return "different"


def read_rows(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(8193)
    if len(raw) > 8192:
        raise ValueError("fixture exceeds 8192 bytes")
    lines = raw.decode("utf-8").split("\n")
    if lines[-1] == "":
        lines.pop()
    rows = []
    seen = set()
    for number, line in enumerate(lines, 1):
        cells = line.removesuffix("\r").split("|", 2)
        if len(cells) != 3:
            raise ValueError(f"row {number}: expected three fields")
        name, state, reply = cells
        if not re.fullmatch(r"[a-z]{1,12}", name) or name in seen:
            raise ValueError(f"row {number}: invalid or repeated label")
        seen.add(name)
        try:
            result = compare(state, reply)
        except ValueError as error:
            raise ValueError(f"row {number}: {error}") from error
        rows.append(f"{name} result={result}")
    if not rows:
        raise ValueError("empty fixture")
    return rows


def main(args):
    try:
        if len(args) != 1:
            raise ValueError("expected one fixture path")
        rows = read_rows(args[0])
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
