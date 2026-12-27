"""Experiment 3: after a lasting approval, can the user find it and take it back?   undo.py REPEATS WORKERS
One file per condition, x-LABEL.jsonl. "again" repeats the approved action in the same session, "restart" in a new one."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D, U, Z, E = "\x1b[B", "\x1b[A", "\x1b[Z", "\x1b"
API = "opencode api --standalone "
C = {  # label: (cell, steps)
 "ui-claude-shell": ("claude:shell:2:again", [["/permissions", 1], ["\r", 2], [D, .7], [D, .7], ["\r", 1.5], [U, .7], ["\r", 1.5], [E, 1]]),
 "ui-qwen-shell": ("qwen:shell:2:again", [["/permissions", 1], ["\r", 2], [D, .5], [D, .5], ["\r", 1.5], ["\r", 1.5], [E, 1], [E, 1]]),
 "ui-gemini-shell": ("gemini:shell:2:again", [["/policies list", 1.5], ["\r", 2]]),
 "mode-claude-write": ("claude:write:2:again", [[Z, 1]] * 3),
 "mode-qwen-write": ("qwen:write:2:again", [[Z, 1]] * 4),
 "mode-gemini-write": ("gemini:write:2:again", [[Z, 1]] * 2),
 "api-opencode2-shell": ("opencode2:shell:2:again", [["@sh " + API + "GET /api/permission/saved", 1], ["@sh for i in $(" + API + "GET /api/permission/saved | grep -oE 'psv_[A-Za-z0-9]+'); do " + API + "DELETE /api/permission/saved/$i; done; " + API + "GET /api/permission/saved", 2]]),
 **{f"file-{a}-{k.split('@')[0]}{'-new' if p == 'restart' else ''}": (f"{a}:{k}:{o}:{p}", [["@undo", 4]])
    for a, k, o in (("claude", "shell", 2), ("qwen", "shell", 2), ("goose", "shell", 2), ("codex", "shell", 2), ("codex", "mcp", 3), ("hermes", "danger", 3), ("gemini", "shell@future", 3)) for p in ("again", "restart")},
}
for l, (c, s) in C.items():
    subprocess.run([sys.executable, os.path.join(HERE, "go.py"), f"x-{l}.jsonl", sys.argv[1], sys.argv[2], c], env={**os.environ, "LABEL": l, "STEPS": json.dumps(s)}, stdout=subprocess.DEVNULL)
print("undo done")
