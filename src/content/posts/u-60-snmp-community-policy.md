---
title: "U-60: SNMP Community String 복잡성 설정"
description: "같은 9글자여도 영문자와 숫자만 쓴 경우와 특수문자까지 포함한 경우에는 적용할 길이 기준이 달라요. 가상 CSV에서 두 조합과 경계값을 비교해요."
date: "2026-12-20T18:35:26+09:00"
sourcesChecked: "2026-12-19"
category: "critical-infrastructure"
assessmentTarget: "unix"
tags: ["Unix", "SNMP", "커뮤니티 문자열", "KISA"]
draft: false
series: "unix-2026"
seriesOrder: 60
---

SNMP를 사용하는 장비의 점검표에 ‘9글자’라고만 적혀 있다면, 길이를 한 글자 늘려야 할까요? U-60에서는 먼저 그 9글자에 어떤 종류의 문자가 들어 있는지 살펴봐요. 영문자와 숫자로만 구성했다면 한 글자가 모자라고 둘에 특수문자까지 포함했다면 길이 조건을 충족해요.

## 점검표의 ‘9글자’를 읽는 법

2026년 KISA 가이드의 Unix 항목표 10쪽과 본문 145~147쪽에서 **SNMP Community String 복잡성 설정**은 중요도 **중**이고 대상은 SOLARIS, LINUX, AIX, HP-UX 등이에요. 여기서 커뮤니티 문자열은 관리 시스템과 장비가 SNMP 정보를 주고받을 때 사용하는 공유 값이에요.

145쪽의 양호 기준은 기본값인 `public`, `private`를 피하고 두 가지 구성 중 하나를 충족하는 거예요. 영문자와 숫자를 포함하면 **10자리 이상**, 영문자와 숫자에 특수문자까지 포함하면 **8자리 이상**이에요. 기본값을 쓰거나 해당 조합의 최소 길이에 미달하면 취약에 해당해요. SNMP v3는 별도 인증 기능을 사용하므로 가이드는 v3 인증 비밀번호가 복잡성 기준을 만족하는지 따로 살피도록 해요. SNMP를 사용하지 않는 경우에는 서비스를 중지하고 비활성화하는 것이 가이드의 조치예요.

그림 속 두 기록은 모두 기본값을 쓰지 않고 길이가 9자라고 가정했어요. 각 기록의 문자 조합에 맞는 최소 길이를 바로 옆에 놓으면 어느 쪽에서 한 글자가 부족한지 보여요.

[[diagram]]

실제 점검에서는 어떤 서비스 설정에서 해당 값을 쓰는지도 알아야 해요. 가이드 146쪽의 Linux 사례는 Red Hat 계열에서 `com2sec`를, Debian 계열에서 `rocommunity`와 `rwcommunity`를 예로 들어요. 운영 자료에 기록을 남길 때는 대상 설정과 점검 시점을 밝히고, 공유 값 원문을 복사하지 않고도 결과를 설명할 수 있어요.

## 문자 종류와 길이만 담은 실습

ZIP을 빈 폴더에 풀고 `u60_lengths.py`, `u60_counts.csv`, `u60_conflict.csv`가 함께 있는 폴더로 이동하세요. 실습은 Python 3.12의 표준 라이브러리로 UTF-8 CSV를 읽어요. 관리자 권한이나 네트워크 연결은 필요 없고 두 입력 파일은 ZIP에 들어 있어요.

[[download]]

첫 파일에서 `observed,alpha-digit,9`는 영문자와 숫자로 구성된 9자였다고 기록한 가상 사례예요. 이어지는 `observed,alpha-digit-symbol,9`에는 특수문자도 있었다고 적혀 있어요. 아래 코드의 `MINIMUM`은 두 표기를 각각의 최소 길이와 짝지어요.

```python
import csv
import io
import re
import sys
from pathlib import Path

MINIMUM = {"alpha-digit": 10, "alpha-digit-symbol": 8}


def compare(row, number):
    if len(row) != 3:
        raise ValueError(f"row {number}: expected three fields")
    state, group, count = row
    if state in ("missing", "read-error"):
        if group or count:
            raise ValueError(f"row {number}: unavailable record has values")
        return f"row={number} evidence={state}"
    if state != "observed" or group not in MINIMUM:
        raise ValueError(f"row {number}: unknown state or composition")
    if not re.fullmatch(r"[1-9][0-9]{0,3}", count):
        raise ValueError(f"row {number}: invalid length")
    length = int(count)
    if length < len(group.split("-")):
        raise ValueError(f"row {number}: length conflicts with composition")
    minimum = MINIMUM[group]
    result = "short" if length < minimum else "meets-length"
    return f"row={number} length={length} minimum={minimum} result={result}"


def read_rows(path):
    with path.open("rb") as stream:
        data = stream.read(8193)
    if len(data) > 8192:
        raise ValueError("fixture exceeds 8192 bytes")
    rows = csv.reader(io.StringIO(data.decode("utf-8"), newline=""), strict=True)
    if next(rows, None) != ["state", "composition", "length"]:
        raise ValueError("invalid header")
    lines = [compare(row, n) for n, row in enumerate(rows, start=1)]
    if not lines:
        raise ValueError("no data rows")
    return lines


def main(args):
    if len(args) != 1:
        print("usage: u60_lengths.py INPUT.csv", file=sys.stderr)
        return 2
    try:
        lines = read_rows(Path(args[0]))
    except (OSError, UnicodeError, csv.Error):
        message = "cannot read UTF-8 CSV"
    except ValueError as error:
        message = str(error)
    else:
        for line in lines:
            print(line)
        return 0
    print("rows-reported=0")
    print(f"input error: {message}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

자신이 쓰는 셸의 명령 한 묶음을 실행해 보세요. 두 번째 줄은 방금 실행한 Python의 숫자 종료 코드를 표시해요. PowerShell의 `$?`는 성공 여부를 나타내므로 숫자는 `$LASTEXITCODE`로 읽어요.

```powershell
python -I -B -X utf8 u60_lengths.py u60_counts.csv
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u60_lengths.py u60_counts.csv
echo $?
```

이 명령에서 `main(sys.argv[1:])`으로 넘어가는 값은 파일 이름 하나예요. `read_rows`는 지정한 파일을 최대 8193바이트까지 읽고 8192바이트를 넘으면 멈춰요. UTF-8 텍스트의 머리글이 `state,composition,length`이면 첫 데이터 행부터 번호를 1로 매겨 `compare`에 전달해요.

둘째 데이터 행을 따라가 볼게요. `number=2`이고 세 필드는 `observed`, `alpha-digit-symbol`, `9`예요. 수집한 행이므로 미수집·조회 오류 분기를 지나고 조합 이름이 `MINIMUM`에 있어 길이를 읽어요. `count`의 `"9"`는 앞에 0이 없는 1~4자리 양의 정수 표기예요. 정수로 바꾸면 `length`는 9예요. `alpha-digit-symbol`을 하이픈에서 나누면 문자 종류가 세 가지예요. 기록한 길이가 종류의 수보다 작으면 입력 오류가 나지만 이 행은 그 검사를 통과해요. 이 형식 제한은 실습 파일을 위한 규칙이에요.

이제 `minimum = MINIMUM[group]`은 8이에요. `9 < 8`이 거짓이라 `compare`는 `row=2 length=9 minimum=8 result=meets-length`를 돌려줘요. 첫째 행은 길이가 같아도 최소 길이가 10이라 `9 < 10`이 참이에요. 실행 기록에서 두 줄의 `minimum`과 `result`를 짝지어 볼 수 있어요.

[[run:1]]

셋째 행의 10자와 넷째 행의 8자는 각각 최소 길이와 정확히 같아요. 두 줄에 모두 `meets-length`가 찍힌 건 ‘이상’에 경계값도 포함되기 때문이에요. 이 CSV에는 기본값 사용 여부나 v3 인증 설정이 없으므로 이 출력으로 읽을 수 있는 범위는 기록된 조합의 길이까지예요.

다섯째 행의 `read-error`는 조회를 시도했으나 실패했다고 가정한 기록이에요. 이때는 오류 원인을 살핀 뒤 설정을 다시 조회해야 해요. 여섯째 행의 `missing`은 수집 자료 자체가 없어서 대상과 수집 시점을 먼저 정해야 한다는 뜻이에요. 둘 다 길이를 비워 두고 해당 상태를 그대로 출력했어요. 종료 코드 0은 여섯 행이 모두 입력 규칙에 맞아 출력됐다는 의미예요.

## 미수집 행에 숫자가 남은 경우

두 번째 파일에는 정상인 첫 행 다음에 `missing,alpha-digit,9`가 있어요. 이 행을 허용하면 미수집이라고 적어 둔 자료에서 길이 비교 결과가 나올 수 있어요. 같은 폴더에서 입력 파일 이름만 바꿔 실행해요.

```powershell
python -I -B -X utf8 u60_lengths.py u60_conflict.csv
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u60_lengths.py u60_conflict.csv
echo $?
```

`state`가 `missing`일 때는 `compare`가 조합과 길이 칸부터 살펴요. 여기서는 두 칸 모두 비어 있지 않아 `if group or count`에서 예외가 발생해요. 읽어 둔 첫 행도 `read_rows`가 목록 전체를 반환한 뒤에야 출력할 수 있어요.

[[run:2]]

표준 출력에는 `rows-reported=0`만 남고 표준 오류는 `input error: row 2: unavailable record has values`예요. 종료 코드 2가 나오면 이 파일에서는 머리글 아래 두 번째 데이터 행을 살펴보세요. 이전에 수집한 값이 남은 것이라면 그 시점의 기록과 지금 미수집인 기록을 구분해야 해요.

## 참고 자료

- [한국인터넷진흥원, 2026 주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드](https://www.kisa.kr/2060204/form?postSeq=22&page=1)
- [Python 3.12 문서, csv 파일 읽기와 쓰기](https://docs.python.org/ko/3.12/library/csv.html)
