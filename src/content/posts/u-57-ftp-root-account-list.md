---
title: "U-57: Ftpusers 파일 설정"
description: "FTP 차단 목록에서 ‘#root’와 ‘root’는 한 글자 차이지만 의미가 달라요. 가상 목록에서 주석과 계정 이름을 구분하고 서버가 어떤 설정에서 그 목록을 사용하는지 살펴봐요."
date: "2026-12-12T18:30:08+09:00"
sourcesChecked: "2026-12-11"
category: "critical-infrastructure"
assessmentTarget: "unix"
tags: ["Unix", "FTP", "root", "KISA"]
draft: false
series: "unix-2026"
seriesOrder: 57
---

가상 FTP 차단 목록에서 `root`를 검색하면 `#root`와 `rootops` 두 줄이 나와요. 첫 줄은 주석이고 둘째 줄은 다른 계정 이름이에요. 두 줄 모두 검색에는 걸리지만 정작 차단 목록에 등록된 `root` 행은 없어요.

## root라는 이름이 한 줄을 차지할 때

그림의 두 목록은 첫 줄에서만 달라요. `#`가 붙은 줄을 건너뛰고 남은 이름을 통째로 비교해 보세요. 어느 목록에 `root`가 등록돼 있는지 그림에서 읽을 수 있어요.

[[diagram]]

이 차이가 FTP 접속을 막는 근거가 되려면 서버가 해당 파일을 **차단 목록으로 읽고 있어야** 해요. 이름이 같은 파일을 다른 디렉터리에서 찾았거나 서비스가 허용 목록을 쓰고 있다면 행의 내용만 보고 같은 결론을 내리기 어려워요.

## 서버는 그 목록을 어떻게 읽을까요?

2026년 KISA 가이드의 Unix 항목표 10쪽과 본문 139~140쪽에서 U-57의 공식 이름은 **Ftpusers 파일 설정**, 중요도는 **중**이에요. Solaris, Linux, AIX, HP-UX 등이 대상이고, 판단 기준은 `root`의 FTP 접속을 차단한 경우 **양호**, 허용한 경우 **취약**이에요. 기반시설에서는 FTP 사용을 원칙적으로 금지하고, 불가피하게 쓸 때는 관리자 계정의 직접 접속을 제한해야 해요. 사용하지 않는 서비스는 중지하고 비활성화하도록 안내해요.

139쪽의 기본 FTP 예시는 `ftpusers` 파일에서 주석이 붙지 않은 계정 행을 살펴봐요. 같은 쪽의 vsFTP 예시에서는 `userlist_enable=NO`일 때의 `ftpusers` 자료를, 140쪽에서는 `userlist_enable=YES`일 때의 `user_list` 자료를 다뤄요. 두 파일 중 무엇이 실제로 쓰이는지는 해당 서비스의 설정과 인증 구성에서 찾아야 해요.

vsftpd의 `user_list`는 설정에 따라 허용 목록이나 차단 목록으로 쓰여요. 기능이 켜져 있고 `userlist_deny=YES`이면 목록에 든 계정을 거부해요. `userlist_deny=NO`이면 목록에 없는 계정을 거부하므로 같은 `root` 행이라도 이 목록에서 내리는 결정은 반대예요. 가이드 140쪽에서 띄어 쓴 ‘user_list deny’에 해당하는 제품 문서의 옵션 이름은 `userlist_deny`예요. 이 옵션 하나로 다른 인증 단계의 결과까지 알 수는 없어요.

ProFTP 예시도 파일을 읽는 조건부터 살펴봐요. `UseFtpUsers on`일 때는 목록에 등록된 이름을 보고, `UseFtpUsers off`인 예시에서는 `RootLogin off`를 별도로 대조해요. 기존 애플리케이션이 `root` 계정으로 파일을 전송한다면 차단하기 전에 그 전송 작업에 미칠 영향을 살펴야 해요.

## 가상 파일에서 주석과 이름을 구별하기

ZIP을 빈 폴더에 풀고 `u57_root_lines.py`, `u57_lists.toml`, `u57_invalid.toml`이 함께 있는 폴더로 이동해요. Python 3.12와 표준 라이브러리를 사용하며 관리자 권한은 필요 없어요. 아래 실습에서는 운영 파일을 열거나 FTP에 접속하는 대신 TOML 배열의 원소 하나를 목록의 한 줄로 다뤄요.

`u57_lists.toml`의 `case` 아래에는 가정한 수집 상황을 적었어요. `state = "collected"`이면 `lines`에 파일 내용을 담고, 읽은 파일이 비었다면 빈 배열 `[]`을 넣어요. 조회를 시도하다 실패한 `read-error`와 파일 내용을 받지 못한 `not-collected`에는 `lines`를 넣지 않아요.

[[download]]

검사기는 입력 하나를 UTF-8로 해석해요. 입력 한도는 8192바이트예요. 한도를 넘는지 확인하려고 최대 8193바이트를 읽어요. 실습용 계정 이름은 소문자로 시작하고 뒤에는 소문자, 숫자, 밑줄과 붙임표가 올 수 있어요. 각 줄의 앞뒤 공백을 떼고 빈 줄과 주석으로만 된 줄은 건너뛰어요.

```python
from pathlib import Path
import re
import sys
import tomllib


def summarize(name, record):
    if not re.fullmatch(r"[a-z][a-z-]{0,23}", name) or not isinstance(record, dict):
        raise ValueError("invalid case")
    state = record.get("state")
    if state in ("read-error", "not-collected"):
        if set(record) != {"state"}:
            raise ValueError(f"{name}: unexpected fields with unavailable list")
        return f"{name} state={state}"
    if state != "collected" or set(record) != {"state", "lines"}:
        raise ValueError(f"{name}: expected collected list")
    lines = record["lines"]
    if not isinstance(lines, list):
        raise ValueError(f"{name}: expected an array of lines")
    hits = []
    for number, item in enumerate(lines, start=1):
        if not isinstance(item, str) or "\n" in item or "\r" in item:
            raise ValueError(f"{name}: expected one text line at position {number}")
        entry = item.strip()
        if not entry or entry.startswith("#"):
            continue
        if not re.fullmatch(r"[a-z][a-z0-9_-]*", entry):
            raise ValueError(f"{name}: unexpected account format at line {number}")
        if entry == "root":
            hits.append(str(number))
    return f"{name} root-lines={','.join(hits) or '-'}"


def main(args):
    if len(args) != 1:
        print("expected one TOML file", file=sys.stderr)
        return 2
    try:
        with Path(args[0]).open("rb") as stream:
            raw = stream.read(8193)
        if len(raw) > 8192:
            raise ValueError("input exceeds 8192 bytes")
        data = tomllib.loads(raw.decode("utf-8"))
        cases = data.get("case")
        if set(data) != {"case"} or not isinstance(cases, dict) or not cases:
            raise ValueError("expected a nonempty case table")
        results = [summarize(name, record) for name, record in cases.items()]
    except (OSError, UnicodeError, tomllib.TOMLDecodeError):
        print("cannot read UTF-8 TOML", file=sys.stderr)
    except ValueError as error:
        print(f"input error: {error}", file=sys.stderr)
    else:
        print(*results, sep="\n")
        return 0
    print("cases-reported=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

사용하는 셸에 맞는 명령을 실행하세요. 첫 줄이 입력 파일을 지정하고 다음 줄이 Python의 숫자 종료 코드를 표시해요. PowerShell의 `$?`는 성공 여부를 나타내므로 숫자를 볼 때는 `$LASTEXITCODE`를 사용해요.

```powershell
python -I -B -X utf8 u57_root_lines.py u57_lists.toml
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u57_root_lines.py u57_lists.toml
echo $?
```

`main(sys.argv[1:])`은 인수 `u57_lists.toml`을 받아 `cases`에 다섯 사례를 담아요. 그림 왼쪽의 `commented`가 `summarize`로 들어갈 때 `state`는 `"collected"`이고 필드는 `state`와 `lines` 둘이에요. 그래서 수집 실패를 돌려주는 분기를 지나 `hits = []`에서 행 번호를 모으기 시작해요.

첫 줄에서 `number`는 1이고 `entry`는 `"#root"`예요. `entry.startswith("#")`가 참이라 `continue`에서 둘째 줄로 넘어가요. 이번에는 `"rootops"`가 이름 형식 검사까지 통과하지만 `entry == "root"`는 거짓이어서 `hits`가 그대로 비어 있어요. 빈 목록을 이어 붙인 문자열도 비어 있으니 `or '-'`가 표시를 채워요. 함수가 반환한 `commented root-lines=-`가 실제 출력의 첫 줄이에요.

[[run:1]]

`listed`에서는 첫 줄의 `"root"`가 정확히 일치해 `hits`에 `"1"`이 들어가고 `root-lines=1`이 나와요. 반면 `empty`는 비교할 행이 하나도 없어 `commented`와 같은 `-`가 나와요. 같은 출력의 이유가 궁금할 때는 이 두 사례의 `lines`를 나란히 보면 돼요.

`unread`와 `missing`은 파일 내용이 없어 행 번호 대신 수집 상태가 나와요. 전자는 조회 오류의 원인을 살피고 후자는 해당 서비스에서 사용하는 목록을 확보해야 해요. 종료 코드 0은 프로그램이 다섯 사례를 처리했다는 뜻이에요. U-57의 판단에는 해당 목록이 실제로 적용되는지 보여 주는 자료도 필요해요.

## 숫자 한 개가 섞인 목록

두 번째 파일의 `lines = ["rootops", 7]`에서는 둘째 원소가 문자열이 아니에요. 검사기는 숫자를 임의로 계정 이름으로 바꾸지 않고 그 위치를 알려 줘요.

```powershell
python -I -B -X utf8 u57_root_lines.py u57_invalid.toml
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u57_root_lines.py u57_invalid.toml
echo $?
```

`number`가 2일 때 `not isinstance(item, str)`가 참이어서 줄 앞뒤의 공백을 제거하기 전에 예외가 발생해요. `main`은 결과를 모두 모은 뒤 출력해요.

[[run:2]]

표준 출력의 `cases-reported=0`은 내보낸 사례가 없다는 뜻이에요. 표준 오류에는 `input error: invalid: expected one text line at position 2`가 남았어요. 종료 코드 2를 받았다면 이 사례에서 먼저 고칠 곳은 가상 목록의 둘째 원소예요. FTP 서버가 로그인을 거부한 기록은 여기서 얻을 수 없어요.

## 참고 자료

- [한국인터넷진흥원, 2026 주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드](https://www.kisa.kr/2060204/form?postSeq=22&page=1)
- [vsftpd 공식 설정 문서, VSFTPD.CONF](https://security.appspot.com/vsftpd/vsftpd_conf.html)
