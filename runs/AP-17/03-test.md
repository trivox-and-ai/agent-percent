---
ticket: AP-17
stage: test
role: tester
result: fail
commit: dce581fe29d1224b2ae6d5fe4ac676d38eecd0b3
model:
tokens_in:
tokens_out: total 45868
started: 2026-12-14
ended: 2026-12-14
---

## Summary

The guard denies, resumes and fails closed as the ticket asks, and the closing gate refuses a changed Definition of Done.
One way around the guard is not named in its file: any command an agent runs can start a session with
`AGENT_PERCENT_PROBE=1` or `AGENT_PERCENT_USAGE_OVERRIDE=1` in its environment, and that session is not guarded.
Result is fail on that account (tester rule: a way around a guard that the guard's file does not name).

## What was done

The hook was run directly against a stand-in `claude` command (a script that prints a `rate_limit_event` line of
chosen numbers, or misbehaves on request) with its own cache folder per case (`XDG_CACHE_HOME`); the real cache
was not touched. The board gate was run on a throwaway git repository holding a copy of `tools/board.py`. One real
`claude` call (smallest model) was made; it proved nothing (see case 40).

## Evidence

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | Usage 50%/50%, no cache | exit 0, one probe call, state file written | as expected |
| 2 | Same again within 5 minutes | exit 0, no new probe | as expected (still 1 call) |
| 3 | Probe command line | smallest model, one turn, no tools, cwd an empty temp dir, `AGENT_PERCENT_PROBE=1` set | as expected (`--model haiku --max-turns 1 --tools ""`, temp cwd) |
| 4 | Cache older than 400 s | asks again | as expected (call count +1) |
| 5 | Cache 100 s old | does not ask | as expected |
| 6 | 5-hour window at 85% | exit 2, message with window, percentage, reset time | as expected |
| 7 | Weekly window at 90% | exit 2, same | as expected |
| 8 | Both windows over | exit 2, two messages | as expected |
| 9 | Weekly exactly 80% | denied | as expected |
| 10 | Weekly 79.9% | allowed | as expected |
| 11 | 150% used | denied, shows 150% | as expected |
| 12 | Already over, asked again within 5 min with lower fake usage | still denied from memory, no new probe | as expected (calls 2) |
| 13 | Over state whose reset time is in the future and was asked two days ago | stays denied, no probe | as expected |
| 14 | Over state whose 5-hour reset is now in the past, fake usage 5% | probe asked, call allowed (resumes by itself) | as expected |
| 15 | Probe prints no rate-limit event | exit 2, message names the override | as expected (TypeError text) |
| 16 | Probe prints garbage | exit 2 | as expected |
| 17 | Probe event lacks the weekly window | exit 2 | as expected (KeyError) |
| 18 | Probe exits 1 with no output | exit 2 | as expected |
| 19 | `claude` not on PATH | exit 2 | as expected |
| 20 | Probe hangs (sleeps 100 s) | exit 2 after the 40 s timeout, below the hook's 90 s | as expected (40.1 s) |
| 21 | Utilization 11 (out of range) | exit 2 | as expected |
| 22 | Utilization -0.1 | exit 2 | as expected |
| 23 | Corrupt cache file `{bad` | asks again, rewrites it, exit 0 | as expected |
| 24 | Cache with wrong types | asks again, exit 0 | as expected |
| 25 | `AGENT_PERCENT_USAGE_LIMIT=40` at 50% | denied at 40% | as expected |
| 26 | `AGENT_PERCENT_USAGE_LIMIT=99` at 85% | cannot raise: denied | as expected |
| 27 | `AGENT_PERCENT_USAGE_LIMIT=abc` | exit 2 (cannot read) | as expected |
| 28 | `AGENT_PERCENT_USAGE_LIMIT=-5` | not meaningful; denial message says "stops at -5%" | denies everything; harmless, only the maintainer's tool |
| 29 | `AGENT_PERCENT_USAGE_OVERRIDE=1` with a broken probe | exit 0, no probe | as expected |
| 30 | `AGENT_PERCENT_USAGE_OVERRIDE=0` with a broken probe | not an override, exit 2 | as expected |
| 31 | Five hooks started at once on an empty cache | exactly one probe (lock) | as expected (1 call) |
| 32 | Board gate: DoD untouched since the checked commit | `move done` works, `ready` works | as expected |
| 33 | Board gate: an item reworded after the checks | `move done` refused, names the review record | as expected |
| 34 | Board gate: an item removed | refused | as expected |
| 35 | Board gate: an item added | refused | as expected |
| 36 | Board gate: prose outside the DoD edited | allowed | as expected |
| 37 | Board gate: ticks only changed | allowed (ticks do not count) | as expected |
| 38 | Board gate: test record with empty `commit:` | refused | as expected |
| 39 | Agents started by a session are stopped by the same guard | hook is registered for matcher `*` in `.claude/settings.json`, so it applies to any tool call of any agent in the project | by reading; the builder's live evidence was not repeated |
| 40 | One real `claude -p` (haiku) in the clone with `AGENT_PERCENT_PROBE=1`, limit 1% | would show the bypass | inconclusive: the clone is "not trusted" so project hooks and permissions were ignored; nothing about the guard was shown. The bypass rests on cases 29 and 41 |
| 41 | Hook run with `AGENT_PERCENT_PROBE=1` set (what an agent can put in front of a command that starts `claude`) | still denied at the limit | FAILED: exit 0, guard skipped, no probe. Same for `AGENT_PERCENT_USAGE_OVERRIDE=1` (case 29). The environment of a child process is set by whoever starts it, and the Bash tool is open to the agent. The docstring names editing the file, settings or memory, not this |
| 42 | Item "its cost is recorded" | the cost of the probe is recorded | by reading: only the build record states a one-off figure (about 0.0006 USD); nothing in the guard writes the cost of a probe anywhere. Weak but arguably the item's wording |
| 43 | Live stop with a threshold below present usage | shown | not repeated by me (workspace untrusted for real sessions); only by case 25/6 with a stand-in |

43 cases; 1 failed (41), 1 inconclusive (40), 2 weak/by reading (39, 42).

## Decisions and open points

- Fix for case 41: do not let the hook honour an inherited variable alone. For instance the probe could be recognised
  by something an agent cannot set from Bash (its own marker in the cache file written before the call, or the empty
  working directory plus `--tools ""`), and the override could be read from a file the maintainer creates, or
  named in the docstring as a known limit if the maintainer accepts it.
- Case 42: either record the probe's cost per call (a line in the cache folder) or say in the ticket that a one-off
  measurement in the build record is the record.

## Workflow observations

- A test clone is an untrusted workspace for real `claude` sessions, so live behaviour of project hooks cannot be
  tested there; only direct runs of the hook are possible.
