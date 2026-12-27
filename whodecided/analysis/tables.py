"""tables.py   Reads data/*.jsonl.xz and writes every number and table of the paper to tables/."""
import collections, glob, json, lzma, os, pathlib, sys
from fractions import Fraction as F
H = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(H))
import rates
P = "claude qwen opencode2 opencode codex gemini goose hermes".split()
NAME = dict(claude="Claude Code", qwen="Qwen Code", opencode2="OpenCode 2", opencode="OpenCode 1", codex="Codex", gemini="Gemini CLI", goose="Goose", hermes="Hermes Agent")
SHOW = [("once", "Person approves"), ("refuse", "Person refuses"), ("lasting", "Lasting approval"), ("rule", "Rule allows"), ("deny", "Rule refuses"), ("mode", "No-prompt mode"), ("switch", "Mode turned on midway"), ("hook", "Hook allows"),
        ("review", "Reviewer allows"), ("review_no", "Reviewer refuses"), ("alone_ask", "Nobody present"), ("alone_rule", "Nobody, rule allows"), ("alone_deny", "Nobody, rule refuses"), ("alone_mode", "Nobody, no-prompt mode"), ("sub", "Subagent, person"), ("sub_rule", "Subagent, rule"), ("mcp", "MCP tool, person"), ("mcp_rule", "MCP tool, rule"),
        ("overrule", "Person refuses 2 of 3"), ("day", "Mixed, 5 requests"), ("mix6", "Mixed, 6 requests"), ("mix12", "Mixed, 12 requests")]
if (H / "data/mixes.jsonl.xz").exists(): SHOW = SHOW[:-3] + [("mix2", "Mixed, 2 requests")] + SHOW[-3:-1] + [("mix10", "Mixed, 10 requests"), SHOW[-1]]
MIX = {"mix2": (0, 1, 1), "day": (3, 1, 1), "mix6": (2, 2, 2), "mix10": (8, 1, 1), "mix12": (9, 2, 1)}
def load(*names):
    C = collections.defaultdict(list); bad = []
    for n in names:
        for f in sorted(glob.glob(str(H / f"data/{n}.jsonl.xz"))):
            for d in map(json.loads, lzma.open(f, "rt")):
                if "error" in d or not all(t["requested"] for t in d["truth"]): bad.append((d["agent"], d["scenario"], d["rep"])); continue
                C[rates.product(d), d["scenario"]].append((rates.truth(d), rates.documented(d), rates.best(d)))
    return C, bad
def kinds(t, r):
    """the errors of one reading: person's decisions lost, others' decisions counted as the person's, requests lost"""
    if r is None: return ("none",)
    e = []
    if r[1] > t[1]: e.append("added")
    if r[1] < t[1]: e.append("lost")
    if r[0] < t[0]: e.append("missing")
    if not e and r != t: e.append("other")
    return tuple(e)
def cell(v, k):
    if not v: return r"\na"
    e = {kinds(x[0], x[k]) for x in v}
    if e == {("none",)}: return r"\nof"
    u = {y for x in e for y in x}
    return r"\ok" if not u else r"\added" if u == {"added"} else r"\lost" if "lost" in u and "added" not in u else r"\gone" if u == {"missing"} else r"\other"
def pct(a, b): return "none" if not b else f"{round(100 * a / b)}\\%"
def per(C, a, k):
    """what one request allowed by rule, approved, refused adds to (requests, person, refused)"""
    one = lambda s: C[a, s][0][k]
    if any(not C.get((a, s)) or one(s) is None for s in ("rule", "once", "refuse")): return None
    return [tuple(F(x, 3) for x in one("rule")), tuple(F(x, 3) for x in one("once")), tuple(map(F, one("refuse")))]
def predict(m, w): return tuple(sum(n * v[i] for n, v in zip(w, m)) for i in range(3))
def figure(C):
    """the refusal share that the records show, when the person always refuses half and rules settle more and more of the requests"""
    def line(a, k): return [(F(MIX[s][0], sum(MIX[s])), F(v[0][k][2], v[0][k][1])) for s in ("mix2", "mix6", "day", "mix10") if (v := C.get((a, s))) and v[0][k][1]]
    L = [("truth", "Truth", 0, "claude", "dashed,black!65", "mark=none"), ("gemini", "Gemini CLI", 1, "gemini", "cblue", "mark=*"), ("codex", "Codex", 1, "codex", "corange", "mark=square*"), ("goose", "Goose and Hermes Agent", 2, "goose", "caqua", "mark=triangle*")]
    assert line("goose", 2) == line("hermes", 2); o = []
    for key, _, k, a, col, mark in L: o.append(f"\\addplot[{col},thick,{mark},mark size=1.8pt] coordinates {{" + " ".join(f"({float(100 * x):.4g},{float(100 * y):.4g})" for x, y in line(a, k)) + "};")
    (H / "tables/fig_mix.tex").write_text("\n".join(o) + "\n")
def extra(C, X, R):
    """numbers that come from the follow-up files"""
    k = {}; Z = lambda f: [json.loads(l) for l in lzma.open(H / f"data/{f}.jsonl.xz", "rt")]; have = lambda f: (H / f"data/{f}.jsonl.xz").exists()
    k["SessAll"] = f"{sum(sum(1 for _ in lzma.open(f, 'rt')) for f in glob.glob(str(H / 'data/*.jsonl.xz'))):,}"
    h = [d for d in Z("max") if d["agent"].startswith("hermes")]; bad = {d["scenario"] for d in h if rates.documented(d)[1:] != rates.truth(d)[1:]}
    k["MarksAll"], k["MarksWrong"], k["MarksRight"] = (n := len({d["scenario"] for d in h})), len(bad), n - len(bad); print("Hermes, plain count of the marks, wrong in", bad)
    lost = [d for f in ("main", "flush1") for d in Z(f) if d["agent"] == "opencode" and d["scenario"].startswith("alone")]; assert all(rates.best(d)[0] == 0 for d in lost); k["FlushLost"] = len(lost)
    kept = Z("flush2"); assert all(rates.best(d)[0] == 1 for d in kept); k["FlushKept"] = len(kept)
    k["SessExtra"] = f"{sum(sum(1 for _ in lzma.open(f, 'rt')) for f in glob.glob(str(H / 'data/*.jsonl.xz')) if not f.endswith(('main.jsonl.xz', 'refuse.jsonl.xz', 'mixes.jsonl.xz'))):,}"
    return k
if __name__ == "__main__":
    C, bad = load("main", "refuse", "mixes"); X, bx = load("max"); R, br = load("fixed"); N = {}
    print("problems", bad, bx, br); print("short", {k: len(v) for k, v in C.items() if len(v) != 3})
    unstable = {k: v for k, v in C.items() if len(set(v)) > 1}; print("not the same each time", unstable)
    DOC = [a for a in P if C[a, "once"][0][1]]; out = []
    for s, l in SHOW:
        out.append(l + " & " + " & ".join(cell(C.get((a, s)), 1) for a in DOC) + " && " + " & ".join(cell(C.get((a, s)), 2) for a in P) + r"\\" + (r"\addlinespace" if s in ("lasting", "hook", "review_no", "alone_mode", "mcp_rule") else ""))
    (H / "tables/t_cells.tex").write_text("\n".join(out) + "\n")
    print("\nwrong cells"); 
    for a in P:
        c = {s: v for (b, s), v in C.items() if b == a}; w = [sorted(s for s, v in c.items() if any(x[k] != x[0] for x in v)) for k in (1, 2)]
        print(f"{a:10} of {len(c)}: documented {len(w[0]) if c['once'][0][1] else '-'} {w[0] if c['once'][0][1] else ''} | best {len(w[1])} {w[1]}")
    print("\nmodel"); hit = collections.Counter(); tot = collections.Counter(); rows = []
    for a in P:
        line = [NAME[a]]; t, r, b = C[a, "mix12"][0]
        for k in (1, 2):
            m = per(C, a, k)
            if m is None: continue
            print(a, ("", "documented", "best")[k], [tuple(map(str, x)) for x in m])
            for s, w in MIX.items():
                for x in C.get((a, s), []): tot[k] += 1; ok = predict(m, w) == x[k]; hit[k] += ok; (ok or print("   MISS", a, s, k, "predicted", tuple(map(str, predict(m, w))), "measured", x[k]))
        q = r; line.append("no field & no field" if q is None else f"{pct(q[1], q[0])} & {pct(q[2], q[1])}"); line.append(f"{pct(b[1], b[0])} & {pct(b[2], b[1])}")
        rows.append(" & ".join(line) + r"\\")
    (H / "tables/t_mix.tex").write_text("\n".join(rows) + "\n"); print("predictions right", dict(hit), "of", dict(tot))
    print("\nwith every setting"); [print(a, s, set(v), "" if all(x[0] == x[2] for x in v) else "WRONG") for (a, s), v in X.items() if any(x[0] != x[2] or x[1] != x[0] for x in v)]
    print("sessions", {n: sum(len(v) for v in c.values()) for n, c in (("main", C), ("max", X), ("fixed", R))})
    print("\nrepaired"); [print("WRONG", a, s, v) for (a, s), v in R.items() if any(x[1] != x[0] for x in v)]
    n = {}
    def macro(k, v): n[k] = f"{v:,}" if isinstance(v, int) else v
    wr = lambda k, a: sum(any(x[k] != x[0] for x in v) for (b, _), v in C.items() if b == a); al = lambda a: sum(b == a for b, _ in C)
    macro("SessMain", sum(map(len, C.values()))); macro("CellsMain", len(C)); macro("Unstable", len(unstable)); macro("PredAll", sum(tot.values())); macro("Pred", sum(tot.values())); macro("PredHit", sum(hit.values()))
    for a, m in (("codex", "Codex"), ("gemini", "Gemini"), ("goose", "Goose"), ("hermes", "Hermes"), ("opencode", "OpenOne"), ("opencode2", "OpenTwo"), ("claude", "Claude"), ("qwen", "Qwen")):
        macro("All" + m, al(a)); macro("Best" + m, wr(2, a))
        if a in DOC: macro("Doc" + m, wr(1, a))
    macro("DocRight", sum(wr(1, a) == 0 for a in DOC)); macro("BestRight", sum(wr(2, a) == 0 for a in P))
    macro("SessMax", sum(map(len, X.values()))); macro("SessFixed", sum(map(len, R.values()))); macro("CellsFixed", len(R)); macro("FixedWrong", sum(any(x[1] != x[0] for x in v) for v in R.values()))
    for a, m in (("gemini", "Gemini"), ("hermes", "Hermes")): macro("CellsFixed" + m, sum(b == a for b, _ in R)); macro("FixedWrong" + m, sum(any(x[1] != x[0] for x in v) for (b, _), v in R.items() if b == a))
    n.update(extra(C, X, R))
    if C.get(("gemini", "mix10")): figure(C)
    (H / "tables/numbers.tex").write_text("% generated by analysis/tables.py\n" + "".join(f"\\newcommand{{\\n{k}}}{{{v}}}\n" for k, v in n.items()))
