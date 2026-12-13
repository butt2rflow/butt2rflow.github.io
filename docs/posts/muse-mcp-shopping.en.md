---
title: "Saving Claude Tokens: Send Muse Shopping, Research, and Video Errands"
nav_title: "Errands with Muse"
date: 2026-11-17
tags: [muse, mcp, claude-code, codex, cloudflare, ngrok]
lang: en
description: "The queue I built to find a camera now handles research with quotes from official sources and short videos. One ticket per errand."
---

# Saving Claude Tokens: Send Muse Shopping, Research, and Video Errands

Picking a camera for my robot arm ate through a fair bit of my Claude allowance. By the time I’d looked up what it could see, who sold it in Canada, and what shipping might cost, I hadn’t changed a line of code. [Muse](https://muse.ai) is widely reported to offer about 100 million free tokens a week. In the app, all I can see is the percentage of the weekly allowance I’ve used. I wanted to spend some of that allowance finding a camera while I got on with my code. The queue I set up for that now takes web research and video requests too.

## A shopping errand needed a ticket

![The coding window sends the requirements, and Muse checks retailers and shipping before returning a comparison](../assets/diagrams/muse-errand.png)

To send errands straight from my coding window, I used MCP, a protocol that lets AI apps call outside tools. The catalog was available inside Muse’s virtual machine (VM), so I put the server there too and connected my PC through a tunnel, a passage that carries outside requests in to the server. Cloudflare called the tunnel Healthy, but requests went nowhere. I still needed a route from the public address to the server.

![A Cloudflare route sends incoming requests to the server inside the VM](../assets/diagrams/muse-routes.png)

The first catalog search needed my approval in Muse chat. I got a ticket number when I submitted the errand, then a 502 when I went to check it. Muse said the server had restarted and the connection had expired. I couldn’t confirm what caused the 502, but after reconnecting I used the same ticket and got the result.

![The same ticket retrieves the result after reconnecting](../assets/diagrams/muse-ticket.png)

The catalog was only a starting point. When I asked for a 2 m USB-C cable delivered in Canada, I got a mix of US retailers and longer cables. I set up a first pass to pick catalog candidates, then had Muse’s scheduled researcher check the specs, stock, shipping, and tax at the stores. For a 100 W cable under CA$25, only one returned option had a confirmed price with shipping, an ALOGIC cable at about CA$17. I handle ordering and payment myself.

When the VM started getting replaced frequently, the tunnel dropped with it. I moved the server and queue to a PC I already leave on at home. Now the researcher checks the home queue every ten minutes and posts its work back under the same ticket.

## From finding products to quoting manuals

I once asked Muse to find a punch set with 7 mm and 11 mm punches for a lightbox. It didn’t find a set that met the requirements. The report showed that it hadn’t been able to open the Amazon.ca and Walmart.ca pages. I searched Amazon.ca myself and found a set with both sizes for about CA$23. Now the first thing I read in a report is which pages Muse actually got to see.

I wanted the same setup for looking up manuals, so I added `ask_muse_to_research`. It hands out the same kind of ticket. The researcher looks for official sources and returns links alongside sentences quoted from the pages. It also records which pages it couldn’t open and what it couldn’t verify.

As a test, I made up a plausible systemd setting, `TimeoutStopGraceSec=`, and asked for its default. Muse checked two official sources and pointed me to `TimeoutStopSec=`. When I asked about a small development board’s charging current, it found that the manufacturer’s wiki and sample code disagreed and left the answer unverified. I had Claude check 35 quotes against their sources. It found 32 verbatim and couldn’t open the pages for the other three.

## A paper boat in Busan harbor

<video controls playsinline preload="metadata" poster="/assets/demos/muse-paper-boat-poster.jpg" src="/assets/demos/muse-paper-boat.mp4" style="max-width:360px;width:100%"></video>

*Muse made this clip in Muse chat.*

Before sending a video through the queue, I tried one in Muse chat to see what it looked like and how much of the allowance it used. I asked for Busan harbor at dawn, with an old fisherman folding a paper boat and setting it on the water. It looked photorealistic. The little boat kept its shape to the end, and the camera moved in one continuous shot. I’d asked for no text, but a boat name appeared. The hazy morning light turned into a deep sunset.

The original was a 10-second, 720×1280 portrait clip in 9:16, about 8.5 MB. It took about 45 seconds to generate. The embeds here use smaller copies. The weekly meter went from 16% to 19%, about three percentage points. With rounding, that’s somewhere around two to four points. At that rate I’d get roughly 30 clips a week.

<video controls playsinline preload="metadata" poster="/assets/demos/muse-paper-boat-2-poster.jpg" src="/assets/demos/muse-paper-boat-2.mp4" style="max-width:360px;width:100%"></video>

*Muse made this clip through the queue from a request in my coding window.*

For the next shot, I asked for the same scene a few seconds later, this time from my coding window. I sent `ask_muse_to_make_video` a scene in which the paper boat drifts away while the fisherman watches with his back to the camera. In the negative prompt I listed text, boat names, and sunset colors. The tool also takes an aspect ratio, a duration, and a count from one to six.

I set up video handling by pasting instructions into Muse chat once. According to Muse, after a one-time approval the scheduled researcher can make up to six clips per run from the same weekly allowance, without asking each time. Video files are several megabytes, so they go through a separate upload route. It requires a token and caps the size per file and the number per request. The server clears out video files two weeks after the job finishes.

The researcher picked up the request about seven minutes after I sent it. It generated the clip and uploaded it to the home PC in about ten minutes total. The original was 720×1280, ten seconds long, and about 7 MB. Its SHA-256 fingerprint matched, so the file arrived intact. In the result note, Muse reported that weekly usage had gone from 21% to 23%, about two points. The boat name was gone. The pink sunset tint was still there.

I still look up urgent questions in the coding window. Anything that can wait goes to Muse, and with a ticket number in hand I get back to the code.

## If you’d like to try it

Give Claude Code the [package page](../assets/downloads/muse-mcp-client-package.en.md) or the [raw .md](https://raw.githubusercontent.com/butt2rflow/butt2rflow.github.io/main/docs/assets/downloads/muse-mcp-client-package.en.md) and say, “Follow this file.” It takes you from the first connection to sending a request and checking that the result comes back under the same ticket.

### Try looking up one ticket

This example just reads a file by its ticket number. To add the real catalog, you’ll need to be able to call Muse’s tools inside the VM. In the server directory, create a private token file with `(umask 077; set -o noclobber; openssl rand -hex 32 > .token)` and save `{"status":"pending"}` in `demo.json` in a `queue` folder. Save the example as `server.py` and run `python3 server.py`. [Python MCP SDK docs](https://py.sdk.modelcontextprotocol.io/run/asgi/)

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

In my test with Python MCP SDK 2.3.0, `/healthz` returned 200 and `/mcp` without a token returned 401. The `/mcp` endpoint exchanges MCP messages over HTTP (Streamable HTTP). With the token, I called `check_shopping_request` with `demo` and got back the status from the file.

### Register the server and wait for a result

Replace `muse.example.com` with your public hostname and leave the port off in the allowed list. First, check `/healthz` at the public address. Both clients use the same token as the server. In the command below, `/path/to/private/token` is the file containing that token, with permissions set to `0600`. Claude Code reads the variable inside the single quotes when it connects. [Claude Code MCP docs](https://code.claude.com/docs/en/mcp)

```bash
export MUSE_SHOPPING_TOKEN="$(cat /path/to/private/token)"
claude mcp add --transport http --scope user muse-shopping https://muse.example.com/mcp \
  --header 'Authorization: Bearer ${MUSE_SHOPPING_TOKEN}'
claude
```

For Codex, add the entry below to `config.toml` and launch Codex from the terminal where you exported the token. I used `codex --no-daemon` to start fresh instead of reusing a process that was already up. [Codex MCP docs](https://developers.openai.com/codex/mcp)

```toml
[mcp_servers.muse-shopping]
url = "https://muse.example.com/mcp"
bearer_token_env_var = "MUSE_SHOPPING_TOKEN"
```

On the real Muse server, send the errand with `ask_muse_to_shop` and give the same ticket to `check_shopping_request` to see the status and result. I pass the ticket to the package’s Python script, `muse_wait.py`, let it run in the background, and get on with my code. It checks right away without using model tokens. While the job is still underway, it waits two minutes, then doubles the interval up to ten minutes. If Muse is redoing a finished request, `--until-changed` waits for the new result. When it finishes, Claude gets a one-line summary and the path to the full result.

### Where to look when it gets stuck

| Symptom | What to check |
| --- | --- |
| Healthy, Routes 0, or 502 | Check the public route and Service URL. Compare `/healthz` where the server runs with the public endpoint. If the session has expired, reconnect and use the same ticket. |
| 401 or zero tools | Check the authorization header and whether the client was launched with the token in its environment. |
| Catalog search fails after Allow | Check the approval card and its record in Muse chat. |
| 421, or 403 only for Python requests | For 421, check the server’s allowed hosts. If only Python gets 403, check its User-Agent. |
| ngrok won’t connect or shows `ERR_NGROK_3200` | For a new connection, check Other TCP connections and the proxy settings. If an address that used to work fails, check whether ngrok is running on the VM. |
| The connection drops and comes back | Check the watchdog’s boot ID. If the VM is the same, check that the start script launches the programs with `systemd-run`. |
| Stuck at `pending` or `researching` | Check that the researcher ran, that it has the right token to pull from the home PC, and whether an approval is waiting in Muse. |
| `done` in seconds, with the budget ignored | Check whether the server returned only catalog candidates and whether the researcher checked retailer totals against the budget. |
| A clip was made but the file is missing | Check the result note, the upload response, the upload token, and the file limits. The server clears files two weeks after completion. |

**Related** [Saving Claude Tokens by Having Local AI Read a 1,069-Page Book](local-llm-reading.md) · [Claude Directs, Codex Does the Work: A Bridge to Save Claude Usage](ai-workbench-routing.md)

## Glossary

- *MCP*: A protocol AI apps use to discover and call outside tools.
- *VM*: A virtual computer that acts like a separate machine inside another computer.
- *Tunnel and route*: A tunnel carries outside requests in. A route tells it which server gets the requests.
- *Token*: A unit of text when counting model usage, or a secret value that proves you have access to a server.
- *Worker and researcher*: The program that picks catalog candidates and the scheduled task that handles retailer checks, web research, and video generation.
- *Watchdog and boot ID*: The scheduled task that checks the server and tunnel, and the identifier assigned each time the VM boots.
- *Queue and ticket*: The list of requests waiting to be handled and the number used to look up a specific request later.
