from pathlib import Path
import re
import sys


TYPES = ("A", "TXT")


def coverage(state, detail):
    if state == "rule":
        entries = detail.split(",")
        if not all(item in TYPES for item in entries) or len(entries) != len(set(entries)):
            raise ValueError("expected distinct A or TXT types")
        return tuple("listed" if item in entries else "outside" for item in TYPES)
    uniform = {"off": "closed", "open": "unrestricted",
               "read-error": "unknown", "missing": "unknown"}
    if state not in uniform or detail != "-":
        raise ValueError("inconsistent state and detail")
    return (uniform[state],) * len(TYPES)


def review(lines):
    rows = []
    seen = set()
    for number, line in enumerate(lines, 1):
        try:
            fields = line.split()
            if len(fields) != 3:
                raise ValueError("expected three fields")
            label, state, detail = fields
            if not re.fullmatch("[a-z]{1,12}", label) or label in seen:
                raise ValueError("invalid or repeated label")
            a_type, txt_type = coverage(state, detail)
        except ValueError as error:
            raise ValueError(f"line {number}: {error}") from error
        seen.add(label)
        rows.append(f"{label} {state} A={a_type} TXT={txt_type}")
    if not rows:
        raise ValueError("empty fixture")
    return rows


def main(args):
    try:
        if len(args) != 1:
            raise ValueError("expected one fixture path")
        with Path(args[0]).open("rb") as stream:
            raw = stream.read(4097)
        if len(raw) > 4096:
            raise ValueError("fixture exceeds 4096 bytes")
        rows = review(raw.decode("utf-8").splitlines())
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
