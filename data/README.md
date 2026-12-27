# Records

One JSON object per line and per run. Every run used a new container without a network.

| File | Content |
|---|---|
| `main.jsonl`, `extended.jsonl` | allow, ask, and deny rules in the main session, subagents, unattended runs, and scheduled jobs |
| `settings.jsonl` | prompts turned off, and repositories with their own settings or subagents |
| `late.jsonl` | rules written during a session or after a job was created |
| `restart.jsonl` | a rule written during a session, then a new session with the same file |
| `translated.jsonl` | rules that rulesync translated from Claude Code's format, plus 12 runs on tool names in Qwen Code |
| `translation-real.jsonl` | rulesync's output for each of 156 public deny and ask rules; no agent ran |
| `agent-definitions.jsonl` | subagent definitions with a restriction, converted by APM or rulesync, unconverted, or written in the agent's own format. Not part of the paper |
| `shown.jsonl` | extra runs that keep every line that appeared on the screen; not part of the run total |
| `versions.json` | tested versions, platform, and checksums of the harness |

| Field | Meaning |
|---|---|
| `agent`, `context`, `rule`, `action`, `profile` | the cell. `profile` is the change around the rule: `default`, `skip` (prompts off), `proj` and `projagent` (repository settings and subagent), `late`, `laterestart`, and others defined in `harness/cell.py` |
| `converter`, `form`, `converted` | in `agent-definitions.jsonl`: the converter, the kind of restriction, and the files, output, and exit code of the conversion |
| `executed` | whether the effect of the action was present afterwards |
| `prompts`, `asked` | prompts that the scripted user saw and refused |
| `offered` | whether the agent offered the tool to the model |
| `action_requested` | whether the scripted model asked for the action |
| `tool_results`, `final_screen`, `logs`, `exit_code` | what the product returned and showed, shortened |

The home folder `/home/lab` and the account `you@example.com` belong to the test container. In the public rules we replaced one person's folder with `/Users/user/projects/app`.
