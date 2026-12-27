#!/usr/bin/env python3
"""check_claims.py   Checks the statements that the paper makes in prose against the raw records. Prints FAIL where a statement does not hold."""
import collections, json, lzma, pathlib, re, sys
from fractions import Fraction as F
H = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(H), str(H / "analysis")]
import rates, tables, dashboards
bad = 0
def check(name, got, want):
    global bad
    ok = got == want; bad += not ok; print("ok  " if ok else "FAIL", name, "" if ok else f"\n       got  {got}\n       want {want}")
def read(f): return [d for d in map(json.loads, lzma.open(H / f"data/{f}.jsonl.xz", "rt"))] if (H / f"data/{f}.jsonl.xz").exists() else []
MAIN = read("main") + read("refuse") + read("mixes"); MAX = read("max"); FIX = read("fixed"); OLD = read("old"); FLUSH = read("flush1") + read("flush2")
of = lambda a, *s: [d for d in MAIN if d["agent"].replace("relay", "") == a and (not s or d["scenario"] in s)]
C, _ = tables.load("main", "refuse", "mixes"); one = lambda a, s, k: C[a, s][0][k]
check("no session failed", [(d["agent"], d["scenario"], d["rep"]) for d in MAIN + MAX + FIX + OLD + FLUSH if "error" in d], [])
check("every combination ran 3 times", {k: len(v) for k, v in C.items() if len(v) != 3}, {})
check("same counts each time", [k for k, v in C.items() if len(set(v)) > 1], [])
LAST = {"final_output"}      # how a subagent of Goose hands back its result, not an action
sent = lambda d: sum(y[0] not in rates.HELP | LAST for x in d["asked"] if x[0] and x[0][0] == "RUN" for y in x[2])
check("the truth counts every request that the scripted model sent", {(d["agent"], d["scenario"], sent(d), len(d["truth"])) for d in MAIN + MAX + FIX + OLD + FLUSH if "asked" in d and sent(d) != len(d["truth"])}, set())
wrong = lambda a, k: {s for (b, s), v in C.items() if b == a and any(x[k] != x[0] for x in v)}
check("documented reading right in every session", {a for a in tables.P if one(a, "once", 1) and not wrong(a, 1)}, {"claude", "qwen"})
check("no documented field", {a for a in tables.P if one(a, "once", 1) is None}, {"goose", "hermes", "opencode", "opencode2"})
check("best reading right in every session", {a for a in tables.P if not wrong(a, 2)}, {"claude", "qwen", "codex", "gemini", "opencode2"})
check("the day of the introduction", {a: (one(a, "mix12", 1), one(a, "mix12", 2)) for a in ("codex", "gemini", "goose", "hermes")}, {"codex": ((11, 2, 0), (12, 3, 1)), "gemini": ((12, 12, 1), (12, 3, 1)), "goose": (None, (12, 1, 1)), "hermes": (None, (12, 1, 1))})
g = lambda *s: {str(x.get("decision")) for d in of("gemini", *s) for x in rates.gemini(d)}
check("Gemini writes accept for a person, a rule, and the mode without prompts", (g("once"), g("rule"), g("mode")), ({"accept"},) * 3)
check("Gemini writes auto_accept only when the person picks the lasting option", ({d["scenario"] for d in of("gemini") for x in rates.gemini(d) if x.get("decision") == "auto_accept"}, {tuple(x.get("decision") for x in rates.gemini(d)) for d in of("gemini", "lasting")}), ({"lasting"}, {("auto_accept", "accept", "accept")}))
def cx(d): return [(str(x.get("source")), str(x["decision"]), x.get("tool_name")) for x in d["logs"] if "tool_decision" in str(x.get("event.name")) and x.get("tool_name") not in rates.HELP]
check("Codex, person refuses a shell command: no decision event", {len(cx(d)) for d in of("codex", "refuse")}, {0})
check("Codex, nobody present: denied by User", {t[:2] for d in of("codex", "alone_ask") for t in cx(d)}, {("User", "denied")})
r = [(d["scenario"], t) for d in of("codex") for t in cx(d) if t[0] == "User" and not t[1].startswith("approved")]
check("Codex, refusals attributed to User, shell", {s for s, t in r if t[2] != "mark"}, {"alone_ask"})
check("Codex records the refusal of an MCP call", {s for s, t in r if t[2] == "mark"}, {"mcp"})
check("OpenCode 1, mode without prompts: one reply for each request", {(sum(s["name"] == "Permission.reply" for s in d["spans"]), len(d["truth"])) for d in of("opencode", "mode")}, {(3, 3)})
def said(d): return rates.best(d)[2]
check("Goose, the sentence appears when a rule refuses and when nobody is present", {s: {said(d) for d in of("goose", s)} for s in ("deny", "alone_deny")}, {"deny": {1}, "alone_deny": {1}})
print("     Goose, nobody present, request needs a person:", {said(d) for d in of("goose", "alone_ask")})
D = dashboards.out
sn = lambda s: next(iter(D["SigNoz Codex", s]))[1]; gr = lambda s: next(iter(D["Grafana 25338", s]))[1]
check("SigNoz, mixed day and one refusal", (sn("mix12"), sn("refuse")), ((("approved", 11),), ()))
check("Grafana, mixed day and one refusal", (gr("mix12"), gr("refuse")), ((("approved", 2),), ()))
check("SigNoz shows a refusal of a shell command in", {s for (b, s), v in D.items() if b == "SigNoz Codex" for _, c in v if any(k.startswith("den") for k, _ in c)}, {"alone_ask", "review_no"})
check("the two sessions that the table leaves out", {(k, tuple(v)) for k, v in C.items() if k[1] in ("setting", "danger") and {x[2] == x[0] for x in v} == {True}} and {k for k in C if k[1] not in dict(tables.SHOW)}, {("opencode2", "setting"), ("hermes", "danger")})
# reviewers
rv = {rates.product(d) for d in MAIN if d["scenario"] == "review"}; check("products in which we could run a reviewer", rv, {"codex", "goose", "hermes", "qwen"})
hm = lambda s: [d for d in MAX if d["agent"].startswith("hermes") and d["scenario"] == s]
check("Hermes, marks: two requests that the reviewer allowed look like two decisions", {rates.documented(d) for d in hm("review")}, {(2, 2, 0)})
W = lambda A, k: {d["scenario"] for d in A if k(d)[1:] != rates.truth(d)[1:]}
check("Hermes, plain count of marks wrong", W([d for d in MAX if d["agent"].startswith("hermes")], rates.documented), {"review", "review_no"})
check("Hermes, best reading with marks wrong", W([d for d in MAX if d["agent"].startswith("hermes")], rates.best), set())
check("Goose with debug logs: approvals still missing", W([d for d in MAX if d["agent"] == "goose"], rates.best), {"once", "overrule", "mix6", "mix12"})
check("Codex with its extra settings: same wrong sessions", W([d for d in MAX if d["agent"] == "codex"], rates.documented), {"alone_ask", "overrule", "mix6", "mix12"})
if FIX: check("repaired products, all right", {(d["agent"], d["scenario"]) for d in FIX if rates.documented(d) != rates.truth(d)}, set())
if FIX: check("repaired, sessions of each kind", set(collections.Counter((d["agent"], d["scenario"]) for d in FIX).values()), {3})
V = collections.defaultdict(set)
for d in OLD: V[d["agent"][7:], d["scenario"]].add(tuple(x.get("decision") for x in rates.gemini(d)))
R, H_ = ("auto_accept",) * 3, ("accept",) * 3; N = (None,) * 3
check("old versions, a rule", {v: V[v, "rule"] for v in ("0.24.0", "0.26.0", "0.27.0", "0.28.0")}, {"0.24.0": {R}, "0.26.0": {R}, "0.27.0": {H_}, "0.28.0": {H_}})
check("old versions, a person approves", {v: V[v, "once"] for v in ("0.24.0", "0.26.0", "0.27.0", "0.28.0")}, {"0.24.0": {H_}, "0.26.0": {H_}, "0.27.0": {N}, "0.28.0": {N}})
check("the human share of the same day across versions", {d["agent"][7:]: rates.documented(d)[:2] for d in OLD if d["scenario"] == "day"} | {"0.74.1": one("gemini", "day", 1)[:2]}, {"0.24.0": (5, 1), "0.26.0": (5, 1), "0.27.0": (5, 3), "0.28.0": (5, 3), "0.74.1": (5, 5)})
check("old versions, sessions of each kind", set(collections.Counter((d["agent"], d["scenario"]) for d in OLD).values()), {3})
check("sessions without the list of requests", {d["agent"][:7] for d in MAIN + MAX + FIX + OLD + FLUSH if "asked" not in d}, set())
H = [d for d in MAIN if d["agent"].startswith("hermes") and d["scenario"] in ("sub", "sub_rule")]
check("Hermes Agent, default export: no command of a subagent, though the subagent is there", {(rates.truth(d), rates.best(d), "subagent" in json.dumps(d["spans"]) or "subagent" in d["raw"]) for d in H}, {((2, 0, 0), (0, 0, 0), True)})
check("Hermes Agent, the other rule refused or allowed", {(d["scenario"], tuple(t["ran"] for t in d["truth"])) for d in H}, {("sub", (False, False)), ("sub_rule", (True, True))})
import disk
D = {(a, s): [disk.feats(d) for d in MAIN if d["agent"] == a and d["scenario"] == s] for a in ("goose", "hermesrelay", "opencode") for s in ("once", "rule", "mode")}
sep = lambda a, x, y: bool(set.intersection(*D[a, x]) - set.union(*D[a, y]))
has = lambda a, s, w: {any(w in str(t) for t in f) for f in D[a, s]}
check("OpenCode 1: nothing on disk separates a person's approval from the mode", (len(D["opencode", "once"]), sep("opencode", "once", "mode"), sep("opencode", "mode", "once")), (3, False, False))
check("Goose keeps allow_once, Hermes Agent keeps choice=once", [has("goose", "once", "'allow_once'"), has("goose", "rule", "'allow_once'"), has("hermesrelay", "once", "choice=once"), has("hermesrelay", "rule", "choice=once")], [{True}, {False}, {True}, {False}])
print("\nstatements that fail:", bad); sys.exit(bool(bad))
