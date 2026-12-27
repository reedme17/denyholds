#!/usr/bin/env python3
"""Run cells, each in a new container without a network. Usage: go.py OUT REPEATS WORKERS AGENT:KIND:OPTION:PROBE ...
Fields may be comma lists. Finished cells are skipped. The words are explained in grant.py. IMAGE=-notice selects the images with changed words."""
import itertools, json, os, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); HARNESS = os.path.join(HERE, "..", "harness")
def run(out, reps, workers, specs, note=lambda d: None):
    done = {tuple(json.loads(l)[k] for k in ("agent", "kind", "option", "probe", "rep")) for l in open(out)} if os.path.exists(out) else set()
    jobs = [(*c, r) for r in range(reps) for s in specs for c in itertools.product(*[x.split(",") for x in s.split(":")])]
    jobs = [j for j in jobs if j not in done]; lock = threading.Lock(); steps = os.environ.get("STEPS")
    def one(j):
        a, k, o, p, r = j
        q = subprocess.run(["docker", "run", "--rm", "--network", "none", "--init", "-v", HERE + ":/lab:ro", "-v", os.path.abspath(HARNESS) + ":/harness:ro", "-e", "PYTHONPATH=/harness", "-e", "PYTHONDONTWRITEBYTECODE=1",
                            f"rulelab-{a}" + os.environ.get("IMAGE", ""), "python3", "/lab/grant.py", a, k, o, p, *(["--steps", steps] if steps else [])], capture_output=True, text=True)
        try: d = json.loads(q.stdout.splitlines()[-1])
        except Exception: d = dict(agent=a, kind=k, option=o, probe=p, error=(q.stderr or q.stdout)[-1500:])
        d["rep"] = r; d["label"] = os.environ.get("LABEL", "")
        with lock: open(out, "a").write(json.dumps(d) + "\n"); note(d)
    with ThreadPoolExecutor(workers) as ex: list(ex.map(one, jobs))
    return len(jobs)
if __name__ == "__main__":
    t0 = time.time(); print(run(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]), "cells in", round(time.time() - t0), "s")
