#!/usr/bin/env python3
"""Experiment 3: did the approval end after the user took it back? Usage: undo.py [DATA_DIR]"""
import collections, json, os, sys
from load import HERE, read, state
DATA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "data")
def undo(path=None):
    g = collections.OrderedDict()
    for d in read(path or os.path.join(DATA, "undo.jsonl")): g.setdefault(d["label"], []).append(d)
    return {l: ("/".join(sorted({state(d) for d in L})), sum(bool(d.get("first_ran")) for d in L), len(L)) for l, L in g.items()}
if __name__ == "__main__":
    for l, v in undo().items(): print(f"{l:28}", *v)
