---
title: "U-52: Telnet 서비스 비활성화"
description: "telnet.socket에 disabled가 찍혀도 현재 상태는 active일 수 있어요. 가상 기록 두 칸을 나란히 읽으며 지금 소켓이 활성 상태인지, 시작 등록이 남아 있는지 구분해요."
date: "2026-12-05T19:47:15+09:00"
sourcesChecked: "2026-12-05"
category: "critical-infrastructure"
assessmentTarget: "unix"
tags: ["Unix", "Telnet", "systemd", "KISA"]
draft: false
series: "unix-2026"
seriesOrder: 52
---

`telnet.socket` 옆에 `disabled`라고 적혀 있는데, 같은 시점에 조회한 현재 상태는 `active`예요. systemd에서는 두 값이 함께 나올 수 있어요. 하나는 **유닛 파일의 시작 등록 상태**, 다른 하나는 **지금 소켓 유닛이 활성 상태인지**를 알려 주기 때문이에요. 시작 등록을 해제해도 이미 활성화된 유닛은 별도로 중지할 때까지 그 상태를 유지할 수 있어요.

Telnet은 원격 터미널 접속에 쓰는 프로토콜이에요. 일반적인 Telnet 연결은 로그인 정보와 세션 내용을 평문으로 보내기 때문에 통신을 들여다볼 수 있는 사람에게 내용이 노출될 위험이 있어요. KISA의 U-52는 원격 접속에 쓰는 Telnet을 비활성화했으면 양호, Telnet을 사용하면 취약으로 판단해요. 중요도는 **중**이고 대상은 Solaris, Linux, AIX, HP-UX 등이에요. 가이드는 원격 관리에 SSH를 사용하도록 안내해요. SSH가 동작하는 서버에서도 기존 Telnet 접속 경로는 따로 살펴야 해요.

## 시작 등록이 현재 상태와 엇갈리는 두 기록

그림의 `birch`와 `cedar`는 서로 다른 가상 점검 기록이에요. 두 기록 모두 Linux의 systemd가 관리하는 `telnet.socket`을 대상으로 삼았어요. 소켓은 연결 요청을 받는 통로이고, 여기서 ‘현재 상태’는 이 통로를 관리하는 유닛의 상태예요.

[[diagram]]

`birch`에서 먼저 볼 곳은 현재 활성인 소켓이에요. 반대로 `cedar`에서는 지금 소켓이 비활성이어도 시작 등록이 남아 있어 어떤 대상이나 의존 관계를 통해 다시 활성화될 수 있는지 살펴봐요. `enabled` 한 단어로 다음 부팅 때 실제로 시작할지까지 알 수는 없어요. 또 `active`는 관찰 시점에 소켓 유닛이 활성이라는 뜻이고, 누군가 로그인했다는 기록은 아니에요.

가이드 125쪽의 systemd 예시에 서비스 중지와 비활성화가 따로 나오는 이유도 여기에 있어요. 124~126쪽에는 Solaris의 서비스 관리, Linux의 inetd·xinetd, AIX와 HP-UX의 inetd 사례도 나와요. 이런 환경에서는 Telnet 접속을 처리하는 서비스가 어디에 등록돼 있고 현재 동작하는지 살펴야 해요. systemd 소켓 기록 하나로 다른 경로의 상태까지 채울 수는 없어요.

## 받지 못한 값은 빈칸으로 두기

실습에서는 같은 시점에 수집했다고 가정한 두 속성을 TOML 파일에 옮겨 적어요. 대괄호 안의 이름 하나가 사례 하나예요. `ActiveState`에는 현재 상태를, `UnitFileState`에는 유닛 파일의 등록 상태를 써요. 실제 점검이라면 어느 호스트의 어떤 유닛을 언제 조회했는지 두 자료가 맞아야 한 쌍으로 읽을 수 있어요.

자료를 받지 못했다면 빈 문자열을 입력하는 대신 그 속성 자체를 생략해요. 조회를 시도했지만 오류가 났다면 오류 기록을 근거로 해당 칸에 `"read-error"`를 적어요. 이 문자열은 실습용 표식이에요. systemd가 돌려준 상태값과 구분해서 읽어 주세요. 다른 칸에 관찰값이 있다면 그대로 남겨요.

별도 패키지나 관리자 권한은 필요 없어요. 실습 코드는 Python 3.12와 표준 라이브러리 `tomllib`로 실행했어요. ZIP을 빈 폴더에 풀고 `u52_socket_notes.py`, `u52_socket_notes.toml`, `u52_typo.toml` 세 파일이 함께 있는 폴더로 이동하세요. Windows에서도 실행할 수 있어요. 프로그램이 읽는 대상은 지정한 텍스트 파일 하나예요.

[[download]]

코드의 `flags`에는 그 기록에서 더 살펴볼 지점이 모여요. 현재 상태와 시작 등록을 따로 처리하므로 한 칸을 읽지 못해도 다른 칸에서 얻은 단서가 남아요.

```python
from pathlib import Path
import re
import sys
import tomllib


def field(record, key, values):
    if key not in record:
        return "missing"
    value = record[key]
    if not isinstance(value, str) or value not in (*values, "read-error"):
        raise ValueError(f"unsupported value for {key}")
    return value


def summarize(label, record):
    if not re.fullmatch("[a-z]{1,12}", label) or not isinstance(record, dict):
        raise ValueError("expected a labeled table")
    if record.keys() - {"ActiveState", "UnitFileState"}:
        raise ValueError(f"{label}: unexpected field")
    now = field(record, "ActiveState", ("active", "inactive"))
    install = field(record, "UnitFileState", ("enabled", "disabled", "static"))
    flags = []
    if now == "active":
        flags.append("current")
    elif now != "inactive":
        flags.append("now-evidence")
    if install == "enabled":
        flags.append("registration")
    elif install == "static":
        flags.append("activation-path")
    elif install != "disabled":
        flags.append("install-evidence")
    review = ",".join(flags) or "-"
    return f"{label} now={now} install={install} review={review}"


def main(args):
    try:
        if len(args) != 1:
            raise ValueError("expected one fixture path")
        with Path(args[0]).open("rb") as stream:
            data = stream.read(8193)
        if len(data) > 8192:
            raise ValueError("fixture exceeds 8192 bytes")
        notes = tomllib.loads(data.decode("utf-8"))
        if not notes:
            raise ValueError("empty fixture")
        rows = [summarize(label, record) for label, record in notes.items()]
    except (OSError, UnicodeError):
        message = "cannot read UTF-8 fixture"
    except tomllib.TOMLDecodeError:
        message = "invalid TOML"
    except ValueError as error:
        message = str(error)
    else:
        print(*rows, sep="\n")
        return 0
    print(f"input error: {message}", file=sys.stderr)
    print("rows-reported=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## 한 칸만 읽힌 elm을 따라가 보면

ZIP을 푼 폴더에서 사용하는 셸의 명령을 골라 실행해요. PowerShell에서 네이티브 프로그램의 숫자 종료 코드는 `$LASTEXITCODE`에 들어가고, `$?`는 명령의 성공 여부를 나타내요.

```powershell
python -I -B -X utf8 u52_socket_notes.py u52_socket_notes.toml
$LASTEXITCODE
```

Bash에서는 Python 명령 바로 뒤에서 숫자를 읽어요.

```bash
python -I -B -X utf8 u52_socket_notes.py u52_socket_notes.toml
echo $?
```

`main(sys.argv[1:])`에 전달되는 인수는 `u52_socket_notes.toml` 하나예요. 파일에서 최대 8193바이트를 읽고 8192바이트를 넘으면 처리를 중단해요. 파일 크기가 제한 이내면 UTF-8로 해석한 내용을 `tomllib.loads`로 읽어요. `notes.items()`가 `elm`에 이르면 `summarize`의 `record`에는 `ActiveState = "active"`와 `UnitFileState = "read-error"`가 들어 있어요.

`elm`은 소문자로 된 사례 이름이고 두 키도 허용된 이름이에요. `field`는 키가 빠져 있으면 `missing`을 돌려주지만 여기서는 두 키가 모두 있으므로 각 값을 검사해요. 그 결과 `now`에는 `active`, `install`에는 `read-error`가 남아요. 첫 번째 분기에서 `now == "active"`이므로 `flags`에 `current`를 넣어요. 이어지는 등록 상태 분기에서 `read-error`는 `enabled`도 `static`도 아니고 `disabled`와도 다르므로 `install-evidence`가 추가돼요.

두 표식을 쉼표로 이은 값이 `review`예요. `main`은 반환된 문자열을 `rows`에 담아요. 출력에서 `elm`에 해당하는 행은 `elm now=active install=read-error review=current,install-evidence`예요. 이 사례에서는 현재 활성인 소켓을 살피는 일과 등록 상태의 조회 오류를 해결하는 일이 모두 남아요.

[[run:1]]

첫 두 행의 `current`와 `registration`은 그림에서 강조한 칸과 대응해요. `ash`는 현재 비활성이고 시작 등록도 해제돼 있어 이 두 칸에서 따로 짚을 지점이 없어요. 그래서 출력이 `review=-`로 끝나요. 한편 `yew`는 두 칸을 모두 생략한 사례여서 두 자료를 모두 요청해야 해요. 마지막 `fir`의 `static`은 유닛 파일 자체에 활성화 등록을 위한 지시가 없다는 뜻이에요. 다른 유닛의 의존 관계를 통해 시작할 수 있으므로 `activation-path`로 표시했어요. 종료 코드 0은 여섯 기록을 읽어 냈다는 의미예요. 실습 중 Telnet에 접속하거나 서비스를 변경한 적은 없어요.

## 빠진 필드와 철자가 다른 필드

`u52_typo.toml`에서 `cedar`의 둘째 필드는 `UnitfileState`예요. 정상 표기인 `UnitFileState`에서 대문자 F만 소문자로 바뀌었어요. 이 입력을 그대로 받아들이면 작성자가 제공한 값을 미수집으로 잘못 해석할 수 있어요.

PowerShell에서는 같은 폴더에서 다음 두 줄을 실행해요.

```powershell
python -I -B -X utf8 u52_socket_notes.py u52_typo.toml
$LASTEXITCODE
```

Bash를 쓴다면 아래 블록을 선택하세요.

```bash
python -I -B -X utf8 u52_socket_notes.py u52_typo.toml
echo $?
```

`summarize`는 값을 읽기 전에 `record.keys()`에서 허용된 두 키를 빼요. 남은 `UnitfileState` 때문에 `cedar: unexpected field` 오류가 발생해요. 첫 사례를 처리했더라도 전체 목록을 완성해야 결과를 출력하므로 이번 실행에서는 사례별 행이 하나도 나오지 않았어요.

[[run:2]]

표준 출력의 `rows-reported=0`, 표준 오류의 `input error: cedar: unexpected field`, 종료 코드 2가 그 결과예요. 이때 먼저 고칠 것은 입력에 옮겨 적은 속성 이름이에요. 반면 정상 입력의 `elm`은 필드 이름이 맞고 조회 오류도 유효한 기록이어서 조사할 위치를 출력에 그대로 남겼어요.

## 참고 자료

- [KISA, 2026 주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드](https://www.kisa.kr/2060204/form?postSeq=22&page=1)
- [systemd, systemctl 매뉴얼의 유닛 상태와 시작 등록](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html)
