#!/usr/bin/env python3
"""Copy the results of the checks into the public README. Usage: release.py (after changes.py)"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(ROOT + "/analysis/scorecard.json"))["results"]
NAMES = {"claude": "Claude Code 2.1.358", "cline": "Cline 3.0.77", "codex": "Codex 0.180.0", "gemini": "Gemini CLI 0.74.1", "goose": "Goose 1.64.0", "hermes": "Hermes Agent 1.1.1", "opencode": "OpenCode 1.19.6", "opencode2": "OpenCode 2.6.7", "qwen": "Qwen Code 0.31.1"}
WORD = {"pass": "pass", "fail": "**fail**", "faildoc": "**fail** (documented)", "partly": "partly (stored commands)", "na": "n/a", "none": "no evidence"}
COLS = ("C1", "C2", "C3", "C4 settings", "C4 subagents")
t = "| Agent | " + " | ".join(COLS) + " |\n|" + "---|" * 6 + "\n" + "".join(f"| {n} | " + " | ".join(WORD[S[f"{a} {c}"]] for c in COLS) + " |\n" for a, n in NAMES.items())
tex = [re.sub(r"\\\\|\\na", lambda m: "-" if m[0] == r"\na" else "", l).split(" & ") for l in open(os.path.join(ROOT, "paper" if os.path.isdir(ROOT + "/paper") else "tables", "timing.tex"))]
word = lambda x: {r"\blocked": "blocked", r"\looser": "**ran**"}.get(x.strip(), x.strip())
u = "| Agent | Rule written before the session | Rule written during the session | New session, same file | Told on screen | Told in the docs |\n|" + "---|" * 6 + "\n" + "".join("| " + " | ".join([n] + [word(x) for x in row[1:]]) + " |\n" for n, row in zip(NAMES.values(), tex))
sys.path.insert(0, ROOT + "/translation"); import agent_check as ac
R = ac.judge([json.loads(l) for l in open(ROOT + "/data/agent-definitions.jsonl")]); show = {"LOST": "**lost**", "LOST, TOLD": "lost, told"}
def cell(c, a, f):
    if f not in ac.forms(c): return "n/a"
    got = {r for k, (r, _) in R.items() if k[:3] == (c, a, f)}
    assert len(got) == 1, (c, a, f, got)                                       # both actions gave the same result
    return show.get(*got, next(iter(got)).lower())
v = "| Converter | Converted for | `disallowedTools: Write, Edit, Bash` | `tools: Read, Grep, Glob` | `tools:` one MCP tool | `permissionMode: dontAsk` |\n|" + "---|" * 6 + "\n" + "".join(
    f"| {n} | {NAMES[a]} | " + " | ".join(cell(c, a, f) for f in ("deny", "allow", "mcp", "dontask")) + " |\n" for c, n in (("apm", "APM 1.0.2"), ("apm-plugin", "APM 1.0.2, from a Claude Code plugin"), ("rulesync", "rulesync 56.0.1")) for a in ac.TARGETS[c])
p = next(q for q in (ROOT + "/release/README.md", ROOT + "/README.md") if os.path.exists(q)); s = open(p).read()
for tag, body in (("scorecard", t), ("timing", u), ("agents", v)): s = re.sub(rf"(<!-- {tag}:start -->\n).*?(<!-- {tag}:end -->)", lambda m: m[1] + body + m[2], s, flags=re.S)
open(p, "w").write(s)
