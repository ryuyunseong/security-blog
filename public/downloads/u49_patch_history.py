from datetime import date
from pathlib import Path
import sys


MAX_GAP_DAYS = 30
REVISIONS = {"rev-a", "rev-b", "rev-c"}


def compare_build(installed, state, running, number):
    if installed not in REVISIONS:
        raise ValueError(f"line {number}: unknown change-record label")
    if state == "observed" and running in REVISIONS:
        return "match" if installed == running else "different"
    if state in ("read-error", "not-collected") and running == "-":
        return state
    raise ValueError(f"line {number}: inconsistent observation")


def build_report(lines):
    previous = None
    report = []
    for number, line in enumerate(lines, 1):
        fields = line.split("|")
        if len(fields) != 4:
            raise ValueError(f"line {number}: expected four fields")
        stamp, installed, state, running = fields
        try:
            day = date.fromisoformat(stamp)
            if day.isoformat() != stamp:
                raise ValueError
        except ValueError:
            raise ValueError(f"line {number}: expected YYYY-MM-DD") from None
        timing = "gap=- excess=-"
        if previous is not None:
            gap = (day - previous).days
            if gap <= 0:
                raise ValueError(f"line {number}: dates must increase")
            timing = f"gap={gap}d excess={max(0, gap - MAX_GAP_DAYS)}d"
        build = compare_build(installed, state, running, number)
        report.append(f"{stamp} {timing} build={build}")
        previous = day
    return report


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
        report = build_report(lines)
    except (OSError, UnicodeError):
        print("입력 오류: cannot read UTF-8 fixture", file=sys.stderr)
    except ValueError as error:
        print(f"입력 오류: {error}", file=sys.stderr)
    else:
        print(*report, sep="\n")
        return 0
    print("reported-rows=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
