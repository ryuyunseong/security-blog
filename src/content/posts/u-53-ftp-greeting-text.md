---
title: "U-53: FTP 서비스 정보 노출 제한"
description: "FTP 서버가 보내는 첫 응답에서 준비 상태를 뜻하는 220과 그 뒤의 인사말을 나눠 봐요. 같은 문구로 시작하는 가상 응답 두 줄을 비교하면 제품 이름과 버전이 어디서 드러나는지 보여요."
date: "2026-12-06T19:33:36+09:00"
sourcesChecked: "2026-12-06"
category: "critical-infrastructure"
assessmentTarget: "unix"
tags: ["Unix", "FTP", "배너", "KISA"]
draft: false
series: "unix-2026"
seriesOrder: 53
---

가상의 FTP 서버가 `220 Ready.`라고 인사해요. 다른 서버의 첫 응답도 같은 글자로 시작하지만 마침표 뒤에 `PaperFTP 4.2`가 더 붙어 있어요. 두 줄 모두 FTP에서 서비스를 사용할 준비가 됐다는 뜻의 응답 코드 `220`을 담고 있어요. 두 번째 인사말에는 서버가 밝힌 제품 이름과 버전이 그대로 나와요. 여기서 PaperFTP는 설명을 위해 지은 이름이에요.

## 첫 응답의 어디까지 공개할까요

KISA의 2026년 가이드에서 U-53은 FTP 접속 배너에 노출되는 정보가 없으면 양호, 있으면 취약으로 판단해요. 특히 서비스 이름이나 버전 정보를 인사말에 넣지 않도록 권고해요. 중요도는 **하**이고 Solaris, Linux, AIX, HP-UX 등이 대상이에요.

아래 그림에서는 운영자가 승인한 가상 문구를 `Ready.`로 정했어요. 두 응답을 마침표까지 나란히 읽은 다음, 그 오른쪽에 어떤 글자가 남는지 보세요.

[[diagram]]

가이드 127~130쪽을 보면 배너 문구를 관리하는 위치는 제품마다 달라요. 예를 들어 vsFTP는 `ftpd_banner`, ProFTP는 `ServerIdent` 설정을 다루고, AIX의 기본 FTP 사례는 메시지 카탈로그에서 인사말을 찾아요. FTP를 쓰지 않는 경우에는 서비스 중지와 비활성화를 안내해요. 계속 쓰는 환경이라면 적용한 설정과 사용자가 실제로 받는 첫 응답을 함께 살펴야 해요.

## 문구를 읽은 경우와 읽지 못한 경우

실습 입력은 각 줄에 `사례 이름|수집 상태|응답 한 줄`을 담은 UTF-8 파일이에요. 권한 있는 점검에서 첫 인사말을 확보했다고 가정하면 `observed` 뒤에 그 줄을 적어요. 자료를 받지 못했으면 `missing`, 조회를 시도했지만 오류가 났으면 `read-error`를 쓰고 마지막 칸을 비워요. 두 경우 모두 서버가 빈 인사말을 보냈는지는 알 수 없어요. 실제 점검에서는 원래의 응답이나 수집 오류 기록을 따로 보관해야 이 구분을 뒷받침할 수 있어요.

ZIP을 빈 폴더에 풀고 `u53_greeting.py`, `u53_greetings.txt`, `u53_conflict.txt`가 함께 있는 폴더에서 실행하세요. Python 3.12와 표준 라이브러리만 사용해요. 관리자 권한이나 FTP 서버를 준비할 필요는 없어요. 파일에 든 응답은 모두 가상이고 프로그램은 지정한 파일 하나만 읽어요.

[[download]]

비교 대상은 `220`과 공백으로 시작하는 한 줄짜리 응답이에요. 예제에서는 화면에 표시할 수 있는 ASCII 문자만 인사말로 받아요. 여러 줄짜리 응답이나 다른 응답 코드에는 이 비교를 적용할 수 없어요. 한 줄의 형식이 잘못되면 원래 인사말은 출력하지 않고 해당 줄 번호를 알려 줘요.

```python
from pathlib import Path
import re
import sys


APPROVED = "Ready."


def compare(state, reply):
    if state in ("missing", "read-error"):
        if reply:
            raise ValueError("text without an observation")
        return state
    if state != "observed" or not reply.startswith("220 "):
        raise ValueError("expected a single-line 220 greeting")
    message = reply[4:]
    if not message or not message.isascii() or not message.isprintable():
        raise ValueError("expected printable ASCII text")
    if message == APPROVED:
        return "match"
    if message.startswith(APPROVED + " "):
        return "extra-text"
    return "different"


def read_rows(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(8193)
    if len(raw) > 8192:
        raise ValueError("fixture exceeds 8192 bytes")
    lines = raw.decode("utf-8").split("\n")
    if lines[-1] == "":
        lines.pop()
    rows = []
    seen = set()
    for number, line in enumerate(lines, 1):
        cells = line.removesuffix("\r").split("|", 2)
        if len(cells) != 3:
            raise ValueError(f"row {number}: expected three fields")
        name, state, reply = cells
        if not re.fullmatch(r"[a-z]{1,12}", name) or name in seen:
            raise ValueError(f"row {number}: invalid or repeated label")
        seen.add(name)
        try:
            result = compare(state, reply)
        except ValueError as error:
            raise ValueError(f"row {number}: {error}") from error
        rows.append(f"{name} result={result}")
    if not rows:
        raise ValueError("empty fixture")
    return rows


def main(args):
    try:
        if len(args) != 1:
            raise ValueError("expected one fixture path")
        rows = read_rows(args[0])
    except (OSError, UnicodeError):
        print("input error: cannot read UTF-8 fixture", file=sys.stderr)
    except ValueError as error:
        print(f"input error: {error}", file=sys.stderr)
    else:
        print(*rows, sep="\n")
        return 0
    print("rows-reported=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## 마침표 다음 글자가 결과를 바꾸는 과정

ZIP에 들어 있는 다섯 사례를 한 번에 읽어 볼게요. 사용하는 셸에 맞는 블록 하나만 실행하세요. PowerShell에서 외부 프로그램의 숫자 종료 코드는 `$LASTEXITCODE`에 들어가요. `$?`는 명령의 성공 여부를 알려 줘요.

```powershell
python -I -B -X utf8 u53_greeting.py u53_greetings.txt
$LASTEXITCODE
```

Bash에서는 같은 Python 명령 바로 다음에 숫자를 출력해요.

```bash
python -I -B -X utf8 u53_greeting.py u53_greetings.txt
echo $?
```

`main(sys.argv[1:])`이 받은 인수는 파일 이름 `u53_greetings.txt` 하나예요. `read_rows`는 최대 8193바이트를 읽고 크기가 8192바이트 이내일 때만 UTF-8로 풀어요. 두 번째 줄 `appended|observed|220 Ready. PaperFTP 4.2`를 처음 두 세로줄에서 나누면 `name`은 `appended`, `state`는 `observed`, `reply`는 `220 Ready. PaperFTP 4.2`가 돼요. 이름이 소문자이고 앞에서 본 사례와 겹치지 않아 `seen`에 들어가요.

이제 `compare`는 응답에서 처음 네 글자 `220 `을 떼고 `message`에 `Ready. PaperFTP 4.2`를 남겨요. 전체 문자열을 비교하는 `message == APPROVED`는 거짓이에요. 그래도 첫 마침표까지는 승인 문구와 같고 바로 뒤에 공백이 있어요. 그래서 `Ready. `로 시작하는지 묻는 다음 조건에서 `extra-text`를 돌려줘요. `read_rows`가 만든 `appended result=extra-text`를 아래 실제 출력의 두 번째 행에서 볼 수 있어요.

[[run:1]]

첫 줄의 `plain`은 마침표까지 승인 문구와 정확히 일치해서 `match`가 나왔어요. 반면 `reworded`의 `220 Welcome.`은 다른 인사말이라 `different`로 남아요. 이것만으로 제품 정보가 노출됐다고 판정할 수는 없어요. 문구 원본을 읽어 무엇이 달라졌는지 살펴야 해요. 마지막 두 행의 `missing`과 `read-error`는 인사말을 비교하기 전에 반환된 값이에요. 종료 코드 0은 이 다섯 입력을 정해 둔 형식대로 처리했다는 뜻이에요.

## 수집 상태와 응답이 서로 맞지 않을 때

`u53_conflict.txt`에는 두 번째 줄에 `failed|read-error|220 Ready.`가 들어 있어요. 조회에 실패했다고 적은 자리 뒤에 응답이 남은 경우예요. 같은 폴더에서 이 파일로 바꿔 실행하세요.

```powershell
python -I -B -X utf8 u53_greeting.py u53_conflict.txt
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u53_greeting.py u53_conflict.txt
echo $?
```

`compare`는 먼저 수집 상태를 읽어요. `read-error`인데 `reply`가 비어 있지 않아 예외가 발생해 문구를 비교하기 전에 처리가 멈춰요.

[[run:2]]

표준 오류의 `input error: row 2: text without an observation`은 두 번째 줄에서 상태와 응답 중 어느 쪽이 원래 자료와 맞는지 살펴보라는 뜻이에요. 표준 출력의 `rows-reported=0`은 내보낸 사례가 한 건도 없다는 뜻이에요. 종료 코드는 2예요. 첫 줄이 올바르더라도 `read_rows`가 목록 전체를 반환해야 `main`이 결과를 출력하기 때문이에요.

## 참고 자료

- [KISA, 2026 주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드](https://www.kisa.kr/2060204/form?postSeq=22&page=1)
- [RFC 959, File Transfer Protocol의 응답 코드](https://www.rfc-editor.org/rfc/rfc959.html#section-4.2)
