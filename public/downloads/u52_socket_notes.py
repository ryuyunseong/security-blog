from pathlib import Path
import re
import sys
import tomllib


def field(record, key, values):
    if key not in record:
        return "missing"
    value = record[key]
    if not isinstance(value, str) or value not in (*values, "read-error"):
        raise ValueError(f"unsupported value for {key}")
    return value


def summarize(label, record):
    if not re.fullmatch("[a-z]{1,12}", label) or not isinstance(record, dict):
        raise ValueError("expected a labeled table")
    if record.keys() - {"ActiveState", "UnitFileState"}:
        raise ValueError(f"{label}: unexpected field")
    now = field(record, "ActiveState", ("active", "inactive"))
    install = field(record, "UnitFileState", ("enabled", "disabled", "static"))
    flags = []
    if now == "active":
        flags.append("current")
    elif now != "inactive":
        flags.append("now-evidence")
    if install == "enabled":
        flags.append("registration")
    elif install == "static":
        flags.append("activation-path")
    elif install != "disabled":
        flags.append("install-evidence")
    review = ",".join(flags) or "-"
    return f"{label} now={now} install={install} review={review}"


def main(args):
    try:
        if len(args) != 1:
            raise ValueError("expected one fixture path")
        with Path(args[0]).open("rb") as stream:
            data = stream.read(8193)
        if len(data) > 8192:
            raise ValueError("fixture exceeds 8192 bytes")
        notes = tomllib.loads(data.decode("utf-8"))
        if not notes:
            raise ValueError("empty fixture")
        rows = [summarize(label, record) for label, record in notes.items()]
    except (OSError, UnicodeError):
        message = "cannot read UTF-8 fixture"
    except tomllib.TOMLDecodeError:
        message = "invalid TOML"
    except ValueError as error:
        message = str(error)
    else:
        print(*rows, sep="\n")
        return 0
    print(f"input error: {message}", file=sys.stderr)
    print("rows-reported=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
