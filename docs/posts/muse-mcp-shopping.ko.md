---
title: "Claude 토큰으로 쇼핑하지 마세요: 공짜 토큰 많은 Muse에게 심부름 보내기"
nav_title: "Muse 쇼핑 심부름"
date: 2026-11-17
tags: [muse, mcp, claude-code, codex, cloudflare, ngrok]
lang: ko
description: "카메라 조사 한 건을 Muse에게 맡기려다 한밤중까지 터널을 붙들었어요. 새로 접속해도 통했던 번호표 덕에 이제는 코딩을 계속하며 물건과 매뉴얼을 찾아요."
---

# Claude 토큰으로 쇼핑하지 마세요: 공짜 토큰 많은 Muse에게 심부름 보내기

로봇 팔에 달 카메라 하나 고르는 데 Claude 토큰이 꽤 나갔어요. 화면에 어디까지 잡히는지, 어느 가게에서 파는지, 배송비는 얼마인지 묻다 보니 코드는 한 줄도 못 고쳤어요. [Muse](https://muse.ai)는 무료로 일주일에 1억 토큰쯤 쓸 수 있다고 알려져 있고, 대부분은 그걸로 충분하다고들 해요. 거기에 조건만 적어 보내고 저는 하던 코딩을 계속하기로 했어요.

직접 해 보고 싶은 분께는 처음 연결부터 전체 점검까지 그대로 따라 할 수 있는 [Muse 쇼핑 MCP 패키지](../assets/downloads/muse-mcp-client-package.ko.md)도 함께 드려요.

## 코딩 창에 쇼핑 창구를 열었어요

코딩 창에서 바로 쪽지를 보내려면 Muse의 도구를 부를 방법이 필요했어요. **MCP**는 AI 프로그램이 외부 도구를 찾아서 쓰게 해 주는 약속이에요. 상품 목록인 카탈로그는 Muse 안에서만 볼 수 있어서, 쪽지를 받는 Python 서버와 처리 프로그램은 Muse의 가상 컴퓨터(VM)에 뒀어요. 제 PC의 Claude Code와 Codex에서 그 서버까지 요청을 전해 줄 통로가 터널이에요.

임시 주소를 주는 Quick Tunnel도 ngrok도 처음엔 연결되지 않았어요. 이름 있는 Cloudflare 터널로 바꿨더니 이번엔 VM이 접속할 주소를 찾지 못했어요. 이름을 주소로 바꿔 주는 DNS를 고치고도 바깥 연결이 막혀서, 결국 `socat`으로 요청을 중계 서버에 넘긴 뒤에야 터널이 열렸어요.

Cloudflare 화면에 **Healthy**가 뜨길래 다 된 줄 알았어요. 그런데 옆에 **Routes 0**이 붙어 있었어요. 공개 주소로 들어온 요청을 어디로 보낼지 정하는 규칙, 라우트를 아직 안 만든 거예요. **Published application** 라우트를 추가하고 **Service URL**을 `http://localhost:8765`로 고쳤어요. 제 PC에서 Cloudflare까지는 HTTPS로 연결하고, 터널에서 VM 안의 서버로는 HTTP를 써요. Path를 비워 두니 도구를 부르는 `/mcp`와 서버 응답을 확인하는 `/healthz`에 모두 닿았어요. [Cloudflare 공개 라우트 문서](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/routing-to-tunnel/)

![Healthy여도 라우트가 없으면 요청이 막히고, 라우트를 추가하면 VM 안 HTTP 서버에 도착하는 모습](../assets/diagrams/muse-routes.png)

나중에 다른 Muse 계정에서는 ngrok도 연결됐어요. **Permissions → Direct network protocols**에서 **Other TCP connections**를 켜고 중계 서버를 거치지 않으니 무료 고정 주소가 생겼어요.

둘 다 써 보니 고르는 기준은 간단했어요. **내 도메인이 있으면 이름 있는 Cloudflare 터널, 없으면 ngrok의 무료 고정 주소**예요. Cloudflare 쪽은 주소가 내 도메인이라 나중에 서버를 다른 컴퓨터로 옮겨도 라우트만 바꾸면 돼서, 오래 쓰기에 더 안정적이에요. 도메인 없이 바로 열 수 있는 Quick Tunnel은 켤 때마다 주소가 바뀌니, 코딩 창에 등록해 두고 쓰기에는 맞지 않아요. 다만 VM이 바뀔 때 잠깐 끊기는 건 어느 터널이든 같았어요.

![Muse 설정의 Direct network protocols 화면. SSH, 메일, 데이터베이스, FTP 같은 직접 연결 항목은 모두 꺼져 있고 Other TCP connections만 켜져 있다](../assets/diagrams/muse-other-tcp.png){ width="420" }

*다른 항목은 꺼 두고 Other TCP connections만 켰어요. 켜 두면 Muse가 연결할 때마다 허락을 물어요. 같은 화면에서 Reset approvals to defaults를 누르면 다시 꺼질 수 있어요. (Muse 앱 화면 캡처)*

이제 들어갈 차례인데 Codex 설정부터 틀렸어요. 토큰은 서버에 접속할 때 내는 비밀 값이에요. 프로그램은 시작할 때 환경변수의 이름을 보고 값을 찾는데, 저는 그 이름을 적는 칸에 토큰을 그대로 넣었어요. 사물함 명찰에 비밀번호를 적은 셈이었죠.

![설정에 적는 환경변수 이름과 실행할 때 전달하는 토큰 값의 차이](../assets/diagrams/muse-name-tag.png)

첫 카탈로그 검색을 보냈을 때는 코딩 창을 보고 기다렸는데, 허락을 묻는 카드는 **Muse 채팅**에 떠 있었어요. **Allow**를 눌렀더니 오류가 나고 기록에는 **Deny**가 남았어요. 서버를 다시 띄운 뒤에야 검색됐어요. 이 카드로 허락하는 건 상품 목록을 읽는 일이에요. 구매 요청은 사람이 Muse 채팅에서 따로 봐요.

![카탈로그 읽기 허락과 사람이 따로 검토하는 구매 요청](../assets/diagrams/muse-permission.png)

조사를 맡기니 `pending`(대기 중)과 함께 접수 번호가 왔어요. 밤늦게 그 번호로 조회했더니 502 오류가 떴어요. Muse는 서버가 재시작되면서 기존 MCP 세션, 그러니까 서버와 이어서 대화하던 연결이 만료됐다고 했어요. 재시작이 502의 원인이었는지는 확인하지 못했어요. 새로 접속해 같은 접수 번호를 넣으니 이번에는 `done`(완료)과 결과가 나왔어요.

![조사를 맡기고 받은 접수증으로, 한밤중 502로 세션이 끊긴 뒤에도 새로 접속해 done 결과를 찾는 흐름](../assets/diagrams/muse-ticket.png)

## 카탈로그 다음엔 판매처를 봐요

다른 계정에서 비슷한 서버를 시험했더니 몇 초 만에 `done`이 떴어요. 열어 보니 캐나다에서 받을 물건인데 미국 판매처와 미국 달러 가격이 나왔어요. 2 m 케이블을 찾는 목록엔 3 m짜리가 들어 있었고요. 카탈로그에서 물건을 찾자마자 조사를 끝냈으니, 실제로 살 수 있는 후보를 가릴 단계가 필요했어요.

그래서 후보를 찾는 프로그램(worker)이 물건 종류와 사양, 받을 지역과 통화, 예산을 읽고 카탈로그를 검색하게 했어요. 엉뚱한 물건을 빼고 괜찮은 후보의 상세 정보를 남기면 상태는 `researching`(조사 중)으로 바뀌어요. 이어서 10분마다 실행되는 Muse의 조사 작업(researcher)이 캐나다 판매처의 상품 페이지를 열어 사양, 판매자, 재고, 배송비와 세금을 더한 총액을 확인해요. 그 조사가 끝나야 `done`이에요. 조건에 맞는 물건을 찾지 못했거나 두 시간이 지나면 `failed`로 마쳐요.

![코딩하다 조건 쪽지를 보내면 Muse가 카탈로그, 판매처, 배송비를 살펴 비교 보고서를 보내고, 결제는 내가 직접 하는 흐름](../assets/diagrams/muse-errand.png)

“캐나다에서 받을 2 m USB-C 케이블. 100 W, CA$25 미만.” 이렇게 보내 봤어요. 2분쯤 지나 `researching`이 떴고, 접수하고 20분쯤 지나 결과를 받았어요.

![Muse의 중간 보고. 시험 요청을 MCP로 접수했고 pending에서 researching으로 넘어가 researcher가 판매처와 총액을 확인하는 중이며, 공개 주소의 /healthz는 200, 토큰 없는 /mcp는 401이라고 적혀 있다](../assets/diagrams/muse-test-progress.png){ width="360" }

*worker가 넘긴 후보를 researcher가 살펴보는 동안 Muse가 보낸 중간 보고예요. (Muse 앱 화면 캡처)*

그사이 첫 카탈로그 검색은 2분 만에 시간 초과로 끝났어요. researcher가 검색을 다시 해 조사를 마쳤고, Muse는 worker가 1분만 기다렸다가 한 번 다시 시도하도록 바꿨어요. 서버와 터널은 별도 예약 작업(watchdog)에 맡겨 뒀어요.

![Muse의 보고 일부. 시험 중 worker의 첫 카탈로그 검색이 120초 만에 시간 초과됐지만 researcher가 다시 검색해 끝냈고, worker를 60초·재시도 1번으로 고쳤다는 설명 아래에 10분마다 실행되는 researcher와 watchdog 예약 작업 카드 두 개가 있다](../assets/diagrams/muse-scheduled-tasks.png){ width="360" }

*researcher는 조사를 마무리하고, watchdog은 서버와 터널을 살펴요. 예약 작업 카드 위에 시간 초과 기록이 보여요. (Muse 앱 화면 캡처)*

후보 여덟 개 중 배송비까지 확인된 건 약 CA$17에 살 수 있는 ALOGIC 2 m 케이블 하나였어요. 카탈로그에서 더 싸 보인 가격은 1 m짜리의 가격이었고요. 나머지 후보의 배송비는 `unverified`(미확인)에 적혀 있었는데, 약 CA$28짜리도 조건에 맞는다고 나왔어요. 다른 계정에선 예산을 넘긴 후보가 아예 1등이어서 Muse에 고쳐 달라고 했어요. 같은 요청을 다시 조회하니 그 후보에는 탈락 표시가 붙었어요.

## 서버가 있던 VM이 바뀌었어요

한동안 잘 쓰던 ngrok 주소를 열었더니 `ERR_NGROK_3200`이 떴어요. 주소에 응답하던 ngrok이 꺼져 있었어요. Muse의 VM이 교체되면서 홈 폴더는 남았지만, 시스템 설정이 든 `/etc`는 비고 부팅할 때 서버와 터널을 띄울 설정도 사라졌어요. Muse가 홈 폴더에 남은 `~/start-all.sh`를 실행하자 같은 주소로 다시 연결됐어요. [ngrok 오류 문서](https://ngrok.com/docs/errors/err_ngrok_3200)

그때 watchdog은 성공했다고 보고했어요. 그런데 기록을 보니 실행한 명령이 하나도 없었어요. Muse는 VM이 교체된 직후라 명령을 받아 줄 서비스가 아직 준비되지 않았던 것 같다고 했어요. 그 뒤로는 명령이 실패하거나 출력이 없으면 실패로 남기고, 부팅할 때마다 붙는 부팅 ID도 기록하게 했어요. 새 VM의 부팅 시각이 더 이를 때도 있어서 가동 시간만 봐서는 교체를 놓칠 수 있거든요. ID를 세어 보니 ngrok 쪽 VM이 하루에 서른 번 가까이 바뀐 적이 있었고, 같은 날 Cloudflare 쪽에서도 여러 번 바뀌었어요.

ngrok 쪽에서 서버와 터널을 다시 띄우는 데는 1분도 안 걸렸어요. 하지만 10분마다 확인하던 때는 끊긴 시간이 평균 8분쯤 됐어요. watchdog 간격을 5분으로 줄였어요.

VM은 그대로인데 프로그램만 꺼지는 일도 있었어요. Cloudflare 쪽에 `nohup`으로 띄운 서버와 터널은 Muse가 작업을 정리할 때 함께 꺼졌어요. `setsid`로 실행 세션을 나눠도 두 프로그램이 같은 작업의 cgroup(시스템이 프로세스를 묶는 단위)에 남아 있다가 함께 종료되는 듯했어요. 그래서 시작 스크립트가 `systemd-run --collect`로 두 프로그램을 작업 바깥의 시스템 서비스 그룹(`system.slice`)에 띄우게 했어요.

## 접수 창구를 집으로 옮겼어요

몇 시간씩 켜져 있던 VM이 15~25분 만에 바뀌기 시작하니 심부름을 보낼 때마다 연결부터 살피게 되더라고요. 마침 집에 늘 켜 두는 PC가 있어서 요청을 받는 MCP 서버와 대기 목록(큐)을 거기로 옮겼어요. 이제 researcher가 10분마다 집 PC에서 요청을 가져가 조사한 뒤 결과를 올려요. 그때 Muse에 저장해 둔 메모도 복사해 둬요. `search_memory`는 이 복사본을 읽어서 채팅에 방금 써 둔 내용은 보이기까지 10분쯤 걸릴 수 있어요.

카탈로그는 여전히 VM에서만 열려요. 집 PC는 예비 주소로 VM에 먼저 물어보고, 10초 안에 답이 없으면 검색도 대기 목록에 넣고 접수 번호를 줘요. 집 PC에 없는 예전 번호의 결과도 VM에서 찾아요. 요청을 보내는 쪽과 researcher가 쓰는 토큰은 따로 만들었고, researcher 토큰은 보안 입력란으로만 건넸어요.

이사는 Cloudflare에서 공개 주소의 라우트를 VM 터널에서 집 터널로 옮기는 걸로 끝났어요. 되돌릴 때는 같은 라우트를 VM 터널에 다시 붙이면 돼요. 옮긴 뒤엔 새 예비 주소를 VM 서버의 접속 허용 목록에 넣어 421을 해결했어요. Python이 기본으로 보내는 User-Agent(어떤 프로그램이 보낸 요청인지 나타내는 값)가 403에 막혀 researcher 전용 값을 넣었고, 4 MiB 업로드 한도를 넘긴 메모리 복사본에서는 쇼핑과 무관한 큰 파일을 뺐어요.

ngrok을 쓰는 다른 계정은 별도 서버를 빌리지 않고 VM에 뒀어요. VM이 한 번 교체됐을 때 감지까지 합치면 6분쯤 걸렸고 실제 연결이 끊긴 시간은 1분 안팎이었어요. 두 Muse 서버에서 쓸 수 있는 도구 수와 요청을 받는 형식도 조금씩 달랐어요. 그래서 예산과 통화는 본문에도 쓰고, 앞선 요청을 바꿀 때는 옛 접수 번호를 넣은 두 가지 표현(`supersedes request <ID>`, `replaces earlier request <ID>`)을 함께 쓰게 했어요.

집으로 옮긴 창구에 “라즈베리 파이 5 8 GB, 예산 CA$200”을 보내 봤어요. 집 PC가 받은 요청을 researcher가 가져갔고, 잠시 뒤 같은 접수 번호로 답이 왔어요. 예산 안에서 찾은 판매처는 없었고, 조사에서 가장 싼 곳도 CA$250쯤이었어요.

## 찾는 데까지만 맡겨요

이제 카메라 말고도 매뉴얼이나 로봇 손 키트의 구성품을 물어봐요. 쪽지엔 “찾기만 해 줘. 사지는 마”라고 적고, 서버에 `intent` 항목이 있으면 `find`를 넣어요. 주문과 결제는 제가 해요.

라이트박스에 7 mm와 11 mm 구멍을 내려던 날엔 망치로 쳐서 쓰는 원형 펀치 세트를 부탁했어요. Muse는 캐나다 판매처를 찾아보고 CA$50 안에 딱 7 mm가 든 세트는 없다며 인치 규격을 권했어요. 그런데 Amazon.ca는 403으로 페이지를 내주지 않았고 Walmart.ca는 봇으로 보고 막았더라고요. 제가 Amazon.ca에서 직접 검색하니 두 치수가 다 들어 있는 13개짜리 미터 규격 세트가 약 CA$23에 있었어요.

찾은 세트를 Muse 채팅에 남겼더니 코딩 창의 Claude가 나중에 `search_memory`로 그 세트를 찾아냈어요. 폰으로 Muse에게 코딩 창에서 보낸 요청이 기억나느냐고 물었을 때도 Claude Code로 보낸 카메라 관련 요청을 하나씩 짚어 주더라고요.

![Muse 앱 화면. 위에서 Jollybot이 헤드폰을 쓰고 노트북을 두드리며 Muse is working이라고 표시되고, 아래 대화에서 Muse가 오늘 밤 Claude Code가 큐로 보낸 요청들이 브리지로 잘 들어오고 있다고 답한다](../assets/diagrams/muse-chat.png){ width="360" }

*Muse가 일하는 동안 캐릭터 Jollybot은 노트북을 두드려요. 아래 채팅에선 Claude Code가 보낸 요청이 들어왔다고 답했어요. (Muse 앱 화면 캡처. Muse와 Jollybot은 Meta의 서비스와 캐릭터예요.)*

그 뒤로는 결과를 받으면 미확인 항목부터 읽어요. 들어가지 못한 가게의 가격과 재고는 미확인으로 남겨요. Windows 11에서도 접수와 조회는 됐고, Muse가 열지 못한 Amazon.ca 상품 페이지는 Claude의 Chrome 확장에서 가격과 재고를 볼 수 있었어요. 그래서 그쪽은 확장으로 보고, Best Buy.ca 같은 다른 캐나다 판매처는 Muse에 맡겨요.

## 궁금한 것도 물어봐요

매뉴얼을 찾을 때도 쇼핑 도구를 쓰다 보니 쪽지가 매번 예산과 판매처 칸을 거쳤어요. 그래서 집 PC 서버에 웹 조사용 도구를 하나 더 만들었어요. 접수 번호와 대기 목록은 그대로 쓰고, researcher는 판매처 대신 공식 문서를 찾아가요. 답에는 출처 주소와 그 페이지에서 그대로 옮긴 문장을 붙이고, 확인하지 못한 것과 열지 못한 페이지도 따로 적게 했어요.

진짜 궁금한 걸 맡기기 전에 시험부터 봤어요. 그중 하나는 세상에 없는 설정의 기본값을 묻는 문제였어요. 리눅스의 systemd에 있을 법한 이름으로 `TimeoutStopGraceSec=`을 지어냈죠. Muse는 공식 문서 두 곳에 그런 설정이 없다며 `TimeoutStopSec=`을 찾는 것 같다고 답했어요. Amazon.ca의 카메라 가격을 물었을 땐 페이지를 열지 못해 가격을 모른다고 했고요. 펀치를 찾던 날 듣고 싶었던 대답이에요.

작은 개발 보드의 충전 전류를 물었더니 제조사 위키의 설명과 예제 코드가 서로 다르다는 것까지 찾아 왔어요. 어느 쪽이 맞는지는 문서만으로 정할 수 없다고 `unverified`에 남겼어요.

Claude에게 인용문 서른다섯 개를 원문과 대조하게 했더니 서른두 개가 그대로 있었어요. 나머지 세 개는 Claude가 원문 페이지를 읽지 못해 확인하지 못했어요. 자동으로 읽는 걸 막는 사이트 앞에서는 Muse나 Claude나 마찬가지예요. 꼭 필요한 페이지라면 Chrome 확장으로 열어 봐요.

researcher가 10분마다 들르니 급한 질문은 코딩 창에서 바로 찾아요. 기다려도 되는 조사는 번호표를 받아 두고 하던 코딩을 계속해요.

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

**관련 글** [1,069쪽 책을 로컬 AI에 맡기기](local-llm-reading.md) · [Claude는 감독, Codex는 일꾼: 사용량 아끼려고 만든 작업 브리지](ai-workbench-routing.md)

## 용어

- *MCP*: AI 프로그램이 외부 도구를 찾아 호출할 때 따르는 규약.
- *VM*: 다른 컴퓨터 위에서 독립된 컴퓨터처럼 동작하는 가상 컴퓨터.
- *터널과 라우트*: 터널은 외부 요청이 들어오는 통로, 라우트는 그 요청을 어느 서버로 보낼지 정하는 규칙.
- *토큰*: 모델의 사용량을 셀 때는 글을 쪼갠 단위, 서버에 접속할 때는 권한을 증명하는 비밀 값.
- *worker와 researcher*: 카탈로그에서 후보를 추리는 프로그램과 판매처에서 조건을 확인하는 예약 작업.
- *watchdog과 부팅 ID*: 서버와 터널의 상태를 살피는 예약 작업과 VM이 부팅될 때마다 새로 붙는 식별자.
- *큐와 접수 번호*: 처리할 요청을 담는 대기 목록과 나중에 같은 요청을 찾는 데 쓰는 번호.
