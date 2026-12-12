---
title: "Don’t Spend Claude Tokens on Shopping: Send Muse and Use Its Free Allowance"
nav_title: "Shopping with Muse"
date: 2026-11-17
tags: [muse, mcp, claude-code, codex, cloudflare, ngrok]
lang: en
description: "I sent Muse to look for a camera and spent the night getting a tunnel to work. The same ticket survived a reconnect. Now I can send off a product or manual lookup and get back to my code."
---

# Don’t Spend Claude Tokens on Shopping: Send Muse and Use Its Free Allowance

Picking one camera for a robot arm ate through a fair bit of my Claude allowance. By the time I’d looked up what the camera could see, who sold it, and what shipping would cost, I hadn’t changed a line of code. [Muse](https://muse.ai) is said to give you about 100 million free tokens a week, and most people say that’s plenty. I wanted to send it the specs and get on with my code.

If you want to try it yourself, I’m sharing a [Muse Shopping MCP package](../assets/downloads/muse-mcp-client-package.en.md) you can follow from the first connection through the full set of checks.

## A shopping counter in my coding window

To send a note straight from my coding window, I needed a way to call Muse’s tools. **MCP** is a common set of rules that lets AI apps find and use outside tools. Only Muse could reach the product catalog, so I put the Python server that takes the notes and the program that processes them on Muse’s virtual machine (VM). A tunnel carries requests from Claude Code and Codex on my PC to that server.

I tried Quick Tunnel, which gives you a temporary address, and then ngrok. Neither connected at first. I switched to a named Cloudflare tunnel, and the VM couldn’t find the addresses it needed. I fixed DNS, which looks up addresses by name, and still couldn’t connect out. The tunnel finally opened when I used `socat` to pass the connection through the VM’s outbound proxy.

Cloudflare said **Healthy**, and I thought I was done. Then I saw **Routes 0** beside it. I still needed a route telling Cloudflare where to send requests to the public address. I added a **Published application** route and changed its **Service URL** to `http://localhost:8765`. My PC connects to Cloudflare over HTTPS, and the tunnel reaches the server inside the VM over HTTP. Leaving Path blank let requests reach both `/mcp` for tool calls and `/healthz` to see if the server was responding. [Cloudflare’s published application docs](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/routing-to-tunnel/)

![A healthy tunnel with zero routes has nowhere to send requests until a route points to the VM’s HTTP server](../assets/diagrams_en/muse-routes.png)

I got ngrok working later on a second Muse account. I turned on **Other TCP connections** under **Permissions → Direct network protocols**, skipped the proxy, and got a free static address.

Having used both, I find the choice simple. **If you have your own domain, use a named Cloudflare tunnel. If you don’t, use ngrok’s free static address.** With Cloudflare the address is on your own domain, so you can move the server to another computer later and only change the route. That makes it the steadier choice for the long run. Quick Tunnel needs no domain, but its address changes every time you start it, so it’s a poor fit for something you register in your coding window. Either way, the connection still drops for a moment when the VM is replaced.

![Muse settings, Direct network protocols: SSH, email, database, FTP and the other direct connections are all off, and only Other TCP connections is on](../assets/diagrams/muse-other-tcp.png){ width="420" }

*I left the other options off. With Other TCP connections on, Muse asks permission for each connection. Reset approvals to defaults on the same screen can switch it back off. (Screenshot of the Muse app.)*

Then I tripped over my Codex settings. The token is the secret value I send to get into the server. When Codex starts, it looks up the value by the name of its environment variable. I pasted the token itself into the field for the name. I’d written my locker password on the name tag.

![The config holds the environment variable name and the launched process receives the token value](../assets/diagrams_en/muse-name-tag.png)

On the first catalog search, I waited in my coding window while the approval card sat in **Muse chat**. I clicked **Allow**, got an error, and found **Deny** in the record. The search worked after I restarted the server. The card lets Muse read the catalog. A person reviews any purchase request separately in Muse chat.

![Catalog permission allows reading, while a person reviews purchase requests separately](../assets/diagrams_en/muse-permission.png)

I sent a research request and got a ticket marked `pending`. When I looked it up late that night, I got a 502. Muse told me the server had restarted and the old MCP session, where the client and server had been talking, had expired. I couldn’t establish whether the restart caused the 502. I reconnected and tried the same ticket. This time it came back `done`, with the result.

![The receipt from a pending request still finds the done result after a late-night 502 and a fresh connection](../assets/diagrams_en/muse-ticket.png)

## From the catalog to the shops

A similar server on the second account said `done` in seconds. I opened the result and saw US sellers quoting US dollars for an item I needed delivered to Canada. A 3 m cable had made the list for a 2 m request. The search had ended at the catalog. I needed a separate step to see which items I could actually buy.

I set up a program, the worker, to read the item type, specs, destination, currency, and budget, then search the catalog. Once it drops unrelated items and saves details for the best candidates, the request moves to `researching`. Every ten minutes, Muse’s scheduled researcher opens Canadian retailers’ product pages and checks the specs, seller, stock, and total with shipping and tax. The request moves to `done` when that work is finished. If nothing fits or two hours pass, it ends as `failed`.

![Send a note of criteria while coding; Muse checks the catalog, sellers and shipping and returns a report, and I sign off on any purchase](../assets/diagrams_en/muse-errand.png)

I sent a test request for a 2 m, 100 W USB-C cable delivered to Canada for under CA$25. It showed `researching` about two minutes later, and I got a result about twenty minutes after I sent it.

![Muse’s progress note: the test request went in over MCP, moved from pending to researching, and the researcher is verifying sellers and totals; the public /healthz returns 200 and /mcp without a token returns 401](../assets/diagrams/muse-test-progress.png){ width="360" }

*Muse’s progress note while the researcher checked sellers after the worker handed off its candidates. (Screenshot of the Muse app.)*

The first catalog search had timed out after two minutes. The researcher ran it again and finished the job, and Muse changed the worker to give it a minute and retry once. I’d put a separate scheduled task, the watchdog, in charge of the server and tunnel.

![Part of Muse’s report: during the test the worker’s first catalog search timed out at 120 seconds, the researcher re-ran it, and the worker now fails fast at 60 seconds with one retry; below are two scheduled-task cards, the researcher and the watchdog, each every 10 minutes](../assets/diagrams/muse-scheduled-tasks.png){ width="360" }

*The researcher finishes the job, and the watchdog looks after the server and tunnel. The timeout is in the note above their cards. (Screenshot of the Muse app.)*

Eight candidates came back. The only one with shipping checked was an ALOGIC 2 m cable at about CA$17 delivered. The cheaper price in the catalog was for the 1 m version. Shipping for the other candidates was listed under `unverified`, and a cable at about CA$28 still showed up as a match. On the second account, an over-budget option even came in first. I asked Muse to fix it, and when I looked up the same request again, that option was marked as outside the criteria.

## The server’s VM got replaced

I opened the ngrok address I’d been using and got `ERR_NGROK_3200`. The ngrok process serving the address had stopped. When Muse replaced the VM, the home folder survived, but `/etc`, where the system settings live, was empty. The settings that started the server and tunnel at boot were gone. Muse ran `~/start-all.sh` from the home folder, and I could connect at the same address again. [ngrok error reference](https://ngrok.com/docs/errors/err_ngrok_3200)

The watchdog had reported success, even though its log showed it hadn’t run a single command. Muse thought the service that accepts commands inside the VM might still have been starting after the swap. From then on, a failed command or missing output counted as a failure, and the watchdog logged the ID assigned at each boot. The replacement VM can have an earlier boot time, so uptime alone can miss a swap. Counting boot IDs showed nearly thirty swaps on the ngrok side in one day, with several on the Cloudflare side that same day.

On the ngrok side, bringing the server and tunnel back took less than a minute. With the watchdog checking every ten minutes, though, outages averaged about eight minutes. I cut the check interval to five minutes.

Sometimes the VM stayed up and the programs stopped anyway. On the Cloudflare side, the server and tunnel I’d started with `nohup` went down together when Muse cleaned up the job. I tried giving them a separate session with `setsid`, but they still appeared to be in the same cgroup, the system’s way of grouping processes, and to stop during cleanup. I changed the start script to use `systemd-run --collect` to launch them outside the job in the system service group, `system.slice`.

## I moved the counter home

The VM used to stay up for hours. Once it started getting replaced after 15 to 25 minutes, I found myself checking the connection before I could send an errand. I had a PC that stays on at home, so I moved the MCP server and its queue there. Now the researcher pulls requests from the home PC every ten minutes and posts the results back. It also uploads a copy of the notes saved in Muse. The `search_memory` tool reads that copy, so a new note in chat can take about ten minutes to show up.

The catalog still opens only inside the VM. The home PC asks the VM first at its backup address. If nothing comes back within ten seconds, it queues the search and issues a ticket. It also asks the VM for results under older tickets the home PC doesn’t have. The clients that submit requests and the researcher have separate tokens. I passed the researcher’s token through secure input only.

I made the switch in Cloudflare by moving the public address’s route from the VM tunnel to the home tunnel. To switch back, I can move that same route to the VM tunnel again. After the move, I added the new backup hostname to the VM server’s allowed list to clear a 421. Python’s default User-Agent, the value that identifies the program making the request, got a 403, so I gave the researcher its own. The memory copy hit the 4 MiB upload limit, so I left out large files unrelated to shopping.

I kept the second account, the one using ngrok, on its VM without renting another server. On one VM swap, the connection was down for about a minute, and the whole episode took about six minutes including detection. The two Muse servers also offered different numbers of tools and accepted requests in slightly different formats. I started putting the amount and currency in the request text too, and when replacing an earlier request, I used both phrases with the old ticket number: `supersedes request <ID>` and `replaces earlier request <ID>`.

I sent the home PC a request for a Raspberry Pi 5 with 8 GB of RAM and a CA$200 budget. The researcher picked it up, and a reply came back under the same ticket. Muse found no seller within budget. The cheapest it found was around CA$250.

## I ask Muse to look, and I decide what to buy

I ask Muse about manuals and what comes in a robot-hand kit now, too. I write “Find it. Don’t buy it” in the note and set `intent` to `find` if that field is available. I handle any orders and payments myself.

I once needed 7 mm and 11 mm holes in a light box and asked for a set of round punches I could strike with a hammer. Muse looked at Canadian retailers and suggested an imperial set, saying it couldn’t find an exact 7 mm punch within my CA$50 budget. Amazon.ca had returned a 403, though, and Walmart.ca had blocked it as a bot. When I searched Amazon.ca myself, I found a 13-piece metric set with both sizes for about CA$23.

I left the set in Muse chat, and Claude later found it with `search_memory` from my coding window. I also asked Muse on my phone if it remembered what I’d sent from the coding window. It went through the camera-related requests I’d sent from Claude Code.

![The Muse app: Jollybot in headphones types on a laptop under "Muse is working", and in the chat Muse says the requests Claude Code queued tonight are coming in through the bridge](../assets/diagrams/muse-chat.png){ width="360" }

*Jollybot taps away at a laptop while Muse works. In the chat below, Muse confirms that the requests from Claude Code made it through (Korean). Screenshot of the Muse app. Muse and Jollybot are Meta’s service and character.*

I read the unverified items first now. The price and stock at any shop Muse couldn’t open stay unverified. Submitting and looking up requests worked on Windows 11 too, and Claude’s Chrome extension could see the price and stock on an Amazon.ca product page Muse couldn’t open. I use the extension there and leave other Canadian retailers, such as Best Buy.ca, to Muse.

## I ask it questions now, too

Even when I was only after a manual, the shopping tool ran my note through budget and seller fields. So I added a second tool to the home PC’s server, just for web research. It uses the same tickets and the same queue, but the researcher goes to official documentation instead of stores. Each answer comes with source addresses and sentences copied straight from those pages. Anything it couldn’t confirm, and any page it couldn’t open, goes in its own list.

Before trusting it with real questions, I gave it a test. One question asked for the default value of a setting that doesn’t exist. I made up `TimeoutStopGraceSec=`, a name that sounds like it belongs in Linux’s systemd. Muse said two official references had no such setting and that I probably meant `TimeoutStopSec=`. When I asked for a camera’s price on Amazon.ca, it said it couldn’t open the page and didn’t know the price. That was the answer I’d wanted the day I was looking for punches.

I also asked about the charging current on a small development board. Muse noticed that the explanation on the maker’s wiki and the sample code on the same wiki disagreed. It left a note under `unverified` saying the documents alone couldn’t settle which was right.

I had Claude check thirty-five quotes against their sources, and thirty-two were there word for word. It couldn’t confirm the other three because it couldn’t read the source pages. Sites that block automated reading stop Claude just as they stop Muse. If I really need one of those pages, I open it through the Chrome extension.

The researcher only comes by every ten minutes, so I look up anything urgent right in the coding window. If a question can wait, I take a ticket and get back to my code.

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

**Related** [Reading a 1,069-page book with local AI](local-llm-reading.md) · [Claude Directs, Codex Does the Work: A Bridge to Save Claude Usage](ai-workbench-routing.md)

## Glossary

- *MCP*: A protocol AI apps use to discover and call outside tools.
- *VM*: A virtual computer that acts like a separate machine inside another computer.
- *Tunnel and route*: A tunnel carries outside requests in. A route tells it which server gets the requests.
- *Token*: A unit of text when counting model usage, or a secret value that proves you have access to a server.
- *Worker and researcher*: The program that picks catalog candidates and the scheduled task that checks them at retailers.
- *Watchdog and boot ID*: The scheduled task that checks the server and tunnel, and the identifier assigned each time the VM boots.
- *Queue and ticket*: The list of requests waiting to be handled and the number used to look up a specific request later.
