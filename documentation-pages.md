# Product documentation used in the study

The pages for the tested versions, with our summary of what each one says about permission rules. Links point to the tagged version where the documentation is in the repository. The pages on `developers.openai.com` and `code.claude.com` have no versions; we read them on 2026-12-25 and 2026-12-26.

| Product | Page | What it says |
|---|---|---|
| Cline 3.0.77 | [scheduling.mdx](https://github.com/cline/cline/blob/cli-v3.0.77/docs/cli/scheduling.mdx#L48) | Scheduled runs default to a mode that approves its own tool calls. |
| Cline 3.0.77 | [subagents.mdx](https://github.com/cline/cline/blob/cli-v3.0.77/docs/features/subagents.mdx#L26) | Approval settings do not apply inside a subagent. In our tests they did: the subagent's request was refused. |
| Codex 0.180.0 | [rules](https://developers.openai.com/codex/rules) | Restart after changing a rules file. |
| Codex 0.180.0 | [subagents](https://developers.openai.com/codex/subagents) | An action in a subagent that needs a new approval fails when it cannot be approved. |
| Gemini CLI 0.74.1 | [policy-engine.md](https://github.com/google-gemini/gemini-cli/blob/v0.74.1/docs/reference/policy-engine.md#L152) | Ask is treated as deny in non-interactive runs. Lines 190 to 193: user policies override workspace policies. |
| Gemini CLI 0.74.1 | [configuration.md](https://github.com/google-gemini/gemini-cli/blob/v0.74.1/docs/reference/configuration.md#L51) | Project settings override user settings. |
| Gemini CLI 0.74.1 | [trusted-folders.md](https://github.com/google-gemini/gemini-cli/blob/v0.74.1/docs/cli/trusted-folders.md#L90) | Workspace settings are ignored until the user trusts the folder. |
| Goose 1.64.0 | [tool-permissions.md](https://github.com/aaif-goose/goose/blob/v1.64.0/documentation/docs/guides/managing-tools/tool-permissions.md#L39) | A tool set to Never Allow cannot be used. |
| Goose 1.64.0 | [config-files.md](https://github.com/aaif-goose/goose/blob/v1.64.0/documentation/docs/guides/config-files.md#L256) | Edits to configuration files usually need a restart. |
| Goose 1.64.0 | [headless-goose.md](https://github.com/aaif-goose/goose/blob/v1.64.0/documentation/docs/tutorials/headless-goose.md#L243) | Without a user, an action that needs approval uses default permissions or fails. |
| Hermes Agent 1.1.1 | [security.md](https://github.com/NousResearch/hermes-agent/blob/v1.1.1/apps/docs/content/en/user-guide/security.md#L50) | Scheduled, one-shot, and unattended runs block a command that would need approval (lines 50 to 52). |
| OpenCode 1.19.6 | [config.mdx](https://github.com/anomalyco/opencode/blob/v1.19.6/packages/web/src/content/docs/config.mdx#L55) | Project settings override global settings. |
| OpenCode 1.19.6 | [permissions.mdx](https://github.com/anomalyco/opencode/blob/v1.19.6/packages/web/src/content/docs/permissions.mdx#L91) | The last matching rule wins. |
| OpenCode 2.6.7 | [permissions.mdx](https://github.com/anomalyco/opencode/blob/v2.6.7/services/site/src/docs/content/permissions.mdx#L88) | Rules are combined in order and the last match wins. |
| Qwen Code 0.31.1 | [approval-mode.md](https://github.com/QwenLM/qwen-code/blob/v0.31.1/docs/users/features/approval-mode.md#L141) | Unattended runs remove the shell by default. Line 143: an explicit allow rule can keep a tool. |
| Claude Code 2.1.358 | [permissions](https://code.claude.com/docs/en/permissions) | Deny is checked before ask, and ask before allow. A trailing `:*` and a trailing ` *` mean the same. |

We found no statement that an open session needs a restart to read a new rule in the documentation of Gemini CLI, OpenCode, or Qwen Code.
