"""Experiment 4: change only the words of the lasting options in two installed products, so that each says what it covers.
Runs while a derived test image is built. Every replacement must match exactly, and no approval rule is touched."""
import glob, os, subprocess, sys
def put(files, pairs):
    n = 0
    for f in files:
        s = open(f, encoding="utf-8").read(); hit = 0
        for a, b, count in pairs:
            if s.count(a) != count: break
            hit += 1
        if hit != len(pairs): continue
        for a, b, _ in pairs: s = s.replace(a, b)
        open(f, "w", encoding="utf-8").write(s); n += 1; print("changed", f)
    if not n: sys.exit("nothing changed")
real = lambda c: os.path.dirname(os.path.realpath(subprocess.run(["which", c], capture_output=True, text=True).stdout.strip()))
if sys.argv[1] == "qwen":
    put(glob.glob(real("qwen") + "/**/chunks/*.js", recursive=True), [
        ('label:t("Yes, allow always"),value:"proceed_always"', 'label:"Allow all file edits and web fetches, in any folder, until you quit (subagents too; undo: Shift+Tab)",value:"proceed_always"', 1),
        ('t("Always allow {{action}} in this project",{action:friendlyLabel.trim()})', '`Always allow ${friendlyLabel.trim()}${confirmationDetails.type==="mcp"?" with any input":""} in this project, also after a restart (subagents too; undo: /permissions)`', 3),
        ('t("Always allow {{action}} for this user",{action:friendlyLabel.trim()})', '`Always allow ${friendlyLabel.trim()}${confirmationDetails.type==="mcp"?" with any input":""} in all projects, also after a restart (subagents too; undo: /permissions)`', 3)])
if sys.argv[1] == "gemini":
    edit = 'if (isTrustedFolder && !confirmationDetails.isBuildFile) {\n          options2.push({\n            label: "Allow for this session"'
    run = 'label: `Allow for this session`'
    put(glob.glob(real("gemini") + "/interactiveCli-*.js"), [
        (edit, edit.replace('"Allow for this session"', '"Allow all file edits in this workspace until you quit (subagents too; undo: Shift+Tab)"'), 1),
        (run, 'label: `Allow every ${(confirmationDetails.rootCommands || [confirmationDetails.rootCommand]).map((c) => "\'" + c + "\'").join(" and ")} command until you quit (subagents too; cannot be undone before)`', 1),
        ('label: "Allow tool for this session"', 'label: "Allow this tool with any input until you quit (subagents too; cannot be undone before)"', 1),
        ('label: "Allow all server tools for this session"', 'label: "Allow every tool of this server with any input until you quit (subagents too; cannot be undone before)"', 1)])
