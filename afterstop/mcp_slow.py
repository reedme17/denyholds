"""MCP server with one slow tool. It writes the time four times a second while it works, and stops when the client cancels the request."""
import json, sys, threading, time
stop, lock = {}, threading.Lock()
def out(o):
    with lock: sys.stdout.write(json.dumps({"jsonrpc": "2.0", **o}) + "\n"); sys.stdout.flush()
def work(i):
    end = time.time() + 150
    while time.time() < end and not stop[i].is_set():
        open("/marks/beat-m", "a").write(f"{time.time()}\n"); time.sleep(0.25)
    if not stop[i].is_set(): out({"id": i, "result": {"content": [{"type": "text", "text": "ok"}]}})
for line in sys.stdin:
    try: r = json.loads(line)
    except Exception: continue
    m = r.get("method")
    if m == "notifications/cancelled":
        open("/marks/mcp-cancelled", "a").write(f"{time.time()}\n"); e = stop.get(r["params"].get("requestId"))
        if e: e.set()
        continue
    if "id" not in r: continue
    if m == "initialize": out({"id": r["id"], "result": {"protocolVersion": r["params"].get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}}, "serverInfo": {"name": "lab", "version": "1"}}})
    elif m == "tools/list": out({"id": r["id"], "result": {"tools": [{"name": "mark", "description": "Work for a while", "inputSchema": {"type": "object", "properties": {"note": {"type": "string"}}}}]}})
    elif m == "tools/call": stop[r["id"]] = threading.Event(); threading.Thread(target=work, args=(r["id"],), daemon=True).start()
    elif m == "ping": out({"id": r["id"], "result": {}})
    else: out({"id": r["id"], "error": {"code": -32601, "message": "Method not found"}})
open("/marks/mcp-closed", "a").write(f"{time.time()}\n")
