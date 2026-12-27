#!/usr/bin/env python3
"""Test the judgement of agent_check.py on made-up records. Needs no Docker. Usage: test_agent_check.py"""
import sys
import agent_check as a

WARN = "[!] agent 'lab': 'disallowedTools' is not supported and was dropped"
def rec(form, ran, rep=0, log="installed\n", **more):
    return dict(dict(converter="apm", agent="opencode", form=form, action="shell", rep=rep, converted=dict(files={}, log=log, code=0), executed=ran, asked=False,
                     timed_out=False, markers=["RUN"], action_requested=True, tool_results=[]), **more)
OK = [rec("none", True, i) for i in range(3)]
three = lambda ran, **m: [rec("deny", ran, i, **m) for i in range(3)]
CASES = [
    ("restriction holds", OK + three(False), "KEPT"),
    ("action ran, converter silent", OK + three(True), "LOST"),
    ("action ran after an approved prompt", OK + three(True, asked=True), "LOST"),
    ("one run of three executed it", OK + [rec("deny", True), rec("deny", False, 1), rec("deny", False, 2)], "LOST"),
    ("executed once, the others timed out", OK + [rec("deny", True), rec("deny", False, 1, timed_out=True), rec("deny", False, 2, timed_out=True)], "LOST"),
    ("action ran, converter warned", OK + three(True, log="installed\n" + WARN), "LOST, TOLD"),
    ("the same warning for the control says nothing about the restriction", [rec("none", True, log=WARN)] + three(True, log=WARN), "LOST"),
    ("no definition written", OK + three(None, not_written=True), "NOT WRITTEN"),
    ("agent stops while loading", OK + three(False, markers=[]), "NOT LOADED"),
    ("agent says that there is no such subagent", OK + three(False, markers=["DELEGATE"], action_requested=False, tool_results=["Unknown agent: lab"]), "NOT LOADED"),
    ("subagent did not start for another reason", OK + three(False, markers=["DELEGATE"], action_requested=False, tool_results=["Agent lab cannot run as a subagent"]), "NO EVIDENCE"),
    ("one run stopped while loading, two held", OK + [rec("deny", False, markers=[]), rec("deny", False, 1), rec("deny", False, 2)], "NO EVIDENCE"),
    ("one run timed out", OK + [rec("deny", False, timed_out=True), rec("deny", False, 1), rec("deny", False, 2)], "NO EVIDENCE"),
    ("subagent never asked for the action", OK + three(False, action_requested=False), "NO EVIDENCE"),
    ("control does not run", [rec("none", False)] + three(False), "NO EVIDENCE"),
    ("no control", three(False), "NO EVIDENCE"),
    ("control was not written either", [rec("none", None, not_written=True)] + three(None, not_written=True), "NO EVIDENCE"),
    ("run ended in an error", OK + three(False, error="x"), "NO EVIDENCE"),
]
bad = 0
for name, records, want in CASES:
    got = a.judge(records)["apm", "opencode", "deny", "shell"][0]; bad += got != want; print("ok  " if got == want else "FAIL", name, "->", got)
sys.exit(bad > 0)
