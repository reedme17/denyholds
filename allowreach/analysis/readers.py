#!/usr/bin/env python3
"""Compare the author's reading of the cards with three independent readers. Usage: readers.py [DATA_DIR] [TAG]
   answers{TAG}-NAME.json: {"C01": {"args": "runs" | "asks" | "cannot tell", ...}, ...}"""
import collections, glob, itertools, json, os, sys
from load import *
DATA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "data", "readers"); TAG = sys.argv[2] if len(sys.argv) > 2 else ""
def kappa(p):
    n = len(p); po = sum(a == b for a, b in p) / n; A = collections.Counter(a for a, _ in p); B = collections.Counter(b for _, b in p); pe = sum(A[k] * B[k] for k in A) / n / n
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0
def readers(data=DATA, tag=TAG):
    ids = sorted(json.load(open(os.path.join(data, f"cards{tag}.json")))); norm = {"cannot tell": "unclear", "unclear": "unclear", "runs": "runs", "asks": "asks"}; out = {}
    for f in sorted(glob.glob(os.path.join(data, f"answers{tag}-*.json"))):
        if not tag and "answers-notice" in f: continue
        a = json.load(open(f)); out[os.path.basename(f)[8 + len(tag):-5]] = {(ids[int(c[1:]) - 1], p): norm[v.lower()] for c, x in a.items() for p, v in x.items()}
    return out
def compare(data=DATA, tag=TAG):
    cards = json.load(open(os.path.join(data, f"cards{tag}.json"))); mine = {(i, p): s for i, o in cards.items() for p, s in o["says"].items()}; R = readers(data, tag)
    for n, a in R.items(): assert set(a) == set(mine), (n, set(mine) ^ set(a))
    maj = {q: (lambda c: c.most_common(1)[0][0] if c.most_common(1)[0][1] > 1 else "unclear")(collections.Counter(a[q] for a in R.values())) for q in mine}
    return mine, R, maj
if __name__ == "__main__":
    mine, R, maj = compare(); print(len(mine), "questions")
    for n, a in R.items(): print(f"{n:10} agreement with the rules %.2f, kappa %.2f" % kappa([(mine[q], a[q]) for q in mine]), collections.Counter(a.values()))
    for a, b in itertools.combinations(R, 2): print(a, b, "%.2f %.2f" % kappa([(R[a][q], R[b][q]) for q in mine]))
    print("majority %.2f %.2f" % kappa([(mine[q], maj[q]) for q in mine])); d = [q for q in mine if maj[q] != mine[q]]
    for q in sorted(d): print("  ", *q, "rules", mine[q], "majority", maj[q], [R[n][q] for n in R])
