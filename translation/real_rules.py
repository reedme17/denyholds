"""One Claude Code settings file per distinct public deny / ask rule. Usage: real_rules.py ENTRIES.csv OUTDIR"""
import csv, json, pathlib, sys
rows = [r for r in csv.DictReader(open(sys.argv[1])) if r["list"] in ("deny", "ask")]
rules = sorted({(r["list"], r["entry"]) for r in rows}); out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
index = []
for i, (l, e) in enumerate(rules):
    d = out / f"{i:03}"; (d / ".claude").mkdir(parents=True, exist_ok=True)
    (d / ".claude/settings.json").write_text(json.dumps({"permissions": {l: [e]}}))
    index.append(dict(id=f"{i:03}", list=l, entry=e, uses=sum(r["list"] == l and r["entry"] == e for r in rows)))
(out / "index.json").write_text(json.dumps(index, indent=0))
