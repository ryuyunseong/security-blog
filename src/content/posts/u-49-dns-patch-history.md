---
title: "U-49: DNS 보안 버전 패치"
description: "가상 BIND 점검 이력에서 점검 사이에 며칠이 지났는지 계산하고 패치 적용 기록과 실행 중인 빌드의 표식이 같은지 따로 살펴봐요."
date: "2026-11-30T18:40:06+09:00"
sourcesChecked: "2026-11-30"
category: "critical-infrastructure"
assessmentTarget: "unix"
tags: ["Unix", "DNS", "BIND", "패치 관리", "KISA"]
draft: false
series: "unix-2026"
seriesOrder: 49
---

가상 DNS 서버의 점검 대장에는 9월 30일 바로 다음에 11월 1일이 나와요. 두 점검일의 날짜 차이는 32일이에요. 나중 점검일의 패치 적용 기록에는 `rev-c`가 적혀 있고 실행 중인 빌드 칸에는 `rev-b`가 남아 있어요. 두 날짜를 비교하면 점검 간격을 알 수 있고, 같은 날의 두 표식을 비교하면 적용했다고 기록한 빌드가 실행 자료에도 나타나는지 볼 수 있어요.

## 점검 간격과 빌드 표식을 한 줄에서 읽기

아래 그림은 같은 가상 서버의 점검 두 건을 이어 놓은 거예요. 이 예제에서는 점검 간격을 최대 **30일**로 정했어요. 9월 30일의 두 표식은 같지만 11월 1일에는 서로 달라요.

[[diagram]]

32일이라는 간격은 대장에 남은 두 날짜로 계산할 수 있어요. 그사이에 다른 점검을 했는지, 서로 다른 표식이 왜 나왔는지는 날짜 계산으로 알 수 없어요. 중간 기록이 빠졌는지 먼저 살펴보고 두 표식을 비교할 때는 변경 기록과 실행 자료가 같은 서버를 가리키는지, 각각 언제 수집했는지 대조해야 해요.

KISA의 2026년 가이드 118\~120쪽에서 U-49의 중요도는 **상**이고 대상은 Solaris, Linux, AIX, HP-UX 등이에요. DNS 소프트웨어인 BIND의 최신 버전 사용 여부와 주기적 보안 패치 여부를 살펴보되 판단 기준은 **주기적으로 패치를 관리하면 양호, 관리하지 않으면 취약**이에요. 가이드는 일수로 된 공통 주기를 지정하지 않아요. 이 글의 30일은 예제에서 정한 점검 간격이에요.

DNS 서비스를 사용한다면 패치 정책을 세우고 서비스에 미칠 영향을 검토해 적용해요. 사용하지 않는 경우 가이드는 서비스 중지와 비활성화를 안내해요. 가이드에 나오는 `named -v`는 호출한 실행 파일의 버전을 보여 줘요. 특정 시점에 구동 중이던 빌드까지 대조하려면 그 서비스의 실행 기록이 더 필요해요. 실제 버전의 보안 패치 여부는 설치 경로에 맞춰 ISC의 릴리스 자료 또는 배포판 공급자의 보안 공지와 비교해요.

## 점검 대장을 읽는 작은 프로그램

ZIP을 빈 폴더에 풀면 `u49_patch_history.py`, 기본 입력인 `u49_reviews.txt`, 날짜가 중복된 `u49_duplicate.txt`와 `README.md`가 있어요. 이 파일들이 있는 폴더에서 Python 3.12로 실행하세요. 표준 라이브러리로 날짜와 문자열만 비교해서 BIND 설치나 관리자 권한은 필요 없어요.

입력 한 줄에는 점검일, 적용 기록의 빌드, 실행 자료의 수집 상태, 실행 중인 빌드를 세로줄로 구분해 적어요. `rev-a`, `rev-b`, `rev-c`는 예제 전용 표식이에요. 이름이 같은지만 비교하며 실제 BIND 릴리스 번호로 해석하지 않아요.

- `observed`는 해당 점검일의 실행 자료를 읽었다고 가정한 경우예요. 마지막 칸에 수집한 표식이 들어가요.
- `read-error`는 실행 자료를 조회하려다 실패한 경우예요. 실제 점검이라면 오류 기록을 함께 살펴야 해요.
- `not-collected`는 실행 자료를 수집하지 않은 경우예요. 수집 범위나 작업 내역을 보면 어느 자료가 빠졌는지 알 수 있어요. 뒤의 두 상태는 마지막 칸에 `-`를 적어요.

[[download]]

`build_report`는 점검 대장을 위에서부터 한 줄씩 읽어요. 날짜 계산에는 직전 점검일인 `previous`를 쓰고 같은 날의 두 표식은 `compare_build`에서 대조해요. 실행 자료가 없는 줄도 점검일 자체가 기록돼 있으면 날짜 간격을 계산할 수 있어요.

```python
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
```

## 11월 1일 행이 출력되기까지

아래에서 사용하는 셸의 블록 하나를 실행하세요. PowerShell에서 외부 프로그램의 숫자 종료 코드는 `$LASTEXITCODE`로 읽고 `$?`는 성공 여부를 나타내요.

```powershell
python -I -B -X utf8 u49_patch_history.py u49_reviews.txt
$LASTEXITCODE
```

Bash에서는 같은 명령 직후에 `echo $?`로 숫자를 읽어요.

```bash
python -I -B -X utf8 u49_patch_history.py u49_reviews.txt
echo $?
```

이 명령으로 `main(sys.argv[1:])`에 들어가는 인수는 `u49_reviews.txt` 하나예요. 프로그램은 파일에서 최대 4097바이트를 읽고 4096바이트를 넘으면 멈춰요. 범위 안에 있는 UTF-8 입력을 줄로 나눠 `build_report(lines)`에 넘기면 셋째 줄 `2026-11-01|rev-c|observed|rev-b`를 만날 때 `previous`에는 둘째 줄의 9월 30일이 들어 있어요.

이 줄은 네 칸으로 나뉘고 날짜를 해석한 값도 원래의 연-월-일 표기와 일치해요. `(day - previous).days`는 32이고 예제 주기를 넘긴 일수는 `max(0, 32 - 30)`으로 구한 2예요. 이어서 `compare_build`가 수집 상태 `observed`와 두 표식을 읽어요. `rev-c`와 `rev-b`가 다르므로 `different`를 반환해요. `report`에 이 결과를 추가한 뒤에야 다음 줄을 위해 `previous`를 11월 1일로 옮겨요.

[[run:1]]

실제 출력의 셋째 줄은 `2026-11-01 gap=32d excess=2d build=different`예요. `d`는 날짜를 기준으로 센 일수를 뜻해요. 첫 줄의 `gap=-`는 그보다 앞선 점검일이 입력에 없다는 뜻이에요. 둘째 줄에서는 29일 간격에 두 표식이 일치했고 마지막 두 줄은 모두 14일 간격이지만 실행 빌드 칸의 자료 상태가 달랐어요. 종료 코드 0은 다섯 행을 모두 읽어 결과를 출력했다는 뜻이에요. 첫 점검 이전과 마지막 점검 이후의 공백은 이 입력으로 계산하지 않아요.

## 같은 날짜가 두 번 나오면

별도 입력 `u49_duplicate.txt`에는 9월 30일 행이 둘 있어요. 이 실습의 대장은 하루 한 행을 전제로 해요. 두 줄의 순서를 날짜만으로 정할 수 없어 프로그램이 멈추도록 했어요. 같은 폴더에서 다음 명령을 실행한 직후 PowerShell은 `$LASTEXITCODE`, Bash는 `echo $?`로 종료 코드를 읽으세요.

```text
python -I -B -X utf8 u49_patch_history.py u49_duplicate.txt
```

둘째 줄에서 날짜 차가 0이 되면 `gap <= 0`에 걸려요. 함수가 전체 목록을 반환하기 전에 오류가 나므로 첫째 줄의 계산값도 출력되지 않아요.

[[run:2]]

표준 출력에는 `reported-rows=0`, 표준 오류에는 `line 2: dates must increase`가 남고 종료 코드는 2예요. 실제 대장에 같은 날의 점검이 두 건 있다면 각 작업의 시각과 변경 기록을 살펴야 어느 빌드가 먼저 적용됐는지 구분할 수 있어요.

## 참고 자료

- [KISA, 2026 주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드](https://www.kisa.kr/2060204/form?postSeq=22&page=1)
- [ISC, BIND 릴리스 노트](https://bind9.readthedocs.io/en/stable/notes.html)
- [ISC, BIND 9 Software Vulnerability Matrix](https://kb.isc.org/docs/aa-00913)
- [ISC, BIND 9 매뉴얼의 named 명령](https://bind9.readthedocs.io/en/stable/manpages.html#named)
