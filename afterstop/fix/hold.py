#!/usr/bin/env python3
"""hold.py   After you stop Claude Code, it starts nothing by itself until you write again.

A finished background command or subagent normally opens a new turn, also after you pressed Esc. This hook refuses such a turn while a stop is in force,
keeps the notice, and hands it to the agent together with your next message. Register it for Interrupt and UserPromptSubmit in ~/.claude/settings.json.
"""
import json, os, pathlib, re, sys
AUTO = re.compile(r"\s*<task-notification>")          # how Claude Code 2.1.358 words a turn that finished background work starts
def main():
    d = json.load(sys.stdin); held = pathlib.Path(os.path.expanduser("~/.claude/held")) / re.sub(r"\W", "_", d["session_id"]); event = d.get("hook_event_name")
    if event == "Interrupt" and d.get("source") == "user": held.parent.mkdir(parents=True, exist_ok=True); held.touch()
    elif event == "UserPromptSubmit" and held.exists():
        if AUTO.match(d.get("prompt", "")):
            with held.open("a") as f: f.write(d["prompt"] + "\n")
            print(json.dumps({"decision": "block", "reason": "You stopped the agent. Background work has ended since then; the agent will hear about it with your next message.", "hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "suppressOriginalPrompt": True}}))
        else:
            notes = held.read_text(); held.unlink()
            if notes: print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": "Ended while the person had stopped you:\n" + notes}}))
main()
