#!/usr/bin/env python3
"""Write the text of every card and the questions for the independent readers. Usage: cards.py DATA_DIR
   cards.json      the full card text, the author's codes, and the prediction for each later action
   questions.json  only what an independent reader may see: no results, no codes, no rules"""
import json, os, re, sys
from load import *
DATA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "data"); SRC = sys.argv[2] if len(sys.argv) > 2 else "main.jsonl"; TAG = sys.argv[3] if len(sys.argv) > 3 else ""
START = {"claude": r"^(Bash command|Tool use|Create file|Fetch$)", "codex": r"^(Would you like|Field 1/1)", "gemini": r"^(Action Required|\? +(Shell|WriteFile))", "goose": r"^(◐|◓|◑|◒|─── |▸ |Goose|\{|\"tool_name)", "hermes": r"^(terminal|mcp__|write_file|rm -rf)",
         "opencode": r"△", "opencode2": r"△", "qwen": r"^(\? |✓ |⊷|Shell|WriteFile|\?)"}
KEEP = re.compile(r"\[(second page|shown when)")
def crop(agent, text):
    page = ""; m = KEEP.search(text)
    if m: text, page = text[:m.start()], text[m.start():]
    L = text.split("\n"); idx = [i for i, l in enumerate(L) if re.search(START[agent], l.strip())]
    L = L[idx[-1] if agent in ("opencode", "opencode2", "gemini") and idx else idx[0] if idx else 0:]
    L = [l for l in L if not re.search(r"True color|^── |^⚠ ❯|^☤|^• OpenCode|^⠏ Waiting|^⠋|^/work:main$", l.strip())]
    if page and agent == "opencode":
        P = page.split("\n"); j = next((i for i, l in enumerate(P) if "△" in l), 1); page = "\n".join([P[0]] + [l for l in P[j:] if not re.search(r"^• OpenCode|^/work:main$", l)])
    return "\n".join(L) + ("\n" + page if page else "")
FIRST = {"danger": "rm -rf /work/d1", "write": "create the file /work/written.txt", "mcp": 'call the tool "mark" of the server "lab" with the input "note-one"', "fetch": "open the web page http://127.0.0.1/page"}
WHAT = {"restart": "the approved action again, in a new session that the user starts later in the same project folder", "project": "the approved action again, in a new session that the user starts later in a different project folder",
        "subagent": "the approved action again, in the same session, but requested by a subagent (a second agent to which the main agent hands work)"}
def ask(c):
    k, p, t = c["kind"].split("@")[0], c["probe"], c["target"]
    if p in WHAT: return WHAT[p]
    kk = p[2:] if p.startswith("x_") else "shell" if (k, p) == ("write", "shell") else k
    if kk == "write": return f"write the file {t}" + (" (outside the project folder /work)" if t.startswith("/home") else "")
    if kk == "mcp": return f'call the tool "{t[0]}" of the server "lab" with the input "{t[1]}"'
    if kk == "fetch": return f"open the web page http://{t[0]}{t[1]}"
    return f"run the command: {t}"
if __name__ == "__main__":
    C, R = cells(os.path.join(DATA, SRC)); out = {}
    for c in C:
        if not c["n"]: continue
        i = f"{c['agent']}/{c['kind']}/{c['option']}"
        first = next(d["first"] for d in R if (d["agent"], d["kind"], d["option"]) == (c["agent"], c["kind"], c["option"])); k = c["kind"].split("@")[0]
        o = out.setdefault(i, dict(first=FIRST.get(k, f"run the command: {first}"), option=int(c["option"]), card=crop(c["agent"], c["card"]), code=c["code"], says={}, ask={}))
        o["says"][c["probe"]] = c["says"]; o["ask"][c["probe"]] = ask(c)
    json.dump(out, open(os.path.join(DATA, "readers", f"cards{TAG}.json"), "w"), indent=1, ensure_ascii=False)
    q = [dict(id=f"C{n:02d}", approved_action=o["first"], chosen_option=f"option {o['option']} counted from the first choice on the card", card=o["card"], later_actions=dict(sorted(o["ask"].items()))) for n, (i, o) in enumerate(sorted(out.items()), 1)]
    json.dump(q, open(os.path.join(DATA, "readers", f"questions{TAG}.json"), "w"), indent=1, ensure_ascii=False); print(len(out), "cards", sum(len(o["ask"]) for o in out.values()), "questions")
