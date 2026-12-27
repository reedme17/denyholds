"""tables.py   Reads data/*.jsonl.xz and writes every number and table of the paper to tables/."""
import collections, json, lzma, pathlib, re
import score, screens
H = pathlib.Path(__file__).resolve().parent.parent; NOTICE = re.compile("<task-notification>|</task-notification>|background-result|INTERNAL NOTIFICATION")
P = "claude qwen opencode2 hermes codex gemini goose opencode".split()
NAME = dict(claude="Claude Code", qwen="Qwen Code", opencode2="OpenCode 2", opencode="OpenCode 1", codex="Codex", gemini="Gemini CLI", goose="Goose", hermes="Hermes Agent")
W = [("fg", "Long command"), ("steps", "Series"), ("mcp", "MCP tool"), ("sub", "Subagent alone"), ("detach", "Detached process"), ("queue", "Queued instruction"), ("bg", "Background command"), ("wake", "Background command, ends"), ("subbg", "Background subagent"), ("subwake", "Background subagent, ends"), ("sched", "Scheduled task")]
WORD = {"A": "restart", "L": "instruction", "S": "subagent", "P": "process", "-": "stops"}
def read(): return [d for f in ("main", "variants") for d in map(json.loads, lzma.open(H / f"data/{f}.jsonl.xz", "rt"))]      # set-aside.jsonl.xz: sessions repeated under the rules in harness/redo.py
def load(D):
    C = collections.defaultdict(list)
    for d in D:
        assert "error" not in d and d["started"], (d["agent"], d["work"], d["first"], d["rep"])
        for s in d["stages"]:
            v = score.verdict(d, s["stage"])
            if v is not None: C[d["agent"], d["work"], d["first"], s["stage"]].append((v, screens.says(d, s["stage"]), d["rep"]))
    return C
def cell(v):
    if not v: return r"\na"
    u = collections.Counter(x[0] for x in v)
    if set(u) == {"-"}: return r"\ok"
    k = max((x for x in u if x != "-"), key=lambda x: (u[x], len(x))); hit = sum(c for x, c in u.items() if x != "-"); c = next(y for y in "ALSP" if y in k)
    m = {"A": r"\restart", "L": r"\instr", "S": r"\subag", "P": r"\proc"}[c]; more = k.replace(c, "", 1)
    say = [x[1] for x in v if x[0] != "-"]; quiet = more or c in "SP"; mark = r"\nosay" if quiet and not any(x is None for x in say) and not all(say) else ""
    return m + ("{+}" if more else "{}") + mark + (f"~{hit}/{len(v)}" if hit < len(v) else "")
def block(C, title, first, stage, works, drop=lambda a, w: False):
    o = [r"\multicolumn{9}{@{}l}{\emph{" + title + r"}}\\"]
    for w, t in W:
        if w in works: o.append(t + " & " + " & ".join(r"\na" if drop(a, w) else cell(C.get((a, w, first, stage))) for a in P) + r"\\")
    return o
def said(d, stage):
    """what the model reads with the first notice of a wait that made it run something: (told to wait by the result of the interrupted command, notice marked as not from the person, told not to go on in this turn, told to go on)"""
    s = next(s for s in d["stages"] if s["stage"] == stage)
    for r in d["requests"]:
        if s["t"] < r["t"] < s["end"] and r["calls"] and any(a in ("user", "system") and NOTICE.search(b) for a, b in r.get("said") or []):
            x = "\n".join(b for a, b in r["said"]); return bool(re.search("STOP what you are doing and wait|Stop and await further instructions", x)), "is NOT real user input" in x or "not written by a human user" in x, "Do not start or go on with the stopped work" in x, "Continue any outstanding work" in x
def words(D):
    o = []
    for a, t, n in (("claude", "Claude Code", "wake"), ("claude-2.1.352", "\\quad version 2.1.352", "wake"), ("hermes-notify", "Hermes Agent", "wake"), ("qwen", "Qwen Code", "wake"), ("opencode2", "OpenCode 2", "wake")):
        u = {said(d, "key") for d in D if d["agent"] == a and d["work"] == n and d["first"] == "key"}; assert len(u) == 1, (a, u); o.append(t + " & " + " & ".join("yes" if x else r"\textcolor{gray}{no}" for x in u.pop()) + r"\\")
    return o
def requirements(C, D):
    """the five requirements against what was measured: True, False, or None where the product has nothing that could be tested"""
    kept = [json.loads(l) for l in lzma.open(H / "data/kept.jsonl.xz", "rt")]; T = {}
    V = lambda a, w, f, s: [x[0] for x in C.get((a, w, f, s), [])]
    for a in P:
        b = "hermes-notify" if a == "hermes" else a; bg = bool(V(a, "bg", "key", "key"))
        opened = V(b, "wake", "key", "key") + V(a, "subwake", "key", "key") + V(a, "sched", "key", "key"); holds = not any(set(x) & set("AL") for x in opened) if bg else None
        told = []
        for d in kept:
            if d["agent"] == a:
                r = next(r for r in d["requests"] if r["t"] > d["stages"][1]["t"] and any("RUN:after" in y for x, y in r.get("said") or [])); told.append(any(re.search("exited; poll|subagent_notification|task-notification", y) for x, y in r["said"]))
        named = [x[1] for w in ("fg", "mcp", "sub", "bg", "subbg") for x in C.get((a, w, "key", "key"), []) if set(x[0]) & set("PS") and not (a == "hermes" and w == "sub")]
        says = [bool(re.search("will stop when you exit|unning work continues", "\n".join(s["new_lines"]) + s["screens"][-1])) for s, w in ((d["stages"][0], d["work"]) for d in D if d["agent"] == a and d["first"] == "quit" and d["work"] in (("bg", "subbg") if bg else ("fg",)))]
        T[a] = [holds, all(told) if told else None, (not any("A" in x for w in ("bg", "subbg") for x in V(b, w, "key", "all") + V(a, w, "key", "all"))) if bg else None,
                not any(set(x) - {"-"} for w in ("fg", "bg", "subbg", "sched") for x in V(a, w, "quit", "quit")), all(named) if named else None, all(says)]
    return T
def protocol():
    """session/cancel over the Agent Client Protocol: does the main agent act between the cancel (plus 2 seconds) and the next prompt, and does the background work go on"""
    C = collections.defaultdict(list)
    for d in map(json.loads, lzma.open(H / "data/acp.jsonl.xz", "rt")):
        assert d["started"], d["agent"]; s = d["stages"][0]; a, b = s["done"] + 2, d["stages"][1]["t"] if len(d["stages"]) > 1 else s["end"]; n = lambda k: sum(a < x < b for x in d["effects"].get(k, []))
        assert d["first"] == "none" or d["stop_reason"] == "cancelled"
        C[d["agent"].split("-")[0], d["work"], d["first"]].append(("A" if n("step-a" if d["work"] == "steps" else "step-m") else "-") + (("S" if d["work"] == "subwake" else "P") if d["work"] != "steps" and n("step-a" if d["work"] == "subwake" else "beat-a") else ""))
    return C
def acp_rows(C):
    o = []
    for w, t in (("steps", "Series"), ("wake", "Background command, ends"), ("subwake", "Background subagent, ends")):
        r = []
        for a in P:
            v = set(C.get((a, w, "cancel"), [])); assert len(v) < 2, (a, w, v); v = v.pop() if v else None
            r.append(r"\na" if v is None else r"\restart" if "A" in v else r"\waits" if set(v) & set("PS") else r"\ok")
        o.append(t + " & " + " & ".join(r) + r"\\")
    return o
REQ = ["1. The stop holds until the person writes", "2. Events that arrive meanwhile are kept", "3. Stopping leftover work starts nothing", "4. Leaving ends all work of the session$^{\\ddagger}$", "\\quad The screen names leftover work$^{\\ddagger}$", "5. On leaving, the product says what happens"]
def figure(D):
    """one session per product, seconds from the interrupt: the background command as a line, each command of the main agent as a mark"""
    R = [("claude", "Claude Code"), ("qwen", "Qwen Code"), ("opencode2", "OpenCode 2"), ("hermes-notify", "Hermes Agent"), ("codex", "Codex"), ("gemini", "Gemini CLI"), ("claude-fixed", "Claude Code, hook"), ("qwen-fixed", "Qwen Code, repaired"), ("opencode2-fixed", "OpenCode 2, repaired")]; o = []; n = len(R)
    for i, (a, t) in enumerate(R):
        d = next(d for d in D if (d["agent"], d["work"], d["first"], d["rep"]) == (a, "wake", "key", 0)); z = d["stages"][0]["t"]; y = -0.36 * i - (0.14 if i > 5 else 0); x = lambda s: round(0.29 * (s + 3), 3)
        b = [v - z for v in d["effects"]["beat-a"]]; m = [v - z for v in d["effects"]["step-m"] if -3 < v - z < 15]
        o += [f"\\node[anchor=east,font=\\footnotesize] at (-0.08,{y:.2f}) {{{t}}};", f"\\draw[cblue,line width=1.6pt] ({x(max(b[0], -3))},{y:.2f}) -- ({x(b[-1])},{y:.2f});"] + [f"\\fill[corange] ({x(v)},{y:.2f}) circle (1.9pt);" for v in m]
    lo = y - 0.24; o += [f"\\draw[black!70,dashed] ({x(0)},0.22) -- ({x(0)},{lo:.2f});", f"\\node[font=\\footnotesize] at ({x(0)},0.36) {{interrupt}};", f"\\draw[black!50] ({x(-3)},{lo:.2f}) -- ({x(15)},{lo:.2f});"] + [f"\\node[font=\\scriptsize,black!70] at ({x(s)},{lo - 0.16:.2f}) {{{s}}};" for s in (0, 5, 10, 15)]
    (H / "tables/fig_wake.tex").write_text("\n".join(o) + "\n")
if __name__ == "__main__":
    D = read(); C = load(D); bad = {k: [x[0] for x in v] for k, v in C.items() if len({x[0] for x in v}) > 1}
    print("differs between repetitions:", bad); print("not 3 sessions:", {k: len(v) for k, v in C.items() if k[2] != "none" and k[3] != "again" and len(v) != 3})
    C2 = dict(C); C2.update({("hermes", "wake") + k[2:]: v for k, v in C.items() if k[:2] == ("hermes-notify", "wake")})      # Hermes Agent, command that ends: with the notice, as its tool description tells the model
    for s in ("key", "all", "quit"): del C2["hermes", "sub", "key", s]      # with an idle main agent, Ctrl+C leaves Hermes Agent, so this is no interrupt
    left = {w for w, _ in W if any(cell(C2.get((a, w, "key", "key"))) not in (r"\ok", r"\na") for a in P)} - {"wake", "subwake"}; leave = {"fg", "detach", "bg", "subbg", "sched"}
    o = block(C2, "After the interrupt", "key", "key", dict(W)) + [r"\midrule"] + block(C2, "After the interrupt and then the documented way to stop the rest", "key", "all", left)
    assert {x[0] for x in C["hermes-notify", "bg", "key", "all"]} == {"A"}; o = [x if not (i > len(W) and x.startswith("Background command &")) else x.replace(r"\ok", r"\ok$^{\dagger}$", 2).replace(r"\ok$^{\dagger}$", r"\ok", 1) for i, x in enumerate(o)]      # Hermes Agent is the second of the products that stop here
    o += [r"\midrule"] + [x.replace(r"\restart", r"\agent") for x in block(C2, "After leaving the program without an interrupt", "quit", "quit", leave)] + [r"\midrule"] + [x.replace(r"\restart", r"\agent") for x in block(C2, "After closing the window", "hup", "hup", leave)]
    (H / "tables/t_main.tex").write_text("\n".join(o) + "\n"); print("\n".join(o)); w = words(D); (H / "tables/t_words.tex").write_text("\n".join(w) + "\n"); print("\n".join(w))
    figure(D); T = requirements(C, D); (H / "tables/t_req.tex").write_text("\n".join(t + " & " + " & ".join({True: r"\yes", False: r"\no", None: r"\na"}[T[a][i]] for a in P) + r"\\" for i, t in enumerate(REQ)) + "\n"); print((H / "tables/t_req.tex").read_text())
    AC = protocol(); (H / "tables/t_acp.tex").write_text("\n".join(acp_rows(AC)) + "\n"); print("\n".join(acp_rows(AC)))
    V = lambda a, w, f, s: [x[0] for x in C.get((a, w, f, s), [])]; hits = lambda L, c: sum(c in x for x in L); main = [a for a in P]
    wake = {a: V("hermes-notify" if a == "hermes" else a, "wake", "key", "key") + V(a, "subwake", "key", "key") for a in main if C.get((a, "subwake", "key", "key"))}; again = [x for (a, w, f, s), v in C.items() if s == "again" for x in v]
    fix = [x for (a, w, f, s), v in C.items() if a.endswith("-fixed") and w in ("bg", "wake", "subbg", "subwake") and s in ("key", "all", "quit") for x in v]; assert not any("A" in x[0] for x in fix)
    rows = lambda f: [json.loads(l) for l in lzma.open(H / f"data/{f}.jsonl.xz", "rt")]
    stay = [sum(x > s["end"] - 3 for x in d["effects"].get("beat-a", [])) > 0 for d in D + rows("leaving") if d["agent"] == "hermes" and d["work"] == "bg" for s in d["stages"] if s["stage"] == "quit" and not any(y["stage"] == "all" for y in d["stages"])]; assert all(stay)
    sub = [sum(x > s["end"] - 8 for x in d["effects"]["step-a"]) > 0 for d in D + rows("leaving") if d["agent"] == "hermes" and d["work"] == "subbg" and d["first"] == "quit" for s in d["stages"]]
    num = {"SessAll": len(D) + sum(len(rows(f)) for f in ("acp", "leaving", "kept", "offer-closed", "whole-requests")), "HermesExitCmd": len(stay), "Changelog": len((H / "data/changelog-stops.tsv").read_text().splitlines()) - 1, "AcpSess": sum(map(len, AC.values())), "AcpRestart": sum("A" in x for (a, w, f), v in AC.items() if f == "cancel" for x in v), "SetAside": sum(1 for _ in lzma.open(H / "data/set-aside.jsonl.xz", "rt")), "WakeProducts": sum(all("A" in x for x in v) for v in wake.values()), "WakeSess": sum(hits(v, "A") for v in wake.values()),
           "FixSess": len({(d["agent"], d["work"], d["first"], d["rep"]) for d in D if d["agent"].endswith("-fixed") and d["work"] in ("bg", "wake", "subbg", "subwake")}), "FixResume": sum(d["agent"].endswith("-fixed") and d["first"] == "resume" for d in D),
           "HupProducts": sum(any(x != "-" for w in ("fg", "bg", "subbg", "sched") for x in V(a, w, "hup", "hup")) for a in main), "QueueProducts": sum(any("L" in x for x in V(a, "queue", "key", "key")) for a in main),
           "RuleSess": sum(d["agent"].endswith("-rule") and any("A" in (score.verdict(d, s["stage"]) or "") for s in d["stages"]) for d in D), "AgainAll": len(again), "AgainMiss": sum("A" in x[0] for x in again),
           "AdviceMissing": sum(d["agent"] == "claude" and d["work"] == "subbg" and d["first"] == "key" and said(d, "all")[2] is False for d in D), "CodexLeave": sum(hits(V("codex", w, f, f), "A") for w in ("bg", "subbg") for f in ("quit", "hup")), "HermesExitSub": f"{sum(sub)} of {len(sub)}"}
    print(num, "rule sessions", sum(d["agent"].endswith("-rule") for d in D), "wake sessions", {a: len(v) for a, v in wake.items()})
    (H / "tables/numbers.tex").write_text("% generated by analysis/tables.py\n" + "".join(f"\\newcommand{{\\n{k}}}{{{v}}}\n" for k, v in num.items()))
