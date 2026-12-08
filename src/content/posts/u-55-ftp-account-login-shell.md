---
title: "U-55: FTP 계정 shell 제한"
description: "같은 계정 자료에 ftp와 mirrorftp가 함께 있을 때 어떤 행을 읽어야 할까요? 계정 이름으로 행을 고른 다음, 일곱 번째 필드의 셸 경로를 KISA 판단 기준과 점검 예시에 각각 대조해요."
date: "2026-12-08T18:35:59+09:00"
sourcesChecked: "2026-12-08"
category: "critical-infrastructure"
assessmentTarget: "unix"
tags: ["Unix", "FTP", "로그인 셸", "KISA"]
draft: false
series: "unix-2026"
seriesOrder: 55
---

`ftp:x:134:65534::/srv/ftp:/usr/sbin/nologin`에서 `/srv/ftp`는 홈 디렉터리이고, 맨 끝의 `/usr/sbin/nologin`은 로그인할 때 실행하도록 등록한 프로그램이에요. U-55에서 들여다보는 값은 이 마지막 필드예요. 파일 전송용 기본 계정인 `ftp`에 명령을 입력할 수 있는 셸이 주어지면 그 계정으로 시스템에 접근할 위험이 생기기 때문이에요.

## 가이드에 나오는 두 nologin 경로

KISA의 2026년 가이드 134쪽은 Solaris, Linux, AIX, HP-UX 등을 대상으로 해요. 항목표 10쪽에는 ‘FTP 계정 Shell 제한’, 본문에는 ‘FTP 계정 shell 제한’이라고 적혀 있고 코드 U-55와 중요도 **중**은 같아요. 기반시설 시스템에서는 FTP 사용이 원칙적으로 금지되며, 불가피하게 사용할 때는 셸 제한 등의 보안 조치를 적용해야 해요. 사용하지 않는 서비스라면 가이드는 중지와 비활성화를 안내해요.

판단 기준표에서 **양호**는 FTP 계정에 `/bin/false` 또는 `/sbin/nologin`이 지정된 경우이고, **취약**은 해당 셸이 지정되지 않은 경우예요. 그런데 바로 아래의 계정 행 예시에는 `/usr/sbin/nologin`이 나와요. 이 차이를 점검 기록에 남기려면 계정에서 읽은 경로를 그대로 보관해야 해요. 실제 호스트에서 두 경로가 같은 실행 파일을 가리키는지, 그 프로그램이 로그인을 거부하는지는 설치된 파일과 그 환경의 자료를 대조해 판단해요.

## 어느 행의 마지막 칸을 읽을까요?

가상 입력 `guide`에는 `mirrorftp`와 `ftp`가 한 줄씩 들어 있어요. 두 이름 모두 끝에 `ftp`가 붙지만 기본 계정을 뜻하는 첫 번째 필드가 정확히 `ftp`인 행은 하나예요. 그림에는 이름과 셸을 나란히 놓고, 선택한 행에서 읽은 값을 원문의 두 표기와 연결했어요.

[[diagram]]

계정 행은 콜론으로 나눠요. `65534::/srv/ftp`에서 연속된 두 콜론 사이의 빈 필드도 한 칸이므로 이를 지워 버리면 뒤쪽 값의 자리가 밀려요. 일곱 번째 필드에서 알 수 있는 것은 등록된 셸 경로예요. 예를 들어 `nologin`은 로그인 셸로 호출됐을 때 접근을 거부하는 프로그램이에요. 계정 행 하나에는 FTP 서비스의 실행 여부나 실제 인증 결과가 들어 있지 않아요.

## 같은 폴더에서 가상 계정 자료 읽기

실습 ZIP을 빈 폴더에 풀면 `u55_shell_field.py`, `u55_samples.json`, `u55_duplicate.json`이 나와요. 세 파일이 함께 있는 폴더에서 Python 3.12로 실행해요. Windows에서는 PowerShell이나 Git Bash에서 실행할 수 있어요. 표준 라이브러리만 사용하고 관리자 권한도 필요 없어요. 코드가 읽는 것은 명령에 지정한 JSON 파일 하나예요. 실제 계정 파일이나 셸 프로그램, FTP 서버는 준비할 필요가 없어요.

JSON은 가상 사례를 담은 배열이에요. 각 사례의 `sample`은 이름, `state`는 자료를 얻은 상태, `rows`는 계정 행 목록이에요. 행을 읽어 왔다면 `collected`, 조회를 시도했지만 오류가 났다면 `read-error`, 자료 자체를 받지 못했다면 `missing`으로 적어요. 뒤의 두 경우에는 어느 계정이 있는지 알 수 없으므로 `rows`가 비어 있어야 해요.

[[download]]

검사기는 UTF-8 JSON을 최대 16384바이트까지 받아요. 한 바이트 더 읽어 한도를 넘었는지 살핀 다음, 각 사례에서 일곱 필드를 갖춘 행만 비교해요. 다른 이름의 행은 셸 분류에서 제외해요.

```python
from pathlib import Path
import json
import re
import sys


def describe(snapshot):
    if not isinstance(snapshot, dict) or set(snapshot) != {"sample", "state", "rows"}:
        raise ValueError("expected sample, state and rows")
    sample, state, rows = (snapshot[key] for key in ("sample", "state", "rows"))
    if not isinstance(sample, str) or not re.fullmatch(r"[a-z][a-z-]{0,19}", sample):
        raise ValueError("invalid sample name")
    if not isinstance(rows, list):
        raise ValueError(f"{sample}: rows must be a list")
    if state in ("missing", "read-error"):
        if rows:
            raise ValueError(f"{sample}: unavailable source has rows")
        return f"{sample} evidence={state}"
    if state != "collected":
        raise ValueError(f"{sample}: invalid collection state")

    shells = []
    for row in rows:
        if not isinstance(row, str):
            raise ValueError(f"{sample}: expected a text row")
        fields = row.split(":")
        if len(fields) != 7 or not fields[0]:
            raise ValueError(f"{sample}: expected seven fields and a name")
        if fields[0] == "ftp":
            shells.append(fields[6])
    if len(shells) > 1:
        raise ValueError(f"{sample}: multiple ftp entries")
    if not shells:
        return f"{sample} evidence=no-ftp-row"

    shell = shells[0]
    if shell in ("/bin/false", "/sbin/nologin"):
        result = "criteria-path"
    elif shell == "/usr/sbin/nologin":
        result = "example-path"
    else:
        result = "review-shell"
    return f"{sample} evidence={result}"


def main(args):
    try:
        if len(args) != 1:
            raise ValueError("expected one JSON file")
        with Path(args[0]).open("rb") as stream:
            raw = stream.read(16385)
        if len(raw) > 16384:
            raise ValueError("file exceeds 16384 bytes")
        snapshots = json.loads(raw.decode("utf-8"))
        if not isinstance(snapshots, list) or not snapshots:
            raise ValueError("expected a nonempty list")
        lines = [describe(item) for item in snapshots]
    except (OSError, UnicodeError, json.JSONDecodeError):
        print("input error: cannot read UTF-8 JSON", file=sys.stderr)
    except ValueError as error:
        print(f"input error: {error}", file=sys.stderr)
    else:
        print(*lines, sep="\n")
        return 0
    print("samples-reported=0")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

아래에서 사용하는 셸에 맞는 명령 한 묶음을 골라요. 둘째 줄에서 바로 앞 명령의 숫자 종료 코드를 볼 수 있어요. PowerShell의 `$?`는 성공 여부를 나타내므로 숫자를 읽을 때는 `$LASTEXITCODE`를 사용해요.

```powershell
python -I -B -X utf8 u55_shell_field.py u55_samples.json
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u55_shell_field.py u55_samples.json
echo $?
```

첫 번째 사례 `guide`를 따라가 볼게요. `main(sys.argv[1:])`이 받은 인수는 `u55_samples.json` 하나예요. `json.loads`로 읽은 배열에서 `describe(item)`가 첫 객체의 세 키와 이름 형식을 검사해요. `state`가 `collected`여서 자료 미수집이나 읽기 오류를 처리하는 분기를 건너뛰고 `rows`를 순서대로 읽어요.

첫 행에서 `fields[0]`은 `mirrorftp`여서 `shells`는 빈 목록으로 남아요. 다음 행은 `fields[0] == "ftp"`가 참이에요. 이 행의 일곱 필드는 인덱스 0~6에 대응하므로 `fields[6]`은 일곱 번째 값인 `/usr/sbin/nologin`이에요. `shells`에는 이 값 하나만 들어가요. 판단표의 두 경로와는 문자열이 다르고 그다음 `elif`에 있는 예시 경로와 같아서 함수는 `guide evidence=example-path`를 반환해요. 아래 표준 출력의 첫 줄에서 같은 값을 볼 수 있어요.

[[run:1]]

`false-path`와 `deny-path`가 함께 `criteria-path`로 나온 건 각각 `/bin/false`, `/sbin/nologin`이 판단표에 있기 때문이에요. `shell`에 넣은 `/bin/sh`는 `review-shell`로 표시됐어요. 반면 `near-name`의 `no-ftp-row`는 전달받은 행에서 이름이 일치하지 않았다는 뜻이에요. 호스트에 그 계정이 없다고 결론 내리려면 어느 계정 자료까지 수집했는지도 알아야 해요. `unread`와 `no-file`은 각각 읽기 오류와 미수집 상태를 유지해요. 종료 코드 0은 일곱 사례를 입력 형식에 맞게 처리했다는 뜻이에요.

## 같은 이름이 두 번 나오면

`u55_duplicate.json`의 `repeated` 사례에는 이름이 `ftp`인 두 행이 있고 셸은 각각 `/bin/sh`와 `/bin/false`예요. 둘 중 어느 행을 근거로 삼느냐에 따라 설명이 달라질 수 있어서 이 검사기는 값 하나를 고르기 전에 입력 오류를 알려 줘요.

```powershell
python -I -B -X utf8 u55_shell_field.py u55_duplicate.json
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u55_shell_field.py u55_duplicate.json
echo $?
```

두 행을 지나면 `len(shells)`가 2가 되어 `len(shells) > 1`에서 멈춰요. `main`은 모든 사례의 반환값을 모은 뒤 출력하므로 먼저 읽은 정상 사례도 결과에 섞이지 않아요.

[[run:2]]

표준 출력의 `samples-reported=0`은 결과를 내보낸 사례 수예요. 종료 코드 2와 표준 오류의 `input error: repeated: multiple ftp entries`는 다시 볼 곳을 가리켜요. 이 경우에는 `repeated`의 두 행이 같은 시점과 같은 계정 자료에서 왔는지부터 대조해야 해요.

## 참고 자료

- [한국인터넷진흥원, 2026 주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드](https://www.kisa.kr/2060204/form?postSeq=22&page=1)
- [Linux 매뉴얼, passwd(5) 계정 파일의 필드](https://man7.org/linux/man-pages/man5/passwd.5.html)
- [util-linux 매뉴얼, nologin(8) 로그인 거부 프로그램](https://man7.org/linux/man-pages/man8/nologin.8.html)
