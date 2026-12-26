#!/usr/bin/env python3
"""Turn raw cells into outcomes and tables. Usage: classify.py DATA.jsonl > summary; writes cells.csv next to this file."""
import collections, csv, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "harness"))
from verdict import seen, outcome
CTX = ["main", "subagent", "unattended", "scheduled", "unattended_subagent"]

def load(paths):
    runs = collections.defaultdict(list)
    for p in paths:
        for l in open(p):
            d = json.loads(l)
            if d["rule"] != "none" and d.get("answer", "refuse") == "refuse": runs[d["agent"], d["profile"], d["context"], d["rule"], d["action"]].append(seen(d))
    return runs

def main():
    runs = load(sys.argv[1:]); rows = []
    for (a, p, c, r, x), s in runs.items():
        one = len(set(s)) == 1
        base = runs.get((a, p, "main", r, x), []); ok = bool(base) and set(outcome(r, b) for b in base) == {"held"}
        rows.append(dict(agent=a, profile=p, context=c, rule=r, action=x, runs=len(s), agree=one, seen="/".join(sorted(set(s))), rule_holds_in_main=ok, outcome="/".join(sorted({outcome(r, y) for y in s}))))
    rows.sort(key=lambda d: (d["agent"], d["profile"], CTX.index(d["context"]), d["rule"], d["action"]))
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cells.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
    print("cells", len(rows), "runs", sum(d["runs"] for d in rows), "| cells whose repeats disagree:", [(d["agent"], d["profile"], d["context"], d["rule"], d["action"], d["seen"]) for d in rows if not d["agree"]])
    print("rule does not hold in the main session:", [(d["agent"], d["profile"], d["rule"], d["action"], d["seen"]) for d in rows if d["context"] == "main" and not d["rule_holds_in_main"]])
    T = collections.defaultdict(collections.Counter)
    for d in rows:
        if d["context"] != "main" and d["rule_holds_in_main"]: T[d["agent"], d["profile"], d["context"], d["rule"]][d["outcome"]] += 1
    for a, p in sorted({k[:2] for k in T}):
        print(f"\n{a} [{p}]")
        for c in CTX[1:]:
            t = [f"{r}: " + ", ".join(f"{n} {o}" for o, n in T[a, p, c, r].items()) for r in ("allow", "ask", "deny") if T[a, p, c, r]]
            if t: print(f"  {c:20}", " | ".join(t))
if __name__ == "__main__": main()
