#!/usr/bin/env python3
"""What happens to each public deny / ask rule when rulesync translates it alone. Usage: translation.py translation-real.jsonl index.json"""
import collections, csv, json, os, re, sys
LOSS = re.compile(r"skipp|cannot be expressed|not enforced|no per-pattern|dropped|cannot express|only enforces|translated to|is deprecated|not supported|ignored", re.I)
idx = {d["id"]: d for d in json.load(open(sys.argv[2]))}; rows = []
def body(files):
    t = "\n".join(v for k, v in files.items() if ".rulesync" not in k)
    t = re.sub(r"(?m)^\s*#.*$|^\s*justification = .*$", "", t)                       # comments repeat the source rule; they enforce nothing
    return re.split(r"(?m)^permissions:\s*\n\s+rulesync:", t)[0]              # Hermes keeps an unused copy of the source rules here
for l in open(sys.argv[1]):
    r = json.loads(l); e = idx[r["id"]]; pat = re.search(r"\((.*)\)$", e["entry"], re.S); pat = pat.group(1) if pat else ""
    t = body(r["files"]); core = re.sub(r"^\./", "", re.sub(r":?\*+$", "", pat).strip())
    words = core.split()
    found = bool(pat) and (json.dumps(core)[1:-1] in t or core in t or bool(words) and all(json.dumps(w) in t or w in t for w in words) and "pattern = [" in t)
    if not pat: found = any(w in t for w in ("deny", "never_allow", "forbidden", "ask", "prompt")) and e["entry"].lower() in t.lower()
    warned = bool(LOSS.search(r["log"]))
    colon = e["entry"].startswith("Bash(") and pat.endswith(":*") and pat != ":*" and '%s:*' % core in t.replace("\\\\", "\\")
    rows.append(dict(id=r["id"], list=e["list"], entry=e["entry"], uses=e["uses"], target=r["target"], in_output=found, warned=warned, literal_colon=colon))
w = csv.DictWriter(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "translation.csv"), "w", newline=""), list(rows[0])); w.writeheader(); w.writerows(rows)
print("rules", len(idx), "with :* on Bash", sum(d["entry"].startswith("Bash(") and d["entry"].endswith(":*)") for d in idx.values()), "Bash", sum(d["entry"].startswith("Bash") for d in idx.values()))
for t in sorted({r["target"] for r in rows}):
    c = collections.Counter(("written" if r["in_output"] else "missing", "warned" if r["warned"] else "silent") for r in rows if r["target"] == t)
    print(f"{t:14}", dict(c), "literal colon:", sum(r["literal_colon"] for r in rows if r["target"] == t))
