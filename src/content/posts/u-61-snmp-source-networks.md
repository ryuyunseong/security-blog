---
title: "U-61: SNMP Access Control 설정"
description: "SNMP 설정에서 읽기 권한과 요청의 출발지는 서로 다른 조건이에요. 관리 주소 하나를 두 IPv4 범위에 대입해 어느 범위에 들어가는지 살펴봐요."
date: "2026-12-22T18:32:46+09:00"
sourcesChecked: "2026-12-21"
category: "critical-infrastructure"
assessmentTarget: "unix"
tags: ["Unix", "SNMP", "접근 제어", "KISA"]
draft: false
series: "unix-2026"
seriesOrder: 61
---

서버 상태를 수집하는 관리 시스템의 주소가 `192.0.2.10`이라고 가정해 볼게요. SNMP 설정에 ‘읽기 전용’이라고 적혀 있으면 관리 시스템이 할 수 있는 일은 짐작할 수 있어요. 어느 주소에서 읽기 요청을 보낼 수 있는지는 같은 설정의 다른 칸에 적혀 있어요.

## 읽기 권한 옆에 있는 출발지

2026년 KISA 가이드의 Unix 항목표 10쪽과 본문 148~149쪽에 실린 U-61의 공식 항목명은 **SNMP Access Control 설정**, 중요도는 **상**이에요. Solaris, Linux, AIX, HP-UX 등이 대상이며 SNMP 서비스에 접근 제어가 설정돼 있으면 양호하고 설정돼 있지 않으면 취약해요. 가이드는 사용 중인 서비스에 접근 제어를 설정하고 서비스를 쓰지 않으면 중지한 뒤 비활성화하도록 안내해요.

Debian 계열 Linux를 예로 들면 `/etc/snmp/snmpd.conf`의 `rocommunity`는 읽기 권한을, `rwcommunity`는 읽기와 쓰기 권한을 정해요. 두 지시문 모두 요청을 받기로 한 출발지를 지정할 수 있어요. 가이드의 Red Hat 계열 예시에서는 `com2sec`의 출발지 칸을 살펴요. 점검 자료를 준비할 때는 커뮤니티 문자열 원문을 옮길 필요 없이 해당 서비스에 적용되는 규칙의 권한과 출발지 범위를 함께 기록해 두면 돼요.

아래 그림의 두 규칙은 각각 별개의 가상 설정이에요. 주소의 앞 세 부분은 모두 `192.0.2`라서 칸마다 마지막 숫자만 적었어요. `/30`은 왼쪽부터 30비트가 같은 IPv4 주소 네 개를 묶어요. 첫 범위의 8부터 11까지, 둘째 범위의 12부터 15까지 양 끝을 포함해 읽어 보세요.

[[diagram]]

관리 주소의 마지막 숫자 10은 첫 범위에만 들어가요. 여기에 나온 네 칸은 주소가 범위에 속하는지를 보여 줘요. 실제로 SNMP 요청이 허용되는지 판단하려면 서비스에 적용된 다른 접근 규칙과 권한도 함께 살펴야 해요.

## 관리 주소 하나를 규칙마다 대조하기

ZIP을 빈 폴더에 풀고 `u61_sources.py`, `u61_rules.csv`, `u61_hostbits.csv`가 모여 있는 폴더에서 셸을 열어 주세요. Python 3.12 표준 라이브러리와 일반 파일 읽기 권한으로 실행할 수 있어요. 주소는 메모리에서만 비교하므로 SNMP 서비스나 네트워크 연결을 준비할 필요가 없어요.

[[download]]

`u61_rules.csv`의 머리글은 `state,source`예요. `recorded`로 시작하는 행에는 설정에서 읽었다고 가정한 IPv4 범위를 적고 조회 오류(`read-error`)나 미수집(`missing`) 행은 주소 칸을 비워요. 관리 시스템의 주소는 실행할 때 두 번째 인수로 전달해요.

```python
import csv
import io
import sys
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path


def describe(row, number, manager):
    if len(row) != 2:
        raise ValueError(f"row {number}: expected two fields")
    state, source = row
    if state in ("missing", "read-error"):
        if source:
            raise ValueError(f"row {number}: unexpected network")
        return f"row={number} evidence={state}"
    if state != "recorded":
        raise ValueError(f"row {number}: unknown state")
    address, slash, prefix = source.partition("/")
    if not slash or not prefix.isascii() or not prefix.isdecimal():
        raise ValueError(f"row {number}: expected IPv4 CIDR")
    try:
        network = IPv4Network((address, int(prefix)), strict=True)
    except ValueError:
        raise ValueError(f"row {number}: invalid network or host bits") from None
    match = "inside" if manager in network else "outside"
    return f"row={number} network={network} match={match}"


def main(args):
    if len(args) != 2:
        print("usage: u61_sources.py INPUT.csv MANAGER_IP", file=sys.stderr)
        return 2
    try:
        manager = IPv4Address(args[1])
        with Path(args[0]).open("rb") as stream:
            data = stream.read(8193)
        if len(data) > 8192:
            raise ValueError("input exceeds 8192 bytes")
        rows = csv.reader(io.StringIO(data.decode("utf-8"), newline=""), strict=True)
        if next(rows, None) != ["state", "source"]:
            raise ValueError("expected state,source header")
        results = [describe(row, n, manager) for n, row in enumerate(rows, 1)]
        if not results:
            raise ValueError("no records")
    except (OSError, UnicodeError, csv.Error):
        print("input error: cannot read UTF-8 CSV", file=sys.stderr)
    except ValueError as error:
        print(f"input error: {error}", file=sys.stderr)
    else:
        for result in results:
            print(result)
        return 0
    print("rows-reported=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

사용 중인 셸에서 아래 두 줄을 실행해 보세요. PowerShell의 `$?`는 성공 여부를 뜻하므로 숫자 종료 코드는 `$LASTEXITCODE`로 읽어요.

```powershell
python -I -B -X utf8 u61_sources.py u61_rules.csv 192.0.2.10
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u61_sources.py u61_rules.csv 192.0.2.10
echo $?
```

`main(sys.argv[1:])`은 첫 인수에서 입력 파일 이름을, 둘째 인수에서 관리 주소를 받아요. `IPv4Address(args[1])`이 만든 `manager`는 `192.0.2.10`이에요. 프로그램은 파일에서 최대 8193바이트를 읽어 8192바이트 한도를 검사하고 UTF-8 CSV의 머리글이 맞으면 첫 데이터 행부터 번호를 매겨요.

둘째 데이터 행 `recorded,192.0.2.12/30`에서는 `describe`의 `number`가 2예요. `state`가 `recorded`이므로 수집 오류나 미수집을 돌려주는 분기를 지나가요. `source.partition("/")`이 주소 `192.0.2.12`와 접두사 길이 `30`을 나누면 `IPv4Network`가 두 값으로 범위를 만들어요. 이 범위는 마지막 숫자가 12부터 시작하므로 `manager in network`는 거짓이에요. 함수가 돌려준 `row=2 network=192.0.2.12/30 match=outside`가 결과 목록에 들어가고 모든 행을 읽은 뒤 표준 출력의 둘째 줄에 나타나요.

[[run:1]]

실행 기록의 첫째 줄과 셋째 줄에는 똑같이 `inside`가 나와요. 첫 범위는 주소 네 개만 포함하지만 셋째 범위 `0.0.0.0/0`에는 IPv4 주소 전체가 들어가기 때문이에요. 관리 주소 하나가 포함됐다는 결과만으로 출발지가 필요한 범위로 제한됐다고 판단하면 이 차이를 놓쳐요.

넷째 줄의 `read-error`는 설정을 읽으려다 실패한 경우이고 마지막 줄의 `missing`은 조회 자료를 받지 못한 경우예요. 전자라면 조회 오류와 읽기 권한을 살펴야 하고 후자라면 해당 서비스에서 사용한 설정 자료부터 확보해야 해요. 두 상태 모두 출발지 제한의 유무를 판단할 근거가 없어요. 종료 코드 0은 다섯 행이 실습 입력 형식에 맞아 출력됐다는 뜻이에요.

## 범위의 시작 주소가 어긋난 행

두 번째 파일의 둘째 행에는 관리 주소와 같은 `192.0.2.10/30`이 들어 있어요. 앞의 예에서 봤듯이 이 주소가 속한 범위의 시작은 `192.0.2.8`이에요. 실습 입력은 범위의 시작 주소를 요구하므로 다음 명령에서는 오류가 나요.

```powershell
python -I -B -X utf8 u61_sources.py u61_hostbits.csv 192.0.2.10
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u61_sources.py u61_hostbits.csv 192.0.2.10
echo $?
```

`strict=True`인 `IPv4Network`는 호스트를 구별하는 뒤쪽 비트가 남아 있으면 예외를 내요. `describe`가 둘째 행에서 예외를 내면서 `results` 목록을 끝까지 만들 수 없어 첫째 행의 결과도 출력하지 않아요.

[[run:2]]

표준 출력에는 결과 행 수인 `rows-reported=0`이 찍히고 표준 오류에 `input error: row 2: invalid network or host bits`가 남았어요. 종료 코드 2를 받으면 입력 파일의 둘째 데이터 행에서 원래 기록이 개별 호스트를 가리켰는지 네트워크 전체를 가리켰는지 살펴보세요. 범위의 시작 주소로 자동 보정하면 원래 기록에서 어느 쪽을 뜻했는지 알 수 없어요.

## 참고 자료

- [한국인터넷진흥원, 주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드](https://www.kisa.kr/2060204/form?postSeq=22&page=1)
- [Net-SNMP, snmpd.conf 설정 설명서](https://www.net-snmp.org/docs/man/snmpd.conf.html)
- [Python 3.12, ipaddress 모듈의 IPv4 네트워크](https://docs.python.org/ko/3.12/library/ipaddress.html#ip-network-definitions)
