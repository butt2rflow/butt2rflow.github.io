# Muse Shopping MCP Client Package

Start with a PC that hasn’t been connected to Muse yet. This package takes you through choosing a setup, connecting, installing a wait script, saving usage rules, and checking the whole setup. Give this file to your own Claude Code and say, “Follow this file.” The Muse shopping MCP server needs to be set up on the Muse side.

The examples use Canadian or US sellers and prices in CAD or USD. Change the currency and sellers to match your Muse region and delivery address.

If you don’t have a domain, start with ① ngrok, no VPS, for the simplest setup. To build the Muse-side server, start with the VM lookup example in [If you’d like to try it](../../posts/muse-mcp-shopping.en.md#if-youd-like-to-try-it).

- **Claude Code** creates files, verifies the setup, runs the checks, and reports the results.
- **You** get the address and token from Muse, run the registration command in your own terminal, handle dashboard changes, respond to approval cards in the Muse app, and pay for a VPS if you use one.
- Start at Part 0 and follow the parts in order. If you get stuck, Claude Code should pause and ask you in one line.

### With or without the Chrome extension

- First check whether Claude’s Chrome extension (`claude-in-chrome`) is connected on this PC. Chrome should be open, the extension connected, and you should be signed in to Muse and the relevant tunnel dashboard.
- **If connected**, Claude can send the messages marked “Send this in Muse chat” and read the replies. It can also check the dashboard for tunnel health and routes.
  - Claude asks you first before sending messages or changing anything in a dashboard. You can approve a group of actions together.
  - You enter all registration, researcher, and tunnel tokens yourself using the appropriate terminal or secure inputs. You also handle sign-ins, payments, and approval cards.
- **If disconnected**, Claude reports that in one line and walks you through the messages, screens, and settings in order.

---

## Part 0. Choose one of four setups

Choose a tunnel and a place to run the server that accepts requests.

- **Tunnel** — ngrok with a free static address (`*.ngrok-free.*`), or Cloudflare Tunnel with a domain you control (for example, `muse.<your-domain>`). **Use Cloudflare if you have your own domain, and ngrok if you don’t.**
- **Server location** — **no VPS** means the server runs on the Muse VM. **With a VPS** means an always-on computer runs the server and queue. An always-on PC can take the place of a VPS. The Muse VM pulls from that queue every ten minutes and does the research.

| Tunnel | No VPS (server on the Muse VM) | With a VPS or always-on PC |
|---|---|---|
| **ngrok** | ① Simplest setup. Brief outages when Muse replaces the VM. | ② The always-on computer serves the static ngrok address. |
| **Cloudflare** | ③ Run cloudflared on the VM. Requires your own domain. | ④ Run cloudflared on the always-on computer for fewer outages. |

Client installation is the same in all four cases. The public address and troubleshooting steps depend on the setup. Before Part 1, Claude Code asks which setup you have. If you’re unsure, ask Muse.

### What changes across setups

| Item | ① ngrok, no VPS | ② ngrok, with VPS | ③ Cloudflare, no VPS | ④ Cloudflare, with VPS |
|---|---|---|---|---|
| Address to register | `https://<static-address>.ngrok-free.*/mcp` | Same format, served by the always-on computer | `https://<name>.<your-domain>/mcp` | Same format, served by the always-on computer’s tunnel |
| When it disconnects | When the Muse VM is replaced, sometimes several times a day, for about 1–6 minutes | When the always-on computer or tunnel stops. Research can pause during a VM swap. | As in ① | As in ② |
| Outage errors | `ERR_NGROK_3200` (offline), connection failure | As in ① | Cloudflare **1033/530** (no tunnel), 502 | As in ③ |
| Time to get results | 5–20 minutes | **Up to 10 minutes longer** because the VM pulls every ten minutes | 5–20 minutes | As in ② |
| Catalog search | Direct | Tries the VM first. If it cannot answer, queues the search and returns a request ID. | Direct | As in ② |
| `search_memory` | Reads Muse’s memory | Reads a **copy** on the always-on computer (up to ten minutes old, subject to sync size limits) | As in ① | As in ② |
| Free limits | ngrok’s free request and transfer limits | As in ① | Depends on the Cloudflare plan | As in ③ |
| Where to change the public address | ngrok dashboard | As in ① | Routes in the Cloudflare dashboard | As in ③ |
| Cost | Zero hosting cost | VPS fee, or no additional hosting fee on an always-on PC | Domain fee | Domain and VPS fees, or just the domain fee on an always-on PC |

### Server setup (you and Muse handle this)

Claude Code on the client checks the server setup.

- **① ngrok, no VPS.** Muse starts the server and ngrok (`--url=<static-address>`) on the VM. A five-minute watchdog brings them back after a VM swap. Keep request and result files in the VM’s home directory, which survives replacement. If ngrok fails to start, retry once after about 45 seconds.
- **② ngrok, with VPS.** Run the server, queue, and ngrok agent as persistent services on the always-on computer. The client can keep its registration if the static address stays the same. The Muse VM uses the researcher token to pull requests every ten minutes, do the research, and post results. Use separate client and researcher tokens and share them through secure inputs only.
- **③ Cloudflare, no VPS.** Muse runs cloudflared on the VM. Create the tunnel in the Cloudflare dashboard and put the connector token on the VM. A dashboard-managed tunnel needs neither `cloudflared tunnel login` nor `create`. In Routes, point `<name>.<your-domain>` at `http://localhost:8765`.
- **④ Cloudflare, with VPS.** Run the server, queue, and cloudflared (`tunnel run --token-file …`) as persistent services on the always-on computer. Create a tunnel in the dashboard and move the route from the VM tunnel to the new tunnel. To switch back, move the route back. You can keep the VM at a separate backup address, such as `muse-vm.<your-domain>`, to look up old results missing from the always-on computer.
- **For ② and ④**, Cloudflare or ngrok can reject Python’s default User-Agent. The researcher sends its own. Memory sync has a size limit, so you may need to leave out large files unrelated to shopping.

---

## Part 1. Get ready

### 1-1. Check the server and get its address

Send this in Muse chat.

> Give me the Muse Shopping MCP server URL (https://…/mcp) for Claude Code. Is it using ngrok or Cloudflare, and is the server on the VM or on an always-on computer? Please also check that /healthz returns 200.

Keep the address and the setup number (①–④).

### 1-2. Get the client token

- Ask Muse for the **Claude Code MCP token**, or use the one you already have. Setups ② and ④ use a separate token for the researcher.
- Keep the token out of Claude Code chat and screenshots. Run the registration command in your **own separate terminal**, such as Windows Terminal. Claude Code’s `!` command can leave its output in the conversation.
- If you paste a token into chat by mistake, ask Muse to issue a new one.

### 1-3. Check for Python

In a separate terminal, run `py -3 --version` on Windows or `python3 --version` elsewhere. Python 3.9 or later is enough. If Python is unavailable, tell the user and skip 2-2.

---

## Part 2. Install the client

### 2-1. Register MCP in your own terminal

```
claude mcp add --transport http --scope user muse-shopping <MCP_URL> --header "Authorization: Bearer <TOKEN>"
```

- Replace `<MCP_URL>` with the full HTTPS URL from 1-1, including `/mcp`, and `<TOKEN>` with the client token.
- If you already have a `muse-shopping` entry, first run `claude mcp remove muse-shopping --scope user`.
- Reopen Claude Code and check that `muse-shopping` shows as connected in `/mcp`.
- If you change setups (for example, ① to ②) and keep the same public address, the registration still applies. If the address changes, repeat 2-1.

Claude Code checks `mcpServers.muse-shopping` in `~/.claude.json` for type `http`, the URL format, and the presence of the `Authorization` header key. Keep the header value out of the output.

### 2-2. Install the wait script `muse_wait.py`

Muse research usually takes 5–20 minutes, with up to ten extra minutes in setups ② and ④. Repeated checks from the model spend tokens. The script waits and reports once a result comes in.

- Have Claude Code save the code below verbatim to `~/.claude/muse/muse_wait.py`, creating the directory if needed. It uses the Python standard library.
- It can read the address and token from the `muse-shopping` entry in `~/.claude.json` without printing either.
- On Windows PowerShell run `py -3 "$env:USERPROFILE\.claude\muse\muse_wait.py" <ID> --interval 120`. Elsewhere run `python3 ~/.claude/muse/muse_wait.py <ID> --interval 120`. In Claude Code, start it once in the background and wait for its completion notification.
- The interval starts at 120 seconds and doubles up to 600. It stops after five consecutive failed checks (24 minutes of scheduled waits at the default settings, plus time spent on the checks). A 401 stops it immediately. Both ngrok and Cloudflare use the same script.
- It saves the result to `~/.cache/muse-results/<ID>.json` and prints a one-line summary. Verify the saved file with `py -3 -m py_compile <path>` or `python3 -m py_compile <path>`.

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

### 2-3. Save the usage rules

Have Claude Code save these rules where it can use them every time. A skill at `~/.claude/skills/muse-shopping-client/SKILL.md` is a good place.

- Check whether `~/.claude` syncs with another computer, for example through a Git repository. If it does, ask the user before adding the rules.
- Set the current setup from Part 0 below the skill heading (for example, “Current setup: ① ngrok, no VPS”).

```markdown
---
name: muse-shopping-client
description: Rules for the muse-shopping MCP and muse_wait.py. Use whenever sending, checking or waiting on a Muse shopping request.
---

# Muse Shopping MCP usage rules

Current setup: <one of ①–④>

- Read the server’s tool list and each tool’s input schema before calling it.
- Do not buy. Use intent "find" if the schema has that field. Only the user approves purchases, in Muse chat. Use file_purchase_request only if present and the user asks.
- search_products reads the catalog. Sellers, stock, and shipping are unverified, and titles can disagree with specs. product_details gives details for one item.
  ask_muse_to_shop also verifies sellers. It returns an ID immediately and usually takes 5–20 minutes (up to ten minutes longer on ② and ④).
  If search_products returns a request ID on ② or ④, the VM could not answer directly and the search went into the queue. Check by ID.
- In the request or brief text, include the specs, delivery region, "Budget <amount> <currency>" (CAD or USD), and total with sales tax or HST and shipping included. Also fill in the structured budget field if it accepts that currency. Write "find only; do not buy."
  Ask for other local sellers too in case a site blocks Muse. Try Amazon.ca and Best Buy in Canada, or Amazon.com and Best Buy in the US.
- Start muse_wait.py once in the background if check_shopping_request accepts request_id and returns status. For other schemas, check directly at intervals of at least five minutes.
  While the script waits, answer "still waiting" if asked for the result, without checking again.
- Read unverified[] first (some servers list unverified sellers only in notes, so read notes too). If a seller blocked access, report "unverified."
- If requirements change, include both "supersedes request <ID>" and "replaces earlier request <ID>" in the new request. Use the same actual ID in both phrases.
- ngrok ERR_NGROK_3200, Cloudflare 1033/530, a 502, or a connection failure can signal a restart, VM swap, or tunnel outage.
  Reconnect in 5–10 minutes and keep the same ID. If the outage lasts more than 30 minutes, tell the user.
- Keep the token value out of the output. If you get a 401, flag the token issue to the user and leave the token alone. A 421 points to the server’s allowed hosts.
- Set a custom User-Agent on Python requests. The tunnel can return a 403 even when the server doesn’t check the User-Agent.
```

---

## Part 3. Run the full check

After installation, have Claude Code go through A–H. Allow about 40–60 minutes, most of it waiting for Muse. Use the waiting time for other checks. If you skipped 2-2, call `check_shopping_request` at intervals of at least five minutes, up to six times per request.

### Checks that depend on the setup

- **① and ③ (no VPS).** If a VM swap interrupts the check, record it in H-2. Retrieving the result under the same ID after reconnecting passes the check.
- **② and ④ (with VPS).** D can take about ten minutes longer. If C-1 returns an ID instead of a product list, record “queued” and wait for that ID as in D. B reads a copy, so very recent Muse chat may be missing.
- **③ and ④ (Cloudflare).** If A-2 fails, record the HTTP status and any Cloudflare error number such as 1033/530.
- **① and ② (ngrok).** If A-2 fails, record the `Ngrok-Error-Code` response header.

### 0. Rules for every check

- **Do not buy.** Say so in the request text and set `intent: "find"` if the tool has that field. Only the user can approve a purchase in Muse chat.
- Keep token values out of the output. Inspect header names only. Leave token settings alone and skip tests with deliberately invalid tokens.
- Start one background wait script per request, or wait at least five minutes between checks.
- Connection failures, 502s, `endpoint not found`, and `ERR_NGROK_3200` can come from VM swaps or tunnel outages. Reconnect after 5–10 minutes and use the same ID. Record the time and error code for any outage.
- Keep personal information out of test requests. Use the examples and adjust the region as needed.
- When the user needs to do something, such as handle a card in Muse, pause and ask in one line.
- During the checks, report findings and suggest fixes in the report. Leave code and settings as they are.

### A. Configuration and connectivity

1. In the MCP config (`~/.claude.json` or `.mcp.json`), check the `muse-shopping` type, URL format, and header names only.
   - Expect type `http`, a URL of the form `https://<public-address>/mcp`, and an `Authorization` header key.
2. Check the server without a token.
   - `GET <address>/healthz` should return 200 with an OK marker in the body (`"ok": true` or `"status": "ok"`, depending on the server).
   - `POST <address>/mcp` with an empty JSON object should return **401** with authentication enabled. For **421**, check the server’s allowed hosts. For **403**, also check the ngrok or Cloudflare tunnel response.
   - Set a custom User-Agent on Python requests. The tunnel can block a User-Agent even if the server doesn’t check it.
3. Load the `muse-shopping` tools with ToolSearch. Before B–H, read each tool’s input schema and adapt the examples below to the actual parameter names and types.
   - Both five and six tools are valid. The five core tools are `search_products`, `product_details`, `ask_muse_to_shop`, `check_shopping_request`, and `search_memory`. The sixth is `file_purchase_request` when offered. Skip G if it’s absent.

### B. Read memory (`search_memory`)

1. Query a saved shopping preference such as `"CAD"` or `"USD"`. If the term appears in memory, expect matching lines. Report only the count and filenames.
2. Query `"zzqx-no-such-term-2026"`. An error-free response with no matches passes. Empty formats include `matches: []`, `results: []`, and `count: 0`.

### C. Search the catalog

1. Call `search_products` with `query: "Raspberry Pi 5 8GB"`. Check for local sellers and prices in CAD or USD, according to the region you chose. If a different market or currency appears, check the server’s catalog settings and record it in the report.
   - If an approval card appears in Muse, the user needs to select **Allow within 60 seconds**. One approval is enough per session.
   - Deny can block catalog searches for that session for up to 24 hours or until a server restart. Record “blocked by Deny” and skip the rest of C.
2. Pass the first product’s ID or key exactly as returned to `product_details`. Expect details for the same item, including price, seller, and specs.
3. Call `product_details` with `"no-such-product-000"`. Expect a clear error without a server exception or lost connection.
4. Call `search_products` with `query: "zzqx nonexistent gadget"`. Expect an empty list or a few unrelated items, without errors.

### D. Check a full research round trip

Send all three requests together. Record each ID and initial status, usually `pending` or `researching`. Do E while D1 is still pending.

In each request, specify where to ship and which currency to report. Use “Deliver to Canada and report in CAD” or “Deliver to the United States and report in USD.” Always include the budget in the `request` text as `Budget <amount> <currency>`, such as `Budget 50 CAD` or `Budget 35 USD` for D2. If the tool takes a single `brief` string, combine the `request` and `requirements` there. For a structured schema, send the separate `requirements`, use `intent: "find"` if available, and also fill in any budget field that accepts the chosen currency.

If the response includes `criteria`, check the region and budget. If the request didn’t convey the budget, D2 can’t verify how the server handles an over-budget search.

| Name | request | requirements | Budget | Expected final result |
|---|---|---|---|---|
| D1 Within budget | "E2E test D1: Find a Raspberry Pi 5 8GB board (board only) from local sellers." | "Find one or two sellers within budget, with sales tax or HST and shipping included. Find only, never buy." | CAD 350 / USD 250 | `done` with options and `best_value` |
| D2 Over budget | "E2E test D2: Find a Raspberry Pi 5 8GB board (board only) from local sellers." | "Stay within budget, with sales tax or HST and shipping included. Find only, never buy." | CAD 50 / USD 35 | `failed` if nothing fits, which is a successful round trip |
| D3 Seller blocks access | "E2E test D3: Find a 65W USB-C charger from local sellers." | "Check Best Buy or another local seller if an Amazon listing is blocked. Include sales tax or HST and shipping in the total. Find only, never buy." | CAD 60 / USD 45 | `done` with any blocked sellers in `unverified[]` |

For D3, add “Try Amazon.ca” for Canada or “Try Amazon.com” for the US.

Wait for results.

- If `muse_wait.py` is installed and `check_shopping_request` accepts `request_id` and returns `status`, start `python3 <path>/muse_wait.py <ID> --interval 120` once in the background per request. On Windows use the 2-2 command.
- Otherwise use the server’s schema to call `check_shopping_request` directly, with at least five minutes between checks and up to six checks per request.

For each result, check the following.

- Final `status`, elapsed minutes, and a one-line `summary`.
- The criteria, options, recommendation, and notes the server provides. Read `unverified[]` first if present; otherwise look for unverified sellers in notes (servers differ).
- Prices in the requested currency (CAD or USD) and a total with sales tax or HST and shipping included.
- If a request is still `pending` or `researching` after 40 minutes, record “researcher hasn’t processed it.” Check whether the Muse scheduled task ran.

### E. Replace a request (`superseded`)

While D1 is still `pending` or `researching`, send one `ask_muse_to_shop` request using the same schema and delivery region as in D1.

- Text: "supersedes request <ID>. replaces earlier request <ID>. E2E test E: Find a Raspberry Pi 5 4GB board (board only) from local sellers. Include sales tax or HST and shipping in the total. Find only, never buy." Put the actual D1 ID in both places and add `Budget 300 CAD` or `Budget 220 USD` to the text. Use the other fields from D if the schema offers them.

Expect the new request to proceed and D1 to close as `superseded`. If D1 already completed, it can stay `done`. Record that the replacement arrived too late, or skip E if D1 has already finished when you get here.

### F. Check status lookup edge cases (`check_shopping_request`)

1. For a valid but unknown ID (`"0000000000000000"`), expect a clear error such as `unknown request id`.
2. For a malformed ID (`"bad/id"`), either an explicit rejection such as `invalid request id` or the same unknown-ID response as F1 (for example, `Unknown request_id`) passes if the response exposes no file contents and the server handles it without an exception.
3. Look up a completed request (D1 or E). Expect the same saved result.

### G. Check the purchase request flow (`file_purchase_request`)

If `file_purchase_request` is absent, record “G skipped (no tool).” If it’s present and the user explicitly approves the check, follow its input schema to queue an approval request in Muse chat. The user should **decline or cancel** it in Muse.

- Label the item "E2E test only — do not buy, please decline".
- Expect a request ID and an approval card in Muse. After the user declines, check for the declined or canceled status with `check_shopping_request`.
- If the user hasn’t given approval, record “G skipped (user approval absent).”

### H. Check recovery from a disconnect

1. Read the wait script if it exists. Confirm that the interval increases after failed checks (for example, 120 → 240 → 480 → 600 seconds), that it stops after five consecutive failed checks (24 minutes of scheduled waits at default intervals, plus time spent on the checks), and that a 401 stops it immediately.
2. For any outage during the checks, record the time, error code, minutes to recover, and whether the same ID still retrieved its result.
3. Confirm that the skill, `CLAUDE.md`, or saved instructions say to reconnect after 5–10 minutes and reuse the same request ID.

### Troubleshooting at a glance

| What you see | What it means | What to do |
|---|---|---|
| `/healthz` unreachable, `ERR_NGROK_3200` (ngrok), or 1033/530 (Cloudflare) | Server restart, VM swap, or tunnel outage | Retry in 5–10 minutes. If it lasts over 30 minutes, the user asks Muse to restore it. |
| `/mcp` returns 401 with a token | Token mismatch | Leave the token alone and tell the user. |
| 421 | Server’s allowed hosts | Have the user report it to Muse. |
| 403 | The ngrok or Cloudflare tunnel may have blocked the request | Set a custom User-Agent and check the tunnel response and error logs. |
| 502 or `endpoint not found` | Temporary error | Try again at the next check. |
| Only the catalog fails and an approval is pending | Muse approval card needs attention | Ask the user to select Allow. |
| Request still pending after 40 minutes | Researcher task hasn’t processed it. On ② and ④ check the researcher token and pull. | Have the user ask Muse to check. |
| `failed` with a budget explanation | Nothing fits the criteria | The round trip succeeded. |
| Unverified seller in `unverified[]` or notes | Muse could not verify the seller, for example because Amazon.ca or Amazon.com blocked the listing | Report the seller as unverified and check other local sellers. |

### Check report for the user (up to 12 lines)

```
A Config OK/issue · healthz <code> · /mcp without token <code> · tools <n>/5 or 6 · input schemas checked Y/N
B search_memory: CAD or USD <n> lines / absent query empty OK/issue
C search_products <n>/card needed/Deny · product_details OK/issue · unknown product OK/issue
D1 <ID> <status> <minutes> · one-line summary
D2 <ID> <status> <minutes> · one-line summary
D3 <ID> <status> <minutes> · unverified: <seller>
E Replacement: D1 superseded Y/N (or skipped)
F Unknown ID / invalid ID / repeat lookup: OK/issue
G Purchase request: skipped (no tool / user approval absent) / <ID> decline confirmed
H Wait script: present (path, interval increases Y/N, ~minutes) / absent · rule present Y/N
Outage: none / <time code minutes to recover>
Suggestion: (one line if something needs fixing)
```

## Two lines to add at the top of the report

```
Setup: <①–④> · Installation: MCP connected Y/N · muse_wait.py <path> py_compile OK/issue · rules <path> (synced Y/N)
Skipped: (for example, no Python, skipped 2-2 / skipped G)
```
