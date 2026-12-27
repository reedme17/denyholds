import json, os, sys, time
d = json.load(sys.stdin); open(os.path.expanduser("~/hooks.jsonl"), "a").write(json.dumps({"t": time.time(), **d}) + "\n")
