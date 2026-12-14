---
title: "U-58: 불필요한 SNMP 서비스 구동 점검"
description: "SNMP 서비스가 지금 멈춰 있어도 시작 설정은 켜져 있을 수 있어요. 두 상태가 엇갈리는 가상 기록을 비교하면 어느 쪽을 더 살펴야 하는지 알 수 있어요."
date: "2026-12-14T18:30:27+09:00"
sourcesChecked: "2026-12-13"
category: "critical-infrastructure"
assessmentTarget: "unix"
tags: ["Unix", "SNMP", "systemd", "KISA"]
draft: false
series: "unix-2026"
seriesOrder: 58
---

SNMP는 관리 시스템이 장비나 서버의 상태를 수집할 때 쓰는 프로토콜이에요. Linux에서 그 요청을 처리하는 서비스가 `snmpd`예요. 서비스를 정지한 직후에 상태를 조회하면 `inactive`라고 나올 수 있어요. `inactive`는 *지금* 서비스가 멈춰 있다는 뜻이에요. 부팅할 때 시작하도록 등록돼 있는지는 어디에서 읽을 수 있을까요?

## 지금 실행 중인지, 시작하도록 등록했는지

systemd를 쓰는 Linux에서는 서비스의 현재 활성 상태와 유닛 파일의 활성화 설정을 따로 조회해요. `systemctl is-active snmpd.service`로 현재 상태를 보고 `systemctl is-enabled snmpd.service`로 시작 설정을 확인해요. 예를 들어 시작 설정이 `disabled`여도 서비스를 수동으로 시작할 수 있어요. `enabled`는 부팅할 때 시작하도록 연결해 둔 상태라 실제 실행에 성공했는지는 부팅한 뒤 확인해야 해요.

그림에는 두 가상 사례의 같은 항목을 나란히 놓았어요. 각 사례에서 색을 넣은 행이 어떤 값을 담고 있는지 살펴보세요.

[[diagram]]

`stopped`에서는 멈춘 서비스의 시작 설정이 남아 있고 `manual`에서는 시작 설정이 꺼진 서비스가 현재 활성 상태예요. 두 번째 사례의 이름은 가상 입력을 구별하기 위해 붙였어요. 누가 어떤 경로로 시작했는지는 이 두 값에 담겨 있지 않아요.

## U-58에서 말하는 사용 여부

2026년 KISA 가이드의 Unix 항목표 10쪽과 본문 141~142쪽에서 U-58의 공식 항목명은 **불필요한 SNMP 서비스 구동 점검**, 중요도는 **중**이에요. 대상은 Solaris, Linux, AIX, HP-UX 등이에요. 가이드의 판단 기준은 SNMP 서비스를 **사용하지 않으면 양호**, **사용하면 취약**이에요. 기반시설에서 불가피하게 사용하는 경우에는 기본 커뮤니티 문자열 변경과 네트워크 모니터링 등의 보호 조치를 요구해요. 예외 사유나 보호 조치를 기록해도 판단표의 사용 여부 기준은 그대로예요.

불필요한 서비스에는 중지와 비활성화가 함께 제시돼요. 141쪽의 Solaris 5.9 이하 예시는 프로세스와 시작 스크립트를 살피고 142쪽은 Solaris 5.10 이상에서 서비스 관리자를 사용하는 예를 들어요. Linux 예시의 `loaded active running`은 현재 상태를 보여 줘요. AIX 예시에는 실행 중인 서비스와 시작 파일이 각각 나와요. HP-UX 예시는 프로세스와 서비스 스크립트를 다뤄요. 어떤 상태를 수집했는지 설명할 때 이 차이가 필요해요.

## 두 칸을 가진 CSV 읽기

실습 파일은 ZIP을 빈 폴더에 풀면 준비돼요. `u58_service_state.py`, `u58_states.csv`, `u58_swapped.csv`가 보이는 폴더에서 PowerShell이나 Bash를 열어요. Python 3.12와 표준 라이브러리만 사용해요. 관리자 권한이나 SNMP 설치는 필요 없어요.

각 CSV의 첫 줄은 `case,runtime,startup`이에요. 한 행에 가상 사례 이름, 조회 시점의 실행 상태, 시작 설정을 순서대로 담았어요. 실습에서 `active`와 `inactive`는 실행 상태 칸에, `enabled`와 `disabled`는 시작 설정 칸에 써요. 조회를 시도했지만 오류가 났다고 가정하는 칸에는 `error`, 자료 자체를 받지 못한 칸에는 `missing`을 넣어요. 실제 점검에서는 해당 서버의 조회 결과와 조회 오류를 수집해야 해요. 이 프로그램은 CSV만 읽으며 서비스나 네트워크에는 접근하지 않아요.

[[download]]

아래 코드에서 `RUNTIME`과 `STARTUP`은 각 칸에서 받을 값과 출력할 메모를 짝지어요. 메모가 빈 문자열이면 해당 칸에 덧붙일 내용이 없다는 뜻이에요.

```python
import csv
import io
from pathlib import Path
import re
import sys


RUNTIME = {
    "active": "running",
    "inactive": "",
    "error": "retry-runtime",
    "missing": "collect-runtime",
}
STARTUP = {
    "enabled": "enabled",
    "disabled": "",
    "error": "retry-startup",
    "missing": "collect-startup",
}


def summarize(raw):
    rows = csv.reader(io.StringIO(raw.decode("utf-8"), newline=""), strict=True)
    if next(rows, None) != ["case", "runtime", "startup"]:
        raise ValueError("expected case,runtime,startup header")
    names = set()
    result = []
    for number, row in enumerate(rows, start=1):
        if len(row) != 3:
            raise ValueError(f"record {number}: expected three fields")
        name, runtime, startup = row
        if not re.fullmatch(r"[a-z][a-z-]{0,23}", name) or name in names:
            raise ValueError(f"record {number}: invalid or duplicate case")
        if runtime not in RUNTIME or startup not in STARTUP:
            raise ValueError(f"record {number}: unknown state")
        names.add(name)
        notes = [value for value in (RUNTIME[runtime], STARTUP[startup]) if value]
        result.append(f"{name} notes={','.join(notes) or 'none'}")
    if not result:
        raise ValueError("expected at least one record")
    return result


def main(args):
    if len(args) != 1:
        print("expected one CSV file", file=sys.stderr)
        return 2
    try:
        with Path(args[0]).open("rb") as stream:
            raw = stream.read(8193)
        if len(raw) > 8192:
            raise ValueError("input exceeds 8192 bytes")
        result = summarize(raw)
    except (OSError, UnicodeError, csv.Error):
        print("cannot read UTF-8 CSV", file=sys.stderr)
    except ValueError as error:
        print(f"input error: {error}", file=sys.stderr)
    else:
        print(*result, sep="\n")
        return 0
    print("records-reported=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

사용하는 셸의 명령 한 묶음을 선택하세요. 두 번째 줄은 바로 앞 Python 프로세스의 숫자 종료 코드를 보여 줘요. PowerShell에서 `$?`는 명령의 성공 여부이므로 여기서는 `$LASTEXITCODE`를 읽어요.

```powershell
python -I -B -X utf8 u58_service_state.py u58_states.csv
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u58_service_state.py u58_states.csv
echo $?
```

첫째 데이터 행은 `stopped,inactive,enabled`예요. 명령 끝의 `u58_states.csv`가 `main(sys.argv[1:])`의 인수로 들어가요. `main`은 8192바이트 한도를 검사하려고 최대 8193바이트를 읽고 한도 안에 있으면 `raw`를 `summarize`에 넘겨요. UTF-8로 해석한 뒤 머리글을 먼저 읽고 데이터 행부터 세므로 이 행의 `number`는 1이에요.

세 필드를 나누면 `name`은 `stopped`예요. 형식에 맞고 앞에서 나온 이름과도 겹치지 않아 두 검사를 통과해요. 두 상태도 각각의 사전에 있어요. 이때 `RUNTIME["inactive"]`는 빈 문자열이고 `STARTUP["enabled"]`는 `"enabled"`예요. 빈 값이 걸러지면서 `notes`에 `["enabled"]`만 남아요. 이 행에서 만든 문자열을 `result`에 담고 마지막 행까지 처리한 뒤 목록을 반환하면 `main`이 한 줄씩 출력해요. 아래 첫 줄이 바로 `stopped notes=enabled`예요.

[[run:1]]

같은 방식으로 `manual`에는 현재 실행을 가리키는 `running`이 남아요. `quiet`는 `inactive,disabled`여서 두 메모가 모두 비었고 출력의 `or 'none'`이 그 자리를 채웠어요. `none`은 주어진 두 값에서 더 표시할 메모가 없다는 뜻이에요.

`partial`은 시작 설정만 읽은 사례예요. `retry-runtime`이 남았으므로 실행 상태 조회에서 어떤 오류가 났는지 살펴야 해요. 두 자료가 모두 빠진 `no-record`에는 각 칸을 수집하라는 메모가 하나씩 나왔어요. 종료 코드 0은 가상 기록 다섯 건이 입력 규칙에 맞았다는 뜻이에요. 실제 서비스 사용 여부나 업무상 필요성은 서비스 기록과 모니터링 구성에서 판단해야 해요.

## 같은 단어라도 들어갈 칸이 달라요

두 번째 CSV는 첫째 기록을 그대로 두고 둘째 기록에 `swapped,enabled,inactive`를 넣었어요. 같은 폴더에서 이번에는 입력 파일 이름만 바꿔요.

```powershell
python -I -B -X utf8 u58_service_state.py u58_swapped.csv
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u58_service_state.py u58_swapped.csv
echo $?
```

`number`가 2일 때 `runtime`으로 들어온 `"enabled"`는 `RUNTIME`에 없어요. 여기서 `ValueError`가 발생해 첫째 기록까지 모아 둔 `result`도 반환하지 않아요.

[[run:2]]

표준 출력의 `records-reported=0`은 밖으로 내보낸 기록 수예요. 표준 오류의 `input error: record 2: unknown state`와 종료 코드 2는 CSV를 고칠 위치를 좁혀 줘요. 이때 `record 2`는 머리글을 뺀 둘째 데이터 기록이므로 예제 파일에서는 셋째 줄의 두 상태 칸을 살펴보면 돼요.

## 참고 자료

- [한국인터넷진흥원, 주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드](https://www.kisa.kr/2060204/form?postSeq=22&page=1)
- [systemd, systemctl 명령 설명서](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html)
