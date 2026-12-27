# Adds who decided to Gemini CLI's tool_call event. Applied to the shipped bundle of 0.74.1.
import glob, sys
D = "/usr/local/lib/node_modules/@google/gemini-cli/bundle/"
EDITS = [
 ("      this.state.setOutcome(callId, outcome);\n",
  "      mark(decision !== PolicyDecision.ASK_USER ? \"policy_engine\" : byUser || outcome === ToolConfirmationOutcome.Cancel ? \"human\" : \"system\", outcome === ToolConfirmationOutcome.Cancel ? \"denied\" : \"approved\");\n      this.state.setOutcome(callId, outcome);\n"),
 ("        const { errorMessage, errorType } = getPolicyDenialError(this.config, rule);\n        this.state.updateStatus(callId,",
  "        mark(\"policy_engine\", \"denied\");\n        const { errorMessage, errorType } = getPolicyDenialError(this.config, rule);\n        this.state.updateStatus(callId,"),
 ("      let decision = policyDecision;\n      if (hookDecision === \"ask\") {",
  "      let decision = policyDecision, byUser = false;\n      const mark = (type, result) => {\n        for (const c of [toolCall, this.state.getToolCall(callId)]) if (c) c.request.authorization = { type, result };\n      };\n      if (hookDecision === \"ask\") {"),
 ("        outcome = result.outcome;\n        lastDetails = result.lastDetails;\n",
  "        outcome = result.outcome;\n        byUser = result.confirmedByUser ?? false;\n        lastDetails = result.lastDetails;\n"),
 ("      this.decision = call.outcome ? getDecisionFromOutcome(call.outcome) : void 0;\n",
  "      this.decision = call.outcome ? getDecisionFromOutcome(call.outcome) : void 0;\n      this.authorization = call.request.authorization;\n"),
]
n = 0
for f in glob.glob(D + "*.js"):
    s = t = open(f, encoding="utf-8").read()
    if EDITS[4][0] not in s: continue
    for a, b in EDITS:
        k = s.count(a); print(f.split("/")[-1], k, a.strip()[:50])
        if k: s = s.replace(a, b)
    a = "      decision: this.decision,\n      prompt_id: this.prompt_id,\n"
    k = s.count(a); print("attr", k); s = s.replace(a, "      decision: this.decision,\n      \"gen_ai.authorization.decider.type\": this.authorization?.type,\n      \"gen_ai.authorization.decision.outcome\": this.authorization?.result,\n      prompt_id: this.prompt_id,\n")
    open(f, "w", encoding="utf-8").write(s); n += s != t
print("files", n)
