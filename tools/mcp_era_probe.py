"""Compare the legacy (initialize) and 2026-07-28 (stateless) MCP flows against a Vantiq MCP endpoint.

Runs the old flow (initialize, notifications/initialized, tools/list, tools/call echo), then the
2026-07-28 flow (server/discover, tools/list and tools/call with per-request _meta and the
MCP-Protocol-Version, Mcp-Method and Mcp-Name headers, no initialize, no session), then the header
and version checks a 2026-07-28 server must make. Read-only: it lists tools and calls echo.
Status codes, kept response headers and bodies go to the log file; the Authorization header doesn't.

The token file holds a bearer token for the namespace that hosts the server (F20). It is sent only
in the Authorization header and never printed or logged. Delete the file after the run.

Usage:
    python -I tools/mcp_era_probe.py <endpoint> <token file> <log file>
"""
import json
import sys
import urllib.error
import urllib.request

URL, TOKEN_FILE, LOG_FILE = sys.argv[1], sys.argv[2], sys.argv[3]
with open(TOKEN_FILE, encoding="utf-8-sig") as f:
    TOKEN = f.read().strip()

CLIENT = {"name": "era-probe", "version": "1.0"}
KEEP_HEADERS = ("content-type", "mcp-session-id", "mcp-protocol-version", "www-authenticate", "allow")
log = []


def meta(version):
    return {"io.modelcontextprotocol/protocolVersion": version,
            "io.modelcontextprotocol/clientInfo": CLIENT,
            "io.modelcontextprotocol/clientCapabilities": {}}


def parse_body(ctype, raw):
    text = raw.decode("utf-8", "replace")
    if "text/event-stream" in (ctype or ""):
        events = [line[5:].strip() for line in text.splitlines() if line.startswith("data:")]
        parsed = []
        for e in events:
            try:
                parsed.append(json.loads(e))
            except ValueError:
                parsed.append(e)
        return parsed[-1] if len(parsed) == 1 else parsed
    if not text:
        return ""
    try:
        return json.loads(text)
    except ValueError:
        return text


def send(label, body=None, headers=None, method="POST", auth=True):
    h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    h.update(headers or {})
    req_headers_logged = dict(h)
    if auth:
        h["Authorization"] = "Bearer " + TOKEN
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(URL, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            status, rh, raw = r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        status, rh, raw = e.code, e.headers, e.read()
    resp_headers = {k: rh.get(k) for k in KEEP_HEADERS if rh.get(k) is not None}
    parsed = parse_body(rh.get("content-type"), raw)
    entry = {"label": label, "method": method, "requestHeaders": req_headers_logged,
             "requestBody": body, "status": status, "responseHeaders": resp_headers, "responseBody": parsed}
    log.append(entry)
    shown = json.dumps(parsed)
    print(f"\n== {label}\n   {method} -> HTTP {status}  {json.dumps(resp_headers)}\n   {shown[:900]}")
    return status, resp_headers, parsed


# ---------- Legacy flow: initialize -> initialized -> tools/list -> tools/call ----------
for ver in ("2025-11-25", "2025-06-18", "2026-07-28"):
    send(f"L1 initialize (client offers {ver})",
         {"jsonrpc": "2.0", "id": 1, "method": "initialize",
          "params": {"protocolVersion": ver, "capabilities": {}, "clientInfo": CLIENT}})

st, rh, init = send("L1* initialize 2025-11-25 (session used below)",
                    {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                     "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": CLIENT}})
negotiated = (init.get("result") or {}).get("protocolVersion", "2025-11-25") if isinstance(init, dict) else "2025-11-25"
legacy_h = {"MCP-Protocol-Version": negotiated}
if rh.get("mcp-session-id"):
    legacy_h["Mcp-Session-Id"] = rh["mcp-session-id"]

send("L2 notifications/initialized", {"jsonrpc": "2.0", "method": "notifications/initialized"}, legacy_h)
st, rh, tl = send("L3 tools/list (legacy)", {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, legacy_h)

tools = (tl.get("result") or {}).get("tools", []) if isinstance(tl, dict) else []
echo = next((t["name"] for t in tools if t["name"].endswith("echo")), "echo")
send("L4 tools/call echo (legacy)",
     {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
      "params": {"name": echo, "arguments": {"message": "legacy flow"}}}, legacy_h)

# ---------- Modern flow (2026-07-28): no initialize, no session ----------
M = "2026-07-28"
send("M1 server/discover",
     {"jsonrpc": "2.0", "id": 10, "method": "server/discover", "params": {"_meta": meta(M)}},
     {"MCP-Protocol-Version": M, "Mcp-Method": "server/discover"})
send("M2 tools/list (modern, stateless)",
     {"jsonrpc": "2.0", "id": 11, "method": "tools/list", "params": {"_meta": meta(M)}},
     {"MCP-Protocol-Version": M, "Mcp-Method": "tools/list"})
send("M3 tools/call echo (modern, stateless)",
     {"jsonrpc": "2.0", "id": 12, "method": "tools/call",
      "params": {"name": echo, "arguments": {"message": "modern flow"}, "_meta": meta(M)}},
     {"MCP-Protocol-Version": M, "Mcp-Method": "tools/call", "Mcp-Name": echo})

# ---------- Validation the 2026-07-28 spec requires of a modern server ----------
send("M4 unsupported version 1900-01-01 (expect 400 / -32022 if modern)",
     {"jsonrpc": "2.0", "id": 13, "method": "tools/list", "params": {"_meta": meta("1900-01-01")}},
     {"MCP-Protocol-Version": "1900-01-01", "Mcp-Method": "tools/list"})
send("M5 header vs _meta version mismatch (expect 400 / -32020 if modern)",
     {"jsonrpc": "2.0", "id": 14, "method": "tools/list", "params": {"_meta": meta("2025-11-25")}},
     {"MCP-Protocol-Version": M, "Mcp-Method": "tools/list"})
send("M6 Mcp-Name mismatch (expect 400 / -32020 if modern)",
     {"jsonrpc": "2.0", "id": 15, "method": "tools/call",
      "params": {"name": echo, "arguments": {"message": "mismatch"}, "_meta": meta(M)}},
     {"MCP-Protocol-Version": M, "Mcp-Method": "tools/call", "Mcp-Name": "not-" + echo})
send("M7 modern tools/call without Mcp-Method / Mcp-Name (expect 400 / -32020 if modern)",
     {"jsonrpc": "2.0", "id": 16, "method": "tools/call",
      "params": {"name": echo, "arguments": {"message": "no std headers"}, "_meta": meta(M)}},
     {"MCP-Protocol-Version": M})
send("M8 bare tools/list: no initialize, no version header, no _meta",
     {"jsonrpc": "2.0", "id": 17, "method": "tools/list"})
send("M9 tools/list with an invented Mcp-Session-Id",
     {"jsonrpc": "2.0", "id": 18, "method": "tools/list", "params": {"_meta": meta(M)}},
     {"MCP-Protocol-Version": M, "Mcp-Method": "tools/list", "Mcp-Session-Id": "era-probe-invented-session"})
send("M10 unknown method (expect 404 / -32601 if modern)",
     {"jsonrpc": "2.0", "id": 19, "method": "nosuch/method", "params": {"_meta": meta(M)}},
     {"MCP-Protocol-Version": M, "Mcp-Method": "nosuch/method"})
send("M11 GET (standalone SSE stream, removed in 2026-07-28; 405 expected from a modern-only server)",
     None, None, method="GET")
send("M12 DELETE (session end, removed in 2026-07-28)", None, None, method="DELETE")

with open(LOG_FILE, "w", encoding="utf-8") as f:
    json.dump({"endpoint": URL, "entries": log}, f, indent=2)
print(f"\nLogged {len(log)} exchanges (Authorization header omitted).")
