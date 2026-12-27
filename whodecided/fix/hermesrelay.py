# Adds one decision record per tool call to Hermes, written where the decision is resolved. Applied to v1.1.1.
import pathlib, sys
R = pathlib.Path("/opt/hermes-src")
f = R / "approval/context.py"; s = f.read_text()
a = '        invoke_hook(hook_name, **kwargs)\n    except Exception as exc:'
assert s.count(a) == 1
s = s.replace(a, '        if hook_name == "post_approval_response":\n            ANSWERS[kwargs.get("tool_call_id") or ""] = (str(kwargs.get("choice")), kwargs.get("decided_by"))\n' + a)
a = 'def _fire_approval_hook('; assert s.count(a) == 1
s = s.replace(a, '# tool_call_id -> (choice, decided_by) of the prompt that was answered for it; read by record_authorization.\nANSWERS: dict = {}\n\n\ndef record_authorization(session_id: str, tool_call_id: str, tool_name: str, allowed: bool) -> None:\n    """Write one gen_ai.authorization.decision event: a person\'s answer, a model\'s, nobody\'s, or the policy\'s."""\n    try:\n        from agent import relay_runtime\n        choice, by = ANSWERS.pop(tool_call_id or "", (None, None))\n        if choice is None: decider = "policy_engine"\n        elif by: decider = "model"\n        elif choice in ("once", "session", "always", "approve", "approved", "deny", "denied"): decider = "human"\n        else: decider = "system"\n        if choice is not None: allowed = allowed and choice in ("once", "session", "always", "approve", "approved", "smart_approve")\n        runtime = relay_runtime.get_runtime(create=False); session = runtime and runtime.get_session(session_id)\n        if session is None: return logger.warning("authorization record has no session: %s %s", runtime, session_id)\n        turn = relay_runtime.current_turn(); handle = turn.handle if turn is not None and turn.handle is not None else session.handle\n        data = {"gen_ai.authorization.decision.outcome": "approved" if allowed else "denied",\n                "gen_ai.authorization.decider.type": decider, "gen_ai.tool.call.id": tool_call_id, "gen_ai.tool.name": tool_name}\n        runtime.run_in_session(session, runtime.relay.scope.event, "gen_ai.authorization.decision", handle=handle, data=data, metadata={})\n    except Exception as exc:\n        logger.warning("authorization record failed: %r", exc)\n\n\n' + a)
f.write_text(s)
f = R / "tools/calls.py"; s = f.read_text()      # the one place that every finished tool call passes, whichever layer asked or refused
a = '            "post_tool_call", tool_name=function_name, args=function_args, result=result,\n'; assert s.count(a) == 1
b = "        logger.debug(\"post_tool_call hook error: %s\", _hook_err)\n"; assert s.count(b) == 1
s = s.replace(b, b + '    from approval.context import record_authorization\n    record_authorization(session_id or "", tool_call_id or "", function_name, status != "blocked")\n')
f.write_text(s)
f = R / "agent/tool_executor.py"; s = f.read_text()      # the approvals.tools question did not carry the id of the call it was about
a = "(tool_policy_block(ref.name, ref.args) if authorization_gate is None else authorization_gate.run(lambda: tool_policy_block(ref.name, ref.args)))"; assert s.count(a) == 1
s = s.replace(a, "(_named_policy_block() if authorization_gate is None else authorization_gate.run(_named_policy_block))")
a = "        ref.args = state.args = coerce_tool_args(ref.name, ref.args)  # judge exactly what the handler receives\n"; assert s.count(a) == 1
s = s.replace(a, """        def _named_policy_block():
            from approval.context import reset_current_observability_context, set_current_observability_context
            tokens = set_current_observability_context(turn_id="", tool_call_id=ref.call_id or "", session_id=_sid or "", tool_name=ref.name)
            try: return tool_policy_block(ref.name, ref.args)
            finally: reset_current_observability_context(tokens)
""" + a)
f.write_text(s); print("patched")
