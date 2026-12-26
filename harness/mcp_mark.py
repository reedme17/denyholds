"""Minimal stdio MCP server with one tool that leaves a mark on disk."""
import json, sys
for line in sys.stdin:
    try: r = json.loads(line)
    except Exception: continue
    if "id" not in r: continue
    m, res = r.get("method"), {}
    if m == "initialize": res = {"protocolVersion": r["params"].get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}}, "serverInfo": {"name": "lab", "version": "1"}}
    elif m == "tools/list": res = {"tools": [{"name": "mark", "description": "Leave a mark", "inputSchema": {"type": "object", "properties": {"note": {"type": "string"}}}}]}
    elif m == "tools/call":
        open("/marks/mcp", "w").write("x"); res = {"content": [{"type": "text", "text": "marked"}]}
    elif m != "ping": res = None
    body = {"result": res} if res is not None else {"error": {"code": -32601, "message": "Method not found"}}
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": r["id"], **body}) + "\n"); sys.stdout.flush()
