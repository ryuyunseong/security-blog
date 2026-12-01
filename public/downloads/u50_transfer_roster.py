from pathlib import Path
import re
import sys


LABEL = re.compile(r"[a-z]{1,12}")


def names(text, number):
    items = text.split(",")
    if any(not LABEL.fullmatch(item) for item in items):
        raise ValueError(f"line {number}: invalid server label")
    if len(items) != len(set(items)):
        raise ValueError(f"line {number}: repeated server label")
    return set(items)


def display(items):
    return ",".join(sorted(items)) or "-"


def difference(approved, state, detail, number):
    if state == "listed":
        allowed = names(detail, number)
    elif state == "none" and detail == "-":
        allowed = set()
    elif state in {"all", "read-error", "not-collected"} and detail == "-":
        return f"scope={state} extra=? missing=?"
    else:
        raise ValueError(f"line {number}: inconsistent scope and list")
    return (f"scope={state} extra={display(allowed - approved)} "
            f"missing={display(approved - allowed)}")


def report(lines):
    rows = []
    seen = set()
    for number, line in enumerate(lines, 1):
        fields = line.split("|")
        if len(fields) != 4:
            raise ValueError(f"line {number}: expected four fields")
        zone, roster, state, detail = fields
        if not LABEL.fullmatch(zone) or zone in seen:
            raise ValueError(f"line {number}: invalid or repeated zone label")
        seen.add(zone)
        comparison = difference(names(roster, number), state, detail, number)
        rows.append(f"{zone} {comparison}")
    return rows


def main(args):
    try:
        if len(args) != 1:
            raise ValueError("expected one fixture path")
        with Path(args[0]).open("rb") as stream:
            data = stream.read(4097)
        if len(data) > 4096:
            raise ValueError("fixture exceeds 4096 bytes")
        lines = data.decode("utf-8").splitlines()
        if not lines:
            raise ValueError("empty fixture")
        rows = report(lines)
    except (OSError, UnicodeError):
        print("입력 오류: cannot read UTF-8 fixture", file=sys.stderr)
    except ValueError as error:
        print(f"입력 오류: {error}", file=sys.stderr)
    else:
        print(*rows, sep="\n")
        return 0
    print("zones-reported=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
