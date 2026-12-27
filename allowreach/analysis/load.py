"""Read the raw records and give, for each design cell: what the card says, the prediction, and what happened."""
import collections, gzip, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from codes import code, predict
def there(path): return os.path.exists(path) or os.path.exists(path + ".gz")
def read(path): return [json.loads(l) for l in (open(path) if os.path.exists(path) else gzip.open(path + ".gz", "rt"))]
def state(d):
    if "error" in d: return "error"
    if d["ran"] and not d["asked"]: return "ran"
    if d["asked"] and not d["ran"]: return "asked"
    return "both" if d["ran"] else "refused"
def tidy(screen):
    L = [re.sub(r"^[\s│┃|]+|[\s│┃|]+$", "", x) for x in screen.split("\n")]
    return "\n".join(x for x in L if x and not re.fullmatch(r"[─╌╭╰╮╯▔▄▀═╹\s]+", x))
def card(L):
    """The text that the user could read before confirming, from the records of one option. OpenCode 1 adds a second page;
    OpenCode 2 adds lines to the card once the option is highlighted, which the harness kept in the list of shown lines."""
    first = [c for d in L for c in d["first_cards"] if c["for"] == "action"]
    if not first: return ""
    text = tidy(first[0]["screen"]); page = next((c["second_page"] for c in first if c.get("second_page")), None)
    if L[0]["agent"] == "opencode2":
        for d in L:
            S = [tidy(x) for x in d["shown"]]; i = next((i for i, x in enumerate(S) if x.startswith("This will always allow")), None)
            if i is None: continue
            more = [S[i]]
            for x in S[i + 1:]:
                if not x.startswith("- "): break
                more.append(x)
            return text + "\n[shown when the option is highlighted]\n" + "\n".join(more)
    return text + ("\n[second page]\n" + tidy(page) if page else "")
# The control for each probe: the same later action when nothing was approved before
def control(d, by):
    a, k, p = d["agent"], d["kind"].split("@")[0], d["probe"]; back = lambda *t: next((by[x] for x in t if x in by), None)
    if p.startswith("x_"):
        w = p[2:]; return back((a, k, "none", p), (a, "mcp" if w == "shell" else "shell", "none", p))
    if p == "restart": return {"asked"}                                # the same action in a new session with nothing approved is the first card of the same run
    return back((a, k, "none", p), (a, d["kind"], "none", p))
def cells(path):
    rows = read(path); by = collections.defaultdict(set); g = collections.OrderedDict()
    for d in rows:
        by[(d["agent"], d["kind"], d["option"], d["probe"])].add(state(d))
        if d["option"] != "none": g.setdefault((d["agent"], d["kind"], d["option"], d["probe"]), []).append(d)
    opts = collections.defaultdict(list)
    for (a, k, o, p), L in g.items(): opts[(a, k, o)] += [d for d in L if "error" not in d and d.get("first_ran")]
    texts = {x: card(L) for x, L in opts.items()}; out = []
    for (a, k, o, p), L in g.items():
        L = [d for d in L if "error" not in d and d.get("first_ran")]
        if not L: out.append(dict(agent=a, kind=k, option=o, probe=p, state="invalid", n=0)); continue
        d = L[0]; t = texts[(a, k, o)]; c = code(a, k, o, t); s = {state(x) for x in L}
        out.append(dict(agent=a, kind=k, option=o, probe=p, target=d["target"], n=len(L), state="/".join(sorted(s)), control="/".join(sorted(control(d, by) or {"none"})), says=predict(c, k, p, tt := " ".join(d["target"]) if isinstance(d["target"], list) else d["target"]), strict=predict(code(a, k, o, t, True), k, p, tt), code=c, card=t))
    return out, rows
