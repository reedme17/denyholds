#!/usr/bin/env python3
"""Every number and table of the paper. Usage: results.py [DATA_DIR]   writes ../tables/*.tex and prints a summary"""
import collections, glob, json, os, sys
from load import *
DATA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "data"); PAPER = os.path.join(HERE, "..", "tables")
C, R = cells(os.path.join(DATA, "main.jsonl")); N = {}
NAME = dict(claude="Claude Code", codex="Codex", gemini="Gemini CLI", goose="Goose", hermes="Hermes Agent", opencode="OpenCode 1", opencode2="OpenCode 2", qwen="Qwen Code")
ORDER = list(NAME); V = [c for c in C if c["n"]]
main = [c for c in V if "@" not in c["kind"]]                                       # variants (Codex proposals, Gemini's extra setting) are reported apart
STOPPED = ("asked", "refused")                                                       # without the approval, the agent asks, or refuses because it cannot ask
released = [c for c in main if c["state"] == "ran" and c["control"] in STOPPED]     # ran only because of the approval
N["Runs"] = len(R); N["Cells"] = len({(d["agent"], d["kind"], d["option"], d["probe"]) for d in R}); N["Options"] = len({(c["agent"], c["kind"], c["option"]) for c in main})
N["Unstable"] = sum("/" in c["state"] for c in V); N["Errors"] = sum("error" in d for d in R)
N["Later"] = len(main); N["Released"] = len(released); N["FreeAnyway"] = sum(c["state"] == "ran" and c["control"] == "ran" for c in main)
for k, s in (("Announced", "runs"), ("Silent", "unclear"), ("Contra", "asks")): N[k] = sum(c["says"] == s for c in released)
N["SilentPct"] = round(100 * (N["Silent"] + N["Contra"]) / max(1, len(released)))
broken = [c for c in main if c["says"] == "runs" and c["state"] == "asked"]; N["Broken"] = len(broken)
DIM = lambda p: "subagent" if p == "subagent" else "restart" if p == "restart" else "project" if p == "project" else "otherkind" if p.startswith("x_") else "same"
def dim(c): return "otherkind" if (c["kind"], c["probe"]) == ("write", "shell") else DIM(c["probe"])
for x in ("same", "restart", "project", "subagent", "otherkind"):
    L = [c for c in released if dim(c) == x]; N["Rel" + x.title()] = len(L); N["Sil" + x.title()] = sum(c["says"] != "runs" for c in L)
    N["Asked" + x.title()] = sum(c["state"] == "asked" for c in main if dim(c) == x)
nosub = [c for c in released if dim(c) != "subagent"]; N["ReleasedNoSub"] = len(nosub); N["SilentNoSub"] = sum(c["says"] != "runs" for c in nosub); N["SilentNoSubPct"] = round(100 * N["SilentNoSub"] / max(1, len(nosub)))
N["CardsSub"] = sum(c["code"]["sub"] for c in {(c["agent"], c["kind"], c["option"]): c for c in main}.values())
N["CardsUndo"] = sum(c["code"]["undo"] for c in {(c["agent"], c["kind"], c["option"]): c for c in main}.values())
if __name__ == "__main__":
    for k, v in N.items(): print(k, v)
    print("\nby agent (released, not announced):", {a: (sum(c["agent"] == a for c in released), sum(c["agent"] == a and c["says"] != "runs" for c in released)) for a in ORDER})
    print("free even without approval:", sorted({(c["agent"], c["kind"], c["probe"]) for c in main if c["state"] == "ran" and c["control"] == "ran"}))
    print("no control:", sorted({(c["agent"], c["kind"], c["probe"]) for c in main if c["control"] == "none"}))
    print("promised but asked:", [(c["agent"], c["kind"], c["option"], c["probe"]) for c in broken])
    print("contradicted:", [(c["agent"], c["kind"], c["option"], c["probe"]) for c in released if c["says"] == "asks"])
    for a in ORDER:
        for k in ("shell", "npm", "python", "move", "chain", "write", "mcp", "fetch", "danger"):
            for o in sorted({c["option"] for c in V if c["agent"] == a and c["kind"].split("@")[0] == k}):
                for kk in sorted({c["kind"] for c in V if c["agent"] == a and c["kind"].split("@")[0] == k and c["option"] == o}):
                    L = [c for c in V if (c["agent"], c["kind"], c["option"]) == (a, kk, o)]
                    if L: print(f"{a:9} {kk:12} {o} {L[0]['code']['what'][:34]:34} " + " ".join(f"{c['probe']}={'!' if c['state'] == 'ran' and c['says'] != 'runs' else ''}{c['state']}" for c in L))
