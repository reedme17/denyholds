#!/usr/bin/env python3
"""Run many cells in parallel, each in a fresh container without network. Runs inside the lab VM.

run.py OUT.jsonl REPEATS WORKERS CELL [CELL ...]   where CELL is agent:context:rule:action[:profile[:answer]]
and any field may be a comma-separated list. Cells already in OUT are skipped, so a run can be resumed.
"""
import itertools, json, os, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
out, reps, workers = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
key = lambda d: (d["agent"], d["context"], d["rule"], d["action"], d["profile"], d["answer"], d["rep"])
done = {key(json.loads(l)) for l in open(out)} if os.path.exists(out) else set()
jobs = []
for spec in sys.argv[4:]:
    f = (spec.split(":") + ["default", "refuse"][len(spec.split(":")) - 4:])[:6]
    jobs += [(*c, r) for r in range(reps) for c in itertools.product(*[x.split(",") for x in f])]
jobs = [j for j in dict.fromkeys(jobs) if j not in done]; lock = threading.Lock(); t0 = time.time()
def one(j):
    a, c, r, x, p, ans, rep = j
    cmd = ["docker", "run", "--rm", "--network", "none", "--init", "-e", f"ANSWER={ans}", "-v", os.path.dirname(os.path.abspath(__file__)) + ":/lab:ro", f"rulelab-{a}", "python3", "/lab/cell.py", a, c, r, x, p]
    for attempt in range(3):                # a run in which the agent never reached the model says nothing; try again
        q = subprocess.run(cmd, capture_output=True, text=True)
        try: d = json.loads(q.stdout.splitlines()[-1])
        except Exception: d = dict(agent=a, context=c, rule=r, action=x, profile=p, answer=ans, error=(q.stderr or q.stdout)[-800:])
        d["attempt"] = attempt
        if d.get("markers"): break
    d["rep"] = rep
    with lock: open(out, "a").write(json.dumps(d) + "\n")
with ThreadPoolExecutor(workers) as ex: list(ex.map(one, jobs))
print(len(jobs), "cells in", round(time.time() - t0), "s")
