---
title: "U-59: 안전한 SNMP 버전 사용"
description: "SNMP 버전 목록에서 v3를 찾았을 때 옆에 v2c도 있다면 어떻게 읽을까요? 가상 기록을 비교하면서 언제 구버전 사용을 확인할 수 있고 언제 자료를 더 수집해야 하는지 살펴봐요."
date: "2026-12-16T18:29:49+09:00"
sourcesChecked: "2026-12-15"
category: "critical-infrastructure"
assessmentTarget: "unix"
tags: ["Unix", "SNMP", "SNMPv3", "KISA"]
draft: false
series: "unix-2026"
seriesOrder: 59
---

장비 상태를 수집하는 관리 도구가 SNMP v3로 통신했다면 그 요청에서 쓴 버전은 알 수 있어요. 같은 장비의 다른 관리 도구가 어떤 버전을 쓰는지까지 알려면 자료가 더 필요해요. 그래서 U-59를 살펴볼 때는 버전 이름 하나를 찾는 일과 사용 중인 버전을 빠짐없이 조사하는 일을 구별해야 해요.

## v3 옆에 어떤 버전이 있나요?

아래 그림은 두 장비에서 사용한 버전을 각각 빠짐없이 수집했다고 가정한 예예요. 두 목록에 공통으로 들어 있는 `v3` 옆을 보면, `mixed`에만 `v2c`가 하나 더 있어요.

[[diagram]]

2026년 KISA 가이드의 Unix 항목표 10쪽과 본문 143~144쪽에서 U-59의 공식 이름은 **안전한 SNMP 버전 사용**, 중요도는 **상**이에요. 대상은 SOLARIS, LINUX, AIX, HP-UX 등이에요. 가이드는 서비스를 **v3 이상으로 사용하는 경우를 양호**, **v2 이하로 사용하는 경우를 취약**으로 분류해요. 그림의 mixed 사례처럼 v2c를 실제로 사용했다는 자료가 있다면 v3 사용 기록과 함께 그 구버전 사용도 점검에 포함해야 해요. 관리 도구가 지원하는 버전을 나열한 제품 사양만으로는 이 목록을 채울 수 없어요.

버전과 메시지 보호 수준도 따로 읽어야 해요. RFC 3411에서 `noAuthNoPriv`는 인증과 암호화를 모두 쓰지 않는 수준이고 `authNoPriv`는 인증만, `authPriv`는 둘 다 쓰는 수준이에요. 가이드 143쪽의 v3 예시는 `authPriv`를 명시해요. 자료에 버전만 적혀 있다면 메시지의 암호화 여부는 보안 수준을 살펴봐야 알 수 있어요.

## 버전 목록 여섯 건을 펼쳐 보면

ZIP을 빈 폴더에 풀고 `u59_versions.py`, `u59_inventory.toml`, `u59_conflict.toml`이 보이는 폴더에서 실행해요. 실습에는 Python 3.12의 표준 라이브러리를 썼어요. 일반 사용자 권한으로 파일을 읽을 수 있으면 되고 SNMP 프로그램이나 접속할 장비는 필요 없어요. 두 TOML 파일에 가상 입력이 이미 들어 있어요.

[[download]]

첫 입력의 `[mixed]` 아래에는 `status = "collected"`와 `versions = ["v2c", "v3"]`가 있어요. 검사기는 대괄호 안의 이름을 각 출력 줄 맨 앞에 써요. 이 이름으로 입력과 출력을 짝지을 수 있어요.

```python
import re
import sys
import tomllib
from pathlib import Path

KNOWN = {"v1", "v2c", "v3"}


def describe(label, entry):
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,31}", label) or not isinstance(entry, dict):
        raise ValueError("invalid record")
    status = entry.get("status")
    if status in ("read-error", "missing") and set(entry) == {"status"}:
        return f"{label} evidence={status}"
    if status != "collected" or set(entry) != {"status", "versions"}:
        raise ValueError(f"{label}: inconsistent evidence")
    versions = entry["versions"]
    if not isinstance(versions, list) or not all(isinstance(v, str) and v in KNOWN for v in versions):
        raise ValueError(f"{label}: invalid version list")
    if not versions:
        return f"{label} evidence=empty-list"
    legacy = sorted(set(versions) - {"v3"})
    old = ",".join(legacy) or "none"
    current = "yes" if "v3" in versions else "no"
    return f"{label} legacy={old} has-v3={current}"


def report(path):
    with path.open("rb") as source:
        data = source.read(16385)
    if len(data) > 16384:
        raise ValueError("file exceeds 16384 bytes")
    records = tomllib.loads(data.decode("utf-8"))
    if not records:
        raise ValueError("empty document")
    return [describe(label, entry) for label, entry in records.items()]


def main(args):
    if len(args) != 1:
        print("usage: u59_versions.py INVENTORY.toml", file=sys.stderr)
        return 2
    try:
        lines = report(Path(args[0]))
    except (OSError, ValueError) as error:
        print("records-reported=0")
        print(f"input error: {error}", file=sys.stderr)
        return 2
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

쓰는 셸에 맞춰 아래 한 묶음을 실행해요. 두 번째 줄은 바로 앞 Python 명령의 숫자 종료 코드를 표시해요. PowerShell에서 `$?`는 성공 여부를 나타내므로 숫자는 `$LASTEXITCODE`로 읽어요.

```powershell
python -I -B -X utf8 u59_versions.py u59_inventory.toml
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u59_versions.py u59_inventory.toml
echo $?
```

이 명령에서 `main(sys.argv[1:])`이 받는 인수는 파일 이름 하나예요. `report`는 지정한 파일에서 최대 16385바이트를 읽어 16384바이트를 넘으면 중단해요. 크기가 한도 이내면 UTF-8로 풀어 TOML 표를 읽어요. `mixed` 표를 읽을 때 `describe`는 수집 상태가 `collected`이고 두 필드가 모두 있으며 두 버전이 `KNOWN`에 들어 있는지 검사해요.

목록이 비어 있지 않으므로 `set(versions) - {"v3"}`에는 `{"v2c"}`가 남아요. 이 값을 정렬한 `legacy`에서 `old`는 `"v2c"`가 되고 원래 목록에 `"v3"`가 있어서 `current`는 `"yes"`예요. 함수가 돌려준 `mixed legacy=v2c has-v3=yes`가 아래 실행 기록의 둘째 줄이에요.

[[run:1]]

`modern`에서는 v3를 빼면 남는 버전이 없어 `legacy=none`이 나왔어요. 반면 `older`에는 v1만 있어서 `has-v3=no`예요. 같은 실행에서 버전을 표시하지 않은 세 줄은 서로 다른 자료를 요구해요.

- `blank evidence=empty-list`는 목록을 읽었지만 항목이 비어 있다는 뜻이에요. 가이드는 SNMP를 사용하지 않을 때 서비스를 중지하고 비활성화하도록 안내해요. 빈 목록만 있다면 서비스의 실행 상태와 시작 설정도 살펴봐야 해요.
- `retry evidence=read-error`는 조회를 시도했으나 오류가 났다고 입력한 사례예요. 버전을 보려면 조회 오류를 해소한 뒤 얻은 자료가 필요해요.
- `pending evidence=missing`은 조회 자료 자체가 없는 사례예요. 여기서는 수집할 대상과 시점부터 정해야 해요.

종료 코드 0은 여섯 기록을 모두 해석해 출력했다는 뜻이에요. 프로그램은 TOML에 적힌 값만 읽어요. 실제 장비의 버전이나 통신 내용을 입증하려면 해당 장비에서 얻은 사용 자료가 필요해요.

## 조회 오류에 버전이 적혀 있다면

두 번째 입력은 `[modern]` 아래에 정상 자료를 두고 다음 `[retry]`에는 `status = "read-error"`와 `versions = ["v3"]`를 함께 적었어요. 조회에 실패한 시점의 자료에 이 값이 들어 있으면 어느 시점에 얻은 버전인지 알 수 없어요. 같은 폴더에서 파일 이름만 바꿔 실행해 보세요.

```powershell
python -I -B -X utf8 u59_versions.py u59_conflict.toml
$LASTEXITCODE
```

```bash
python -I -B -X utf8 u59_versions.py u59_conflict.toml
echo $?
```

`describe`의 첫 번째 상태 분기는 `read-error`에서 필드가 `{"status"}` 하나일 때만 바로 반환해요. 이 사례는 `versions`까지 있으므로 다음 조건으로 넘어가고 상태가 `collected`와 달라 예외가 발생해요.

[[run:2]]

표준 오류의 `input error: retry: inconsistent evidence`에서 문제의 표 이름을 찾을 수 있어요. `report`가 모든 표를 읽어야 `main`이 출력을 시작하기 때문에 앞의 정상 기록까지 보류돼요. 그 결과 표준 출력에는 `records-reported=0`만 남고 Python은 종료 코드 2를 반환했어요.

## 참고 자료

- [한국인터넷진흥원, 2026 주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드](https://www.kisa.kr/2060204/form?postSeq=22&page=1)
- [RFC 3411, SNMP 관리 체계의 구조와 보안 수준(3.4.3절)](https://www.rfc-editor.org/rfc/rfc3411.html#section-3.4.3)
