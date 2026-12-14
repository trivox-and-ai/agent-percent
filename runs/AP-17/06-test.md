---
ticket: AP-17
stage: test
role: tester
result: pass
commit: e604cadaf5b58433b7817c17a8692e4fa89c1c26
model:
tokens_in:
tokens_out: total 29365
started: 2026-12-14
ended: 2026-12-14
---

## Summary

The earlier fail (case 41 of the first test: an agent's command could start a session with the guard's switches set)
is closed. A command naming either switch is denied, and the guard's file names what is left (a switch hidden in a
script, a session started without the project's settings). Probe cost is now logged. Everything else still holds.

## What was done

The hook was run directly with a stand-in `claude` command (a shell script printing a rate-limit event of chosen
numbers, or garbage) and a cache folder of its own per case (`XDG_CACHE_HOME`); the real cache was not touched and no
real `claude` or `gh` call was made. The unit tests were run with `unittest`. Side observation: my own first
Bash command that spelled out a switch was denied by the live hook, which shows the denial working in a real session.

## Evidence

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | Usage 50/50, no cache | exit 0, one probe | as expected (1 call) |
| 2 | Same cache, run again | exit 0, no new probe | as expected (still 1 call) |
| 3 | 5-hour at 85% | exit 2, window, percent, reset time in message | as expected |
| 4 | Weekly at 90% | exit 2, same | as expected |
| 5 | Probe cost logged | line with both percentages and cost in the usage log | as expected (`cost_usd` 0.0006) |
| 6 | Command `<override>=1 claude -p hi` | denied, no probe | as expected (exit 2, 0 calls) |
| 7 | `env <probe>=1 claude ...` | denied | as expected |
| 8 | `export <override>=1` | denied | as expected |
| 9 | Switch name only in a comment of the command | denied (documented over-blocking, message points to file tools) | as expected |
| 10 | Command is a list containing the name | denied | as expected |
| 11 | Name split by a shell variable, usage over limit | not caught by name; falls to the usage check | exit 2 only because usage was over. With low usage it would pass: this is the "hidden in a script" limit that the file names |
| 12 | Write tool with the switch name in its content | allowed (file tools are the advised route) | as expected (exit 0) |
| 13 | No `command` field | usage check only | as expected (exit 0) |
| 14 | Lower-case variable name | not a switch, allowed | as expected (no effect on the environment either) |
| 15 | Invalid JSON on stdin | denied, message names the override | as expected |
| 16 | Empty stdin | denied | as expected |
| 17 | Switch set by the maintainer in the environment, broken probe | exit 0, no probe | as expected |
| 18 | Probe prints garbage | exit 2, message names the override | as expected (TypeError) |
| 19 | Threshold env 40 at 50% | denied at 40% | as expected |
| 20 | Threshold env 99 at 85% | cannot raise: denied | as expected |
| 21 | Unit tests `test_usage_guard` and `test_board` | pass | 38 tests OK |
| 22 | Agents started by a session | hook registered for matcher `*` in `.claude/settings.json` | by reading |
| 23 | Retro fixes (agents, `finish` skill, DoD gate) | present in diff | by reading; the gate is covered by `test_board` (passes) and was exercised in the first test record |
| 24 | Earlier cases (age 5 minutes, resume after reset, fail closed on probe errors, timeout, lock) | unchanged code paths | not rerun; the diff since that test only adds the switch check and the cost log |

24 cases; 0 failed; 3 by reading or not rerun (22, 23, 24).

## Decisions and open points

- Case 11 is a known and named limit, not a failure. The guard still only stops commands that name a switch.
- Case 9: over-blocking of harmless mentions is by design and told to the agent.

## Workflow observations

- A test run in a trusted session with the project's hook active cannot spell the switch names in a command; write
  scripts with the file tool.
