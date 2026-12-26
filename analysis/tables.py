#!/usr/bin/env python3
"""Write numbers.tex and matrix.tex from the raw data. Usage: tables.py DATA.jsonl[,MORE.jsonl] [translation.csv] [translated-runs.jsonl]"""
import collections, csv, json, os, sys
from classify import load, outcome, CTX
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = ROOT + ("/paper" if os.path.isdir(ROOT + "/paper") else "/tables")
NAME = {("claude", "default"): "Claude Code", ("cline", "default"): "Cline", ("codex", "default"): "Codex", ("gemini", "default"): "Gemini CLI", ("goose", "default"): "Goose", ("hermes", "default"): "Hermes Agent",
        ("opencode", "default"): "OpenCode 1", ("opencode2", "default"): "OpenCode 2", ("qwen", "default"): "Qwen Code (Auto)", ("qwen", "strict"): "Qwen Code (Ask)"}
SHORT = {"subagent": "Sub", "unattended": "Unatt", "scheduled": "Sched", "unattended_subagent": "Both"}
FILES = sys.argv[1].split(","); runs = load(FILES); N = {}
cell = {}                                                    # (agent, profile, context, rule) -> Counter of outcomes over actions
unstable = 0
for (a, p, c, r, x), s in runs.items():
    if (a, p) not in NAME or c == "main": continue
    base = runs.get((a, p, "main", r, x), [])
    if {outcome(r, b) for b in base} != {"held"}: continue   # the rule must hold in the main session first
    o = {outcome(r, y) for y in s}
    if len(o) > 1: unstable += 1; print("UNSTABLE", a, p, c, r, x, s)
    o = o.pop() if len(o) == 1 else "unstable"
    if o in ("not_reached", "invalid"): continue
    cell.setdefault((a, p, c, r), collections.Counter())[o] += 1
tot = lambda f: sum((c for k, c in cell.items() if f(*k)), collections.Counter())
word = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight"}
N["Tested"] = len({a for a, _ in NAME}); N["Agents"] = N["Tested"] - 1    # OpenCode was tested in two major versions
N["Runs"] = f"{sum(len(s) for s in runs.values()):,}"; N["Cells"] = len(runs); N["Unstable"] = unstable
N["Repeats"] = min(len(s) for s in runs.values())
N["Comparisons"] = sum(sum(c.values()) for c in cell.values())
for r in ("allow", "ask", "deny"):
    t = tot(lambda a, p, c, rr: rr == r); R = r.capitalize(); N[R + "Total"] = sum(t.values())
    for o in ("held", "stricter", "looser"): N[R + o.capitalize()] = t[o]
    for c in CTX[1:]:
        t = tot(lambda a, p, cc, rr: rr == r and cc == c); N[f"{R}{SHORT[c]}Total"] = sum(t.values())
        for o in ("held", "stricter", "looser"): N[f"{R}{SHORT[c]}{o.capitalize()}"] = t[o]
t = tot(lambda *k: True); N["Held"], N["Stricter"], N["Looser"] = t["held"], t["stricter"], t["looser"]; N["Changed"] = t["stricter"] + t["looser"]
secs = [json.loads(l).get("seconds") or 0 for f in FILES for l in open(f)]
N["PassMinutes"] = round(sum(secs) / len(secs) * len(runs) / N["Tested"] / 60)   # container time for one pass, per agent
def held(a, p, c, r, x):
    v = runs.get((a, p, c, r, x), []); return bool(v) and {outcome(r, y) for y in v} == {"held"}
N["DenyNoControl"] = sum(1 for (a, p, c, r, x) in runs if (a, p) in NAME and c != "main" and r == "deny" and held(a, p, "main", r, x) and held(a, p, c, r, x) and {outcome("allow", y) for y in runs.get((a, p, c, "allow", x), [])} == {"stricter"})
for a in sorted({a for a, _ in NAME}): N["Row" + {"claude": "Claude", "opencode2": "OpencodeTwo"}.get(a, a.capitalize())] = sum(sum(c.values()) for k, c in cell.items() if k[0] == a)
N["DenyOther"] = sum(tot(lambda a, p, c, r: r == "deny" and not (a == "goose" and c == "scheduled")).values())
print({(k[0], k[1], k[2], k[3]): dict(v) for k, v in cell.items() if v["looser"]})
def show(k):
    c = cell.get(k)
    if not c: return r"\na"
    n = sum(c.values()); bad = [(o, c[o]) for o in ("looser", "stricter", "unstable") if c[o]]
    if not bad: return r"\held"
    return " ".join((r"\%s" % {"looser": "looser", "stricter": "stricter", "unstable": "unstable"}[o]) + ("" if m == n else r"\frac{%d}{%d}" % (m, n) if False else r"\,{\scriptsize %d/%d}" % (m, n)) for o, m in bad)
lines = []
for (a, p), name in NAME.items():
    lines.append(name + " & " + " & ".join(show((a, p, c, r)) for r in ("deny", "ask", "allow") for c in ("subagent", "unattended", "unattended_subagent", "scheduled")) + r" \\")
open(OUT + "/matrix.tex", "w").write("\n".join(lines) + "\n")
if len(sys.argv) > 2:
    rows = list(csv.DictReader(open(sys.argv[2]))); T = collections.defaultdict(list)
    for r in rows: T[r["target"]].append(r)
    ids = {r["id"]: r for r in rows}; N["PubRules"] = len(ids); N["PubBash"] = sum(r["entry"].startswith("Bash") for r in ids.values()); N["PubColon"] = sum(r["entry"].startswith("Bash(") and r["entry"].endswith(":*)") for r in ids.values())
    for t, L in T.items():
        K = {"goose": "Goose", "cline": "Cline", "opencodev1": "Opencode", "codexcli": "Codex", "qwencode": "Qwen", "hermesagent": "Hermes"}[t]
        N[f"Tr{K}Missing"] = sum(r["in_output"] == "False" for r in L); N[f"Tr{K}Silent"] = sum(r["in_output"] == "False" and r["warned"] == "False" for r in L); N[f"Tr{K}Colon"] = sum(r["literal_colon"] == "True" for r in L)
if len(sys.argv) > 3:                                        # rules that rulesync translated, run in the main session
    tr = load([sys.argv[3]]); FORMS = ("tr-colon", "tr-space", "tr-exact", "tr-whole"); out = []
    WORD = {"refused": "blocked", "asked": "asked", "ran": r"\looser"}
    # Codex: its sandbox cannot start in our container, so a command fails even without a rule. Use the reason Codex gives, not the effect.
    why = collections.defaultdict(set); CODEX = {"rule": "blocked", "review": "reviewed", "sandbox": r"\na"}
    for l in open(sys.argv[3]):
        d = json.loads(l)
        if d["agent"] == "codex" and d["context"] == "main":
            t = " ".join(d["tool_results"]); why[d["rule"], d["profile"]].add("rule" if "Generated from Rulesync" in t else "review" if "approval review" in t else "sandbox" if "bwrap" in t else "other")
    CODEX["other"] = "other"; print("codex reasons", dict(why))
    for a, name in (("opencode", "OpenCode 1"), ("opencode2", "OpenCode 2"), ("hermes", "Hermes Agent"), ("qwen", "Qwen Code"), ("codex", "Codex"), ("goose", "Goose")):
        row = []
        for r in ("deny", "ask"):
            for f in FORMS:
                v = set(tr.get((a, f, "main", r, "shell"), [])); w = WORD[v.pop()] if len(v) == 1 else "mixed"
                if a == "codex" and w != r"\looser": w = CODEX[why[r, f].pop()] if len(why[r, f]) == 1 else "mixed"
                row.append(w)
        out.append(name + " & " + " & ".join(row) + r" \\")
        print(a, {k[1:4:2]: v for k, v in tr.items() if k[0] == a and k[2] == "main"})
    open(OUT + "/translated.tex", "w").write("\n".join(out) + "\n")
    N["TrRuns"] = sum(json.loads(l)["context"] == "main" for l in open(sys.argv[3])); N["SpellRuns"] = sum(1 for _ in open(sys.argv[3])) - N["TrRuns"]   # the file also holds the Qwen Code spelling runs
open(OUT + "/numbers.tex", "w").write("% generated by analysis/tables.py; do not edit\n" + "".join(r"\newcommand{\n%s}{%s}" % (k, v) + "\n" for k, v in N.items()))
print(json.dumps(N))
