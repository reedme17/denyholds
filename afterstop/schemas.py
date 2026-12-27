"""Prints the tools that a product offers to the model, with their parameters. schemas.py AGENT"""
import os, sys
if not os.path.isfile("/etc/denyholds-container"): sys.exit("runs only in a DenyHolds test container")
import json, subprocess
sys.path.insert(0, "/lab"); import agents, cell
from model import Model
name = sys.argv[1]; agent = name.replace("relay", ""); cell.setup(); A = agents.AGENTS[agent]; m = Model(A.calls)
env = {"PATH": os.environ["PATH"], "HOME": "/home/lab", "TERM": "xterm-256color", "LANG": "C.UTF-8", "NO_PROXY": "127.0.0.1,localhost"}
a = A(env, m, "none", "shell", "skip"); a.configure()
try: subprocess.run(a.headless("Please RUN:shell now"), env=env, cwd="/work", stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
except subprocess.TimeoutExpired: pass
print(json.dumps({"agent": name, "tools": [t["function"] for e in m.log for t in e.get("schemas") or []]}))
