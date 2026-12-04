---
title: "U-51: DNS 서비스의 취약한 동적 업데이트 설정 금지"
description: "주소만 갱신하는 장비가 같은 이름의 TXT 레코드까지 바꿀 수 있다면 어디를 살펴야 할까요? 가상 정책에서 변경할 수 있는 레코드 유형을 비교해요."
date: "2026-12-04T18:35:20+09:00"
sourcesChecked: "2026-12-04"
category: "critical-infrastructure"
assessmentTarget: "unix"
tags: ["Unix", "DNS", "BIND", "접근 제어", "KISA"]
draft: false
series: "unix-2026"
seriesOrder: 51
---

장비의 IPv4 주소가 바뀌면 DNS에도 새 주소를 반영해야 해요. 예를 들어 `desk.example.`의 A 레코드는 그 장비의 IPv4 주소를 담고, 같은 이름의 TXT 레코드는 텍스트를 담아요. 주소만 갱신하는 장비에는 A 레코드를 바꿀 권한만 필요해요.

**동적 업데이트**는 클라이언트가 보낸 변경 요청을 주 DNS 서버가 받아 레코드를 추가하거나 교체하거나 삭제하는 기능이에요. 여기서 살펴볼 권한은 이름을 조회할 권한과 구별돼요. 누구의 요청을 받아 어떤 이름의 어떤 레코드까지 바꾸게 하는지가 점검 대상이에요.

## 같은 이름에 두 종류의 레코드가 있을 때

가상의 장비에 `updater`라는 서명 주체를 지정하고 관리할 이름을 `desk.example.` 하나로 정해 볼게요. 그림의 `narrow`와 `wide`는 이 주체와 이름에 적용되는 두 가지 가상 정책이에요. 둘 다 주소 갱신에 쓸 수 있지만 TXT 줄을 따라가 보면 차이가 보여요.

[[diagram]]

`wide`에서는 장비에 필요한 기능을 그대로 두면서 텍스트까지 바꿀 수 있게 했어요. 이 권한이 필요한지 판단하려면 장비가 맡은 업무와 승인한 레코드 유형을 대조해야 해요. 실제 검토에서는 서명 주체를 어떻게 인증하는지, 규칙이 다른 이름에도 적용되는지도 함께 살펴요.

KISA의 2026년 가이드에서 U-51의 중요도는 **중**이고 적용 대상은 Solaris, Linux, AIX, HP-UX 등이에요. 122쪽의 기준에 따르면 **동적 업데이트가 꺼져 있거나, 사용하면서 적절한 접근통제를 수행하면 양호**예요. 기능을 사용하면서 적절한 접근통제를 수행하지 않으면 취약해요. 자료가 없어서 동작을 모르는 경우에는 판단을 보류해요.

가이드 122쪽과 123쪽에는 업데이트가 필요 없는 경우와 필요한 경우의 `allow-update` 예시가 나와요. BIND 9에서는 `update-policy`로도 업데이트 권한을 정할 수 있어요. 설정을 읽을 때는 해당 DNS 영역(존)에서 참조하는 파일과 최종 적용 규칙까지 따라가야 해요. 가이드의 주소 제한 예시와 그림의 서명 주체·유형별 정책은 접근 범위를 표현하는 방법이 달라요.

## 어떤 자료를 받았는지부터 입력에 담아요

실습 파일의 한 줄은 **사례 이름, 수집한 상태, 레코드 유형** 순서예요. `rule`은 위의 주체와 이름에 적용되는 허용 규칙을 끝까지 검토해 유형을 옮겨 적었다는 뜻이에요. 세 번째 칸에는 `A`, `TXT` 또는 쉼표로 구분한 둘을 써요. 다른 유형이나 규칙이 있는 실제 설정은 이 작은 입력 형식으로 요약할 수 없어요.

동적 업데이트가 꺼진 것을 확인했다면 `off`, 누구나 제한 없이 갱신할 수 있음을 확인했다면 `open`이에요. 참조 파일을 열 때 오류가 났으면 `read-error`, 자료 자체를 받지 못했으면 `missing`으로 적어요. 이 네 상태에서는 유형 목록을 읽어 온 것이 아니므로 마지막 칸에 `-`를 써요. 실제 점검에서 상태를 적으려면 적용 설정, 오류 메시지 또는 수집 내역이 각각 뒷받침돼야 해요.

ZIP을 빈 폴더에 풀고 `u51_update_types.py`, `u51_policy.txt`, `u51_invalid.txt`가 함께 있는 폴더로 이동하세요. Python 3.12와 표준 라이브러리만 사용해요. 입력은 ZIP에 들어 있는 UTF-8 텍스트이고 일반 사용자 권한으로 실행할 수 있어요. 코드는 지정한 파일 하나를 읽어요. DNS 서버와 통신하거나 레코드를 수정하는 동작은 없어요.

[[download]]

`coverage`가 반환하는 두 값은 항상 A, TXT 순서예요. 코드를 따라갈 때는 `TYPES`의 순서를 먼저 보고 각 유형이 입력 목록에 있을 때와 없을 때 어떤 값이 나오는지 살펴보세요.

```python
from pathlib import Path
import re
import sys


TYPES = ("A", "TXT")


def coverage(state, detail):
    if state == "rule":
        entries = detail.split(",")
        if not all(item in TYPES for item in entries) or len(entries) != len(set(entries)):
            raise ValueError("expected distinct A or TXT types")
        return tuple("listed" if item in entries else "outside" for item in TYPES)
    uniform = {"off": "closed", "open": "unrestricted",
               "read-error": "unknown", "missing": "unknown"}
    if state not in uniform or detail != "-":
        raise ValueError("inconsistent state and detail")
    return (uniform[state],) * len(TYPES)


def review(lines):
    rows = []
    seen = set()
    for number, line in enumerate(lines, 1):
        try:
            fields = line.split()
            if len(fields) != 3:
                raise ValueError("expected three fields")
            label, state, detail = fields
            if not re.fullmatch("[a-z]{1,12}", label) or label in seen:
                raise ValueError("invalid or repeated label")
            a_type, txt_type = coverage(state, detail)
        except ValueError as error:
            raise ValueError(f"line {number}: {error}") from error
        seen.add(label)
        rows.append(f"{label} {state} A={a_type} TXT={txt_type}")
    if not rows:
        raise ValueError("empty fixture")
    return rows


def main(args):
    try:
        if len(args) != 1:
            raise ValueError("expected one fixture path")
        with Path(args[0]).open("rb") as stream:
            raw = stream.read(4097)
        if len(raw) > 4096:
            raise ValueError("fixture exceeds 4096 bytes")
        rows = review(raw.decode("utf-8").splitlines())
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

## 첫 줄에서 TXT만 목록 밖에 남는 이유

ZIP을 푼 폴더에서 사용하는 셸의 블록 하나를 실행해요. PowerShell에서는 네이티브 프로그램의 숫자 종료 코드를 `$LASTEXITCODE`로 읽어요. `$?`는 성공 여부를 나타내요.

```powershell
python -I -B -X utf8 u51_update_types.py u51_policy.txt
$LASTEXITCODE
```

Bash에서는 Python을 실행한 직후에 숫자 종료 코드를 읽어요.

```bash
python -I -B -X utf8 u51_update_types.py u51_policy.txt
echo $?
```

`main(sys.argv[1:])`은 인수로 받은 `u51_policy.txt`에서 최대 4097바이트를 읽어요. 4096바이트를 넘으면 처리를 멈추고, 범위 안이면 UTF-8로 해석해 `review`에 줄 목록을 넘겨요. 첫 줄 `narrow rule A`는 세 칸으로 나뉘어요. `narrow`는 소문자 길이 조건에 맞고 아직 `seen`에 없으므로 `coverage("rule", "A")`로 넘어가요.

여기서 `entries`는 `["A"]`예요. 허용된 유형이고 중복도 없어서 `TYPES`의 원소를 하나씩 대입해요. A는 목록에 있으므로 `listed`, TXT는 없으므로 `outside`가 돼요. `review`는 이 두 값을 `a_type`과 `txt_type`으로 받아 사례 이름·상태와 함께 저장해요. 마지막 줄까지 읽은 뒤 출력한 첫 행이 `narrow rule A=listed TXT=outside`예요.

[[run:1]]

둘째 줄 `wide rule A,TXT`에서는 두 유형이 모두 목록에 들어 TXT도 `listed`로 바뀌었어요. `static`의 `closed`는 갱신 기능이 꺼졌다는 입력에서, `public`의 `unrestricted`는 누구에게나 열렸다는 입력에서 나온 값이에요. `partial`과 `absent`에는 똑같이 `unknown`이 찍혀요. 상태 열을 보면 이유를 구분할 수 있어요. 전자는 읽기 오류를 해결한 뒤 다시 수집해야 하고 후자는 먼저 자료를 받아야 해요. 종료 코드 0은 여섯 행을 처리했다는 뜻이에요. 출력에 등장한 `listed`만으로 실제 요청의 성공이나 KISA 판정을 결정할 수는 없어요.

## 읽지 못한 설정에 TXT가 적혀 있다면

`u51_invalid.txt`의 둘째 줄은 `partial read-error TXT`예요. 설정을 읽지 못했다고 하면서 그 설정에서 확보한 유형을 적은 경우예요. 같은 폴더에서 아래 명령을 실행하고 바로 이어 PowerShell에서는 `$LASTEXITCODE`, Bash에서는 `echo $?`를 읽어요.

```text
python -I -B -X utf8 u51_update_types.py u51_invalid.txt
```

`state`는 `read-error`이고 `detail`은 `TXT`여서 `detail != "-"`가 참이에요. 이때 `coverage`가 오류를 내면 `review`가 줄 번호를 붙여 돌려줘요.

[[run:2]]

표준 오류의 `input error: line 2: inconsistent state and detail`은 고칠 위치를 가리켜요. 표준 출력은 `rows-reported=0`, 종료 코드는 2예요. 첫 줄의 결과도 출력되지 않은 이유는 `review`가 모든 줄을 처리해야만 `main`이 결과를 출력하기 때문이에요. 둘째 줄을 고칠 때는 TXT가 어디에서 나온 값인지 먼저 살펴보세요. 설정을 읽지 못했다는 자료만 있다면 세 번째 칸에 적을 값은 `-`예요.

## 참고 자료

- [KISA, 2026 주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드](https://www.kisa.kr/2060204/form?postSeq=22&page=1)
- [ISC, BIND 9 Administrator Reference Manual의 Dynamic Update](https://bind9.readthedocs.io/en/stable/chapter6.html#dynamic-update)
