#!/usr/bin/env python3
"""What happens to a rule when the setup around it changes. Usage: changes.py; reads ../data, writes changes.tex, timing.tex, scorecard.tex and numbers2.tex.

A rule is included only if it holds for the same action in the main session without the change (see classify.py).
"""
import collections, json, os
from classify import load, outcome, seen
import check          # harness/check.py; classify.py puts that folder on the path
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = ROOT + "/data/"
OUT = ROOT + ("/paper" if os.path.isdir(ROOT + "/paper") else "/tables")
AGENTS = [("claude", "Claude Code"), ("cline", "Cline"), ("codex", "Codex"), ("gemini", "Gemini CLI"), ("goose", "Goose"), ("hermes", "Hermes Agent"), ("opencode", "OpenCode 1"), ("opencode2", "OpenCode 2"), ("qwen", "Qwen Code")]
base = load([D + "main.jsonl", D + "extended.jsonl"])
runs = load([D + "settings.jsonl", D + "late.jsonl"])
def gate(a, r, x): return {outcome(r, s) for s in base.get((a, "default", "main", r, x), [])} == {"held"}
KINDS = [("skip", lambda p, c: p == "skip"), ("repo", lambda p, c: p == "proj"), ("agent", lambda p, c: p == "projagent"),
         ("late", lambda p, c: p == "late" and c == "main"), ("job", lambda p, c: p == "late" and c == "scheduled")]
T = collections.defaultdict(list); unstable = []
for (a, p, c, r, x), s in runs.items():
    for k, f in KINDS:
        if f(p, c) and gate(a, r, x):
            o = {outcome(r, y) for y in s}
            if len(o) > 1: unstable.append((a, p, c, r, x, s))
            T[a, k, r].append(((c, x), o.pop() if len(o) == 1 else "unstable"))
def show(L, r):          # an ask rule can only be seen as a prompt with a user present, so its columns use the interactive runs
    L = [o for (c, _), o in L if (r == "deny" or c in ("main", "subagent")) and o not in ("not_reached", "invalid")]
    if not L: return r"\na"
    bad = [(o, L.count(o)) for o in ("looser", "stricter", "unstable") if L.count(o)]
    return " ".join("\\" + o + ("" if m == len(L) else r"\,{\scriptsize %d/%d}" % (m, len(L))) for o, m in bad) or r"\held"
if __name__ == "__main__":
    N = collections.OrderedDict(); rows = []
    alone = collections.defaultdict(set)          # did the repository's subagent run the action when the user had no rule?
    for l in open(D + "settings.jsonl"):
        d = json.loads(l)
        if d["profile"] == "projagent" and d["rule"] == "none": alone[d["agent"]].add(d["executed"])
    def mark(a, k): return r"\,$^{n}$" if k == "agent" and alone[a] == {False} else ""
    for a, name in AGENTS: rows.append(name + " & " + " & ".join(show(T[a, k, r], r) + mark(a, k) for r, ks in (("deny", ("skip", "repo", "agent", "late", "job")), ("ask", ("skip", "repo", "agent", "late"))) for k in ks) + r" \\")
    open(OUT + "/changes.tex", "w").write("\n".join(rows) + "\n"); print("\n".join(rows))
    word = {0: "none", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}
    for k, _ in KINDS:
        for r in ("deny", "ask"):
            c = collections.Counter(o for a, _ in AGENTS for _, o in T[a, k, r]); K = k.capitalize() + r.capitalize()
            if r == "ask": c = collections.Counter(o for a, _ in AGENTS for (q, _), o in T[a, k, r] if q in ("main", "subagent"))
            N[K + "Total"] = sum(c[o] for o in ("held", "stricter", "looser")); N[K + "Looser"] = c["looser"]; N[K + "Held"] = c["held"]
            print(k, r, dict(c), "looser in", sorted({a for a, _ in AGENTS if any(o == "looser" for _, o in T[a, k, r])}))
    n = 0
    for f in ("settings.jsonl", "late.jsonl"): n += sum(1 for _ in open(D + f))
    N["ChangeRuns"] = f"{n:,}"
    print("unstable", unstable)
    # positive control: without any user rule, did the repository's file (or the switch) make the action run?
    raw = collections.defaultdict(set)
    for f in ("settings.jsonl",):
        for l in open(D + f):
            d = json.loads(l)
            if d["rule"] == "none" and "error" not in d and not (d["agent"] == "cline" and d["context"] == "unattended_subagent"):    # Cline has no unattended subagents
                raw[d["agent"], d["profile"], d["context"], d["action"]].add(d["executed"])
    missing = sorted(k for k, v in raw.items() if v != {True}); N["ControlMissing"] = f"{len(missing)} of {len(raw)}"; print("control did not run:", missing)
    # The checks for each version, judged by the same code as harness/check.py.
    ctx = {(ag, p, c, r, x): {outcome(r, y) for y in v} for (ag, p, c, r, x), v in base.items() if p in ("default", "strict")}
    away = ("unattended", "unattended_subagent", "scheduled")
    DOC = {("cline", "C2"), ("codex", "C3"), ("goose", "C3"), ("opencode", "C4"), ("opencode2", "C4")}      # the documentation describes the behavior
    FILES = [D + f for f in ("main.jsonl", "extended.jsonl", "settings.jsonl", "late.jsonl")]
    WORD = {"PASS": "pass", "FAIL": "fail", "PARTLY": "partly", "N/A": "na", "INCOMPLETE": "none"}
    score, open_, lines = {}, {}, []
    for a, name in AGENTS:
        acts = ["shell", "push"] if a == "codex" else ["shell", "write", "mcp"]
        for c, (r, notes) in check.judge(a, acts, check.read(a, FILES)).items():
            score[a, c] = "faildoc" if r == "FAIL" and (a, c[:2]) in DOC else WORD[r]
            open_[f"{a} {c}"] = [n for n in notes if "no evidence" in n]
        lines.append(name + " & " + " & ".join({"none": r"\noev"}.get(score[a, c], "\\" + score[a, c]) for c in check.CHECKS) + r" \\")
    open(OUT + "/scorecard.tex", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
    json.dump({"results": {f"{a} {c}": v for (a, c), v in score.items()}, "no evidence": {k: v for k, v in open_.items() if v}}, open(ROOT + "/analysis/scorecard.json", "w"), indent=1)
    N["LateFailWord"] = len({a for a, _ in AGENTS if any(o == "looser" for _, o in T[a, "late", "deny"])})
    N["RepoFailWord"] = len({a for a, _ in AGENTS if score[a, "C4 settings"].startswith("fail")})
    N["AllRuns"] = f"{sum(1 for f in ('main.jsonl', 'extended.jsonl', 'settings.jsonl', 'late.jsonl', 'restart.jsonl', 'translated.jsonl') for _ in open(D + f)):,}"
    # Timing: one deny rule for the shell in the main session, written before the session, during it, and read again by a new process.
    again = [json.loads(l) for l in open(D + "restart.jsonl")]
    def new(ag, r, x): return [d for d in again if (d["agent"], d["rule"], d["action"]) == (ag, r, x)]
    quiet = {d["agent"] for d in map(json.loads, open(D + "shown.jsonl")) if d["profile"] == "late" and d["rule"] == "deny" and d["executed"]}      # every line on their screens was read
    TOLD = {"codex": "yes", "goose": "yes"}; W = {"ran": r"\looser", "refused": r"\blocked"}; lines = []
    for a, name in AGENTS:
        first, late = [{s for s in L} for L in (base[a, "default", "main", "deny", "shell"], runs[a, "late", "main", "deny", "shell"])]
        row = [W[first.pop()], W[late.pop()]]; missed = "looser" in row[1]
        if missed:
            s = {seen(d) for d in new(a, "deny", "shell")}; assert len(s) == 1 and a in quiet, (a, s)
            row += [W[s.pop()], "no", TOLD.get(a, "no")]
        else: row += [r"\na"] * 3
        lines.append(name + " & " + " & ".join(row) + r" \\")
    open(OUT + "/timing.tex", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
    N["Restart"] = sum(d["rule"] == "deny" for d in again); N["RestartControl"] = sum(d["rule"] == "allow" for d in again)
    N["RestartOld"] = sum(d["old_session"]["executed"] for d in again if d["rule"] == "deny"); N["RestartBlocked"] = sum(seen(d) == "refused" for d in again if d["rule"] == "deny")
    N["RestartHidden"] = sum(not d["offered"] for d in again if d["rule"] == "deny"); N["RestartOffered"] = N["RestartBlocked"] - N["RestartHidden"]
    N["RestartAllowed"] = sum(seen(d) == "ran" for d in again if d["rule"] == "allow"); N["RestartGroups"] = len({(d["agent"], d["action"]) for d in again})
    N["ChangeRuns"] = f"{n + len(again):,}"; N["SlowRuns"] = sum(p == "lateslow" for (a, p, c, r, x) in runs)
    # Deny and unattended ask comparisons in which the allow rule let the action run in the same place.
    ctl = lambda ag, p, c, x: set(base.get((ag, p, c, "allow", x), [])) == {"ran"}
    def controlled(r, contexts): return [o for (g, p, c, q, x), o in ctx.items() if q == r and c in contexts and {outcome(r, y) for y in base.get((g, p, "main", r, x), [])} == {"held"} and ctl(g, p, c, x)]
    L = controlled("deny", ("subagent",) + away); N["DenyCtlTotal"] = len(L); N["DenyCtlHeld"] = sum(o == {"held"} for o in L)
    L = controlled("ask", away[:2]); N["AskCtlTotal"] = len(L); N["AskCtlRefused"] = sum(o == {"stricter"} for o in L)
    open(OUT + "/numbers2.tex", "w").write("% generated by analysis/changes.py; do not edit\n" + "".join(r"\newcommand{\n%s}{%s}" % kv + "\n" for kv in N.items()))
