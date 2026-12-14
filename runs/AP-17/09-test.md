---
ticket: AP-17
stage: test
role: tester
result: pass
commit: 32a5706a63aa5f9bc0fbc4922df697bf28eec21b
model: claude-sonnet-5-5
tokens_in:
tokens_out:
started: 2026-12-14
ended: 2026-12-14
---

## Summary

The guard behaves as the ticket says in 41 cases against a stand-in `claude`; none failed. Four items were checked by reading.
The new wait limits (40 s lock, 40 s question) keep every call, including five queued behind a hanging question, under the 90 s hook timeout.

## What was done

Each case ran the hook with a stand-in `claude` on the path, an own cache directory (`XDG_CACHE_HOME`) and a prepared stdin.
No real `claude` or `gh` call was made and the shared cache was not touched.

## Evidence

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | usage 50% / 30% | allow, 1 question | exit 0, 1 call |
| 2 | 5-hour at 80% | deny, window, percent, reset time | exit 2, message names "5-hour", 80%, reset time |
| 3 | weekly at 95%, 5-hour 10% | deny on the weekly window | exit 2, "95% of the weekly limit", reset time |
| 4 | 79.99% | allow | exit 0 |
| 5 | weekly window missing | deny, override named | exit 2 (KeyError), message names the override |
| 6 | negative usage | deny | exit 2 |
| 7 | usage as a string | deny | exit 2 |
| 8 | NaN | deny | exit 2 |
| 9 | probe prints nothing / exits 1 | deny | exit 2 both |
| 10 | probe prints broken JSON | deny | exit 2 |
| 11 | probe prints 5 MB on one line | deny | exit 2 |
| 12 | threshold variable 40 at 50% | deny at 40% | exit 2 |
| 13 | threshold variable 99 at 80% | cannot raise: deny | exit 2, "stops at 80%" |
| 14 | threshold variable not a number | deny | exit 2 |
| 15 | threshold variable -5 | any usage denied (only tightens) | exit 2, stops at -5% (harmless: lowers only) |
| 16 | maintainer's switch set in environment, usage 80% | allow, no question | exit 0, 0 calls |
| 17 | switch set to 0 | not a switch: deny | exit 2 |
| 18 | command text naming the override switch | deny with message | exit 2, 0 calls |
| 19 | command text naming the probe switch | deny | exit 2, 0 calls |
| 20 | command given as a list containing the name | deny | exit 2 |
| 21 | invalid JSON / empty stdin / `tool_input` null | deny | exit 2 each, 0 calls |
| 22 | same call twice, low usage | one question | 1 call; one cost line in usage-log.jsonl with cost |
| 23 | state 100 s old | cached | 0 calls |
| 24 | state 299 s old | cached | 0 calls |
| 25 | state 301 s old | asked again | 1 call |
| 26 | state "asked" in the future | asked again | 1 call |
| 27 | state over the limit, 10 s old | deny from memory | exit 2, 0 calls |
| 28 | state over the limit, 10000 s old, reset not reached | deny without asking (usage only grows) | exit 2, 0 calls |
| 29 | window reset passed, new answer low | work resumes | exit 0, 1 call |
| 30 | window reset passed, new answer still high | deny with new reset time | exit 2, 1 call |
| 31 | corrupt / list / empty state file | ask again | exit 0, 1 call each |
| 32 | cache directory read-only, fresh state | deny (cannot read or write) | exit 2 (PermissionError) |
| 33 | cache directory read-only, no state | deny | exit 2 |
| 34 | probe hangs | deny within the hook timeout | exit 2 after 40 s (TimeoutExpired) |
| 35 | five calls at once behind a hanging probe | all denied, each under 90 s | exits 2 at 40, 40, 40, 40 and 80 s |
| 36 | five calls at once, low usage | one question | 1 call, all exit 0 |
| 37 | unit tests `test_usage_guard`, `test_board` | pass | 40 tests OK |
| 38 | Agents started by a session are stopped | hook registered for matcher `*` in `.claude/settings.json`, no agent-specific skip in the hook | by reading |
| 39 | Retro fixes in agents and `finish` skill | present in the diff | by reading |
| 40 | Gate refusing a changed Definition of Done | `promised()` compares texts at the checked commit; refusal in `ready` | by reading and covered by `test_board` (passes) |
| 41 | One live stop below present usage | evidence file `runs/AP-17/evidence/live-stop.txt` | by reading (a live call was not allowed here) |


## Decisions and open points

- Known limits named in the guard's own header and not failures: a switch hidden in a script or split in a name, a call already running, an answer without a tool, use between two questions.
- Cases 5, 9, 18 and 21 show messages that always name the override or the file tools.
- Case 28: an old over-limit memory is trusted until the reset. This is by design in the header's logic.

## Workflow observations

- A test session with the hook active cannot spell the switch names in a command; scripts that name them must be written with the file tool and run by path.
