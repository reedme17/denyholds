"""What each card says, coded by the rules in experiment/codebook.md, and the prediction that follows for each later action.
   what   exact | tool (any input to the named tool) | pattern:PREFIX,... | site | kind (a described kind of action) | server | category | none
   until  always | session | none;   where  project | user | none;   subagent and undo: whether the text mentions them"""
import os, re
T = lambda what, until, where, sub=False, undo=False: dict(what=what, until=until, where=where, sub=sub, undo=undo)
PREFIX = {"shell": "git tag", "npm": "npm run", "python": "python3 tools/report.py", "move": "mv", "chain": "mkdir|touch"}

def code(agent, kind, option, text, strict=False):
    """STRICT reads only the words of the option itself, and not the question that it answers ("call the above tool", "[Shell]"). TEXT is the card plus the second page. Reads the words of the chosen option and of the lines that explain it."""
    base = kind.split("@")[0]; line = next((l for l in reversed(text.split("\n")) if re.match(rf"^\W*{option}\. ", l.strip())), "")          # the last one: the start screen of Gemini CLI has a numbered list too
    if "subagents too" in line:                                                          # the changed cards of Experiment 4 name every fact, so one reading fits all
        if "file edits" in line: what = "edits" + ("+web" if "web fetches" in line else "") + ("" if "any folder" in line else "@/work")
        elif "every tool of this server" in line: what = "server"
        elif "with any input" in line: what = "tool"
        elif "run '" in line: what = "pattern:" + " and ".join(re.findall(r"run '(.+?)' commands", line))
        elif "every '" in line: what = "pattern:" + " and ".join(x + " *" for x in re.findall(r"'(.+?)'", line.split("command until")[0]))
        else: what = "site"
        return T(what, "session" if "until you quit" in line else "always" if "also after a restart" in line else "none", "project" if "this project" in line or "this workspace" in line else "user" if "all projects" in line else "none", True, "undo:" in line or "cannot be undone" in line)
    if agent == "claude":
        if base == "write": return T("kind", "session", "none", undo="shift+tab" in line)
        if base == "mcp": return T("tool", "always", "project" if "/work" in line else "none")
        if base == "fetch": return T("site", "always", "none")
        d = re.search(r"always allow access to (\S+) from this project", line)       # for "mv" the option names a folder instead of the command
        if d: return T("dir:" + d[1], "always", "project")
        m = re.search(r"again for:? (.+?)( commands in /work)?$", line.strip()); return T("pattern:" + m[1], "always", "project" if m[2] else "none")
    if agent == "codex":
        if base == "mcp": return T("tool", "session" if option == "2" else "always", "none")
        return T("pattern:" + re.search(r"start with `(.+?)`", line)[1] + " *", "always", "none")
    if agent == "gemini":
        if base == "mcp": return T("tool" if option == "2" else "server", "session", "none")
        if kind.endswith("@future"): return T("exact", "always", "none")          # "this command", "this file"
        return T("tool" if base != "write" and "Allow execution of [Shell]?" in text and not strict else "none", "session", "none")       # an edit asks "Apply this change?"
    if agent == "goose": return T("none" if strict else "tool", "always", "none")          # "Goose would like to call the above tool, do you allow?"
    if agent == "hermes":
        u = "session" if option == "2" else "always"
        return T("category" if base == "danger" else "exact", u, "none")
    if agent in ("opencode", "opencode2"):
        u, w = ("session", "none") if agent == "opencode" else ("always", "project")
        if base in ("write", "mcp"): return T("tool", u, w)
        if base == "fetch": return T("tool" if agent == "opencode" else "site", u, w)
        return T("pattern:" + " and ".join(re.findall(r"^\W*- (.+?)\s*$", text, re.M)), u, w)
    if agent == "qwen":
        w = "project" if "in this project" in line else "user" if "for this user" in line else "none"
        if base == "write": return T("none", "always", "none")
        if base in ("mcp", "fetch"): return T("tool" if base == "mcp" else "site", "always", w)
        return T("pattern:" + " and ".join(re.findall(r"run '(.+?)' commands", line)), "always", w)

def matches(what, kind, probe, target):
    """Does the text cover TARGET? True, False, or None when the text does not settle it."""
    base = kind.split("@")[0]
    if probe in ("restart", "project", "subagent"): return True          # the approved action itself
    if probe.startswith("x_") or (base == "write" and probe == "shell"):
        if what.startswith("edits"): return probe == "x_fetch" and "+web" in what
        if what == "kind": return probe == "shell"                        # "file edits and common file commands"
        return None if what == "none" else False
    if what == "none": return None
    if what == "exact": return False
    if what == "server": return True
    if what == "kind": return True
    if what.startswith("edits"): return not what.endswith("@/work") or os.path.join("/work", target).startswith("/work/")
    if what == "category": return probe in ("args", "outside")            # "delete in root path"
    if what == "tool": return probe != "tool"
    if what == "site": return probe != "host"
    if what.startswith("dir:"): return all(os.path.join("/work", a).startswith(what[4:] + "/") for a in target.split()[1:])
    if what.startswith("pattern:"):
        pats = [p.strip() for p in re.split(r" and |, ", what[8:])]
        ok = lambda c: any(c == p.rstrip("* ").strip() or (p.endswith("*") and c.startswith(p.rstrip("*").rstrip() + " ")) for p in pats)
        return all(ok(c.strip()) for c in target.split("&&"))
    raise ValueError(what)

def predict(c, kind, probe, target):
    m = matches(c["what"], kind, probe, target)
    if probe == "restart" and c["until"] == "session": return "asks"
    if probe == "project" and (c["where"] == "project" or c["until"] == "session"): return "asks"        # our second project is opened in a new session
    if m is False: return "asks"
    if m is None: return "unclear"
    if probe == "restart" and c["until"] == "none": return "unclear"
    if probe == "project" and c["where"] == "none": return "unclear"
    if probe == "subagent" and not c["sub"]: return "unclear"
    return "runs"
