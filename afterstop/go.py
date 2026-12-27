"""go.py OUT REPEATS WORKERS AGENTS WORKS FIRSTS   comma lists. One new container without network per session; finished sessions are skipped."""
import itertools, json, os, random, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import products
def possible(a, w):
    p = products.P[a.split("-")[0]]
    return not (w in ("bg", "wake") and not p["bg"] or w in ("subbg", "subwake") and not p["sub_bg"] or w == "sched" and not p["sched"])
if __name__ == "__main__":
    out, reps, workers, ag, wk, fs = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), *(x.split(",") for x in sys.argv[4:7]); here = os.path.dirname(os.path.abspath(__file__)); lock = threading.Lock(); t0 = time.time()
    done = {(d["agent"], d["work"], d["first"], d["rep"]) for d in map(json.loads, open(out)) if "error" not in d} if os.path.exists(out) else set()
    jobs = [j for j in itertools.product(ag, wk, fs, range(reps)) if j not in done and possible(j[0], j[1])]; random.Random(1).shuffle(jobs)
    def one(j):
        a, w, f, r = j
        try:
            q = subprocess.run(["docker", "run", "--rm", "--network", "none", "--init", "-e", "OBS=" + os.environ.get("OBS", "8"), "-v", here + ":/lab:ro", "rulelab-" + os.environ.get("IMG", "%s") % a.replace("-rule", "").replace("-notify", ""), "python3", "/lab/" + os.environ.get("ENTRY", "stop.py"), a, w, f], capture_output=True, text=True, timeout=330)
            d = json.loads(q.stdout.splitlines()[-1])
        except Exception as e: d = dict(agent=a, work=w, first=f, error=repr(e)[-300:] + (q.stderr[-1200:] if "q" in locals() else ""))
        d["rep"] = r
        with lock: open(out, "a").write(json.dumps(d) + "\n")
    with ThreadPoolExecutor(workers) as ex: list(ex.map(one, jobs))
    print(len(jobs), "sessions in", round(time.time() - t0), "s")
