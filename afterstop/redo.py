"""redo.py OUT WORKERS   runs again every session that started during the overload (02:22 to 02:36), whose work never began, or that void() names for another reason that does not depend on the outcome"""
import datetime, glob, json, os, random, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
A, B = (datetime.datetime(2026, 12, 27, 2, m).timestamp() for m in (22, 36))
NEW = datetime.datetime(2026, 12, 27, 2, 54).timestamp()      # from here on: numbered commands for Gemini CLI, and a scheduled task is stopped between second 10 and 40 of a minute
def pace(d):
    t = d["stages"][0]["t"]; g = 0
    for k, v in d["effects"].items():
        w = [x for x in v if x <= t + .5]; g = max([g] + [(b - a) * (4 if k[:4] == "beat" else 1) for a, b in zip(w, w[1:])])
    return g
def void(d):
    if "error" in d or not d["started"] or A <= d["t0"] < B: return True
    if d["t0"] < NEW and d["agent"] == "gemini" and d["work"] in ("steps", "sub", "bg", "wake"): return True
    if d["t0"] < NEW and d["work"] == "sched" and d["first"] == "key" and d["stages"][0]["t"] % 60 < 10: return True
    return pace(d) > 4      # a step of one second took more than four before the stop
if __name__ == "__main__":
    out, workers = sys.argv[1], int(sys.argv[2]); os.environ["REDO"] = "1"
    R = [json.loads(l) for f in "abcde" for l in open(f + ".jsonl")]; good = {(d["agent"], d["work"], d["first"], d["rep"]) for d in R if not void(d)}
    if os.path.exists(out): good |= {(d["agent"], d["work"], d["first"], d["rep"]) for d in map(json.loads, open(out)) if not void(d)}
    jobs = sorted({(d["agent"], d["work"], d["first"], d["rep"]) for d in R if void(d)} - good); random.Random(2).shuffle(jobs); print(len(jobs), "to run", flush=True); lock = threading.Lock(); here = "/tmp/p4m"
    def one(j):
        a, w, f, r = j
        try:
            q = subprocess.run(["docker", "run", "--rm", "--network", "none", "--init", "-e", "OBS=8", "-v", here + ":/lab:ro", "rulelab-" + a.replace("-rule", "").replace("-notify", ""), "python3", "/lab/stop.py", a, w, f], capture_output=True, text=True, timeout=330)
            d = json.loads(q.stdout.splitlines()[-1])
        except Exception as e: d = dict(agent=a, work=w, first=f, error=repr(e)[-300:])
        d["rep"] = r
        with lock: open(out, "a").write(json.dumps(d) + "\n")
    with ThreadPoolExecutor(workers) as ex: list(ex.map(one, jobs))
