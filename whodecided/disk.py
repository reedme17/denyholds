"""disk.py AGENTS FILES   Do the files that a product keeps on disk tell a person's decision from an automatic one? Same comparison as pairs.py, on the files."""
import collections, json, lzma, re, sys
PAIRS = [("once", "rule"), ("once", "mode"), ("once","review"), ("sub", "sub_rule"), ("mcp", "mcp_rule"), ("refuse", "deny"), ("refuse","review_no")]
def norm(v): return re.sub(r"\d+", "#", re.sub(r"[0-9a-fA-F]{8}-[0-9a-fA-F-]{20,}|\b[0-9a-f]{12,}\b|\b(call|toolu|msg|ses|prt|per|req)_\w+", "ID", str(v)))[:160]
def walk(o, p=()):
    if isinstance(o, dict):
        for k, v in o.items(): yield from walk(v, p + (norm(k),))
    elif isinstance(o, list):
        for v in o: yield from walk(v, p + ("*",))
    else:
        yield p, norm(o)
        if isinstance(o, str) and o[:1] in "{[":
            try: yield from walk(json.loads(o), p + ("json",))
            except Exception: pass
def feats(d):
    out = set()
    for f, t in d.get("files", {}).items():
        if re.search(r"config\.(toml|yaml|json)|settings.*json|opencode\.json|permission|allowlist|trusted|hooks|\.bak", f): continue      # what the lab itself wrote
        n = norm(f); whole = None
        try: whole = json.loads(t)
        except Exception: pass
        if whole is not None: out |= {(n,) + x for x in walk(whole)}; continue
        for l in t.splitlines():
            try: out |= {(n,) + x for x in walk(json.loads(l))}
            except Exception: out.add((n, "line", norm(re.sub(r"^\S*\d\S*( \d\S*)?", "", l))))
    return out
if __name__ == "__main__":
    only = sys.argv[1].split(","); G = collections.defaultdict(list)
    for f in sys.argv[2:]:
        for d in map(json.loads, lzma.open(f, "rt")):
            if "error" not in d and d["agent"] in only and any(d["scenario"] in p for p in PAIRS): G[d["agent"], d["scenario"]].append(feats(d))
    for a in only:
        for x, y in PAIRS:
            p, q = G.get((a, x)), G.get((a, y))
            if not p or not q: continue
            for n, m, u, v in ((x, y, p, q), (y, x, q, p)):
                s = sorted(set.intersection(*u) - set.union(*v), key=str); s = [t for t in s if re.search("approv|decision|permission|allow|deny|denied|declin|reject|confirm|source|outcome|auto|user", str(t), re.I)]
                print(f"== {a}: every {n} ({len(u)}), no {m} ({len(v)}): {len(s)}"); [print("    ", str(t)[:260]) for t in s[:5]]
