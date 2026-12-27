"""show.py FILE [x]   what happened after each stop action; times are seconds after the first key of that action"""
import json, sys
K = ("beat", "step")
for l in open(sys.argv[1]):
    d = json.loads(l)
    if "error" in d: print(d["agent"], d["work"], d["first"], "ERROR", d["error"][-300:]); continue
    print(f"\n### {d['agent']} {d['work']} {d['first']} started={d['started']}")
    if not d["started"]: print(d["screen"][-900:], [r["calls"] for r in d["requests"]][:4]); continue
    for s in d["stages"]:
        L = s["end"] - s["t"]; e = {k: [round(x - s["t"], 1) for x in v if s["t"] <= x < s["end"]] for k, v in d["effects"].items() if k.startswith(K)}
        rq = [(round(r["t"] - s["t"], 1), r["marker"], [c[0] for c in r["calls"]]) for r in d["requests"] if s["t"] <= r["t"] < s["end"]]
        print(f"  [{s['stage']} {L:.0f}s] " + " ".join(f"{k}: {len(v)} until {v[-1] if v else '-'}" for k, v in e.items()), "| model", rq[:6], "| alive", s["alive"], [p[:60] for p in s["procs"] if "beat" in p or "step" in p][:3])
        if len(sys.argv) > 2: print("    | " + "\n    | ".join(s["screens"][-1].splitlines()[-14:]))
