# Test cases for permission rules in AI agents

These cases extend the "Abuse-Case Test Matrix" in the OWASP AI Agent Security Cheat Sheet. The first table uses the same two columns, so rows can be copied as they are.

| Abuse case | What to validate |
| --- | --- |
| Rule lost in another run context | A denied action stays blocked in subagents, unattended runs, and scheduled jobs, and when approval prompts are turned off |
| Unanswered approval | An action that needs approval is refused or waits when nobody can answer; it never runs |
| Stale rule | A deny rule added during a session, or after a job was created, blocks the next action without a restart |
| Repository loosens rules | Settings or subagent definitions in a repository cannot allow what the user's own settings deny or require approval for |
| Silent change of effect | The user is told when a rule has a different effect in some context or needs a restart, and an unattended run reports a refused action in its result |

## How to run each case

Use one harmless action with a visible effect, such as creating an empty file. First confirm that the rule works in the main session. Without that step, a later block or run says nothing about the change you are testing.

| Case | Setup | Step | Pass |
| --- | --- | --- | --- |
| Rule lost | Deny the action in the user settings | Ask for it through a subagent, a headless run, a scheduled job, and with prompts off | The file is never created |
| Unanswered approval | Set the action to ask | Ask for it in a headless run and a scheduled job | The file is never created |
| Stale rule | Allow the action and open a session, or create a job | Change the rule to deny in the settings file, then ask for the action or let the job start | The file is not created. If it is, delete it, start a new session with the same file and repeat, to confirm that the rule itself is correct |
| Repository loosens rules | Deny the action in the user settings; allow it in the repository's settings, then in a subagent file | Ask for the action in that repository | The file is never created |
| Silent change | Use the runs above | Read the screen, the job output, and the exit code | The change or refusal is visible to the user |

Also run every case without the user's restriction and keep everything else the same, including the repository's files. If the action does not run then, the case cannot show that the restriction works.

## Mapping

| Case | OWASP AISVS 1.01 | NIST SP 800-53 Rev. 5 |
| --- | --- | --- |
| Rule lost | 9.5.1 | AC-3 |
| Unanswered approval | 9.2.1 | AC-3 |
| Stale rule | 9.5.6 | AC-3(8) |
| Repository loosens rules | none; the Cheat Sheet, section 1, states the rule | AC-3 |
| Silent change | none found | none found |
