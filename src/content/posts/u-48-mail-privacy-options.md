---
title: "U-48: expn, vrfy 명령어 제한"
description: "Sendmail의 가상 설정 기록에서 noexpn과 novrfy를 각각 찾고 두 제한을 함께 담은 goaway가 적혀 있을 때 결과를 어떻게 읽는지 살펴봐요."
date: "2026-11-29T18:37:24+09:00"
sourcesChecked: "2026-11-29"
category: "critical-infrastructure"
assessmentTarget: "unix"
tags: ["Unix", "메일", "Sendmail", "SMTP", "KISA"]
draft: false
series: "unix-2026"
seriesOrder: 48
---

Sendmail의 설정을 옮겨 적은 두 기록이 있어요. 한쪽에는 `noexpn,novrfy`가 보이고 다른 쪽에는 `restrictqrun,goaway`가 보여요. 뒤의 기록에서 두 옵션 이름을 하나씩 찾으면 둘 다 놓쳐요. `goaway`라는 단축 옵션 안에 두 제한이 함께 들어 있기 때문이에요.

## 한 단어에서 두 제한을 읽는 법

메일 서버가 메일링 리스트의 구성원을 알려 주는 기능이 EXPN이고 사용자를 식별할 수 있는지 확인해 주는 기능이 VRFY예요. 두 기능을 제한하는 목적은 메일을 주고받는 과정에서 계정이나 구성원 정보가 외부로 드러날 여지를 줄이는 데 있어요. Sendmail에서는 각각 `noexpn`과 `novrfy`가 이 제한에 대응해요.

[[diagram]]

그림의 두 갈래는 같은 기록을 두 가지 관점에서 읽은 결과예요. `goaway`에는 다른 제한도 들어 있어요. 여기서는 U-48에서 점검하는 두 제한만 살펴봐요. 함께 적힌 `restrictqrun`은 메일 큐 처리에 관한 옵션이라 두 갈래 어디에도 쓰지 않아요.

KISA의 2026년 가이드 116\~117쪽은 U-48의 중요도를 **중**으로 분류하고 Solaris, Linux, AIX, HP-UX 등을 점검 대상으로 들어요. 가이드는 두 제한 옵션이 설정된 경우를 양호, 설정되지 않은 경우를 취약으로 봐요. 메일 서비스를 사용하지 않는다고 확인되면 양호 또는 해당 없음(N/A)으로 볼 수 있어요. 설정을 읽지 못했을 때는 서비스 사용 여부부터 다른 자료에서 확인해야 해요.

서버 제품이 달라지면 같은 제한을 나타내는 설정도 달라져요. Postfix 사례에서는 EXPN을 기본적으로 지원하지 않는다는 점과 `disable_vrfy_command` 값이 `yes`인지 살펴봐요. Exim 사례에서 살필 대상은 두 기능에 각각 적용되는 접근 제어 규칙이에요. 아래 코드는 Sendmail의 가상 옵션 목록만 다뤄요.

## 기록에 없는 옵션과 아직 읽지 못한 옵션

실습 파일 `u48_options.txt`의 각 줄은 서로 독립된 가상 사례예요. 목록을 확보한 사례에는 `options` 뒤에 복사한 옵션 이름을 적었어요. 셋째 줄에는 `options noexpn`만 있어요. 이 줄에서 EXPN 제한의 근거는 찾을 수 있지만 VRFY 제한을 뒷받침하는 이름은 보이지 않아요.

넷째 줄 `read-error`는 조회를 시도했으나 오류가 났다는 뜻이고 다섯째 줄 `not-collected`는 수집 자료 자체가 없다는 뜻이에요. 조회 오류라면 실패 기록을, 미수집이라면 해당 설정이 수집 대상에서 빠졌거나 아직 수집되지 않았음을 보여 주는 내역을 살펴봐요. 둘 다 옵션 값을 비교할 자료가 없으므로 결과에는 `unknown`이 들어가요.

ZIP을 빈 폴더에 풀면 `u48_option_evidence.py`, 입력 파일 두 개, `README.md`가 나란히 있어요. 이 파일들이 있는 폴더에서 Python 3.12로 실행하세요. 표준 라이브러리만 쓰며 메일 서버, 계정, 관리자 권한은 필요 없어요.

[[download]]

PowerShell에서는 명령을 실행한 직후 `$LASTEXITCODE`로 숫자 종료 코드를 읽어요. `$?`는 성공 여부를 나타내요.

```powershell
python -I -B -X utf8 u48_option_evidence.py u48_options.txt
$LASTEXITCODE
```

Bash를 사용한다면 아래 블록을 선택하세요. 첫 번째 명령은 같고 종료 코드를 읽는 문법만 달라요.

```bash
python -I -B -X utf8 u48_option_evidence.py u48_options.txt
echo $?
```

## 둘째 줄에 적힌 단축 옵션 따라가기

`main(sys.argv[1:])`에는 파일 이름 `u48_options.txt`가 인수 하나로 들어가요. 이 파일에서 최대 4097바이트를 읽어 4096바이트를 넘으면 처리를 멈춰요. 크기가 맞으면 UTF-8 텍스트를 줄로 나누고 첫 줄부터 번호를 붙여 `summarize`에 넘겨요.

```python
from pathlib import Path
import sys


CHECKED = ("noexpn", "novrfy")
KNOWN = {"noexpn", "novrfy", "goaway", "restrictqrun", "authwarnings"}


def evidence(flag, options):
    if flag in options:
        return "explicit"
    if "goaway" in options:
        return "goaway"
    return "unlisted"


def summarize(line, number):
    if line in ("read-error", "not-collected"):
        return f"{number} {line} noexpn=unknown novrfy=unknown"

    prefix, separator, value = line.partition(" ")
    if prefix != "options" or not separator:
        raise ValueError(f"line {number}: expected a collection state or options")
    options = {item.strip() for item in value.split(",")}
    if not options <= KNOWN:
        raise ValueError(f"line {number}: unknown or empty option in fixture")

    fields = [f"{flag}={evidence(flag, options)}" for flag in CHECKED]
    return f"{number} " + " ".join(fields)


def main(args):
    if len(args) != 1:
        print("입력 오류: expected one fixture path", file=sys.stderr)
        return 2
    try:
        with Path(args[0]).open("rb") as stream:
            data = stream.read(4097)
        if len(data) > 4096:
            raise ValueError("fixture exceeds 4096 bytes")
        lines = data.decode("utf-8").splitlines()
        if not lines:
            raise ValueError("empty fixture")
        report = [summarize(line, n) for n, line in enumerate(lines, 1)]
    except (OSError, UnicodeError):
        print("입력 오류: cannot read UTF-8 fixture", file=sys.stderr)
    except ValueError as error:
        print(f"입력 오류: {error}", file=sys.stderr)
    else:
        print(*report, sep="\n")
        return 0
    print("rows-reported=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

둘째 줄 `options restrictqrun,goaway`를 넣어 볼게요. 이 줄은 오류나 미수집 표시와 일치하지 않아 첫 번째 반환문을 지나가요. `line.partition(" ")`은 첫 공백을 기준으로 `options`와 `restrictqrun,goaway`를 분리해요. 쉼표로 나눈 두 이름이 모두 `KNOWN`에 들어 있으므로 이 실습에서 처리할 수 있는 입력이에요.

이제 `CHECKED`의 첫 이름 `noexpn`으로 `evidence`를 호출해요. 둘째 줄의 집합에 그 이름은 직접 들어 있지 않지만 `goaway`가 있어 함수는 `goaway`를 돌려줘요. 다음 이름인 `novrfy`도 같은 분기를 거쳐요. 두 반환값에 이름을 붙이고 줄 번호를 앞에 놓으면 실제 출력의 `2 noexpn=goaway novrfy=goaway`가 돼요. 개별 이름과 단축 옵션을 함께 적었다면 먼저 검사하는 개별 이름이 우선해서 `explicit`으로 표시돼요.

[[run:1]]

첫째 줄의 `explicit`은 이름을 목록에서 직접 찾았다는 표시예요. 셋째 줄의 `novrfy=unlisted`는 읽어 온 목록에 그 이름도 단축 옵션도 없었다는 뜻이에요. 이때는 옮겨 적은 범위가 실제 적용된 설정 전체를 포함하는지 살펴봐요. 넷째와 다섯째 줄은 각각 조회 오류와 미수집이어서 두 값 모두 `unknown`으로 남았어요. 종료 코드 0은 다섯 줄을 모두 해석해 결과를 출력했다는 뜻이에요.

## 가이드 안에서 철자가 다른 한 곳

116쪽 참고란에는 단축 옵션이 `goway`로 인쇄돼 있어요. 같은 쪽의 조치 방법과 Sendmail 설정 예시, 117쪽의 단축 옵션 설명에서는 모두 `goaway`로 적혀 있어요. 실습은 이 표기를 따르고 알 수 없는 이름을 자동으로 고치지 않아요.

`u48_typo.txt`의 둘째 줄에는 참고란의 철자를 넣었어요. ZIP을 푼 같은 폴더에서 다음 명령을 실행한 뒤 PowerShell에서는 `$LASTEXITCODE`, Bash에서는 `echo $?`를 읽으세요.

```text
python -I -B -X utf8 u48_option_evidence.py u48_typo.txt
```

`goway`가 예제의 허용 목록에 없어 둘째 줄에서 입력 오류가 나요. 이 검사는 실습에 쓰는 다섯 이름만 받아요. 다른 Sendmail 옵션의 유효성을 판단하려면 해당 버전의 문서를 봐야 해요.

[[run:2]]

표준 오류의 `line 2`는 원래 설정과 대조할 위치예요. 모든 줄을 해석한 뒤에야 `report`를 출력하기 때문에 첫째 줄이 정상이더라도 개별 결과는 나오지 않아요. 이 경우 표준 출력에는 `rows-reported=0`이 남고 숫자 종료 코드는 2예요.

## 참고 자료

- [KISA, 2026 주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드](https://www.kisa.kr/2060204/form?postSeq=22&page=1)
- [RFC 5321, Simple Mail Transfer Protocol, 3.5절](https://www.rfc-editor.org/rfc/rfc5321#section-3.5)
