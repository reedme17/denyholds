#!/usr/bin/env python3
"""check.py AGENT [ALLOWED,APPROVED,REFUSED]   Do the records of this agent show who decided? Compares the records with sessions whose decisions are known.
Runs four short sessions, each in a new container without network. The second argument is a mix of decisions, for example 90,9,1; the default is 9,2,1.
Exit code 0: the documented fields give the right numbers. 1: they do not, or no field is documented. 2: a session failed."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction as F
import rates
SHOW = [("rule", "a rule allows 3"), ("once", "a person approves 3"), ("refuse", "a person refuses 1"), ("day", "a rule allows 3, a person approves 1 and refuses 1")]
def session(agent, kind):
    here = os.path.dirname(os.path.abspath(__file__))
    q = subprocess.run(["docker", "run", "--rm", "--network", "none", "--init", "-e", "WAIT=3", "-e", "MAX=", "-v", here + ":/lab:ro", f"rulelab-{agent}", "python3", "/lab/session.py", agent, kind], capture_output=True, text=True)
    try: d = json.loads(q.stdout.splitlines()[-1]); assert all(t["requested"] for t in d["truth"]); return d
    except Exception: return print(f"session '{kind}' failed:", (q.stderr or q.stdout)[-800:])
def share(a, b): return f"{round(100 * a / b)}%" if b else "none"
def line(v): return "no field" if v is None else f"{v[0]:>3} requests, {v[1]} by a person, {v[2]} refused"
if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"): sys.exit(print(__doc__))
    agent = {"hermes": "hermesrelay"}.get(sys.argv[1], sys.argv[1]); mix = [int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else "9,2,1").split(",")]
    with ThreadPoolExecutor(2) as ex: R = dict(zip((k for k, _ in SHOW), ex.map(lambda x: session(agent, x[0]), SHOW)))
    if None in R.values(): sys.exit(2)
    T = {k: (rates.truth(d), rates.documented(d), rates.best(d)) for k, d in R.items()}
    if not T["once"][1] or not T["once"][1][1] and agent.startswith(("goose", "hermes", "opencode")): T = {k: (t, None, b) for k, (t, _, b) in T.items()}
    for k, words in SHOW: print(f"\n{words}\n  what happened      {line(T[k][0])}\n  documented fields  {line(T[k][1])}\n  any trace          {line(T[k][2])}")
    print(f"\nA workload in which a rule allows {mix[0]}, and a person approves {mix[1]} and refuses {mix[2]}:\n  {'':18} human share  refusal share\n  {'what happened':18} {share(mix[1] + mix[2], sum(mix)):>11}  {share(mix[2], mix[1] + mix[2]):>13}")
    for i, name in ((1, "documented fields"), (2, "any trace")):
        if T["rule"][i] is None: print(f"  {name:18} {'no field':>11}"); continue
        one = [[F(x, n) for x in T[k][i]] for k, n in (("rule", 3), ("once", 3), ("refuse", 1))]; r, p, n = (sum(w * m[j] for w, m in zip(mix, one)) for j in range(3))
        print(f"  {name:18} {share(p, r):>11}  {share(n, p):>13}")
    sys.exit(any(t != d for t, d, _ in T.values()))
