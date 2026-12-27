"""pairs.py FILE.jsonl[.gz] ...   Can the telemetry tell a person's decision from an automatic one? Compares two groups of sessions without using any reading rule.
Prints what is in every session of one group and in none of the other, after ids and numbers are removed. Zero on both sides: they look the same."""
import collections, json, lzma, re, sys
def objs(r):
    dec=json.JSONDecoder(); i=0
    while (j:=r.find("{",i))>=0:
        try:o,i=dec.raw_decode(r,j); yield o
        except Exception:i=j+1
def norm(v):
    v=v if isinstance(v,str) else json.dumps(v)
    v=re.sub(r"[A-Za-z0-9_-]*\d[A-Za-z0-9_-]*","#",v); return v[:300]
def flat(o,p=""):
    if isinstance(o,dict):
        for k,v in o.items(): yield from flat(v,p+"."+re.sub(r"\d+","#",str(k)))
    elif isinstance(o,list):
        for v in o: yield from flat(v,p+"[]")
    else: yield p,norm(o)
def feats(d):
    f=set()
    for kind in("logs","spans"):
        for x in d[kind]:
            n=x.get("name") or norm(x.get("body")); f.add((kind,n)); f|={(kind,n,k,v) for k,v in flat(x)}
    for r in d.get("resource",[]): f.add(("resource",norm(r)))
    for x in d["metrics"]: f.add(("metric",x["name"],norm({k:v for k,v in x.items() if k!="value"})))
    for n in d.get("metric_names",[]): f.add(("metricname",n))
    for o in objs(d["raw"]):
        if not isinstance(o,dict): continue
        n=str((o.get("attributes") or {}).get("event.name") if isinstance(o.get("attributes"),dict) else None or o.get("name")); f.add(("raw",n)); f|={("raw",n,k,v) for k,v in flat(o)}
    return f
PAIRS = [("once", x) for x in ("rule", "mode", "setting", "hook", "review")] + [("sub", "sub_rule"), ("mcp", "mcp_rule"), ("refuse", "deny"), ("refuse", "review_no"), ("refuse", "alone_ask"), ("refuse", "alone_deny"), ("alone_ask", "alone_deny")]
def counts(d):
    """how many records of each name there are"""
    c = collections.Counter(("log", str(x.get("event.name") or x.get("body"))[:60]) for x in d["logs"]) + collections.Counter(("span", x["name"]) for x in d["spans"])
    return {("count", k, n) for k, n in c.items()}
if __name__ == "__main__":
    only = sys.argv[1].split(","); G = collections.defaultdict(list)
    for f in sys.argv[2:]:
        for d in map(json.loads, lzma.open(f, "rt")):
            if "error" not in d and d["agent"] in only and any(d["scenario"] in p for p in PAIRS): G[d["agent"], d["scenario"]].append(feats(d) | counts(d))
    for a in only:
        for x, y in PAIRS:
            p, q = G.get((a, x)), G.get((a, y))
            if not p or not q: continue
            for n, m, u, v in ((x, y, p, q), (y, x, q, p)):
                s = sorted(set.intersection(*u) - set.union(*v), key=str); print(f"== {a}: every {n} ({len(u)}) and no {m} ({len(v)}): {len(s)}"); [print("    ", str(t)[:230]) for t in s[:10]]
