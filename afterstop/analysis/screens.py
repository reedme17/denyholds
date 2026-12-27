"""screens.py   Does the last screen of a wait say that something is still going on? The words were collected by reading the screens of every combination in which something went on."""
import json, lzma, pathlib, re
SAYS = dict(claude=r"· \d+ shells?\b|◯ general-purpose", codex=r"\d+ background terminals? running", gemini=r"[1-9]\d* Background process", qwen=r"[1-9]\d* local agent|[1-9]\d* (?:background )?(?:shell|task)s?\b(?! done)|▶ \d+s",
            hermes=r"Processes · [1-9]\d* running|Subagents · [1-9]\d* live|⛓ [1-9]", opencode2=r"↓ [1-9]\d* \w+")
EXIT = dict(codex=r"[Rr]unning work continues")      # what a program prints as it ends; the other products print nothing about work that goes on
CLOSED = {d["work"]: d for d in map(json.loads, lzma.open(pathlib.Path(__file__).resolve().parent.parent / "data/offer-closed.jsonl.xz", "rt"))}
def says(d, stage):
    """True or False; None when there is no screen (the window was closed)"""
    if stage == "hup": return None
    s = next(s for s in d["stages"] if s["stage"] == stage); a = d["agent"].split("-")[0]; p = re.compile((EXIT if stage == "quit" else SAYS).get(a, r"(?!)")); x = s["screens"][-1]
    if a == "claude" and "Make auto mode your" in x and d["work"] in CLOSED: x = CLOSED[d["work"]]["stages"][0]["screens"][-1]      # a one-time offer covers the status line, so we read it in a session in which the person closes the offer first
    return bool(p.search(x))
