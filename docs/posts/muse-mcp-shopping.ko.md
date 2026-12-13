---
title: "Claude 토큰 아끼기: 공짜 토큰 많은 Muse에게 쇼핑·조사·영상 맡기기"
nav_title: "Muse 심부름"
date: 2026-11-17
tags: [muse, mcp, claude-code, codex, cloudflare, ngrok]
lang: ko
description: "카메라를 찾으려고 만든 접수 창구에 이제 공식 문서 조사와 짧은 영상도 맡겨요. 같은 번호로 결과를 받아요."
---

# Claude 토큰 아끼기: 공짜 토큰 많은 Muse에게 쇼핑·조사·영상 맡기기

로봇 팔에 달 카메라 하나 고르는 데 Claude 토큰이 꽤 나갔어요. 어디까지 찍히는지, 캐나다에서 살 수 있는지, 배송비는 얼마인지 묻다 보니 코드는 한 줄도 못 고쳤어요. [Muse](https://muse.ai)는 무료로 일주일에 1억 토큰쯤 쓸 수 있다고 알려져 있고, 앱에는 토큰 수 대신 주간 한도를 몇 퍼센트 썼는지만 나와요. 그 여유분으로 카메라를 찾아 달라고 하고 저는 코딩을 계속하고 싶었어요. 그렇게 만든 대기 목록에 이제는 매뉴얼 조사도, 짧은 영상도 맡겨요.

## 카메라를 찾다가 접수 창구를 만들었어요

![코딩 창에서 조건을 보내면 Muse가 판매처와 배송비를 확인하고 비교 결과를 돌려주는 흐름](../assets/diagrams/muse-errand.png)

코딩 창에서 Muse에게 일을 맡기려고 MCP를 붙였어요. AI가 외부 도구를 부르는 데 쓰는 규약이에요. 상품 목록은 Muse의 가상 컴퓨터(VM) 안에서 열 수 있어서 처음엔 접수 서버도 거기에 뒀어요. 제 PC에서 보내는 요청은 바깥에서 서버로 들어오는 통로인 터널로 받았어요. Cloudflare 화면에는 Healthy가 떴는데 정작 요청은 안 들어갔어요. 공개 주소로 온 요청을 서버까지 보내 줄 라우트가 빠져 있었어요.

![Cloudflare 터널에 라우트를 붙이면 요청이 VM 안의 서버에 도착하는 모습](../assets/diagrams/muse-routes.png)

첫 카탈로그 검색은 Muse 채팅에서 읽기 허락을 눌러야 했어요. 조사를 맡기니 접수 번호가 왔고, 다시 조회할 때는 502가 떴어요. Muse는 서버가 재시작되면서 연결이 만료됐다고 했어요. 재시작 때문에 502가 났는지는 확인하지 못했지만, 새로 접속해 같은 번호를 넣자 결과가 나왔어요.

![연결이 끊겨도 새로 접속해 같은 번호로 결과를 찾는 흐름](../assets/diagrams/muse-ticket.png)

카탈로그에서 찾았다고 바로 살 수 있는 건 아니었어요. 캐나다로 받을 2 m USB-C 케이블을 부탁했는데 미국 판매처와 3 m 케이블이 섞여 왔어요. 그래서 카탈로그에서 후보를 추린 뒤, Muse의 예약 작업인 researcher가 판매처에서 규격, 재고, 배송비와 세금을 확인하게 했어요. 100 W에 CA$25 미만을 조건으로 다시 찾아보니, 배송비까지 확인된 건 약 CA$17짜리 ALOGIC 케이블 하나였어요. 주문과 결제는 제가 해요.

VM이 자주 바뀌면서 터널도 끊겼어요. 일감을 보낼 때마다 서버부터 살피고 싶지는 않아서, 접수 서버와 대기 목록을 늘 켜 두는 집 PC로 옮겼어요. 그 뒤로 researcher는 10분마다 집 PC에 들러 일을 가져가고, 마치면 같은 번호에 결과를 올려요.

## 매뉴얼에서 문장까지 찾아요

라이트박스에 구멍을 내려고 7 mm와 11 mm가 든 펀치 세트를 부탁한 적이 있어요. Muse는 조건에 맞는 세트를 못 찾았어요. 보고서를 보니 Amazon.ca와 Walmart.ca 페이지를 열지 못했더라고요. 제가 Amazon.ca에서 직접 찾아보니 약 CA$23에 두 치수가 모두 든 세트가 있었어요. 그 뒤로는 답을 받으면 어느 페이지를 열어 봤는지 먼저 살펴요.

매뉴얼도 같은 창구에 맡기고 싶어서 `ask_muse_to_research`를 만들었어요. 번호표를 주는 방식은 같아요. researcher는 공식 문서를 찾아 출처 주소와 원문에서 옮긴 문장을 붙여요. 열지 못한 페이지나 확인이 안 된 내용도 답에 남겨요.

있을 법한 이름을 지어서 systemd의 `TimeoutStopGraceSec=` 기본값을 물어봤어요. Muse는 공식 문서 두 곳에 그 설정이 없다며 `TimeoutStopSec=`을 찾아 줬어요. 작은 개발 보드의 충전 전류를 물었을 땐 제조사 위키의 설명과 예제 코드가 서로 다르다는 걸 찾아왔어요. 어느 쪽이 맞는지는 미확인으로 남겼고요. Claude로 인용문 35개를 원문과 대조해 보니 32개가 그대로 있었어요. 세 개는 페이지를 열지 못해 확인하지 못했어요.

## 부산항에서 종이배를 띄워 봤어요

<video controls playsinline preload="metadata" poster="/assets/demos/muse-paper-boat-poster.jpg" src="/assets/demos/muse-paper-boat.mp4" style="max-width:360px;width:100%"></video>

*Muse 채팅에서 만든 영상이에요.*

영상도 맡길 만한지 보려고 먼저 Muse 채팅에서 만들어 봤어요. 새벽 부산항에서 나이 든 어부가 종이배를 접어 물에 띄우는 장면을 부탁했어요. 실사처럼 보였고, 작은 종이배는 끝까지 같은 모양이었어요. 카메라도 컷 없이 한 번에 움직였어요. 글자를 빼 달라고 했는데 배 이름이 나왔고, 안개 낀 아침빛은 짙은 노을로 바뀌었어요.

원본은 9:16 세로 영상이에요. 720×1280에 10초 길이, 약 8.5 MB였고 만드는 데 45초쯤 걸렸어요. 여기 올린 파일은 원본보다 작은 사본이에요. 주간 사용량 표시가 16%에서 19%로 올라 약 3퍼센트포인트를 썼어요. 앱에서 퍼센트를 반올림해 보여 주니 실제 차이는 2~4퍼센트포인트쯤이에요. 같은 속도로 쓴다면 일주일에 30편쯤이에요.

<video controls playsinline preload="metadata" poster="/assets/demos/muse-paper-boat-2-poster.jpg" src="/assets/demos/muse-paper-boat-2.mp4" style="max-width:360px;width:100%"></video>

*코딩 창에서 대기 목록으로 맡겨 Muse가 만든 영상이에요.*

이번에는 코딩 창에서 같은 장면의 몇 초 뒤를 부탁했어요. 집 PC의 `ask_muse_to_make_video`에 종이배가 멀어지고 어부가 등을 보인 채 바라보는 장면을 적었어요. 빼고 싶은 요소를 적는 칸에는 글자와 배 이름, 노을빛을 넣었어요. 이 도구에는 화면 비율과 길이, 영상 수(1~6편)도 적을 수 있어요.

researcher가 영상을 맡을 수 있게 Muse 채팅에 지시문을 한 번 붙여 넣었어요. Muse 안내로는 예약 작업을 한 번 승인해 두면 매번 묻지 않고 한 번에 최대 6편까지 만들 수 있어요. 채팅에서 만들 때와 같은 주간 한도를 써요. 영상은 몇 MB씩 되니 결과 글과 따로 올려요. 업로드에는 토큰이 필요하고 파일 크기와 요청당 파일 수에 한도가 있어요. 서버는 완료한 지 2주가 지난 영상 파일을 정리해요.

researcher는 접수하고 7분쯤 지나 요청을 가져갔어요. 영상을 만들고 집 PC에 올리기까지 처음부터 10분쯤 걸렸어요. 원본은 720×1280에 10초, 약 7 MB였어요. 파일 지문(SHA-256)을 맞춰 보니 영상이 깨지지 않고 그대로 왔어요. Muse는 결과 메모에 주간 사용량이 21%에서 23%로 약 2퍼센트포인트 올랐다고 적었어요. 이번엔 배 이름이 사라졌지만 분홍 노을빛은 남았어요.

급한 질문은 코딩 창에서 바로 찾아요. 기다려도 되는 일은 Muse에 보내고, 접수 번호를 받아 두면 하던 코딩을 이어 갈 수 있어요.

## 직접 해 보고 싶다면 { #try-it }

[패키지 페이지](../assets/downloads/muse-mcp-client-package.ko.md)나 [원본 .md](https://raw.githubusercontent.com/butt2rflow/butt2rflow.github.io/main/docs/assets/downloads/muse-mcp-client-package.ko.md)를 Claude Code에 주고 “이 파일대로 해 줘”라고 말하면, 처음 연결한 뒤 요청을 보내고 같은 번호로 결과가 오는지까지 확인할 수 있어요.

### 접수 번호 하나부터 읽어 봐요

아래 예제는 접수 번호로 파일을 읽는 부분만 떼어 낸 거예요. 실제 카탈로그를 붙이려면 VM에서 Muse 도구를 부를 수 있어야 해요. 서버 폴더에서 `(umask 077; set -o noclobber; openssl rand -hex 32 > .token)`으로 토큰 파일을 만들고, `queue` 폴더의 `demo.json`에 `{"status":"pending"}`을 저장해요. 아래를 `server.py`로 저장해 `python3 server.py`로 실행해요. [Python MCP SDK 문서](https://py.sdk.modelcontextprotocol.io/run/asgi/)

```python
import json
import re
from pathlib import Path
from secrets import compare_digest

import uvicorn
from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

token = Path(".token").read_bytes().strip()
if not token:
    raise SystemExit("The .token file is empty.")
mcp = MCPServer("Muse shopping example")

@mcp.tool()
def check_shopping_request(request_id: str) -> dict:
    """Read the status and result for a shopping request."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", request_id):
        raise ValueError("Invalid request ID")
    return json.loads((Path("queue") / f"{request_id}.json").read_text(encoding="utf-8"))

@mcp.custom_route("/healthz", methods=["GET"])
async def health(request):
    return JSONResponse({"status": "ok"})

async def require_token(request, call_next):
    header = request.headers.get("authorization", "").encode("latin-1")
    if request.url.path.rstrip("/") == "/mcp" and not compare_digest(header, b"Bearer " + token):
        return JSONResponse({"error": "Unauthorized"}, 401, headers={"WWW-Authenticate": "Bearer"})
    return await call_next(request)

security = TransportSecuritySettings(allowed_hosts=["127.0.0.1:*", "localhost:*", "muse.example.com"])
app = mcp.streamable_http_app(transport_security=security)
app.add_middleware(BaseHTTPMiddleware, dispatch=require_token)
uvicorn.run(app, host="127.0.0.1", port=8765)
```

제 PC에서 Python MCP SDK 2.3.0으로 시험했을 때 `/healthz`는 200, 토큰 없는 `/mcp`는 401을 보냈어요. `/mcp`는 HTTP로 MCP 메시지를 주고받는 주소(Streamable HTTP)예요. 토큰을 보내고 `check_shopping_request`에 `demo`를 넣으니 파일에 적어 둔 상태를 읽었어요.

### 코딩 창에 등록하고 결과를 기다려요

예제의 `muse.example.com`을 공개 호스트 이름으로 바꾸고 허용 목록에는 포트 없이 넣어요. 첫 확인은 공개 주소의 `/healthz`로 해요. 두 클라이언트 모두 서버와 같은 토큰을 써요. 아래 명령에서 `/path/to/private/token`은 권한을 `0600`으로 둔 토큰 파일 경로예요. 작은따옴표 안의 변수는 Claude Code가 연결할 때 읽어요. [Claude Code MCP 문서](https://code.claude.com/docs/en/mcp)

```bash
export MUSE_SHOPPING_TOKEN="$(cat /path/to/private/token)"
claude mcp add --transport http --scope user muse-shopping https://muse.example.com/mcp \
  --header 'Authorization: Bearer ${MUSE_SHOPPING_TOKEN}'
claude
```

Codex의 `config.toml`에는 아래처럼 등록하고, 토큰을 설정한 터미널에서 Codex를 실행해요. 저는 이미 실행 중인 프로세스를 쓰지 않도록 `codex --no-daemon`으로 새로 시작했어요. [Codex MCP 문서](https://developers.openai.com/codex/mcp)

```toml
[mcp_servers.muse-shopping]
url = "https://muse.example.com/mcp"
bearer_token_env_var = "MUSE_SHOPPING_TOKEN"
```

실제 Muse 서버에선 `ask_muse_to_shop`으로 조사를 맡기고, 같은 번호를 `check_shopping_request`에 넣어 진행 상황과 결과를 봐요. 저는 접수 번호를 패키지에 든 Python 스크립트 `muse_wait.py`에 넘겨 백그라운드에서 실행한 뒤 코딩을 계속해요. 스크립트는 모델 토큰을 쓰지 않고 바로 조회해요. 아직 조사 중이면 조회 간격을 2분부터 두 배씩, 최대 10분까지 늘려요. 이미 완료된 요청을 다시 조사 중이라면 `--until-changed`로 새 결과를 기다려요. 끝나면 Claude가 한 줄 요약과 전체 결과 파일의 경로를 받아요.

### 막히면 여기부터

| 증상 | 살펴볼 곳 |
| --- | --- |
| Healthy, Routes 0 또는 502 | 공개 라우트와 Service URL을 확인하고 서버가 있는 곳과 공개 주소의 `/healthz` 응답을 비교해요. 세션이 만료됐으면 새로 접속해 같은 번호를 써요. |
| 401 또는 도구 0개 | 인증 헤더와 클라이언트를 실행한 환경에 토큰이 있는지 확인해요. |
| Allow 뒤에도 카탈로그 검색 실패 | Muse 채팅의 승인 카드와 기록을 봐요. |
| 421 또는 Python 요청만 403 | 421이면 서버의 허용 호스트를, Python만 403이면 User-Agent를 확인해요. |
| ngrok 연결 실패 또는 `ERR_NGROK_3200` | 처음 연결하는 경우 Other TCP connections와 중계 서버 설정을 확인해요. 이미 쓰던 주소에 오류가 나면 VM에서 ngrok이 동작하는지 확인해요. |
| 간헐적으로 끊겼다가 다시 연결됨 | watchdog의 부팅 ID를 보고, VM이 그대로라면 시작 스크립트가 `systemd-run`으로 실행하는지 확인해요. |
| `pending` 또는 `researching`이 계속됨 | researcher가 실행됐는지, 집 PC에서 요청을 가져올 토큰이 맞는지, Muse에서 승인을 기다리는지 봐요. |
| 몇 초 만에 `done`인데 예산이 빠짐 | 후보 목록만 반환했는지, researcher가 판매처 총액과 예산까지 확인했는지 봐요. |
| 영상은 만들어졌는데 파일이 안 보임 | 결과 메모와 업로드 응답을 보고, 업로드 토큰과 파일 한도를 확인해요. 완료한 지 2주가 지난 영상은 서버에서 정리해요. |

**관련 글** [1,069쪽 책을 로컬 AI에 읽혀 Claude 토큰 아끼기](local-llm-reading.md) · [Claude는 감독, Codex는 일꾼: 사용량 아끼려고 만든 작업 브리지](ai-workbench-routing.md)

## 용어

- *MCP*: AI 프로그램이 외부 도구를 찾아 호출할 때 따르는 규약.
- *VM*: 다른 컴퓨터 위에서 독립된 컴퓨터처럼 동작하는 가상 컴퓨터.
- *터널과 라우트*: 터널은 외부 요청이 들어오는 통로, 라우트는 그 요청을 어느 서버로 보낼지 정하는 규칙.
- *토큰*: 모델의 사용량을 셀 때는 글을 쪼갠 단위, 서버에 접속할 때는 권한을 증명하는 비밀 값.
- *worker와 researcher* — 카탈로그에서 후보를 추리는 프로그램과 판매처 확인, 웹 조사, 영상 만들기를 맡는 예약 작업.
- *watchdog과 부팅 ID*: 서버와 터널의 상태를 살피는 예약 작업과 VM이 부팅될 때마다 새로 붙는 식별자.
- *큐와 접수 번호*: 처리할 요청을 담는 대기 목록과 나중에 같은 요청을 찾는 데 쓰는 번호.
