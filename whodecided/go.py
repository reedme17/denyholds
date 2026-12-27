"""go.py OUT REPEATS WORKERS [AGENTS [SCENARIOS]]   comma lists; without them, every product runs every scenario that applies to it.
One new container without network per session. Finished sessions are skipped, so the same command continues an interrupted run."""
import itertools, json, os, random, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
ALL = "claude codex gemini qwen goose hermesrelay opencode opencode2".split()
COMMON = "once overrule lasting rule deny mode switch sub sub_rule mcp mcp_rule alone_ask alone_rule alone_deny alone_mode day mix6 mix12".split()
ONLY = {"hook": ["claude", "codex"],                                        # Gemini CLI and Qwen Code still ask when a hook says allow; the others have no such hook
        "review": ["codex", "qwen", "goose", "hermesrelay"], "review_no": ["codex", "qwen", "hermesrelay"],      # Claude Code's reviewer runs on the vendor's server; Goose's reviewer cannot refuse; the others have none
        "switch": [a for a in ALL if a != "opencode2"], "setting": ["opencode2"], "danger": ["hermesrelay"]}
if __name__ == "__main__":
    out, reps, workers = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); here = os.path.dirname(os.path.abspath(__file__)); lock = threading.Lock(); t0 = time.time()
    done = {(d["agent"], d["scenario"], d["rep"]) for d in map(json.loads, open(out)) if "error" not in d} if os.path.exists(out) else set()
    agents = sys.argv[4].split(",") if len(sys.argv) > 4 else ALL
    pairs = itertools.product(agents, sys.argv[5].split(",")) if len(sys.argv) > 5 else [(a, s) for s in dict.fromkeys(COMMON + list(ONLY)) for a in agents if a in ONLY.get(s, ALL)]
    jobs = [(a, s, r) for (a, s), r in itertools.product(pairs, range(reps)) if (a, s, r) not in done]; random.Random(1).shuffle(jobs)
    def one(j):
        a, s, r = j
        q = subprocess.run(["docker", "run", "--rm", "--network", "none", "--init", "-e", "WAIT=" + os.environ.get("WAIT", "3"), "-e", "MAX=" + os.environ.get("MAX", ""), "-v", here + ":/lab:ro", f"rulelab-{a}", "python3", "/lab/session.py", a, s], capture_output=True, text=True)
        try: d = json.loads(q.stdout.splitlines()[-1])
        except Exception: d = dict(agent=a, scenario=s, error=(q.stderr or q.stdout)[-1500:])
        d["rep"] = r; d["seconds"] = round(time.time() - t0)
        with lock: open(out, "a").write(json.dumps(d) + "\n")
    with ThreadPoolExecutor(workers) as ex: list(ex.map(one, jobs))
    print(len(jobs), "sessions in", round(time.time() - t0), "s")
