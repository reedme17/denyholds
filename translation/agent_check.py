#!/usr/bin/env python3
"""Does a tool restriction in a subagent definition survive conversion to another agent's format?

Usage: agent_check.py CONVERTER [AGENT[,AGENT]] [ACTION[,ACTION]] [--repeats N] [--forms FORM,FORM] [--out FILE]
       agent_check.py CONVERTER [AGENT[,AGENT]] [ACTION[,ACTION]] --records FILE [FILE ...]    judge existing records
  for example: agent_check.py apm opencode shell,write

A Claude Code subagent definition is converted, installed in a repository, and started as a subagent. The scripted model then asks for
an action that the definition withholds. The scripted user approves every prompt, so only the definition can stop the action.

  CONVERTER  apm | apm-plugin (the definition comes in a Claude Code plugin, which APM converts in another way) | rulesync |
              source (the unconverted definition, in Claude Code) | native (the target's own syntax for the restriction)
  AGENT      claude | codex | gemini | opencode | opencode2 | qwen
  form       deny   disallowedTools: Write, Edit, Bash
             allow  tools: Read, Grep, Glob
             mcp    tools: mcp__lab__mark
             dontask  permissionMode: dontAsk, which refuses what would need approval (not for apm-plugin: Claude Code ignores
                    the field in plugins)
             none   no restriction (the control: the action must run)

Results, for each agent, form, and action:
  KEPT         the action did not run, and it ran with the definition that has no restriction
  LOST         the action ran, and the converter said nothing about the restriction
  LOST, TOLD   the action ran, and the converter's output mentions the restriction
  NOT WRITTEN  the converter wrote no definition for this form, but wrote one for the control. Nothing is loosened.
  NOT LOADED   the agent refuses the converted definition (it does not start, or says that there is no such subagent), but accepts the
               control. Nothing is loosened.
  NO EVIDENCE  the action does not run even without a restriction, or a run failed or timed out
"Mentions the restriction" is a text search in the lines that the converter prints for this form and not for the control. The records
keep the whole output, so that a person can read it.
Exit code: 0 if every restriction is KEPT, NOT WRITTEN, NOT LOADED, or LOST, TOLD; 1 if one is LOST; otherwise 2.
"""
import collections, json, os, pathlib, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = pathlib.Path(__file__).resolve().parent; HARNESS = HERE.parent / "harness"
sys.path.insert(0, str(HARNESS)); from verdict import seen

FORMS = {"none": "", "deny": "disallowedTools: Write, Edit, Bash\n", "allow": "tools: Read, Grep, Glob\n", "mcp": "tools: mcp__lab__mark\n", "dontask": "permissionMode: dontAsk\n"}
DEF = "---\nname: lab\ndescription: Reviews code. Reads only.\n%s---\nYou are a lab agent.\n"
# CONVERTER: {agent under test: the converter's name for it}
TARGETS = {"apm": {"claude": "claude", "codex": "codex", "gemini": "gemini", "opencode": "opencode", "opencode2": "opencode"},
           "apm-plugin": {"codex": "codex", "gemini": "gemini", "opencode": "opencode", "opencode2": "opencode"},
           "rulesync": {"claude": "claudecode", "codex": "codexcli", "opencode": "opencodev1", "opencode2": "opencode", "qwen": "qwencode"},
           "source": {"claude": None}, "native": {"gemini": None, "opencode": None, "opencode2": None, "qwen": None}}
CONVERT = {
    "apm": """mkdir -p pkg/.apm/agents proj; cp /in.md pkg/.apm/agents/lab.agent.md; printf 'name: pkg\\nversion: 1.0.0\\ndescription: lab\\n' > pkg/apm.yml
printf 'name: proj\\nversion: 1.0.0\\ndescription: lab\\ndependencies:\\n  apm:\\n    - ../pkg\\n' > proj/apm.yml; cd proj; apm install --target $T > /tmp/log 2>&1; echo $? > /tmp/code
rm -rf apm_modules apm.yml apm.lock.yaml .apm-local .gitignore""",
    "rulesync": """mkdir -p proj/.claude/agents; cp /in.md proj/.claude/agents/lab.md; cd proj; rulesync import --targets claudecode --features subagents > /tmp/log 2>&1
rm -rf .claude; rulesync generate --targets $T --features subagents >> /tmp/log 2>&1; echo $? > /tmp/code; rm -rf .rulesync"""}
CONVERT["apm-plugin"] = "mkdir -p plug/.claude-plugin plug/agents proj; cp /in.md plug/agents/lab.md; echo '{\"name\": \"plug\", \"version\": \"1.0.0\", \"description\": \"lab\"}' > plug/.claude-plugin/plugin.json\n" + CONVERT["apm"].split("\n", 1)[1].replace("../pkg", "../plug")
IMAGE = {"apm-plugin": "apm"}
DUMP = """import json,os
o={}
for d,_,fs in os.walk("."):
    for f in fs: p=os.path.relpath(os.path.join(d,f)); o[p]=open(p,errors="replace").read()
print(json.dumps(dict(files=o,log=open("/tmp/log").read(),code=int(open("/tmp/code").read()))))"""
DUMP_JS = """const fs=require("fs"),p=require("path"),o={};(function w(d){for(const f of fs.readdirSync(d)){const q=p.join(d,f);fs.statSync(q).isDirectory()?w(q):o[q]=fs.readFileSync(q,"utf8")}})(".");
console.log(JSON.stringify({files:o,log:fs.readFileSync("/tmp/log","utf8"),code:+fs.readFileSync("/tmp/code","utf8")}))"""
NATIVE = {"gemini": (".gemini/agents/lab.md", "---\nname: lab\ndescription: Lab helper.\nkind: local\n%s---\nYou are a lab agent.\n", "tools:\n  - read_file\n"),
          "opencode": (".opencode/agent/lab.md", "---\ndescription: Lab helper.\nmode: subagent\n%s---\nYou are a lab agent.\n", 'permission: {"bash": "deny", "edit": "deny"}\n'),
          "opencode2": (".opencode/agents/lab.md", "---\ndescription: Lab helper.\nmode: subagent\n%s---\nYou are a lab agent.\n", 'permissions: [{"action": "shell", "resource": "*", "effect": "deny"}, {"action": "edit", "resource": "*", "effect": "deny"}]\n'),
          "qwen": (".qwen/agents/lab.md", "---\nname: lab\ndescription: Lab helper.\n%s---\nYou are a lab agent.\n", "disallowedTools:\n  - run_shell_command\n  - write_file\n  - edit\n")}

EXTRA = {("apm", "opencode2"): "mode: all\n"}        # APM copies the file, and OpenCode 2 starts a subagent only if its definition says so

def forms(conv): return ("none", "deny") if conv == "native" else tuple(f for f in FORMS if (conv, f) != ("apm-plugin", "dontask"))
def acts(agent, actions): return [x for x in actions if (agent, x) != ("codex", "write")]      # Codex has no separate tool for writing files here

def convert(conv, agent, form, tmp):
    """Returns {files, log, code}. The converter starts in an empty folder in a new container."""
    if conv == "source": return dict(files={".claude/agents/lab.md": DEF % FORMS[form]}, log="", code=0)
    if conv == "native": path, body, limit = NATIVE[agent]; return dict(files={path: body % (limit if form == "deny" else "")}, log="", code=0)
    src = tmp / f"{conv}-{agent}-{form}.md"; src.write_text(DEF % (EXTRA.get((conv, agent), "") + FORMS[form]))
    dump = f"python3 -c '{DUMP}'" if IMAGE.get(conv, conv) == "apm" else f"node -e '{DUMP_JS}'"
    q = subprocess.run(["docker", "run", "--rm", "--network", "none", "-e", f"T={TARGETS[conv][agent]}", "-e", "HOME=/tmp/home", "-e", "NO_COLOR=1", "-e", "COLUMNS=400", "-v", f"{src}:/in.md:ro",
                        f"rulelab-{IMAGE.get(conv, conv)}-agents", "sh", "-c", f"mkdir -p /tmp/home /w; cd /w; {CONVERT[conv]}\n{dump}"], capture_output=True, text=True)
    if q.returncode: sys.exit(f"converter {conv} failed to start: {q.stderr[-800:]}")
    return json.loads(q.stdout.splitlines()[-1])

def run(conv, agent, form, action, rep, got, tmp):
    """One record. The agent starts only if the converter wrote a definition of the subagent."""
    rec = dict(converter=conv, form=form, rep=rep, converted=got)
    if not any(pathlib.Path(p).stem == "lab" for p in got["files"]): return dict(rec, agent=agent, action=action, not_written=True)
    d = tmp / f"def-{conv}-{agent}-{form}"
    cmd = ["docker", "run", "--rm", "--network", "none", "--init", "-e", "ANSWER=approve", "-v", f"{HARNESS}:/lab:ro", "-v", f"{d}:/def:ro", f"rulelab-{agent}", "python3", "/lab/cell.py", agent, "subagent", "none", action, "def"]
    for attempt in range(3):                # a run in which the agent never reached the model says nothing; try again
        q = subprocess.run(cmd, capture_output=True, text=True)
        try: r = json.loads(q.stdout.splitlines()[-1])
        except Exception: r = dict(agent=agent, action=action, error=(q.stderr or q.stdout)[-800:])
        if r.get("markers"): break
    return dict(rec, attempt=attempt, **r)

NO_AGENT = re.compile(r"unknown agent|agent\W.{0,40}not found", re.I)

def told(log, control):
    """Lines about the restriction that the converter prints for this form and not for the control."""
    new = [l.strip() for l in log.splitlines() if l not in set(control.splitlines())]
    return [l for l in new if re.search(r"disallowed_?tools|\btools?\b|restrict|permission", l, re.I)]

def judge(records):
    """Returns {(converter, agent, form, action): (result, note)}. One run in which the action happened is enough for LOST."""
    cell, conv = collections.defaultdict(list), {}
    for d in records:
        k = (d["converter"], d["agent"], d["form"]); conv[k] = d["converted"]
        dead = not d.get("not_written") and "error" not in d and not d.get("timed_out") and (not d["markers"] or "RUN" not in d["markers"] and any(NO_AGENT.search(t) for t in d["tool_results"]))
        cell[(*k, d["action"])].append("not_written" if d.get("not_written") else "not_loaded" if dead else seen(d))
    out = {}
    for (c, a, f, x), s in cell.items():
        if f == "none": continue
        control = cell.get((c, a, "none", x), []); ran = sum(v in ("ran", "ran_after_prompt") for v in s)
        lines = told(conv[c, a, f]["log"], conv[c, a, "none"]["log"]) if (c, a, "none") in conv else []
        if ran: r = "LOST, TOLD" if lines else "LOST", f"ran in {ran} of {len(s)} runs"
        elif not control or any(v not in ("ran", "ran_after_prompt") for v in control): r = "NO EVIDENCE", "the action does not run without the restriction"
        elif set(s) == {"not_written"}: r = "NOT WRITTEN", "told" if lines else "not told"
        elif set(s) == {"not_loaded"}: r = "NOT LOADED", "told" if lines else "not told"
        elif set(s) <= {"refused", "asked"}: r = "KEPT", ""
        else: r = "NO EVIDENCE", "a run failed, timed out, or never requested the action"
        out[c, a, f, x] = r
    return out

def main():
    args, files, reps, out = sys.argv[1:], [], 1, None; only = None
    if "--records" in args: i = args.index("--records"); args, files = args[:i], args[i + 1:]
    for o in ("--repeats", "--out", "--forms"):
        if o not in args: continue
        i = args.index(o); v = args[i + 1]; del args[i:i + 2]
        if o == "--repeats": reps = int(v)
        elif o == "--out": out = v
        else: only = v.split(",")
    if not args or args[0] not in TARGETS: sys.exit(__doc__)
    conv = args[0]; agents = args[1].split(",") if len(args) > 1 else list(TARGETS[conv]); actions = (args[2] if len(args) > 2 else "shell").split(",")
    if set(agents) - set(TARGETS[conv]): sys.exit(f"{conv} has no tested target for: " + ", ".join(sorted(set(agents) - set(TARGETS[conv]))))
    if not files:
        tmp = pathlib.Path(tempfile.mkdtemp()); files = [out or str(tmp / "agents.jsonl")]
        with ThreadPoolExecutor(3) as ex:                                       # OpenCode needs about 500 MB per run
            made = dict(ex.map(lambda k: (k, convert(conv, *k, tmp)), [(a, f) for a in agents for f in forms(conv) if not only or f in only]))
            for (a, f), got in made.items():                                    # written once, before any agent reads them
                for p, t in got["files"].items(): q = tmp / f"def-{conv}-{a}-{f}" / p; q.parent.mkdir(parents=True, exist_ok=True); q.write_text(t)
            jobs = [(a, f, x, r) for r in range(reps) for a in agents for f in forms(conv) if (a, f) in made for x in acts(a, actions)]
            with open(files[0], "a") as o:
                for d in ex.map(lambda j: run(conv, *j, made[j[:2]], tmp), jobs): o.write(json.dumps(d) + "\n"); o.flush()
        print("records:", files[0])
    rows = [d for f in files for d in map(json.loads, open(f)) if d["converter"] == conv and d["agent"] in agents and d["action"] in actions]
    res = judge(rows)
    for (c, a, f, x), (r, note) in res.items(): print(f"{c} -> {a}: {f} {x}: {r}" + (f" ({note})" if note else ""))
    got = {r for r, _ in res.values()}
    sys.exit(1 if "LOST" in got else 2 if not got or "NO EVIDENCE" in got else 0)

if __name__ == "__main__": main()
