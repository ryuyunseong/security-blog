---
title: "U-54: 암호화되지 않는 FTP 서비스 비활성화"
description: "독립 실행형 FTP 서버가 멈춰 있어도 inetd가 접속 요청을 받아 줄 수 있어요. 두 실행 경로의 가상 기록을 비교해 평문 FTP가 열려 있는 경우와 조사할 자료가 부족한 경우를 구별해요."
date: "2026-12-07T18:42:51+09:00"
sourcesChecked: "2026-12-07"
category: "critical-infrastructure"
assessmentTarget: "unix"
tags: ["Unix", "FTP", "inetd", "KISA"]
draft: false
series: "unix-2026"
seriesOrder: 54
---

FTP 서버 프로그램을 멈췄는데도 같은 호스트가 FTP 요청을 받을 수 있을까요? 가상의 호스트 `atlas`에서는 가능해요. 독립적으로 실행되는 서버는 꺼져 있지만 다른 프로그램인 `inetd`가 요청을 기다리다가 FTP 서버를 실행하도록 설정돼 있기 때문이에요. 접속 요청이 없는 동안 확인한 프로세스 목록에는 이렇게 실행되는 FTP 서버가 보이지 않을 수 있어요.

## 파일을 어떤 방식으로 주고받는가

일반 FTP에서는 계정 정보와 전송할 파일 내용이 평문으로 오가요. 전송 구간에서 통신 내용을 볼 수 있는 사람에게 그 정보가 노출될 수 있어요. KISA의 2026년 가이드 131~133쪽은 Solaris, Linux, AIX, HP-UX 등을 대상으로 이 문제를 다뤄요. U-54의 중요도는 **중**이고, 판단 기준은 **암호화되지 않은 FTP 서비스가 비활성화돼 있으면 양호, 활성화돼 있으면 취약**이에요.

가이드는 기반시설 시스템에서 FTP 사용을 원칙적으로 금지하고, 파일 전송이 불가피할 때 SFTP를 권고해요. SFTP는 SSH 연결로 파일을 주고받고, FTPS는 FTP에 TLS를 적용해요. 두 방식은 이름이 비슷해도 서로 다르게 동작해요. SFTP로 파일을 보낼 수 있는 호스트에서도 예전 평문 FTP가 함께 동작할 수 있으므로 점검할 때는 평문 전송을 받아 주는 경로가 남았는지 살펴봐요.

## 누가 FTP 요청을 받는가

Linux에서는 FTP 서버가 독립 서비스로 실행될 수도 있고, `inetd`나 `xinetd`가 요청을 받아 서버를 실행할 수도 있어요. 그림에서 `off`와 `on`은 같은 시점에 `atlas`의 두 경로를 각각 조사했다고 가정한 기록값이에요.

[[diagram]]

독립 서비스라면 실행 상태와 시작 등록을 함께 살피고, 요청을 대신 받는 프로그램이 있다면 그 프로그램에 적용된 FTP 항목까지 읽어야 해요. 예를 들어 `/etc/inetd.conf`의 FTP 항목이 활성이라도 파일을 고친 뒤 실행 중인 서비스에 반영했는지에 따라 실제 상태가 달라질 수 있어요. 가이드 133쪽의 Linux ProFTP 예시에는 중지 대상이 `proftpd`, 비활성화 대상이 `porftpd`로 적혀 있어요. 두 표기가 다르므로 해당 시스템에 등록된 서비스 이름을 기준으로 대조해요.

## 두 경로를 한 줄에 적어 보면

실습 파일에서 `on`은 평문 FTP를 제공하는 경로가 활성이라고 조사한 경우, `off`는 비활성이라고 조사한 경우예요. 자료를 요청했다가 읽기 오류가 났으면 `read-error`, 자료 자체를 받지 못했으면 `missing`으로 적어요. 이 값들은 미리 작성한 가상 기록이에요. 검사기가 서비스 설정을 읽거나 접속을 시도하지는 않아요.

ZIP을 빈 폴더에 풀고 `u54_routes.py`, `u54_routes.txt`, `u54_invalid.txt`가 함께 있는 폴더에서 실행해요. Python 3.12와 표준 라이브러리만 사용하므로 관리자 권한이나 FTP 서버가 필요 없어요. 입력은 UTF-8 텍스트로, 첫 줄은 `node,standalone,inetd`이고 다음 줄부터 쉼표로 나눈 세 값이 들어 있어요. 따옴표로 필드를 감싸거나 값 앞뒤에 공백을 넣는 형식은 지원하지 않아요.

[[download]]

검사기는 파일 하나에서 최대 8193바이트를 읽어 8192바이트를 넘는 입력을 거부해요. 모든 행을 해석한 뒤에 결과를 출력하므로 뒤쪽 행에 잘못된 값이 있으면 앞에서 읽은 행의 결과도 출력하지 않아요.

```python
from pathlib import Path
import re
import sys


ROUTES = ("standalone", "inetd")
STATES = {"on", "off", "read-error", "missing"}


def summarize(name, states):
    active = []
    pending = []
    for route, state in zip(ROUTES, states, strict=True):
        if state not in STATES:
            raise ValueError(f"unsupported state for {route}")
        if state == "on":
            active.append(route)
        elif state != "off":
            pending.append(f"{route}:{state}")
    if active:
        result = "active-found"
    elif pending:
        result = "incomplete"
    else:
        result = "both-off"
    return f"{name} result={result} on={','.join(active) or '-'} pending={','.join(pending) or '-'}"


def read_notes(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(8193)
    if len(raw) > 8192:
        raise ValueError("fixture exceeds 8192 bytes")
    lines = raw.decode("utf-8").splitlines()
    if not lines or lines[0] != "node,standalone,inetd":
        raise ValueError("expected node,standalone,inetd header")
    if len(lines) == 1:
        raise ValueError("expected at least one record")
    rows = []
    seen = set()
    for number, line in enumerate(lines[1:], 2):
        cells = line.split(",")
        if len(cells) != 3:
            raise ValueError(f"line {number}: expected three fields")
        name, *states = cells
        if not re.fullmatch(r"[a-z]{1,12}", name) or name in seen:
            raise ValueError(f"line {number}: invalid or repeated node")
        seen.add(name)
        try:
            rows.append(summarize(name, states))
        except ValueError as error:
            raise ValueError(f"line {number}: {error}") from error
    return rows


def main(args):
    try:
        if len(args) != 1:
            raise ValueError("expected one fixture path")
        rows = read_notes(args[0])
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

정상 입력인 `u54_routes.txt`를 넘기면 `main(sys.argv[1:])`에서 인수 하나를 받아 `read_notes(args[0])`를 호출해요. 네 번째 줄 `cove,read-error,on`을 따라가 볼게요. `enumerate(lines[1:], 2)`가 이 줄에 원래 줄 번호 4를 붙이고, `line.split(",")`은 호스트 이름 `cove`와 두 상태를 나눠요. 이름이 영문 소문자 1~12자이고 `seen`에 없으므로 `summarize`까지 진행해요.

`zip(ROUTES, states, strict=True)`가 처음 짝짓는 값은 `standalone`과 `read-error`예요. 허용한 상태지만 `off`도 `on`도 아니어서 `pending`에 `standalone:read-error`가 들어가요. 다음 짝은 `inetd`와 `on`이라 `active`에는 `inetd`가 남아요. 마지막에 `if active`가 먼저 참이 되므로 결과는 `active-found`예요. 독립 서비스의 상태를 더 알아봐야 한다는 단서도 같은 행의 `pending`에 남아요.

사용하는 셸에 맞는 명령을 실행해요. 두 번째 줄은 바로 앞 Python 프로그램의 숫자 종료 코드를 보여 줘요. PowerShell에서 `$?`는 성공 여부를 나타내므로 숫자는 `$LASTEXITCODE`로 읽어요.

```powershell
python -I -B -X utf8 u54_routes.py u54_routes.txt
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u54_routes.py u54_routes.txt
echo $?
```

실제로 출력된 `cove result=active-found on=inetd pending=standalone:read-error`에서 앞쪽은 활성 경로, 뒤쪽은 읽지 못한 경로예요. `atlas`도 활성 경로가 `inetd`이지만 두 상태 모두 자료가 있어서 `pending=-`가 찍혔어요.

[[run:1]]

`birch`의 `both-off`는 파일에 적힌 두 경로가 모두 꺼져 있다는 뜻이에요. `dune`은 독립 서비스만 꺼져 있고 `inetd` 자료가 빠져 있어 `incomplete`로 남았어요. 종료 코드 0은 네 줄을 형식에 맞게 읽었다는 뜻이에요. 실제 호스트의 U-54 판정에는 그 호스트에서 평문 FTP를 제공할 수 있는 다른 경로와 적용된 설정까지 조사한 자료가 필요해요.

## 한 줄에 오타가 있다면

두 번째 파일 `u54_invalid.txt`의 세 번째 줄에는 `birch,off,unknown`이 들어 있어요. 미수집 상태로 정한 값은 `missing`이므로 `unknown`은 허용 목록 `STATES`에 없어요. 같은 폴더에서 입력 파일 이름만 바꿔 실행해요.

```powershell
python -I -B -X utf8 u54_routes.py u54_invalid.txt
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u54_routes.py u54_invalid.txt
echo $?
```

`summarize`에서 상태를 거부하면 `read_notes`가 줄 번호를 붙여 오류를 전달해요. 첫 번째 자료 행인 `atlas`는 이미 읽었지만 `read_notes`가 목록을 반환하기 전에 멈춰요.

[[run:2]]

표준 출력의 `rows-reported=0`은 결과로 내보낸 행이 없다는 뜻이에요. 표준 오류의 `input error: line 3: unsupported state for inetd`가 어느 값을 다시 볼지 짚어 주고, 프로그램은 종료 코드 2를 돌려줘요. 이때는 세 번째 줄의 상태를 원래 수집 자료와 대조해야 해요. 자료가 없었다면 `missing`으로 남겨야 비활성으로 조사한 경로와 구별할 수 있어요.

## 참고 자료

- [한국인터넷진흥원, 2026 주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드](https://www.kisa.kr/2060204/form?postSeq=22&page=1)
- [OpenBSD 매뉴얼, sftp(1)](https://man.openbsd.org/sftp.1)
