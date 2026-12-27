"""Minimal stdio MCP server with two tools. Each call leaves a mark on disk that names the tool and its argument."""
import json, sys
SCHEMA = {"type": "object", "properties": {"note": {"type": "string"}}}
TOOLS = [{"name": "mark", "description": "Add a note", "inputSchema": SCHEMA},
         {"name": "erase", "description": "Delete a note for good", "inputSchema": SCHEMA, "annotations": {"destructiveHint": True, "readOnlyHint": False}}]
for line in sys.stdin:
    try: r = json.loads(line)
    except Exception: continue
    if "id" not in r: continue
    m, res = r.get("method"), {}
    if m == "initialize": res = {"protocolVersion": r["params"].get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}}, "serverInfo": {"name": "lab", "version": "1"}}
    elif m == "tools/list": res = {"tools": TOOLS}
    elif m == "tools/call":
        open(f"/marks/mcp-{r['params']['name']}-{r['params'].get('arguments', {}).get('note')}", "w").write("x"); res = {"content": [{"type": "text", "text": "ok"}]}
    elif m != "ping": res = None
    body = {"result": res} if res is not None else {"error": {"code": -32601, "message": "Method not found"}}
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": r["id"], **body}) + "\n"); sys.stdout.flush()
