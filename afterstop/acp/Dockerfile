# The two products that speak the Agent Client Protocol through an official adapter, and the protocol parts of Hermes Agent.
# docker build --target claude -t rulelab-claude-acp . ; the same for codex and hermes
FROM rulelab-claude AS claude
RUN npm install -g @agentclientprotocol/claude-agent-acp@0.120.1
FROM rulelab-codex AS codex
RUN npm install -g @agentclientprotocol/codex-acp@2.18.0
FROM rulelab-hermes AS hermes
RUN uv pip install --python /opt/hermes/bin/python agent-client-protocol==0.9.0      # the version that the acp extra of Hermes Agent 1.1.1 pins
