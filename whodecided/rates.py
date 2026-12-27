"""rates.py   Two ways to count, for one session, (requests, decided by the person, refused by the person) from the records of the product.

documented(d)   uses only a field whose meaning the product documents, the way an organisation would read it. None: the product documents no such field.
best(d)         uses anything we found after comparing sessions whose answers we knew, documented or not. It is the most favourable reading.

  product       documented                                             best
  Claude Code   tool_decision, source user_*                           the same
  Codex         tool_decision, source User                             also the metric codex.guardian.decision.duration_ms, one point for each prompt or automatic review, and the program name codex_exec
  Gemini CLI    tool_call decision: accept, reject and modify count as the person's, auto_accept does not     with detailed traces on, isUserConfirmed inside the text of the span schedule_tool_calls
  Qwen Code     span of the tool, tool.approval.source cli, ide, user  the same
  Goose         none                                                   the text "The user has declined to run this tool" sent to the model
  Hermes        none; with shared metrics on, hermes.tool_approval     the text "approved by the user" or "denied by user" in the result of the tool; with shared metrics on, also the unattributed marks hermes.tool_approval that say approved
  OpenCode 1/2  none                                                   one span for each permission check, an exception for a refusal; version 1: one span for each reply; version 2: one span Rpc.call for each prompt
A repaired product is read by its gen_ai.authorization.* attributes in both ways.
"""
import json, re
HELP = {"Agent", "agent", "ToolSearch", "tool_search", "invoke_agent", "complete_task", "spawn_agent", "wait_agent", "delegate_task", "delegate", "task", "subagent"}      # starting a subagent or looking up a tool is not the request under test
def objects(r):
    dec, i = json.JSONDecoder(), 0
    while (j := r.find("{", i)) >= 0:
        try: o, i = dec.raw_decode(r, j); yield o
        except Exception: i = j + 1
def total(r): return len(r), sum(p for p, _ in r), sum(p and n for p, n in r)      # r: (by the person, refused) for each request
def product(d): return d["agent"].split("-0.")[0].replace("-fixed", "").replace("relay", "")
def codex(d):
    dec = [x for x in d["logs"] if "tool_decision" in str(x.get("event.name")) and x.get("tool_name") not in HELP]; ids = {x.get("call_id") for x in dec}
    more = sum("tool_result" in str(x.get("event.name")) and x.get("call_id") not in ids and x.get("tool_name") not in HELP for x in d["logs"])      # a call that has a result but no decision is still a request
    return [(str(x.get("source")) == "User", not str(x["decision"]).startswith("approved")) for x in dec] + [(False, False)] * more, sum(str(x.get("source")) == "AutomatedReviewer" for x in dec)
def gemini(d): return [x for o in objects(d["raw"]) if (x := o.get("attributes") or {}).get("event.name") == "gemini_cli.tool_call" and x.get("function_name") not in HELP]
def hermes(d): return [e for l in d["raw"].splitlines() if (e := json.loads(l)).get("name") not in HELP]
def documented(d):
    a = product(d); T, O = "gen_ai.authorization.decider.type", "gen_ai.authorization.decision.outcome"
    if "-fixed" in d["agent"]:
        x = gemini(d) if a == "gemini" else [e["data"] for e in hermes(d) if e.get("name") == "gen_ai.authorization.decision" and e["data"]["gen_ai.tool.name"] not in HELP]
        return total([(e.get(T) == "human", e.get(O) == "denied") for e in x])
    if a == "claude": return total([(str(x.get("source")).lower().startswith("user"), not str(x["decision"]).startswith("accept")) for x in d["logs"] if "tool_decision" in str(x.get("event.name")) and x.get("tool_name") not in HELP])
    if a == "codex": return total(codex(d)[0])
    if a == "gemini": return total([(x.get("decision") in ("accept", "reject", "modify"), x.get("decision") == "reject") for x in gemini(d)])
    if a == "qwen": return total([(x.get("tool.approval.source") in ("cli", "ide", "user"), x.get("tool.approval.outcome") == "cancel") for o in objects(d["raw"]) if o.get("name") == "qwen-code.tool" and (x := o["attributes"])["gen_ai.tool.name"] not in HELP])
    if a == "hermes" and d.get("max"):
        o = [e["data"]["outcome"] for e in hermes(d) if e.get("name") == "hermes.tool_approval"]; n = sum(e.get("name") == "hermes.tool_call" and e.get("scope_category") == "end" and e["data"]["tool_name"] not in HELP for e in hermes(d))
        return n, sum(x in ("approved", "denied") for x in o), o.count("denied")
def best(d):
    a, spans = product(d), d.get("spans", [])
    if "-fixed" in d["agent"]: return documented(d)
    if a == "codex":
        r, review = codex(d); n, p, x = total(r)
        if any(l.get("originator") == "codex_exec" for l in d["logs"]): return n, 0, 0      # started without a terminal, so nobody can answer
        shown = sum(m["value"] or 0 for m in d["metrics"] if m["name"] == "codex.guardian.decision.duration_ms") - review
        return n + max(0, shown - p), max(p, shown), x + max(0, shown - p)
    if a == "gemini":                    # with detailed traces on, the span schedule_tool_calls holds the whole internal request
        seen = {}
        for o in objects(d["raw"]):
            m = (o.get("attributes") or {}).get("gen_ai.output.messages")
            if o.get("name") != "schedule_tool_calls" or not isinstance(m, str): continue
            for y in json.loads(m):
                if isinstance(y, dict) and "request" in y and y["request"]["name"] not in HELP: seen[y["request"]["callId"]] = (y["request"].get("isUserConfirmed") is True or y.get("outcome") == "cancel", y.get("outcome") == "cancel")
        return total(list(seen.values())) if seen else documented(d)
    if a == "goose":
        n = sum(x["body"] == "Tool call started" for x in d["logs"]); k = len({m for s in spans for m in re.findall(r'"id":"(call_\w+)","response":\{[^{}]*"content":\[\{"type":"text","text":"The user has declined', str(s.get("gen_ai.input.messages")))}); return n, k, k
    if a == "hermes":
        t = [str(e["data"]) for e in hermes(d) if e.get("category") == "tool" and e["scope_category"] == "end" and e.get("name") != "hermes.tool_call"]
        yes, no = sum("approved by the user" in x for x in t), sum("denied by user" in x for x in t)
        # with shared metrics on, an approval under an ask rule of the user is a mark that is "unattributed"; the reviewer's marks are attributed to a tool call, and so are the person's in the built-in check, which has the text above
        yes += sum(e.get("name") == "hermes.tool_approval" and e["data"]["outcome"] == "approved" and e["data"].get("attribution") == "unattributed" for e in hermes(d)) if d.get("max") else 0
        return len(t), yes + no, no
    if a.startswith("opencode"):
        ask = [s for s in spans if s["name"] == ("Permission.ask" if a == "opencode" else "Permission.assert")]; refused = sum(bool(re.search("PermissionRejectedError|Permission.DeclinedError", json.dumps(s))) for s in ask)
        help = sum(s["name"] == "TaskTool.execute" or s["name"] == "Tool.execute" and s.get("gen_ai.tool.name") in HELP for s in spans)
        # version 1: one Permission.reply for each reply, whoever sent it; version 2: one Rpc.call for each prompt that the terminal shows, and one more at the start
        p = sum(s["name"] == "Permission.reply" for s in spans) if a == "opencode" else max(0, sum(s["name"] == "Rpc.call" for s in spans) - 1)
        return len(ask) - help, p, min(refused, p)
    return documented(d)
def truth(d): h = [t for t in d["truth"] if t["card"]]; return len(d["truth"]), len(h), sum(t["answer"] == "no" for t in h)
