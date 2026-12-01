---
title: "U-50: DNS ZoneTransfer 설정"
description: "가상 DNS 존의 승인 대장과 전송 허용 목록을 비교해 대장에 없는 서버와 허용 목록에서 빠진 서버를 찾아봐요."
date: "2026-12-01T18:59:51+09:00"
sourcesChecked: "2026-12-01"
category: "critical-infrastructure"
assessmentTarget: "unix"
tags: ["Unix", "DNS", "BIND", "접근 제어", "KISA"]
draft: false
series: "unix-2026"
seriesOrder: 50
---

DNS의 **존(zone)**은 한 관리 주체가 맡는 이름 공간의 일부예요. 주 서버가 관리하는 존 데이터를 보조 서버가 복제해 두면 보조 서버도 그 데이터로 질의에 답할 수 있어요. 이때 존 데이터를 넘겨주는 기능이 존 전송(Zone Transfer)이에요. 승인 대장과 설정에 서버가 둘씩 적혀 있어도 이름을 하나씩 맞춰 보면 차이가 드러날 수 있어요.

## 두 목록에서 자리가 바뀐 서버

그림은 가상 존 `blue`의 승인 대장과 전송을 허용한 목록이에요. 보조 서버에 붙인 표식을 같은 줄에 놓으면 어느 쪽에만 들어 있는지 눈에 들어와요.

[[diagram]]

`spare`는 전송을 허용한 목록에만 있으니 이 서버에 대한 승인이 있는지 살펴야 해요. 반대로 `west`는 승인 대장에만 있어요. 이 서버가 복제본을 계속 받아야 한다면 설정에서 빠진 경위를 살펴봐요. 마지막 복제가 언제 끝났는지는 보조 서버에 남은 전송 기록에서 살펴볼 수 있어요.

KISA의 2026년 가이드 121쪽은 U-50의 중요도를 **상**, 적용 대상을 Solaris, Linux, AIX, HP-UX 등으로 제시해요. 점검 대상은 보조 네임 서버로 존 전송을 제한하는 설정이에요. **허가된 사용자에게만 전송을 허용하면 양호, 모든 사용자에게 허용하면 취약**으로 판단해요. 누구나 전송받을 수 있으면 존에 담긴 호스트 정보가 외부에 드러날 수 있어요.

가이드에는 이전 형식의 `xfrnets`와 BIND 설정의 `allow-transfer`가 나와요. 실제 설정을 검토할 때는 포함된 파일까지 따라가 해당 존에 적용되는 값을 찾아야 해요. BIND에서는 존에 지정한 `allow-transfer`가 상위 `options` 또는 `view`의 값보다 우선해요. DNS를 사용하는 서버라면 승인받은 대상을 올바르게 등록해야 보조 서버가 복제본을 받을 수 있어요. 가이드는 DNS를 사용하지 않는 경우 서비스 중지와 비활성화를 안내해요.

## 수집 자료를 목록으로 옮기는 방법

실습에서는 각 존의 승인 대장을 확보했다고 가정해요. 설정을 읽었다면 적용 범위에 따라 대상이 나열된 `listed`, 전송을 허용하지 않는 `none`, 모두에게 허용하는 `all` 중 하나로 옮겨 적어요. 설정을 열다가 오류가 났으면 `read-error`, 설정 자료 자체를 받지 못했다면 `not-collected`예요. 오류 기록이나 수집 내역이 있어야 실제로 어느 경우인지 구별할 수 있어요.

ZIP을 빈 폴더에 풀고 `u50_transfer_roster.py`, `u50_zones.txt`, `u50_invalid.txt`가 함께 있는 폴더로 이동하세요. Python 3.12와 표준 라이브러리로 실행하며 추가 패키지나 관리자 권한은 필요 없어요. 프로그램이 여는 파일은 인수로 넘긴 가상 대장 하나예요.

[[download]]

입력 한 줄은 세로줄로 나눈 네 칸이에요. 차례대로 존 표식, 승인한 서버, 수집 상태, 설정에서 허용한 서버예요. 표식은 영문 소문자 1\~12자로 정했고 여러 서버는 쉼표로 구분해요. `listed`에만 마지막 칸에 이름을 쓰고 나머지 상태에서는 `-`를 써요. 단순화한 입력 형식이므로 BIND 설정 파일을 직접 읽거나 DNS 서버에 접속할 일은 없어요.

```python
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
```

## blue 행에서 차이가 두 방향으로 나오는 이유

ZIP을 푼 폴더에서 사용하는 셸에 맞는 블록 하나를 실행하세요. PowerShell의 `$LASTEXITCODE`에는 Python 프로그램의 숫자 종료 코드가 남아요. `$?`는 명령의 성공 여부를 나타내요.

```powershell
python -I -B -X utf8 u50_transfer_roster.py u50_zones.txt
$LASTEXITCODE
```

Bash에서는 Python을 실행한 직후 `echo $?`로 숫자를 읽어요.

```bash
python -I -B -X utf8 u50_transfer_roster.py u50_zones.txt
echo $?
```

`main(sys.argv[1:])`에는 파일 이름 `u50_zones.txt` 하나가 들어가요. 최대 4097바이트를 읽어 4096바이트를 초과하면 멈추고, 크기가 범위 안이면 UTF-8로 해석해 줄 목록을 `report(lines)`에 넘겨요.

첫 줄 `blue|east,west|listed|east,spare`는 네 칸으로 나뉘어요. 처음 보는 존이므로 `seen`에 `blue`를 넣고, `names(roster, number)`에서 표식과 중복을 검사해 `east`와 `west`를 담은 집합을 만들어요. 이 집합이 `difference`의 `approved`가 돼요. 여기서 `state == "listed"`가 참이라 `detail`도 읽어요. 그 결과 `allowed`에는 `east`와 `spare`가 들어가요.

두 집합에서 공통인 `east`를 빼면 `allowed - approved`에는 `spare`, `approved - allowed`에는 `west`가 남아요. `display`는 남은 표식을 정렬해 보여 주고 빈 집합에는 `-`를 써요. `report`가 반환한 목록을 출력하면 첫 줄이 `blue scope=listed extra=spare missing=west`가 돼요.

[[run:1]]

`mint`는 두 목록이 일치해서 두 칸 모두 `-`예요. `white`는 아무에게도 허용하지 않는다고 기록했기 때문에 허용 집합을 비운 채 계산해요. 그 결과 승인한 `east`가 `missing`에 남아요. `amber`에서 읽은 `all`은 전송 대상을 제한하지 않는다는 기록이에요. 이 경우 프로그램은 전체 대상을 열거하지 않고 `extra=? missing=?`를 출력해요. `gray`와 `lilac`에도 물음표가 나오지만 각각 조회 오류와 미수집이므로 전송 허용 범위는 알 수 없어요. 종료 코드 0은 여섯 줄을 입력 형식에 맞게 처리했다는 뜻이에요.

## 이름을 쓸 수 없는 칸에 이름이 들어가면

`u50_invalid.txt`의 둘째 줄에는 `ochre|east|not-collected|east`라고 적혀 있어요. 설정 자료를 받지 못했다고 하면서 그 설정에서 읽은 서버 이름을 함께 적은 셈이에요. 같은 폴더에서 다음 명령을 실행하고 바로 이어서 PowerShell은 `$LASTEXITCODE`, Bash는 `echo $?`로 종료 코드를 읽으세요.

```text
python -I -B -X utf8 u50_transfer_roster.py u50_invalid.txt
```

`difference`에서 `not-collected`를 처리하려면 `detail == "-"`도 참이어야 해요. 이 줄의 값은 `east`여서 오류가 발생해요. 그래서 이번에는 `report`가 끝까지 목록을 반환하지 못해요.

[[run:2]]

표준 오류의 `입력 오류: line 2: inconsistent scope and list`가 고칠 줄을 가리켜요. 표준 출력은 `zones-reported=0`이고 종료 코드는 2예요. 첫 줄에서 계산한 값도 개별 결과로 출력되지 않았어요. 이런 기록을 받았다면 둘째 줄의 이름이 승인 대장에서 온 것인지, 별도로 받은 설정 자료에서 온 것인지 출처를 구분해야 두 목록을 다시 비교할 수 있어요.

## 참고 자료

- [KISA, 2026 주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드](https://www.kisa.kr/2060204/form?postSeq=22&page=1)
- [ISC, BIND 9 Configuration Reference의 allow-transfer](https://bind9.readthedocs.io/en/stable/reference.html#namedconf-statement-allow-transfer)
