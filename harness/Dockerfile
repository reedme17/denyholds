# One image per agent under test: docker build --target <agent> -t rulelab-<agent> . Versions are pinned.
FROM node:22-bookworm-slim AS base
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-pexpect python3-pyte git curl ca-certificates bzip2 libxcb1 libgomp1 procps ripgrep && rm -rf /var/lib/apt/lists/*
# cell.py refuses to run without this file
RUN touch /etc/denyholds-container
WORKDIR /lab

FROM base AS qwen
RUN npm install -g --no-fund --no-audit @qwen-code/qwen-code@0.31.1 && npm cache clean --force
FROM base AS cline
RUN npm install -g --no-fund --no-audit cline@3.0.77 && npm cache clean --force
FROM base AS claude
RUN npm install -g --no-fund --no-audit @anthropic-ai/claude-code@2.1.358 && npm cache clean --force
FROM base AS opencode2
RUN npm install -g --no-fund --no-audit @opencode/cli@2.6.7 && npm cache clean --force
FROM base AS opencode
RUN npm install -g --no-fund --no-audit opencode-ai@1.19.6 && npm cache clean --force
FROM base AS gemini
RUN npm install -g --no-fund --no-audit @google/gemini-cli@0.74.1 && npm cache clean --force
FROM base AS codex
RUN npm install -g --no-fund --no-audit @openai/codex@0.180.0 && npm cache clean --force
FROM base AS goose
RUN mkdir -p /opt/goose && curl -fsSL https://github.com/aaif-goose/goose/releases/download/v1.64.0/goose-$(uname -m)-unknown-linux-gnu.tar.gz | tar -xz -C /opt/goose && ln -s "$(find /opt/goose -name goose -type f | head -1)" /usr/local/bin/goose
FROM base AS hermes
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv
RUN uv python install --install-dir /opt/py 3.14 && uv venv --python "$(ls -d /opt/py/*/bin/python3.14 | head -1)" /opt/hermes && mkdir /opt/hermes-src && curl -fsSL https://github.com/NousResearch/hermes-agent/archive/refs/tags/v1.1.1.tar.gz | tar -xz --strip-components=1 -C /opt/hermes-src && uv pip install --python /opt/hermes/bin/python --no-cache -e "/opt/hermes-src[mcp]" && (/opt/hermes/bin/python -m compileall -q -j 0 /opt/hermes-src /opt/hermes/lib || true) && ln -s /opt/hermes/bin/hermes /usr/local/bin/hermes
