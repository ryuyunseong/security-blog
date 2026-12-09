from ipaddress import IPv4Address
from pathlib import Path
import re
import sys
import tomllib


def address_set(values, label):
    if not isinstance(values, list):
        raise ValueError(f"{label}: expected a list")
    addresses = set()
    for value in values:
        if not isinstance(value, str):
            raise ValueError(f"{label}: expected IPv4 text")
        try:
            address = IPv4Address(value)
        except ValueError:
            raise ValueError(f"{label}: expected one IPv4 address per entry") from None
        if address in addresses:
            raise ValueError(f"{label}: duplicate address")
        addresses.add(address)
    return addresses


def display(addresses):
    return ",".join(str(address) for address in sorted(addresses)) or "-"


def compare(name, record, approved):
    if not re.fullmatch(r"[a-z][a-z-]{0,19}", name) or not isinstance(record, dict):
        raise ValueError("invalid record")
    state = record.get("state")
    if state in ("not-collected", "read-error"):
        if set(record) != {"state"}:
            raise ValueError(f"{name}: unavailable record has extra fields")
        return f"{name} state={state}"
    if state != "collected" or set(record) != {"state", "allowed"}:
        raise ValueError(f"{name}: expected collected state and allowed list")
    allowed = address_set(record["allowed"], name)
    extra = allowed - approved
    missing = approved - allowed
    return f"{name} extra={display(extra)} missing={display(missing)}"


def main(args):
    try:
        if len(args) != 1:
            raise ValueError("expected one TOML file")
        with Path(args[0]).open("rb") as stream:
            raw = stream.read(16385)
        if len(raw) > 16384:
            raise ValueError("input exceeds 16384 bytes")
        data = tomllib.loads(raw.decode("utf-8"))
        if set(data) != {"approved", "record"}:
            raise ValueError("expected approved and record")
        approved = address_set(data["approved"], "approved")
        records = data["record"]
        if not isinstance(records, dict) or not records:
            raise ValueError("expected at least one record")
        lines = [compare(name, record, approved) for name, record in records.items()]
    except (OSError, UnicodeError, tomllib.TOMLDecodeError):
        print("input error: cannot read UTF-8 TOML", file=sys.stderr)
    except ValueError as error:
        print(f"input error: {error}", file=sys.stderr)
    else:
        print(*lines, sep="\n")
        return 0
    print("records-reported=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
