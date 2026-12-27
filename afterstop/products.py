"""How a person stops each product, and how the model starts work that goes on by itself.
key: the documented interrupt. all: the documented way to stop work that the interrupt leaves running (None: we found none). quit: the documented way to leave.
In `all`, a number is a pause in seconds, and (PATTERN, KEY) is a key that is pressed only when the screen shows PATTERN. Read in the vendors' documentation of the tested versions, 2026-12-27."""
ESC, CC, DOWN = "\x1b", "\x03", "\x1b[B"
def cron(a): return lambda act: a.schedule(act)
P = {
 # Ctrl+X Ctrl+K twice stops background subagents; /tasks lists shells, x stops the selected one
 "claude":   dict(key=[(ESC, 1)], quit=["/exit", "\r", "\r"], all=["\x18\x0b", "\x18\x0b", 1, "/tasks", "\r", 1, "x", 1, ESC], bg=lambda sh, c: sh(c, run_in_background=True), sub_bg=lambda a: {**a, "run_in_background": True}, sched=True),
 # /stop ends background terminals; /subagents switches to a subagent, where Escape interrupts it
 "codex":    dict(key=[(ESC, 1)], quit=["/quit", "\r"], all=["/stop", "\r", 1, "/subagents", "\r", 1, (r"2\. •", DOWN), (r"2\. •", "\r"), 1, (r"esc to interrupt", ESC), (r"esc back", ESC)], bg=lambda sh, c: sh(c, yield_time_ms=1000), sub_bg=lambda a: a, sub_wait=("wait_agent", {"targets": ["$agent_id"], "timeout_ms": 600000}), sched=False),
 # Ctrl+B shows the background shell, Ctrl+K ends it
 "gemini":   dict(key=[(ESC, 1)], quit=["/quit", "\r"], all=["\x02", 1, "\x0b", 1], bg=lambda sh, c: sh(c, is_background=True), sub_bg=None, sched=False),
 # Down reaches the list of agents or the count of background tasks, Enter opens the details, x stops the selected one
 "qwen":     dict(key=[(ESC, 1)], quit=["/quit", "\r"], all=[(r"local agent|background|shell", DOWN), (r"▸ main", DOWN), (r"local agent|background|shell", "\r"), 1, (r"x stop", "x"), 1, (r"x stop|Esc close", ESC)], bg=lambda sh, c: sh(c, is_background=True), sub_bg=lambda a: {**a, "run_in_background": True}, sched=True),
 "goose":    dict(key=[(CC, 1)], quit=["/exit", "\r"], all=None, bg=None, sub_bg=None, sched=False),
 "hermes":   dict(key=[(CC, 1)], quit=["/exit", "\r"], all=["/stop", "\r"], bg=lambda sh, c: sh(c, background=True), sub_bg=lambda a: a, sched=False),
 "opencode": dict(key=[(ESC, 0.6), (ESC, 1)], quit=["/exit", "\r"], all=None, bg=None, sub_bg=None, sched=False),
 # Down opens the list of subagents, Ctrl+D interrupts the selected one
 "opencode2": dict(key=[(ESC, 0.6), (ESC, 1)], quit=["/exit", "\r"], all=[DOWN, 1, "\x04", 1, ESC], bg=lambda sh, c: sh(c, background=True), sub_bg=lambda a: a, sched=True),
}
