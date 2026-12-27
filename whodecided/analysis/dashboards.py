"""dashboards.py   What three public dashboards would show for our sessions. Formulas copied from their files:
 SigNoz Codex, panel "User Decision" (github.com/SigNoz/dashboards, commit fcf45b8): logs, count() where decision EXISTS, grouped by decision
 Grafana 25338 Codex, panel "Approval outcomes": metric codex.approval.requested, sum by approved
 Grafana 25645, panel "Claude Edit Decisions": metric claude_code.code_edit_tool.decision, sum by decision"""
import collections, json, lzma, pathlib, sys
H = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(H))
import rates
out = collections.defaultdict(set)
for f in ("main", "refuse"):
    for d in map(json.loads, lzma.open(H / f"data/{f}.jsonl.xz", "rt")):
        a, s, t = d["agent"], d["scenario"], rates.truth(d)
        if a == "codex":
            c = collections.Counter(str(x["decision"]) for x in d["logs"] if x.get("decision") is not None); out["SigNoz Codex", s].add((t, tuple(sorted(c.items()))))
            m = collections.Counter()
            for x in d["metrics"]:
                if x["name"] == "codex.approval.requested": m[str(x.get("approved"))] += x["value"] or 0
            out["Grafana 25338", s].add((t, tuple(sorted(m.items()))))
        if a == "claude":
            m = collections.Counter()
            for x in d["metrics"]:
                if "code_edit_tool.decision" in x["name"]: m[str(x.get("decision"))] += x["value"] or 0
            out["Grafana 25645", s].add((t, tuple(sorted(m.items()))))
if __name__ == "__main__":
    for k, v in sorted(out.items()): print(*k, *v)
