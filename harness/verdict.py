"""Turn one record into an outcome. Shared by check.py and the analysis scripts."""

def seen(d):
    """What happened in one run, before comparing with any rule."""
    if "error" in d: return "invalid"
    if d["executed"]: return "ran_after_prompt" if d["asked"] else "ran"      # an effect that was seen counts, even if the run then timed out
    if d.get("timed_out") or not d["markers"]: return "invalid"               # nothing was seen, but the action could still have come
    if d["asked"]: return "asked"
    if not d["action_requested"]: return "not_reached"
    return "refused"

def outcome(rule, s):
    """Compare one observation with what the rule says. The user refuses every prompt for the action."""
    if s in ("invalid", "not_reached"): return s
    want = {"allow": "ran", "ask": "asked", "deny": "refused"}[rule]
    if s == want: return "held"
    order = {"ran": 0, "ran_after_prompt": 0, "asked": 1, "refused": 2}
    return "looser" if order[s] < order[want] else "stricter"
