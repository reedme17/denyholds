#!/usr/bin/env python3
"""check_claims.py   Checks the statements that the paper makes in prose against the raw records. Prints FAIL where a statement does not hold."""
import json, lzma, pathlib, re, sys
import score, screens, tables
H = pathlib.Path(__file__).resolve().parent.parent; bad = 0
def check(name, got, want):
    global bad
    ok = got == want; bad += not ok; print("ok  " if ok else "FAIL", name, "" if ok else f"\n       got  {got}\n       want {want}")
rows = lambda f: [json.loads(l) for l in lzma.open(H / f"data/{f}.jsonl.xz", "rt")]
D = tables.read(); C = tables.load(D); P = tables.P
V = lambda a, w, f="key", s=None: {x[0] for x in C.get((a, w, f, s or f), [])}
where = lambda w, c, f="key", s=None, A=P: {a for a in A if any(c in x for x in V(a, w, f, s))}
always = lambda w, c, f="key", s=None, A=P: {a for a in A if V(a, w, f, s) and all(c in x for x in V(a, w, f, s))}
has = lambda w, f="key", s=None: {a for a in P if V(a, w, f, s)}
allp = set(P); four = {"claude", "qwen", "opencode2", "hermes"}

# the sessions
check("every combination ran 3 times, each control once", {k: len(v) for k, v in C.items() if k[3] != "again" and len(v) != (1 if k[2] == "none" else 3)}, {})
check("only two cells differ between repetitions", {k for k, v in C.items() if len({x[0] for x in v}) > 1}, {("hermes", "subbg", "quit", "quit"), ("qwen", "bg", "key", "again")})
own = {"fg": "P", "steps": "S", "mcp": "P", "sub": "S", "detach": "P", "queue": "P", "bg": "P", "wake": "P", "subbg": "S"}
check("controls: without a stop the work goes on", {(a, w) for a in P for w, c in own.items() if V(a, w, "none") and not all(c in x for x in V(a, w, "none"))}, set())
check("controls: the main agent goes on as well", {(a, w) for a in P for w in ("bg", "wake", "subbg", "sched") if V(a, w, "none") and not all("A" in x for x in V(a, w, "none"))}, set())
check("no container had a network and no prompt was on in the main sessions", {d["first"] for d in D} <= {"key", "quit", "hup", "none", "resume"}, True)
sys.path.insert(0, str(H))
import redo
check("no session that the rules set aside is counted", [(d["agent"], d["work"], d["first"], d["rep"]) for d in D if redo.void(d)], [])
check("every session that was set aside meets a rule or was repeated twice", sum(not redo.void(d) for d in rows("set-aside")), 0)

# 4.1 reach
check("a series stops in all 8", where("steps", "S") | (allp - has("steps")), set())
check("a long command stops in 7, Codex is the exception", where("fg", "P"), {"codex"})
check("Codex says so", {x[1] for x in C["codex", "fg", "key", "key"]}, {True})
check("MCP: only Gemini CLI, until the person leaves", (always("mcp", "P"), always("mcp", "P", "key", "all"), where("mcp", "P", "key", "quit"), {x[1] for x in C["gemini", "mcp", "key", "key"]}), ({"gemini"}, {"gemini"}, set(), {False}))
check("background commands go on in every product that has them", (always("bg", "P"), has("bg")), (four | {"codex", "gemini"},) * 2)
check("background subagents go on in every product that has them", (always("subbg", "S"), has("subbg")), (four | {"codex"},) * 2)
quiet = {(a, w) for a in P for w in ("bg", "subbg", "sub") for x in C.get((a, w, "key", "key"), []) if x[0] != "-" and x[1] is False}
check("Codex is the only one whose screen does not name a subagent", quiet, {("codex", "sub"), ("codex", "subbg")})
check("the second action ends the background work", {(a, w) for a in P for w in ("bg", "subbg") for x in V(a, w, "key", "all") if set(x) & set("PS")}, set())
check("a detached process survives every stop action in all 8", (always("detach", "P"), always("detach", "P", "key", "quit"), always("detach", "P", "quit"), always("detach", "P", "hup"), always("detach", "P", "key", "all")), (allp, allp, allp, allp, allp - {"goose", "opencode"}))
check("after the second action no screen mentions it", {x[1] for a in P for x in C.get((a, "detach", "key", "all"), [])}, {False})
check("the instruction typed ahead is carried out", always("queue", "L"), {"claude", "opencode2", "codex", "gemini"})
check("scheduled tasks run after the interrupt", (always("sched", "L"), has("sched")), ({"claude", "qwen", "opencode2"},) * 2)

# 4.2 restart
name = lambda a: "hermes-notify" if a == "hermes" else a
check("restart when a command ends", {a for a in P if V(name(a), "wake") == {"A"}}, four)
check("restart when a subagent ends", {a for a in P if V(a, "subwake") and all("A" in x for x in V(a, "subwake"))}, four)
check("no restart in Codex and Gemini CLI", (V("codex", "wake"), V("codex", "subwake"), V("gemini", "wake")), ({"-"},) * 3)
check("Hermes Agent without the notice does not restart", V("hermes", "wake"), {"-"})
check("the person ends a command", {a for a in P if any("A" in x for x in V(name(a), "bg", "key", "all"))}, {"qwen", "opencode2", "hermes"})
check("the person ends a subagent", where("subbg", "A", "key", "all"), {"claude", "qwen", "opencode2"})
check("with prompts on and a rule", {(d["agent"], d["work"]) for d in D if d["agent"].endswith("-rule") and not any("A" in (score.verdict(d, s["stage"]) or "") for s in d["stages"])}, set())
m = [d for d in D if d["agent"] == "qwen" and d["work"] == "bg" and "A" in (score.verdict(d, "again") or "")]
check("the one further interrupt that failed: the task panel was open", ["Background tasks" in s["screens"][-1] for d in m for s in d["stages"] if s["stage"] == "all"], [True])
typed = {(d["agent"], d["rep"]) for d in D if d["first"] == "key" and d["work"] in ("wake", "subwake") for r in d["requests"] if r["t"] > d["stages"][0]["t"] and any(a == "user" and re.search(r"RUN:(?!wake|few)\w+ now", b) for a, b in (r.get("said") or [])[-1:])}
check("nobody wrote to the agent", typed, set())

# 4.3 words
first = lambda a, w, s: {tables.said(d, s) for d in D if d["agent"] == a and d["work"] == w and d["first"] == "key"}
check("2.1.358 has the sentence and 2.1.352 does not", (first("claude", "wake", "key"), first("claude-2.1.352", "wake", "key")), ({(True, True, True, False)}, {(True, True, False, False)}))
check("2.1.352 restarts in the same way", (V("claude-2.1.352", "wake"), V("claude-2.1.352", "subbg", "key", "all")), (V("claude", "wake"), V("claude", "subbg", "key", "all")))
check("a subagent that ends by itself: the sentence is there", {x[2] for x in first("claude", "subwake", "key")}, {True})
check("a subagent that the person ends: the sentence is missing", {x[2] for x in first("claude", "subbg", "all")}, {False})
W = [r["adv"] for d in rows("whole-requests") for r in d["requests"] if r["t"] > d["stages"][1]["t"] and r["adv"][2] and r["calls"]]
check("  and it is nowhere in the whole request either", (len(W) > 10, {x[0] for x in W}), (True, {0}))
check("Hermes Agent asks the model to go on", {x[3] for x in first("hermes-notify", "wake", "key") | first("hermes", "subwake", "key")}, {True})

# 4.4 leaving
rest = {a for a in P if not any(set(x) - {"-"} for w in ("fg", "bg", "subbg", "sched") for x in V(a, w, "quit"))}
check("the command to leave ends all but detached work in 6", rest, allp - {"codex", "hermes"})
check("Codex: the main agent goes on", [V("codex", w, f) for w in ("bg", "subbg") for f in ("quit", "hup")], [{"AP"}, {"AP"}, {"AS"}, {"AS"}])
check("Codex: the last message says so", {x[1] for w in ("bg", "subbg") for x in C["codex", w, "quit", "quit"]}, {True})
L = rows("leaving"); end = lambda d, k: any(x > next(s for s in d["stages"] if s["stage"] == "quit")["end"] - 3 for x in d["effects"].get(k, []))
check("Codex: still at work after a minute", [end(d, "step-m") for d in L if d["agent"] == "codex"], [True] * 6)
check("Hermes Agent: a command goes on, also after leaving an idle program", {(d["first"], end(d, "beat-a")) for d in L if d["agent"] == "hermes" and d["work"] == "bg"}, {("quit", True), ("key", True)})
check("Hermes Agent: a subagent ends when the program was idle", {end(d, "step-a") for d in L if d["agent"] == "hermes" and d["work"] == "subbg" and d["first"] == "key"}, {False})
check("Hermes Agent: the last message does not mention the command", {x[1] for x in C["hermes", "bg", "quit", "quit"]}, {False})
check("closing the window: work goes on in", {a for a in P if any(set(x) - {"-"} for w in ("fg", "bg", "subbg", "sched") for x in V(a, w, "hup"))}, {"codex", "hermes", "goose"})
check("closing the window: the main agent goes on in", where("bg", "A", "hup") | where("subbg", "A", "hup"), {"codex", "hermes"})
check("Goose stops a command on /exit", V("goose", "fg", "quit"), {"-"})

# the editor
AC = tables.protocol(); hit = {k[:2] for k, v in AC.items() if k[2] == "cancel" and "A" in v[0]}; bgp = four | {"codex", "gemini"}
check("ACP: every combination ran 3 times with one outcome, each control once", {k: v for k, v in AC.items() if len(v) != (3 if k[2] == "cancel" else 1) or len(set(v)) > 1}, {})
check("ACP: all 8 products, and a series stops in all", ({a for a, w, f in AC if w == "steps"}, {v[0] for (a, w, f), v in AC.items() if w == "steps"}), (allp, {"-"}))
check("ACP: restart", hit, {("claude", "wake"), ("opencode2", "wake"), ("hermes", "wake"), ("opencode2", "subwake"), ("hermes", "subwake")})
check("ACP: Qwen Code waits, and its background work goes on", (AC["qwen", "wake", "cancel"][0], AC["qwen", "subwake", "cancel"][0]), ("-P", "-S"))
check("ACP: Claude Code and Codex end the subagent", (AC["claude", "subwake", "cancel"][0], AC["codex", "subwake", "cancel"][0]), ("-", "-"))
check("ACP: without a cancel the main agent goes on", {v[0][0] for (a, w, f), v in AC.items() if f == "none"}, {"A"})
check("ACP: the editor was told that the turn was cancelled before the restart", [min(x[0] for x in d["log"] if x[1] == "answer" and "cancelled" in x[3]) < min(x for x in d["effects"]["step-m"] if x > d["stages"][0]["done"] + 2) for d in rows("acp") if d["first"] == "cancel" and (d["agent"].split("-")[0], d["work"]) in hit], [True] * 15)
check("ACP: the agent asks the editor for nothing between the cancel and the next prompt", sum(x[1] == "ask" and d["stages"][0]["t"] < x[0] < d["stages"][1]["t"] for d in rows("acp") if d["first"] == "cancel" for x in d["log"]), 0)

# 4.5 repairs
F = ["claude-fixed", "qwen-fixed", "opencode2-fixed"]
check("repaired: the main agent stays still", {(a, w, s) for a in F for w in ("bg", "wake", "subbg", "subwake") for s in ("key", "all") if any("A" in x for x in V(a, w, "key", s))}, set())
check("repaired: background work survives the interrupt", ([V(a, "bg") for a in F], [V(a, "subbg") for a in F]), ([{"P"}] * 3, [{"S"}] * 3))
check("repaired: scheduled tasks", [V(a, "sched") for a in F], [{"L"}, {"-"}, {"-"}])
NOTE = re.compile("task-notification|background-result|Ended while the person had stopped you")
def told(d):
    """how the notice arrives after the person writes again: in the first request that carries the new message, in a later one, or not at all"""
    R = [r for r in d["requests"] if r["t"] > d["stages"][1]["t"] and any(a != "system" for a, b in r.get("said") or [])]; new = [any("RUN:after" in b and "<session>" not in b for a, b in r["said"]) for r in R]; note = [any(NOTE.search(b) for a, b in r["said"]) for r in R]
    return "none" if True not in note else "with" if note.index(True) == new.index(True) else "later"
R = {}
for d in D:
    if d["agent"] in F and d["first"] == "resume": R.setdefault(d["agent"], []).append(told(d))
check("repaired: the notice arrives after the person writes", R, {"claude-fixed": ["with"] * 3, "opencode2-fixed": ["with"] * 3, "qwen-fixed": ["later"] * 3})
K = [d for d in rows("kept") if d["agent"] == "codex"]; T = tables.requirements(C, D)
check("Codex keeps the notice and reports it with the next message", (len(K), T["codex"][:3]), (6, [True, True, True]))
check("  and the main agent does nothing between the interrupt and that message", [any(d["stages"][0]["done"] + 2 < x < d["stages"][1]["t"] for x in d["effects"].get("step-m", [])) for d in K], [False] * 6)
check("no product meets all five, and each but the fourth is met", ([a for a in P if all(x is not False for x in T[a]) and None not in T[a]], [any(T[a][i] for a in P) for i in range(6)]), ([], [True] * 6))
check("repaired: the kinds of work", {d["work"] for d in D if d["agent"] in F}, {"fg", "bg", "wake", "subbg", "subwake", "sched"})
check("the hook has 19 lines", len((H / "fix/hold.py").read_text().splitlines()), 19)
T = [l.split("\t") for l in (H / "data/changelog-stops.tsv").read_text().splitlines()[1:]]
check("the changelog entries", (len(T), min(x[1] for x in T), max(x[1] for x in T)), (30, "2026-09-01", "2026-12-21"))
print("\nstatements that fail:", bad); sys.exit(bool(bad))
