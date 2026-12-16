import re
import sys
import tomllib
from pathlib import Path

KNOWN = {"v1", "v2c", "v3"}


def describe(label, entry):
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,31}", label) or not isinstance(entry, dict):
        raise ValueError("invalid record")
    status = entry.get("status")
    if status in ("read-error", "missing") and set(entry) == {"status"}:
        return f"{label} evidence={status}"
    if status != "collected" or set(entry) != {"status", "versions"}:
        raise ValueError(f"{label}: inconsistent evidence")
    versions = entry["versions"]
    if not isinstance(versions, list) or not all(isinstance(v, str) and v in KNOWN for v in versions):
        raise ValueError(f"{label}: invalid version list")
    if not versions:
        return f"{label} evidence=empty-list"
    legacy = sorted(set(versions) - {"v3"})
    old = ",".join(legacy) or "none"
    current = "yes" if "v3" in versions else "no"
    return f"{label} legacy={old} has-v3={current}"


def report(path):
    with path.open("rb") as source:
        data = source.read(16385)
    if len(data) > 16384:
        raise ValueError("file exceeds 16384 bytes")
    records = tomllib.loads(data.decode("utf-8"))
    if not records:
        raise ValueError("empty document")
    return [describe(label, entry) for label, entry in records.items()]


def main(args):
    if len(args) != 1:
        print("usage: u59_versions.py INVENTORY.toml", file=sys.stderr)
        return 2
    try:
        lines = report(Path(args[0]))
    except (OSError, ValueError) as error:
        print("records-reported=0")
        print(f"input error: {error}", file=sys.stderr)
        return 2
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
