---
title: "U-56: FTP 서비스 접근 제어 설정"
description: "FTP에서 막을 계정과 접속을 허용할 호스트는 서로 다른 목록이에요. 가상의 승인 목록과 허용 주소 기록을 대조해 어느 쪽에만 주소가 남는지 살펴봐요."
date: "2026-12-09T18:43:22+09:00"
sourcesChecked: "2026-12-09"
category: "critical-infrastructure"
assessmentTarget: "unix"
tags: ["Unix", "FTP", "접근 제어", "KISA"]
draft: false
series: "unix-2026"
seriesOrder: 56
---

FTP 서버의 `ftpusers` 파일에서 차단할 계정 이름을 읽었다고 해 볼게요. 그 파일을 보면 어떤 사용자를 막으려는지 알 수 있어요. 그런데 파일 전송을 승인한 컴퓨터가 두 대뿐이라면 그 두 곳에서만 서버에 접속할 수 있는지는 어디에서 읽어야 할까요? U-56을 점검할 때 필요한 자료가 여기서 갈려요. 계정 목록에는 접속을 시작한 컴퓨터의 주소가 들어 있지 않거든요.

## 가이드가 말하는 접속 출발지

KISA의 2026년 가이드 135~138쪽에 실린 U-56의 중요도는 **하**이고, 적용 대상은 Solaris, Linux, AIX, HP-UX 등이에요. 가이드는 기반시설 시스템에서 FTP 사용을 원칙적으로 금지하고, 불가피하게 사용할 때는 접근 제어 등의 보안 조치를 적용하도록 해요. 쓰지 않는 FTP 서비스에는 중지와 비활성화를 안내해요.

판단 기준표에서 **양호**는 특정 IP 주소 또는 호스트에서만 FTP 서버에 접속할 수 있도록 접근 제어를 적용한 경우예요. **취약**은 FTP 서버에 접근 제어 설정을 적용하지 않은 경우예요. 가이드의 점검 예시는 서로 다른 두 질문을 다뤄요.

- **누가 로그인할 수 있나요?** 135~137쪽의 `ftpusers`와 vsFTP의 `user_list` 예시는 계정을 다뤄요. 가령 `userlist_enable`이 켜진 경우에는 `userlist_deny` 값에 따라 등록한 사용자를 허용하거나 차단해요.
- **어디에서 접속할 수 있나요?** 137~138쪽의 ProFTP 예시에서는 `<Limit LOGIN>` 안에서도 사용자 이름을 다루는 조건과 접속 주소를 다루는 조건을 구분해요. 실제 점검에는 해당 서버에 적용된 출발지 규칙과 그 밖의 주소를 처리하는 기본 동작이 필요해요. 파일 소유자와 권한을 조사한 기록만으로는 어느 주소가 허용되는지 알 수 없어요.

## 두 목록이 어긋나는 자리

아래 그림은 접속 출발지를 개별 IPv4 주소로 관리한다고 가정한 `drift` 사례예요. 승인 문서에 적힌 두 주소와 서버에서 허용한 것으로 기록한 두 주소를 나란히 놓았어요. 한 주소는 양쪽에 있지만 나머지 주소는 서로 달라요.

[[diagram]]

허용 기록에만 있는 주소가 보이면 그 주소까지 허용하기로 한 근거가 있는지 살펴봐요. 반대로 승인 목록에만 남은 주소는 예정한 전송 경로가 허용 기록에서 빠진 이유를 찾는 단서예요. 이 비교에는 RFC 5737의 문서용 주소를 사용했어요. 실제 서버의 설정을 수집하거나 접속 허용 여부를 시험한 결과는 아니에요.

## 가상 기록을 읽을 준비

실습 ZIP을 빈 폴더에 풀고 `u56_host_lists.py`, `u56_records.toml`, `u56_range.toml`이 함께 있는 폴더에서 실행해요. Python 3.12와 표준 라이브러리만 있으면 돼요. PowerShell과 Bash에서 실행할 수 있고 관리자 권한이나 FTP 서버는 필요 없어요.

`u56_records.toml`의 `approved`는 승인 목록이에요. 각 `record`의 `state`가 `"collected"`이면 `allowed`에 조사한 주소를 적어요. 빈 목록 `[]`도 수집한 값이에요. 계정 자료만 있고 출발지 자료를 받지 못한 `account-only`는 `"not-collected"`, 조회를 시도했다가 오류가 난 `unread`는 `"read-error"`로 적었어요. 이 두 사례에는 `allowed` 필드가 없어요.

[[download]]

검사기는 인수로 받은 UTF-8 TOML 파일을 최대 16384바이트까지 처리해요. `address_set`은 개별 IPv4 주소를 읽어 비교할 집합을 만들어요. 같은 주소가 두 번 나오거나 한 항목에 네트워크 범위가 들어 있으면 이 함수는 예외를 일으켜요.

```python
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
```

사용하는 셸에 맞춰 아래 명령 한 묶음을 실행해요. 둘째 줄은 바로 앞 Python 명령의 숫자 종료 코드를 보여 줘요. PowerShell의 `$?`는 성공 여부를 나타내므로 숫자는 `$LASTEXITCODE`에서 읽어요.

```powershell
python -I -B -X utf8 u56_host_lists.py u56_records.toml
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u56_host_lists.py u56_records.toml
echo $?
```

`main(sys.argv[1:])`이 받는 인수는 `u56_records.toml` 하나예요. `tomllib.loads`가 해석한 값에서 `address_set(data["approved"], "approved")`는 `192.0.2.14`와 `192.0.2.28`을 담은 집합을 돌려줘요. 파일 속 사례마다 이 집합을 같은 기준으로 사용해요.

그림에 나온 `drift`의 차례가 되면 `compare`는 `state`가 `"collected"`이고 `allowed` 필드가 있는지 살펴봐요. 이 사례에서 `allowed`는 `192.0.2.28`과 `192.0.2.90`이에요. `allowed - approved`를 계산하면 양쪽에 있는 `192.0.2.28`이 빠져 `extra`에는 `192.0.2.90`만 남아요. 빼는 순서를 바꾼 `approved - allowed`에서는 `missing`에 `192.0.2.14`가 남아요. `display`가 두 집합을 출력용 문자열로 바꾸면 아래의 둘째 줄 `drift extra=192.0.2.90 missing=192.0.2.14`가 돼요.

[[run:1]]

`match`는 입력 순서만 달라 두 차집합이 모두 비었어요. 출력의 `-`는 해당 방향의 차이가 없다는 표시예요. `empty`는 허용 목록을 빈 값으로 수집한 사례라 승인 주소 두 개가 모두 `missing`에 나와요. 실제 서버에서 모든 접속을 막았다는 뜻으로 읽으려면 목록에 없는 주소에 적용되는 규칙까지 알아야 해요.

반면 `account-only`와 `unread`에서는 `compare`가 수집 상태를 반환하고 집합 비교로 넘어가지 않아요. 두 사례 모두 어느 주소를 허용했는지 알 수 없어요. 전자는 출발지 자료를 받아야 하고 후자는 조회가 실패한 이유부터 살펴야 해요. 종료 코드 0은 가상 사례 다섯 건을 입력 형식에 맞게 처리했다는 뜻이에요.

## 주소 하나를 받을 자리에 범위가 오면

두 번째 파일에서는 `allowed`에 `192.0.2.0/24`를 넣었어요. 네트워크 범위도 접근 정책에서 사용할 수 있지만 이 실습의 입력 단위는 호스트 주소 한 개예요. 범위의 첫 주소만 골라 비교하면 나머지 주소는 비교에서 빠져요.

```powershell
python -I -B -X utf8 u56_host_lists.py u56_range.toml
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u56_host_lists.py u56_range.toml
echo $?
```

`IPv4Address(value)`가 범위를 개별 주소로 해석할 수 없어 `address_set`이 사례 이름 `range`를 붙인 오류를 전달해요. `main`은 모든 사례의 결과를 모아야 출력하므로 이 입력에서는 비교 결과가 나오지 않아요.

[[run:2]]

표준 출력의 `records-reported=0`은 내보낸 비교 결과가 없다는 뜻이고, 표준 오류의 `input error: range: expected one IPv4 address per entry`는 다시 살필 입력을 가리켜요. 종료 코드 2는 형식 오류를 알린 값이에요. 실제 정책에 범위나 호스트 이름이 있다면 그 규칙이 어떤 출발지에 적용되는지 따로 해석해야 해요.

## 참고 자료

- [한국인터넷진흥원, 2026 주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드](https://www.kisa.kr/2060204/form?postSeq=22&page=1)
- [RFC 5737, IPv4 Address Blocks Reserved for Documentation](https://www.rfc-editor.org/rfc/rfc5737)
- [Python 3.12 문서, ipaddress](https://docs.python.org/3.12/library/ipaddress.html)
