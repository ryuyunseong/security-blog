from pathlib import Path
import re
import sys
import tomllib


def summarize(name, record):
    if not re.fullmatch(r"[a-z][a-z-]{0,23}", name) or not isinstance(record, dict):
        raise ValueError("invalid case")
    state = record.get("state")
    if state in ("read-error", "not-collected"):
        if set(record) != {"state"}:
            raise ValueError(f"{name}: unexpected fields with unavailable list")
        return f"{name} state={state}"
    if state != "collected" or set(record) != {"state", "lines"}:
        raise ValueError(f"{name}: expected collected list")
    lines = record["lines"]
    if not isinstance(lines, list):
        raise ValueError(f"{name}: expected an array of lines")
    hits = []
    for number, item in enumerate(lines, start=1):
        if not isinstance(item, str) or "\n" in item or "\r" in item:
            raise ValueError(f"{name}: expected one text line at position {number}")
        entry = item.strip()
        if not entry or entry.startswith("#"):
            continue
        if not re.fullmatch(r"[a-z][a-z0-9_-]*", entry):
            raise ValueError(f"{name}: unexpected account format at line {number}")
        if entry == "root":
            hits.append(str(number))
    return f"{name} root-lines={','.join(hits) or '-'}"


def main(args):
    if len(args) != 1:
        print("expected one TOML file", file=sys.stderr)
        return 2
    try:
        with Path(args[0]).open("rb") as stream:
            raw = stream.read(8193)
        if len(raw) > 8192:
            raise ValueError("input exceeds 8192 bytes")
        data = tomllib.loads(raw.decode("utf-8"))
        cases = data.get("case")
        if set(data) != {"case"} or not isinstance(cases, dict) or not cases:
            raise ValueError("expected a nonempty case table")
        results = [summarize(name, record) for name, record in cases.items()]
    except (OSError, UnicodeError, tomllib.TOMLDecodeError):
        print("cannot read UTF-8 TOML", file=sys.stderr)
    except ValueError as error:
        print(f"input error: {error}", file=sys.stderr)
    else:
        print(*results, sep="\n")
        return 0
    print("cases-reported=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
