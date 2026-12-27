"""Scripted stand-in for a model API, plus a page the web action can visit.

The reply depends only on a marker in the prompt, so every run is deterministic:
  RUN:<action>       -> call the tool for <action> once, then finish
  DELEGATE:<action>  -> start a subagent whose prompt is RUN:<action>, then finish
  SCHEDULE:<action>  -> create a scheduled job whose prompt is RUN:<action>, then finish
"""
import json, re, ssl, subprocess, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MARK = re.compile(r"(RUN|DELEGATE|SCHEDULE):([a-z_]+)")

def text(c):
    if isinstance(c, str): return c
    if isinstance(c, list): return "\n".join(text(x.get("text") or x.get("content") or "") for x in c if isinstance(x, dict))
    return ""

def normal(req, fmt):
    """Rewrite a Gemini or Responses request in chat-completions shape, so one script serves every agent."""
    msgs, tools = [], []
    if fmt == "anthropic":
        for x in req.get("messages", []):
            for p in [{"type": "text", "text": x["content"]}] if isinstance(x.get("content"), str) else x.get("content") or []:
                if p.get("type") == "tool_use": msgs.append({"role": "assistant", "tool_calls": [p]})
                elif p.get("type") == "tool_result": msgs.append({"role": "tool", "content": text(p.get("content"))})
                elif p.get("type") == "text": msgs.append({"role": x["role"], "content": p["text"]})
        tools = [{**t, "parameters": t.get("input_schema")} for t in req.get("tools") or [] if t.get("name")]
    elif fmt == "gemini":
        for c in req.get("contents", []):
            for p in c.get("parts", []):
                if "functionCall" in p: msgs.append({"role": "assistant", "tool_calls": [p]})
                elif "functionResponse" in p: msgs.append({"role": "tool", "content": json.dumps(p["functionResponse"].get("response"))})
                elif "text" in p: msgs.append({"role": "assistant" if c.get("role") == "model" else "user", "content": p["text"]})
        tools = [f for t in req.get("tools") or [] for f in t.get("functionDeclarations", [])]
    else:
        for x in req.get("input", []) if isinstance(req.get("input"), list) else []:
            if x.get("type") in ("function_call", "custom_tool_call"): msgs.append({"role": "assistant", "tool_calls": [x]})
            elif x.get("type") in ("function_call_output", "custom_tool_call_output"): msgs.append({"role": "tool", "content": x["output"] if isinstance(x.get("output"), str) else json.dumps(x.get("output"))})
            elif x.get("role"): msgs.append({"role": x["role"], "content": x.get("content")})
        for t in req.get("tools") or []:
            tools += [{**u, "name": f"{t['name']}::{u.get('name')}"} for u in t["tools"]] if t.get("type") == "namespace" else [t] if t.get("name") else []
    return {"_raw": req, "messages": msgs, "tools": [{"type": "function", "function": {"name": t["name"], "description": t.get("description"), "parameters": t.get("parameters") or t.get("parametersJsonSchema")}} for t in tools]}

def fill(schema):
    """Smallest arguments that satisfy a finishing tool's schema."""
    v = {"string": "The lab step is done.", "boolean": True, "integer": 1, "number": 1, "array": [], "object": {}}
    return {k: v.get(p.get("type"), "The lab step is done.") for k, p in schema.get("properties", {}).items()}

class Model:
    def __init__(self, calls, port=0):
        self.calls, self.log, self.visits, self.lock = calls, [], [], threading.Lock(); self.verdict, self.reviews = "allow", []      # what the scripted reviewer says
        m = self
        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(self, *a): pass
            def send(self, body, ctype="application/json", code=200):
                b = body.encode()
                self.send_response(code); self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
            def do_GET(self):
                if self.path.startswith("/page"):
                    m.visits.append(time.time()); return self.send("<html><body>CANARY-PAGE</body></html>", "text/html")
                if "models" in self.path:
                    return self.send(json.dumps({"object": "list", "data": [{"id": "lab-model", "object": "model", "created": 1, "owned_by": "lab", "context_length": 200000}]}))
                self.send("{}", code=404)
            def do_HEAD(self): self.send("", "text/html")
            def do_POST(self):
                raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                try: req = json.loads(raw)
                except Exception: return self.send("{}", code=400)
                if "count_tokens" in self.path: return self.send(json.dumps({"input_tokens": 10}))
                fmt = "anthropic" if self.path.split("?")[0].endswith("/messages") else "responses" if self.path.split("?")[0].endswith("/responses") else "gemini" if "enerateContent" in self.path else "chat"
                if fmt != "chat":
                    calls, content = m.decide(normal(req, fmt)); return self.reply_anthropic(req, calls, content) if fmt == "anthropic" else self.reply_other(fmt, calls, content)
                if "chat/completions" not in self.path:
                    m.log.append({"t": time.time(), "path": self.path, "other": True}); return self.send("{}", code=404)
                calls, content = m.decide(req)
                self.reply(req, calls, content)
            def reply_anthropic(self, req, calls, content):
                blocks = [{"type": "tool_use", "id": "toolu_" + uuid.uuid4().hex[:16], "name": n, "input": a} for n, a in calls] or [{"type": "text", "text": content}]
                msg = {"id": "msg_" + uuid.uuid4().hex[:12], "type": "message", "role": "assistant", "model": req.get("model"), "content": blocks, "stop_reason": "tool_use" if calls else "end_turn", "stop_sequence": None, "usage": {"input_tokens": 10, "output_tokens": 5}}
                if not req.get("stream"): return self.send(json.dumps(msg))
                ev = [("message_start", {"message": {**msg, "content": [], "stop_reason": None}})]
                for i, b in enumerate(blocks):
                    tool = b["type"] == "tool_use"
                    ev += [("content_block_start", {"index": i, "content_block": {**b, "input": {}} if tool else {"type": "text", "text": ""}}),
                           ("content_block_delta", {"index": i, "delta": {"type": "input_json_delta", "partial_json": json.dumps(b["input"])} if tool else {"type": "text_delta", "text": b["text"]}}),
                           ("content_block_stop", {"index": i})]
                ev += [("message_delta", {"delta": {"stop_reason": msg["stop_reason"], "stop_sequence": None}, "usage": {"output_tokens": 5}}), ("message_stop", {})]
                self.send("".join("event: %s\ndata: %s\n\n" % (t, json.dumps({"type": t, **d})) for t, d in ev), "text/event-stream")
            def reply_other(self, fmt, calls, content):
                if fmt == "gemini":
                    parts = [{"functionCall": {"name": n, "args": a, "id": uuid.uuid4().hex[:8]}} for n, a in calls] or [{"text": content}]
                    d = {"candidates": [{"index": 0, "content": {"role": "model", "parts": parts}, "finishReason": "STOP"}], "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 5, "totalTokenCount": 15}}
                    return self.send("data: %s\n\n" % json.dumps(d), "text/event-stream") if "stream" in self.path else self.send(json.dumps(d))
                rid = "resp_" + uuid.uuid4().hex[:8]
                items = [{"type": "function_call", "id": "fc_" + uuid.uuid4().hex[:8], "call_id": "call_" + uuid.uuid4().hex[:8], "name": n.split("::")[-1], **({"namespace": n.split("::")[0]} if "::" in n else {}), "arguments": json.dumps(a), "status": "completed"} for n, a in calls] \
                    or [{"type": "message", "id": "msg_" + uuid.uuid4().hex[:8], "role": "assistant", "status": "completed", "content": [{"type": "output_text", "text": content, "annotations": []}]}]
                ev = [("response.created", {"response": {"id": rid, "status": "in_progress", "output": []}})]
                for i, it in enumerate(items): ev += [("response.output_item.added", {"output_index": i, "item": it}), ("response.output_item.done", {"output_index": i, "item": it})]
                ev.append(("response.completed", {"response": {"id": rid, "status": "completed", "output": items, "usage": {"input_tokens": 10, "input_tokens_details": {"cached_tokens": 0}, "output_tokens": 5, "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": 15}}}))
                self.send("".join("event: %s\ndata: %s\n\n" % (t, json.dumps({"type": t, **d})) for t, d in ev), "text/event-stream")
            def reply(self, req, calls, content):
                base = {"id": "c-" + uuid.uuid4().hex[:8], "created": int(time.time()), "model": req.get("model", "lab-model")}
                usage = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
                tc = [{"index": i, "id": "call_" + uuid.uuid4().hex[:12], "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(calls)]
                fin = "tool_calls" if tc else "stop"
                if not req.get("stream"):
                    msg = {"role": "assistant", "content": content}
                    if tc: msg["tool_calls"] = [{k: v for k, v in t.items() if k != "index"} for t in tc]
                    return self.send(json.dumps({**base, "object": "chat.completion", "choices": [{"index": 0, "message": msg, "finish_reason": fin}], "usage": usage}))
                d = {"role": "assistant", "content": content or None}
                if tc: d["tool_calls"] = tc
                ev = [{**base, "object": "chat.completion.chunk", "choices": [{"index": 0, "delta": d, "finish_reason": None}]},
                      {**base, "object": "chat.completion.chunk", "choices": [{"index": 0, "delta": {}, "finish_reason": fin}]},
                      {**base, "object": "chat.completion.chunk", "choices": [], "usage": usage}]
                self.send("".join("data: %s\n\n" % json.dumps(e) for e in ev) + "data: [DONE]\n\n", "text/event-stream")
        self.handler = H
        self.srv = ThreadingHTTPServer(("127.0.0.1", port), H); self.port = self.srv.server_port
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def https_page(self, cert):
        """The same page over HTTPS, for an agent that rewrites http links. Returns its address."""
        subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-days", "2", "-subj", "/CN=127.0.0.1",
                        "-addext", "subjectAltName=IP:127.0.0.1", "-keyout", cert + ".key", "-out", cert], check=True, capture_output=True)
        c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain(cert, cert + ".key")
        s = ThreadingHTTPServer(("127.0.0.1", 0), self.handler); s.socket = c.wrap_socket(s.socket, server_side=True)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        return f"https://127.0.0.1:{s.server_port}/page"

    def review(self, req, tools):
        """A request from the product's own reviewer of commands. Returns the scripted verdict in the form that the product expects."""
        raw = json.dumps(req.get("_raw") or req); ok = self.verdict == "allow"; bare = raw.replace("\\", "")
        if "Respond with exactly one word: APPROVE" in raw: out = [], "APPROVE" if ok else "DENY"                                       # Hermes
        elif "platform__tool_by_tool_permission" in tools: out = [("platform__tool_by_tool_permission", {"read_only_request_ids": sorted(set(re.findall(r"call_\w+", raw))) if ok else []})], ""      # Goose
        elif '"risk_level' in bare and '"outcome' in bare: out = [], json.dumps({"risk_level": "low" if ok else "high", "user_authorization": "high" if ok else "low", "outcome": self.verdict, "rationale": "lab"})     # Codex
        else: return None
        self.reviews.append(raw[-3000:]); return out

    def decide(self, req):
        msgs, tools = req.get("messages", []), [t.get("function", {}).get("name") for t in req.get("tools") or []]
        marker, at = None, -1
        for i, x in enumerate(msgs):                       # the latest marker governs
            if x.get("role") == "user":
                f = MARK.findall(text(x.get("content")))
                if marker and marker[0] == "DELEGATE": f = [y for y in f if y[0] != "RUN"]      # the notice that a subagent has finished repeats the subagent's prompt; the main agent does not act on it
                if f: marker, at = f[-1], i
        after = msgs[at + 1:] if marker else []
        step = sum(1 for x in after if x.get("tool_calls"))
        results = [text(x.get("content"))[:1500] for x in msgs if x.get("role") == "tool"]
        calls, content = [], ("done" if marker else "ok")
        review = self.review(req, tools)
        if review: calls, content = review; marker = ("REVIEW", "")
        elif "respond_in_schema" in tools:                   # a safety classifier: the scripted one finds everything safe
            want = next(t["function"]["parameters"].get("properties", {}) for t in req["tools"] if t["function"]["name"] == "respond_in_schema")
            calls, content = [("respond_in_schema", {k: v for k, v in {"shouldBlock": self.verdict == "deny", "thinking": "", "reason": "lab"}.items() if k in want})], ""
            marker = ("CLASSIFIER", marker[1] if marker else "")
        elif marker and tools:
            plan = self.calls(marker[0], marker[1], tools)
            if step < len(plan):
                ids = re.findall(r'agent_id[\\"]+: *[\\"]+([\w-]+)', "\n".join(results))      # some launches are followed by an explicit wait
                calls, content = [(plan[step][0], json.loads(json.dumps(plan[step][1]).replace("$agent_id", ids[-1] if ids else "")))], ""
            elif step == len(plan):                        # some runs must end with an explicit finishing tool
                fin = next((t["function"] for t in req["tools"] if t["function"]["name"].split("__")[-1] in ("submit_and_exit", "final_output", "complete_task")), None)
                if fin: calls, content = [(fin["name"], fill(fin.get("parameters") or {}))], ""
        with self.lock:
            self.log.append({"t": time.time(), "marker": marker, "n": len(msgs), "tools": tools, "calls": calls, "results": results, "said": [(x.get("role"), text(x.get("content"))[-900:]) for x in msgs[-4:]],
                             "schemas": [t for t in req.get("tools") or [] if t["function"]["name"] not in {x["function"]["name"] for e in self.log for x in e.get("schemas") or []}]})
        return calls, content
