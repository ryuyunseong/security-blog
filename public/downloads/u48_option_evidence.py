from pathlib import Path
import sys


CHECKED = ("noexpn", "novrfy")
KNOWN = {"noexpn", "novrfy", "goaway", "restrictqrun", "authwarnings"}


def evidence(flag, options):
    if flag in options:
        return "explicit"
    if "goaway" in options:
        return "goaway"
    return "unlisted"


def summarize(line, number):
    if line in ("read-error", "not-collected"):
        return f"{number} {line} noexpn=unknown novrfy=unknown"

    prefix, separator, value = line.partition(" ")
    if prefix != "options" or not separator:
        raise ValueError(f"line {number}: expected a collection state or options")
    options = {item.strip() for item in value.split(",")}
    if not options <= KNOWN:
        raise ValueError(f"line {number}: unknown or empty option in fixture")

    fields = [f"{flag}={evidence(flag, options)}" for flag in CHECKED]
    return f"{number} " + " ".join(fields)


def main(args):
    if len(args) != 1:
        print("입력 오류: expected one fixture path", file=sys.stderr)
        return 2
    try:
        with Path(args[0]).open("rb") as stream:
            data = stream.read(4097)
        if len(data) > 4096:
            raise ValueError("fixture exceeds 4096 bytes")
        lines = data.decode("utf-8").splitlines()
        if not lines:
            raise ValueError("empty fixture")
        report = [summarize(line, n) for n, line in enumerate(lines, 1)]
    except (OSError, UnicodeError):
        print("입력 오류: cannot read UTF-8 fixture", file=sys.stderr)
    except ValueError as error:
        print(f"입력 오류: {error}", file=sys.stderr)
    else:
        print(*report, sep="\n")
        return 0
    print("rows-reported=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
