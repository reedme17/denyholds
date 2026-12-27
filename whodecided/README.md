# WhoDecided

**Your dashboard says that people refused 8% of what the agent asked for. Did they?**

WhoDecided runs a coding agent with a scripted model and a scripted person, so that it is known who decided each request. It then computes two numbers from the agent's own records and compares them with what happened. It is an addition to [DenyHolds](../README.md).

## One example

A day with 12 requests. A saved rule allows 9. A person approves 2 and refuses 1.

| | Requests that a person decided | Of those, refused |
|---|---|---|
| **What happened** | **25%** | **33%** |
| Claude Code 2.1.358, Qwen Code 0.32.0 | 25% | 33% |
| Codex 0.180.0, documented fields | 18% | 0% |
| Gemini CLI 0.74.1, documented fields | 100% | 8% |
| Goose 1.64.0, any trace in the export | 8% | 100% |
| Hermes Agent 1.1.1, any trace in the default export | 8% | 100% |
| OpenCode 1.19.6 and 2.6.7, any trace in the export | 25% | 33% |

Goose, Hermes Agent, and OpenCode document no field for who decided. The results describe these versions on Linux, not later releases.

## Test one agent

You need Linux with Docker and Python 3. No model account is needed. All commands run from the top folder of the repository.

```bash
docker build --target gemini -t rulelab-gemini - < harness/Dockerfile
```

```bash
python3 whodecided/check.py gemini 90,9,1
```

The last argument is a workload: 90 requests allowed by a rule, 9 approved by a person, and 1 refused by a person. The check runs four short sessions and ends with the numbers that the records would show for this workload:

```text
                     human share  refusal share
  what happened              10%            10%
  documented fields         100%             1%
  any trace                  10%            10%
```

| Exit code | Meaning |
|---|---|
| 0 | the documented fields give the right numbers |
| 1 | they do not, or the product documents no field |
| 2 | a session failed |

Agents: `claude`, `codex`, `gemini`, `goose`, `hermes`, `opencode`, `opencode2`, `qwen`. Hermes Agent also needs its telemetry plugin: `docker build -t rulelab-hermesrelay -f whodecided/Dockerfile.hermes-relay whodecided`. For Qwen Code we tested 0.32.0; change the version in `harness/Dockerfile` before building.

A wrong number is a statement about the record. It does not mean that a permission was bypassed.

## Test your own dashboard

You can do the same by hand with any agent and any collector. Run a session with one request that a rule allows, one that you approve, and one that you refuse. Your dashboard should then show that a person decided 2 of 3 requests and refused 1 of those 2.

## What a record needs

1. Every request gets one decision record, including requests that a person refuses.
2. The component that settles the request writes who decided.
3. Nobody is not a person. A timeout or a missing terminal needs its own value.
4. An automated reviewer is neither a person nor a rule.
5. The record carries the identifier of the tool call and survives the end of the program.

`fix/gemini.py` and `fix/hermesrelay.py` make this change in the installed copies of Gemini CLI and Hermes Agent. They write `gen_ai.authorization.decision.outcome` and `gen_ai.authorization.decider.type`, the fields of an open OpenTelemetry proposal. To build a repaired copy:

```bash
docker build --build-arg AGENT=gemini -t rulelab-gemini-fixed whodecided/fix
```

```bash
python3 whodecided/check.py gemini-fixed 90,9,1
```

## Reproduce the paper

This needs only Python 3. It regenerates every number and table from the raw records and then checks the statements in the text:

```bash
sh whodecided/analysis/all.sh
```

| Path | Content |
|---|---|
| `check.py` | the test of one agent |
| `session.py`, `go.py` | one session, and many sessions |
| `rates.py` | how the records of each product are read |
| `pairs.py`, `disk.py` | comparisons of two kinds of session without any reading rule |
| `fix/` | the two repairs |
| `data/` | one JSON record per session: `main`, `refuse`, `mixes` (main experiment), `max` (every recording setting on), `old` (older Gemini CLI), `fixed` (repaired products), `flush1` and `flush2` (lost records of OpenCode 1), `void/` (sessions that are not counted) |
| `analysis/`, `tables/` | the scripts and their output in LaTeX |

Older versions of Gemini CLI: see `Dockerfile.old-gemini`.

## Cite

*Counted as Human: Testing the Oversight Numbers in AI Agent Records.* Ting Yan, 2026.

Apache-2.0, like the rest of the repository. Product names and the product text in the records belong to their owners. This project is not affiliated with any of the tested products.
