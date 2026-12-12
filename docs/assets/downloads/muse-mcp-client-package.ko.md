# Muse 쇼핑 MCP 클라이언트 패키지

아무것도 설정되지 않은 PC에서 시작해요. 이 파일 하나로 **구성 고르기 → 연결 → 대기 스크립트 → 사용 규칙 → 전체 점검**까지 끝내요.
이 파일을 자기 Claude Code에 주고 “이 파일대로 해 줘”라고 말해 보세요. 연결할 Muse 쇼핑 MCP 서버는 Muse 쪽에서 준비해요.

예시는 한국 판매처와 원화(KRW)를 기준으로 해요. 지역·통화는 Muse 지역 설정에 맞춰 바꾸세요. 판매처도 배송받을 지역에 맞춰 고르세요.

도메인이 없다면 ① ngrok·VPS 없음 구성이 가장 단순해요. Muse 쪽 서버를 만들려면 블로그의 [직접 해 보고 싶다면](../../posts/muse-mcp-shopping.ko.md#try-it)에서 VM 조회 서버 예제부터 시작해 보세요.

- **Claude Code가 하는 일:** 파일 만들기, 확인, 점검, 보고.
- **사용자가 직접 하는 일(Claude가 대신하면 안 됨):** Muse에서 주소·토큰 받기, 토큰이 들어간 등록 명령을 **자기 터미널에서** 실행하기,
  대시보드 변경 승인, Muse 앱의 승인 카드 누르기, VPS 결제.
- 순서: 0부 구성 확인 → 1부 준비 → 2부 설치 → 3부 전체 점검 → 보고. 막히면 그 자리에서 멈추고 사용자에게 한 줄로 물어요.

### Chrome 확장이 있으면 (Muse·대시보드 작업을 Claude가 직접)

- 시작할 때 Chrome 확장(claude-in-chrome)이 이 PC에서 연결돼 있는지 확인해요(Chrome 켜짐, 확장 연결, 사용자가 Muse·Cloudflare/ngrok에 로그인됨).
- **연결돼 있으면:** 이 파일에서 "Muse 채팅에 이렇게 보내요"로 적힌 메시지는 Claude가 Muse 채팅에 직접 보내고 답을 읽어요.
  대시보드 확인(터널 Healthy, Routes 목록)도 직접 봐요. 단,
  - 메시지를 보낼 때마다, 대시보드에서 무언가 **바꿀** 때마다 사용자에게 먼저 묻고 "해도 돼"를 받아요(한 번에 묶어서 승인받아도 됨).
  - **토큰·비밀값은 어떤 입력칸에도 Claude가 넣지 않아요**(MCP 등록 토큰, Muse 보안 입력, 터널 토큰). 그건 사용자가 해요.
  - 로그인·결제·승인 카드는 사용자가 해요.
- **연결돼 있지 않으면:** 한 줄로 알리고, 이 파일 순서대로 사용자에게 보낼 메시지 초안과 누를 화면·넣을 값을 하나씩 안내해요.

---

## 0부. 구성 고르기 (네 가지 경우)

터널 종류와 서버를 둘 곳을 골라요.

- **터널:** 바깥 주소를 무엇으로 내보내나 — **ngrok**(무료 고정 주소 `*.ngrok-free.*`) 또는 **Cloudflare 터널**(내 도메인, 예: `muse.<내 도메인>`). **내 도메인이 있으면 Cloudflare, 없으면 ngrok**을 골라요.
- **앞단(요청 받는 서버) 위치:** **VPS 없음** = Muse VM이 서버까지 직접 실행 / **VPS 있음** = VPS나 늘 켜 둔 PC가 서버와 요청 큐를 맡아요. Muse VM은 10분마다 큐를 가져가(pull) 조사해요.

| | VPS 없음 (Muse VM이 서버) | VPS 있음 (상시 컴퓨터가 서버, VM은 조사만) |
|---|---|---|
| **ngrok** | ① 가장 단순. VM 교체 때 몇 분 끊김 | ② 상시 컴퓨터에서 ngrok 고정 주소로 내보냄 |
| **Cloudflare** | ③ VM에서 cloudflared. 내 도메인 필요 | ④ 상시 컴퓨터에서 cloudflared. 끊김 가장 적음 |

**이 PC(클라이언트) 쪽 설치는 네 경우 모두 똑같아요.** 구성에 따라 등록할 주소와 문제를 살펴볼 곳이 달라요.
Claude Code는 1부 전에 사용자에게 "지금 어느 구성(①~④)이에요?"라고 한 번 물어요. 모르면 Muse에게 물어보게 해요.

### 경우별 차이 한눈에

| 항목 | ① ngrok·VPS 없음 | ② ngrok·VPS 있음 | ③ Cloudflare·VPS 없음 | ④ Cloudflare·VPS 있음 |
|---|---|---|---|---|
| 등록할 주소 | `https://<고정>.ngrok-free.*/mcp` | 같음(상시 컴퓨터의 ngrok) | `https://<이름>.<내 도메인>/mcp` | 같음(상시 컴퓨터의 터널) |
| 끊기는 때 | Muse VM 교체(하루 여러 번, 1~6분) | 상시 컴퓨터나 터널이 멈추면 끊김. 조사는 VM 교체 때 잠시 밀림 | ①과 같음 | ②와 같음 |
| 끊김 오류 모양 | `ERR_NGROK_3200`(오프라인), 연결 실패 | 같음 | Cloudflare 오류 **1033/530**(터널 없음), 502 | 같음 |
| 요청 결과 나오는 시간 | 5~20분 | **최대 10분 더**(VM이 10분마다 큐를 가져감) | 5~20분 | ②와 같음 |
| 카탈로그 검색 | 바로 | VM에 먼저 물어보고, 안 되면 큐 작업으로 바뀌어 요청 ID를 줌 | 바로 | ②와 같음 |
| search_memory | Muse 메모리 그대로 | 상시 컴퓨터의 **복사본**(최대 10분 늦음, 동기화 크기 상한 있음) | 그대로 | ②와 같음 |
| 무료 한도 | ngrok 무료 요청·전송 한도 | 같음 | Cloudflare 요금제에 따름 | 같음 |
| 바깥 주소 바꾸기 | ngrok 대시보드 | 같음 | Cloudflare 대시보드 Routes | 같음 |
| 비용 | 0 | VPS 요금(상시 PC라면 추가 호스팅 요금 없음) | 도메인 비용 | 도메인 비용 + VPS 요금(상시 PC라면 도메인 비용만) |

### 경우별 서버 쪽 할 일 (사용자와 Muse가 맡음, 이 PC의 Claude는 확인만)

- **① ngrok·VPS 없음:** Muse가 VM에서 서버와 ngrok(`--url=<고정 주소>`)을 띄우고, 5분 watchdog으로 VM 교체 뒤 다시 켬.
  요청·결과 파일은 VM 홈 폴더에(교체 때 남음). ngrok 시작 실패 때 45초쯤 뒤 한 번 다시 시도해요.
- **② ngrok·VPS 있음:** 상시 컴퓨터에 서버와 큐, ngrok 에이전트를
  상시 서비스로 띄움(고정 주소 그대로 → 이 PC 설정 안 바꿔도 됨). Muse VM은 연구 담당 토큰으로 10분마다 pull → 조사 → 결과 post.
  토큰은 두 개(Claude Code용, 연구 담당용)로 나누고 보안 입력으로만 전달.
- **③ Cloudflare·VPS 없음:** Muse가 VM에서 cloudflared를 띄움. 터널은 Cloudflare 대시보드에서 만들고 connector 토큰만 VM에 둠
  (대시보드 관리형이면 `cloudflared tunnel login`/`create`가 필요 없음). Routes에 `<이름>.<내 도메인>` → `http://localhost:8765`.
- **④ Cloudflare·VPS 있음:** 상시 컴퓨터에 서버와 큐, cloudflared(`tunnel run --token-file …`)를 상시 서비스로.
  대시보드에서 새 터널을 만들고 Routes의 주소를 기존 VM 터널에서 새 터널로 옮기면 전환 끝(되돌리기도 같은 방법).
  VM은 다른 주소(예: `muse-vm.<내 도메인>`)로 예비로 남겨, 상시 컴퓨터에 없는 예전 결과 조회를 넘겨받게 할 수 있음.
- ②·④ 공통 주의: Cloudflare나 ngrok이 Python 기본 User-Agent를 막을 수 있어 연구 담당 클라이언트는 자기 UA를 보냄.
  메모리 동기화에는 크기 상한이 있어 쇼핑과 무관한 큰 파일은 빼야 할 수 있음.

---

## 1부. 준비 (사용자)

### 1-1. Muse 쪽이 켜져 있는지와 주소
Muse 채팅에 이렇게 보내요.
> Claude Code에서 쓸 muse-shopping MCP 서버 주소(https://…/mcp)를 알려 줘. 지금 구성이 ngrok인지 Cloudflare인지, 서버가 VM인지 상시 컴퓨터인지도 알려 줘. /healthz가 200인지도 확인해 줘.

받을 것: 주소 하나와 구성(①~④).

### 1-2. 토큰

- Muse에게 "Claude Code용 MCP 토큰"을 받아요(이미 받은 게 있으면 그것). ②·④의 연구 담당용 토큰과는 **다른** 토큰이에요.
- **토큰은 Claude Code 채팅창에 절대 붙여넣지 않아요.** 아래 등록 명령은 사용자의 **별도 터미널**(Windows Terminal 등)에서만 실행해요.
  Claude Code 안의 `!` 명령으로도 실행하지 않아요(출력이 대화에 남아요). 토큰 화면을 사진으로 찍어 보내지도 않아요.
- 실수로 채팅에 붙여넣었으면 Muse에게 토큰을 새로 만들어 달라고 해요.

### 1-3. Python 확인
별도 터미널에서 `py -3 --version`(Windows) 또는 `python3 --version` → 3.9 이상이면 돼요. 없으면 사용자에게 알리고 2-2는 건너뛰어요.

---

## 2부. 설치

### 2-1. MCP 등록 (사용자, 별도 터미널)
```
claude mcp add --transport http --scope user muse-shopping <MCP_URL> --header "Authorization: Bearer <TOKEN>"
```
- `<MCP_URL>`은 1-1에서 받은 전체 HTTPS 주소(`/mcp` 포함)로, `<TOKEN>`은 클라이언트용 토큰 값으로 바꿔요.
- 이미 `muse-shopping`이 있으면 먼저 `claude mcp remove muse-shopping --scope user`.
- 등록 뒤 Claude Code를 다시 열고 `/mcp`에서 `muse-shopping`이 connected인지 봐요.
- 나중에 구성이 바뀌어도(예: ①→②) 바깥 주소가 같으면 다시 등록할 필요가 없어요. 주소가 바뀌면 이 명령만 다시 해요.

**Claude Code 확인(값 출력 금지):** `~/.claude.json`에서 `mcpServers.muse-shopping`의 `type`(http), `url` 모양,
`headers`에 `Authorization` 키가 있는지만 확인해요.

### 2-2. 대기 스크립트 `muse_wait.py` (Claude Code가 만듦)
Muse 조사는 5~20분(②·④는 최대 10분 더) 걸려요. 그동안 모델이 반복 조회하면 토큰이 많이 들어요.
이 스크립트가 대신 기다리다가 끝나면 한 번만 알려요.

- 아래 코드를 **그대로** `~/.claude/muse/muse_wait.py`에 저장해요(폴더 없으면 만들기). 표준 라이브러리만 써요.
- 주소·토큰은 `~/.claude.json`의 `muse-shopping` 항목에서 자동으로 읽어요(출력하지 않음).
- 실행: Windows PowerShell에서는 `py -3 "$env:USERPROFILE\.claude\muse\muse_wait.py" <ID> --interval 120`, 그 밖 `python3 ~/.claude/muse/muse_wait.py <ID> --interval 120`.
  Claude Code에서는 **백그라운드로 한 번** 띄우고 완료 알림을 기다려요.
- 동작: 120초부터 두 배씩 최대 600초 간격으로 확인해요. 5번 연속 실패하면 멈춰요. 기본 간격에선 대기만 총 24분이고 연결·조회 시간은 별도예요. 401이면 즉시 멈춰요.
  결과는 `~/.cache/muse-results/<ID>.json`에 저장하고 한 줄 요약만 출력해요. ngrok·Cloudflare 둘 다 그대로 써요.
- 저장 뒤 확인: `py -3 -m py_compile <경로>`(또는 `python3 -m py_compile`) 오류 없음.

```python
#!/usr/bin/env python3
"""Wait for a Muse shopping request without spending model tokens.

Calls the server's check_shopping_request tool over MCP Streamable HTTP
(stdlib only). Checks immediately, then waits --interval seconds, doubling
up to --max-interval, while the status is pending, queued, running,
in_progress or researching. Saves the final result to
~/.cache/muse-results/<ID>.json and prints one JSON line.

Usage:
  python muse_wait.py REQUEST_ID [--url URL] [--token-file PATH] [--full] [--until-changed]
  URL defaults to $MUSE_SHOPPING_URL, then the muse-shopping entry in ~/.claude.json; token to $MUSE_SHOPPING_TOKEN unless
  --token-file is given (the file wins).
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

UA = "muse-wait/1.0"  # the tunnel can reject Python's default User-Agent
PROTOCOL = "2025-06-18"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # keep the bearer token on the configured endpoint


OPENER = urllib.request.build_opener(NoRedirect())
WAITING = {"pending", "queued", "running", "in_progress", "researching"}


class Mcp:
    def __init__(self, url, token):
        self.url, self.token, self.session, self.next_id = url, token, None, 1

    def _post(self, payload):
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {self.token}",
            "User-Agent": UA,
            "MCP-Protocol-Version": PROTOCOL,
        }
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        req = urllib.request.Request(self.url, json.dumps(payload).encode(), headers, method="POST")
        with OPENER.open(req, timeout=60) as resp:
            self.session = resp.headers.get("Mcp-Session-Id", self.session)
            body = resp.read().decode("utf-8", "replace")
            ctype = resp.headers.get("Content-Type", "")
        if "id" not in payload:
            return None  # notification
        if "text/event-stream" in ctype:
            for line in body.splitlines():
                if line.startswith("data:"):
                    msg = json.loads(line[5:].strip())
                    if msg.get("id") == payload["id"]:
                        return msg
            raise RuntimeError("no matching response in event stream")
        return json.loads(body)

    def request(self, method, params):
        msg = self._post({"jsonrpc": "2.0", "id": self.next_id, "method": method, "params": params})
        self.next_id += 1
        if "error" in msg:
            raise RuntimeError(f"{method}: {msg['error']}")
        return msg["result"]

    def connect(self):
        self.session = None
        self.request("initialize", {
            "protocolVersion": PROTOCOL,
            "capabilities": {},
            "clientInfo": {"name": "muse-wait", "version": "1.0"},
        })
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def check(self, request_id):
        result = self.request("tools/call", {"name": "check_shopping_request",
                                             "arguments": {"request_id": request_id}})
        if result.get("isError"):
            raise RuntimeError(f"tool error: {result.get('content')}")
        if isinstance(result.get("structuredContent"), dict):
            data = result["structuredContent"]
            data = data.get("result", data) if set(data) == {"result"} else data
            if isinstance(data, str):  # some servers wrap the JSON in a string
                try:
                    data = json.loads(data)
                except json.JSONDecodeError:
                    data = {"status": "unknown", "summary": data}
            if isinstance(data, dict):
                return data
        for item in result.get("content", []):
            if item.get("type") == "text":
                try:
                    return json.loads(item["text"])
                except json.JSONDecodeError:
                    return {"status": "unknown", "summary": item["text"]}
        return {"status": "unknown"}


def find_server():
    url, token = None, os.environ.get('MUSE_SHOPPING_TOKEN')
    cfg = Path.home() / '.claude.json'
    if cfg.exists():
        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k == 'muse-shopping' and isinstance(v, dict) and 'url' in v:
                        yield v
                    else:
                        yield from walk(v)
        for s in walk(json.loads(cfg.read_text(encoding='utf-8'))):
            url = url or s['url']
            auth = s.get('headers', {}).get('Authorization', '')
            if not token and auth.startswith('Bearer ') and '${' not in auth:
                token = auth[7:].strip()
    if not url or not token:
        sys.exit('muse_wait: Muse server URL or token not found')
    return url, token


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("request_id")
    ap.add_argument("--url", default=os.environ.get("MUSE_SHOPPING_URL"))
    ap.add_argument("--token-file")
    ap.add_argument("--interval", "--every", type=int, default=120)
    ap.add_argument("--max-interval", "--max-every", type=int, default=600)
    ap.add_argument("--full", action="store_true", help="print the full result instead of a summary")
    ap.add_argument("--until-changed", action="store_true",
                    help="for a request that is being re-researched: ignore the result it has "
                         "now and wait until a different final result appears")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to a legacy code page

    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.request_id):
        sys.exit("invalid request ID")
    if not args.url and not args.token_file and not os.environ.get("MUSE_SHOPPING_TOKEN"):
        args.url, os.environ["MUSE_SHOPPING_TOKEN"] = find_server()  # this PC: ~/.claude.json
    elif not args.url:
        args.url = find_server()[0]
    if not args.url.startswith("https://"):
        sys.exit("the Muse endpoint must use HTTPS")
    if args.token_file:
        token = Path(args.token_file).read_text(encoding="utf-8-sig").strip()  # Notepad may add a BOM
    else:
        token = os.environ.get("MUSE_SHOPPING_TOKEN", "").strip()
    if not token:
        sys.exit("no token: set MUSE_SHOPPING_TOKEN or pass --token-file")

    client, delay, failures = Mcp(args.url, token), args.interval, 0
    baseline = None  # fingerprint of the result to ignore (--until-changed)
    first = True
    while True:
        try:
            if client.session is None:
                client.connect()
            data = client.check(args.request_id)
            failures = 0
        except urllib.error.HTTPError as e:
            if e.code == 401:
                sys.exit("HTTP 401: token rejected")
            failures += 1
            print(f"HTTP {e.code}; reconnecting next round", file=sys.stderr)
            client.session, data = None, None
        except (urllib.error.URLError, OSError, RuntimeError, ValueError) as e:
            failures += 1
            print(f"check failed: {e}", file=sys.stderr)
            client.session, data = None, None
        if failures >= 5:
            sys.exit("5 failed checks in a row; giving up (the request ID is still valid)")

        fingerprint = json.dumps(data, sort_keys=True) if data is not None else None
        if args.until_changed and first and data is not None:
            baseline = fingerprint
            print(f"ignoring current result (status {data.get('status')}); waiting for a new one",
                  file=sys.stderr)
        if data is not None:
            first = False

        if (data is not None and str(data.get("status", "")).lower() not in WAITING
                and fingerprint != baseline):
            out_dir = Path.home() / ".cache" / "muse-results"
            out_dir.mkdir(parents=True, exist_ok=True)
            path = out_dir / f"{args.request_id}.json"
            path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            if args.full:
                print(json.dumps(data, ensure_ascii=False))
            else:
                print(json.dumps({
                    "request_id": args.request_id,
                    "status": data.get("status"),
                    "summary": str(data.get("summary") or data.get("error") or "")[:500],
                    "result_file": str(path),
                }, ensure_ascii=False))
            return

        time.sleep(delay)
        delay = min(delay * 2, args.max_interval)


if __name__ == "__main__":
    main()
```

### 2-3. 사용 규칙 (Claude Code가 만듦)
아래를 이 PC의 Claude Code가 늘 볼 수 있는 곳에 넣어요. 권장: 스킬 `~/.claude/skills/muse-shopping-client/SKILL.md`.

- 먼저 `~/.claude`가 다른 PC와 동기화되는 폴더인지(예: Git 저장소) 확인해요. 동기화된다면 넣기 전에 사용자에게 물어요.
- 0부에서 확인한 구성(①~④)을 첫 줄 아래에 한 줄로 적어 둬요(예: "현재 구성: ① ngrok·VPS 없음").

```markdown
---
name: muse-shopping-client
description: Rules for the muse-shopping MCP and muse_wait.py. Use whenever sending, checking or waiting on a Muse shopping request.
---

# Muse 쇼핑 MCP 사용 규칙

현재 구성: <①~④ 중 하나>

- 호출 전에 서버의 도구 목록과 각 도구의 입력 스키마를 확인한다.
- 사지 않는다. 스키마에 intent가 있으면 "find"를 쓴다. 구매 승인은 사용자가 Muse 채팅에서만 한다. file_purchase_request는 도구가 있고 사용자가 요청할 때만 쓴다.
- search_products는 카탈로그만(판매처·재고·배송 미검증, 제목과 사양이 다를 수 있음). product_details는 한 항목 상세.
  ask_muse_to_shop은 판매처 검증까지 하는 정식 조사로, 요청 ID를 바로 주고 보통 5~20분(②·④는 최대 10분 더) 걸린다.
  ②·④에서 search_products가 요청 ID를 반환하면 VM이 잠시 안 닿아 큐 작업으로 바뀐 것이다(정상, ID로 조회).
- request 또는 brief 본문에 사양, 배송받을 지역, 원화 예산(예: "Budget 150000 KRW"), 부가세·배송비 포함 총액, "찾기만 하고 구매하지 말아 줘"를 적는다. 해당 통화를 받는 별도 예산 필드가 있으면 그 필드에도 금액을 넣는다.
  일부 쇼핑몰은 페이지 읽기를 막을 수 있으니 다른 국내 판매처도 확인해 달라고 적는다.
- check_shopping_request가 request_id를 받고 상태를 status로 반환하면 muse_wait.py를 백그라운드로 한 번 띄운다. 다른 스키마라면 서버에 맞춰 5분 이상 간격으로 직접 조회한다.
  스크립트가 실행되는 동안 "결과 나왔어?"에는 다시 조회하지 말고 "대기 중"이라고 답한다.
- 결과는 unverified[]부터 읽는다(서버에 따라 미확인 판매처가 notes에만 적히기도 하니 notes도 읽는다). 판매처가 막혀 확인 못 한 것은 "없음"이 아니라 "미확인"으로 보고한다.
- 조건이 바뀌면 새 요청 본문에 "supersedes request <ID>"와 "replaces earlier request <ID>"를 모두 적는다. 두 곳에 같은 실제 접수 번호를 넣는다.
- ngrok `ERR_NGROK_3200`, Cloudflare 1033/530, 502, 연결 실패는 서버 쪽 재시작·VM 교체나 터널 중단 때 나타날 수 있다.
  5~10분 뒤 다시 연결하고, 요청 ID는 그대로 유효하니 같은 요청을 새로 보내지 않는다. 30분 넘게 안 되면 사용자에게 알린다.
- 토큰 값은 절대 출력하지 않는다. 401이면 토큰 문제라 사용자에게 알린다(직접 바꾸지 않는다). 421이면 서버 허용 호스트 문제.
- Python 요청에는 자체 User-Agent를 지정한다. 서버가 User-Agent를 검사하지 않아도 터널에서 403을 반환할 수 있다.
```

---

## 3부. 전체 점검 (Claude Code)

설치가 끝나면 아래 A→H를 차례로 해요. 40~60분쯤 걸리고 대부분은 Muse 조사 대기예요. 대기 중에는 다른 단계를 진행해도 돼요.
2-2를 건너뛰었으면 5분 이상 간격으로 `check_shopping_request`를 요청당 최대 6번 실행해요.

**구성별 추가 확인**

- ①·③(VPS 없음): 점검 중 VM 교체로 끊기면 H-2에 기록해요. 끊긴 뒤에도 같은 요청 ID로 결과가 나오면 통과예요.
- ②·④(VPS 있음): D의 대기 시간이 10분쯤 더 길어도 정상이에요. C-1이 상품 목록 대신 요청 ID를 주면 "큐로 바뀜"으로 적고
  그 ID를 D처럼 기다려요. B는 복사본이라 아주 최근 Muse 대화 내용은 아직 없을 수 있어요.
- ③·④(Cloudflare): A-2에서 실패하면 HTTP 코드와 함께 Cloudflare 오류 번호(1033/530 등)를 적어요.
- ①·②(ngrok): A-2에서 실패하면 응답 헤더 `Ngrok-Error-Code`를 적어요.

### 0. 규칙 (모든 단계 공통)

- **사지 않아요.** 요청 본문에 구매하지 말라고 적고, 도구에 `intent` 필드가 있으면 `"find"`를 넣어요. 구매 승인은 사용자가 Muse 채팅에서만 해요.
- **토큰 값은 절대 출력하지 않아요.** 설정은 헤더 이름만 보고, 토큰을 바꾸거나 일부러 틀리게 넣는 시험은 하지 않아요.
- **짧게 반복 조회하지 않아요.** 결과 대기는 대기 스크립트를 백그라운드로 한 번 띄우거나, 없으면 5분 이상 간격으로.
- **끊김은 실패가 아니에요.** 연결 실패·502·`endpoint not found`·`ERR_NGROK_3200`이면 VM 교체나 터널 중단일 수 있으니 5~10분 뒤 다시 연결해요.
  요청 ID는 그대로 유효하니 같은 요청을 새로 보내지 않아요. 단계 결과에는 "끊김 있었음(시각·코드)"으로 적어요.
- 시험 요청 내용에 개인 정보를 넣지 않아요. 아래 예시 문장을 바탕으로 지역 조건만 맞춰요.
- 사용자가 할 일(Muse 앱에서 카드 승인 등)이 나오면 멈추고 사용자에게 한 줄로 요청해요.
- 이 점검은 **보고만** 해요. 코드·설정은 고치지 않아요(고칠 게 보이면 보고에 "제안"으로).

### A. 설정과 연결

1. MCP 설정(`~/.claude.json` 또는 `.mcp.json`)에서 `muse-shopping`의 `type`, `url` 모양, 헤더 이름만 확인해요.
   - 기대: `type: http`, `url`이 `https://<공개 주소>/mcp`, 헤더 `Authorization` 있음.
2. 서버 상태(토큰 없이):
   - `GET <주소>/healthz` → 기대 200, 본문에 정상 표시(`"ok": true`나 `"status": "ok"` 등 서버마다 달라요).
   - `POST <주소>/mcp`(빈 JSON) → 기대 **401**(인증 켜짐). **421**이면 Muse 서버 허용 호스트를 확인해요. **403**이면 ngrok 또는 Cloudflare 터널 응답도 확인해요.
   - Python으로 조회할 때는 자체 User-Agent를 지정해요. 서버가 User-Agent를 검사하지 않아도 터널에서 차단할 수 있어요.
3. ToolSearch로 `muse-shopping` 도구 목록을 불러와요. B~H를 시작하기 전에 각 도구의 입력 스키마를 읽고, 아래 예시의 필드 이름과 형태를 실제 스키마에 맞춰요.
   - 기본 5개는 `search_products`, `product_details`, `ask_muse_to_shop`, `check_shopping_request`, `search_memory`예요. `file_purchase_request`가 있으면 6개예요. 두 구성 모두 통과예요. 구매 요청 도구가 없으면 G를 건너뛰어요.

### B. 메모리 읽기 (`search_memory`)

1. `query: "원화"`처럼 저장한 쇼핑 조건을 검색해요. 해당 말이 저장돼 있으면 일치하는 줄이 나와요. 내용은 개수와 파일 이름만 적고 길게 옮기지 않아요.
2. `query: "zzqx-no-such-term-2026"` → 오류 없이 일치 결과가 없으면 통과예요. `matches: []`, `results: []`, `count: 0` 모두 빈 결과로 봐요.

### C. 카탈로그 (바로 답이 오는 경로)

1. `search_products`, `query: "Raspberry Pi 5 8GB"` →
   - 국내 판매처의 상품과 원화 가격이 나오는지 봐요. 다른 지역이나 통화가 나오면 연결한 서버의 카탈로그 설정을 확인하고 보고에 기록해요.
   - Muse 앱에 승인 카드가 뜨면 사용자가 **60초 안에 Allow**를 눌러야 해요. 승인은 세션 단위라 한 번이면 돼요.
   - Deny를 누르면 그 세션 검색이 24시간 막혀요(서버 재시작 때까지). 그때는 "Deny로 막힘"으로 적고 C는 건너뛰어요.
2. 결과 중 첫 상품으로 `product_details`(결과에 있는 id/키 그대로) → 기대: 같은 상품의 상세(가격·판매처·사양).
3. 없는 상품: `product_details`에 `"no-such-product-000"` → 기대: 깔끔한 오류 메시지(서버 예외·연결 끊김 아님).
4. 걸러지지 않는 검색: `search_products`, `query: "zzqx nonexistent gadget"` → 기대: 빈 결과 또는 무관한 소수, 오류 아님.

### D. 정식 조사 왕복 (요청 → Muse 연구 담당 → 결과)

세 요청을 **한꺼번에** 보내요. ID와 처음 상태(보통 `pending`/`researching`)를 적어요. D1이 대기 중일 때 E를 먼저 진행해요.

각 행의 예산은 `request` 본문에 `Budget <금액> <통화>` 형식으로 꼭 넣어요(예: D2는 `Budget 30000 KRW`). `brief` 문자열 하나만 받으면 `request`와 `requirements`를 합쳐 `brief`에 넣어요. 분리형 스키마라면 `requirements`도 전달하고, `intent`가 있을 때 `"find"`를 넣어요. 원화를 받는 구조화된 예산 필드가 있으면 그 필드에도 금액을 넣어요.

응답에 `criteria`가 있으면 한국 배송과 원화 예산을 반영하는지 확인해요. 다른 통화로 처리되면 지역·통화 설정 문제로 기록해요. 예산이 전달되지 않은 상태에서는 D2의 결과로 예산 판정을 확인할 수 없어요.

| 이름 | request | requirements | 예산 | 기대 최종 |
|---|---|---|---|---|
| D1 예산 안 | "시험 D1. 국내 판매처에서 라즈베리 파이 5 8GB 보드 단품 가격을 찾아 줘." | "부가세·배송비 포함 원화 총액이 150000원 이하인 국내 판매처를 한두 곳 찾아 줘. 구매하지 마." | 15만 원 | `done`, options·best_value 있음 |
| D2 예산 밖 | "시험 D2. 국내 판매처에서 라즈베리 파이 5 8GB 보드 단품을 찾아 줘." | "부가세·배송비 포함 원화 총액 30000원 이하. 구매하지 마." | 3만 원 | 조건에 맞는 상품이 없으면 `failed`로 정상 왕복 |
| D3 판매처 차단 | "시험 D3. 국내 판매처에서 65W USB-C 충전기를 찾아 줘." | "부가세·배송비 포함 원화 총액 50000원 이하. 일부 쇼핑몰은 페이지 읽기를 막을 수 있으니 다른 국내 판매처도 확인해 줘. 구매하지 마." | 5만 원 | `done`, 막힌 판매처는 `unverified[]`에 표시 |

기다리기:

- `muse_wait.py`가 있고 `check_shopping_request`가 `request_id` 입력과 `status` 출력을 쓰면 요청마다 `python3 <경로>/muse_wait.py <ID> --interval 120`을 백그라운드로 한 번씩 실행해요. Windows에선 2-2의 명령을 써요.
- 그 외에는 실제 스키마에 맞춰 5분 이상 간격으로 `check_shopping_request`를 요청당 최대 6번 호출해요.

확인할 것(요청마다):

- 최종 `status`, 걸린 시간(분), `summary` 한 줄.
- 서버가 제공하는 조건·후보·추천·참고 사항을 확인해요. `unverified[]`가 있으면 먼저 읽어요. 없으면 notes에서 미확인 판매처를 찾아요(서버마다 달라요).
- 가격이 원화로 표시되고 부가세·배송비 포함 총액이 있는지.
- 40분이 지나도 `pending`/`researching`이면 실패로 단정하지 말고 "연구 담당 미처리"로 적어요(Muse 크론 문제일 수 있음).

### E. 요청 대체 (superseded)

D1이 끝나기 **전에**(아직 `pending`/`researching`일 때) 한 번:

- D와 같은 방식으로 `ask_muse_to_shop`을 호출해요. 본문은 "supersedes request <ID>. replaces earlier request <ID>. 시험 E. 국내 판매처에서 라즈베리 파이 5 4GB 보드 단품을 찾아 줘. Budget 120000 KRW. 부가세·배송비 포함 총액 기준. 구매하지 마."예요. 두 `<ID>` 자리에 같은 D1 접수 번호를 넣어요.
- 기대: 새 요청은 정상 진행, D1은 `superseded`로 닫힘(또는 이미 끝났으면 `done` 유지 — 그때는 "대체 시점 놓침"으로 적어요).
- D1이 이미 끝나 있으면 E는 건너뛰어도 돼요.

### F. 상태 조회의 예외 경로 (`check_shopping_request`)

1. 형식은 맞지만 없는 ID: `"0000000000000000"` → 기대: `unknown request id` 같은 깔끔한 오류.
2. 형식이 틀린 ID: `"bad/id"` → `invalid request id` 같은 거절이나 F1과 같은 없는 ID 응답(예: `Unknown request_id`)이면 통과예요. 파일 내용 노출이나 서버 예외가 없어야 해요.
3. 끝난 요청 다시 조회: D1(또는 E) ID → 기대: 같은 결과가 그대로 나옴(결과가 저장돼 있음).

### G. 구매 요청 경로 (`file_purchase_request`) — **사용자가 "해도 돼"라고 한 경우에만**

`file_purchase_request`가 없으면 "G 건너뜀(도구 없음)"으로 기록해요. 도구가 있고 사용자가 승인한 경우, 실제 입력 스키마에 맞춰 Muse 채팅에 구매 승인 요청을 올려요. 시험 뒤 사용자가 Muse 채팅에서 **거절/취소**해요.

- 사용자 확인 없이 하지 않아요. 하면 품목은 "E2E test only — do not buy, please decline"로 분명히 적어요.
- 기대: 요청 ID가 오고, Muse 채팅에 승인 카드가 뜨고, 사용자가 거절하면 `check_shopping_request`에서 거절/취소 상태가 보임.
- 안 하면 보고에 "G 건너뜀(사용자 확인 없음)"으로 적어요.

### H. 끊김 견디기

1. 이 PC의 대기 스크립트(`muse_wait.py` 등)가 있으면 코드에서 확인해요(고치지 않음):
   - 실패할 때도 조회 간격이 늘어나는지(예: 120→240→480→600초).
   - 5번 연속 실패한 뒤 멈추는지(기본 간격으로 대기 시간 합계 24분, 연결·조회 시간은 별도). 401은 바로 멈추는 게 맞아요.
2. 점검 중 실제 끊김이 있었다면: 시각, 오류 코드, 몇 분 뒤 다시 됐는지, 진행 중 요청이 사라지지 않았는지(같은 ID로 결과가 나왔는지).
3. Muse 쇼핑 규칙(스킬·CLAUDE.md·메모)에 "끊기면 5~10분 뒤 재연결하고 같은 요청 ID로 조회" 규칙이 있는지.

### 문제별 빠른 판단표

| 보이는 것 | 뜻 | 할 일 |
|---|---|---|
| healthz 연결 실패, `ERR_NGROK_3200`(ngrok) 또는 1033/530(Cloudflare) | 서버 쪽 재시작·VM 교체 중 / 터널 꺼짐 | 5~10분 뒤 다시. 30분 넘으면 사용자가 Muse에 복구 요청 |
| `/mcp` 401 (토큰 넣었는데) | 토큰 불일치 | 토큰은 건드리지 말고 사용자에게 보고 |
| 421 | Muse 서버 허용 호스트 | 사용자가 Muse에 보고 |
| 403 | ngrok·Cloudflare 터널에서 차단했을 수 있음 | 자체 User-Agent를 쓰고 터널 응답과 오류 기록을 확인 |
| 502 / endpoint not found | 일시 오류 | 다음 조회에서 다시 |
| 카탈로그만 안 됨, 승인 대기 | Muse 앱 카드 미승인 | 사용자에게 Allow 요청 |
| 요청이 40분 넘게 pending | 연구 담당(크론) 미처리. ②·④면 연구 담당 토큰·pull 확인 | 사용자가 Muse에 확인 요청 |
| `failed` + 예산 설명 | 맞는 상품 없음 | 정상 |
| `unverified[]`나 notes에 미확인 판매처 | 쇼핑몰의 페이지 읽기 차단 등으로 확인하지 못함 | "미확인"으로 보고하고 다른 국내 판매처도 확인 |

### 점검 결과 보고 (사용자에게, 12줄 이내)

```
A 설정 OK/문제 · healthz <코드> · 토큰 없는 /mcp <코드> · 도구 <n>/5 또는 6 · 입력 스키마 확인 Y/N
B search_memory: 원화 <n>줄 / 없는 말 빈 목록 OK/문제
C search_products <n>개/카드 필요/Deny · product_details OK/문제 · 없는 상품 오류 처리 OK/문제
D1 <ID> <status> <분> · 한 줄 요약
D2 <ID> <status> <분> · 한 줄 요약
D3 <ID> <status> <분> · unverified: <판매처>
E 대체: D1 superseded Y/N (또는 건너뜀)
F 없는 ID / 틀린 ID / 다시 조회: OK/문제
G 구매 요청: 건너뜀(도구 없음/사용자 확인 없음) / <ID> 거절 확인
H 대기 스크립트: 있음(경로, 간격 증가 Y/N, ~분) / 없음 · 규칙 줄 있음 Y/N
끊김: 없음 / <시각 코드 복구분>
제안: (고칠 게 보였으면 한 줄)
```


---

## 보고 맨 위에 붙일 두 줄

```
구성: <①~④> · 설치: MCP connected Y/N · muse_wait.py <경로> py_compile OK/문제 · 규칙 <경로>(동기화 폴더 여부)
건너뛴 것: (예: Python 없음 → 2-2 건너뜀 / G 건너뜀)
```
