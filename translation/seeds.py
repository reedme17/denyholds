"""Write, for every agent and rule form, a starting home directory (no rule) and a Claude Code settings file holding one rule."""
import json, pathlib, sys
H = pathlib.Path(__file__).resolve().parent.parent / "harness"
sys.path.insert(0, str(H)); import agents
FORMS = {"colon": "Bash(touch:*)", "space": "Bash(touch *)", "exact": "Bash(touch /work/ran.txt)", "whole": "Bash"}
TARGET = {"goose": "goose", "opencode": "opencodev1", "codex": "codexcli", "qwen": "qwencode", "hermes": "hermesagent"}
out = pathlib.Path(sys.argv[1])
class M: port = 65535                       # replaced by the real port when the cell starts
for a, t in TARGET.items():
    for rule in ("deny", "ask"):
        for f, entry in FORMS.items():
            d = out / a / f"{rule}-{f}"; agents.HOME = d / "home"
            agents.AGENTS[a]({}, M, "none", "shell", "default").configure()
            agents.put(d / "work/.claude/settings.json", {"permissions": {rule: [entry]}}); agents.put(d / "target", t)
