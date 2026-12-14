---
ticket: AP-17
stage: review
role: reviewer
result: merge
commit: 32a5706a63aa5f9bc0fbc4922df697bf28eec21b
model:
tokens_in:
tokens_out: total 33004
started: 2026-12-14
ended: 2026-12-14
---

## Summary

All nine Definition-of-Done items are proven. No blocking finding. Three notes.

## What was done

Definition of Done, with proof:

1. Check before a tool call, refresh after five minutes: `usage_guard.py` `current()` (MAX_AGE 300), matcher `*` in `.claude/settings.json`; unit tests pass (16 tests, run by me). Two consecutive probes with a fake `claude` wrote two log lines, as expected for a stale or over-limit state.
2. Deny at or above 80% with window, percentage, reset time: I ran the hook with a fake `claude` reporting 85%. Exit 2 and the message "85% of the 5-hour limit ... resets at ...". A lower limit via `AGENT_PERCENT_USAGE_LIMIT` works. A value of 500 cannot raise the limit.
3. Goes on after the reset: `over()` ignores windows whose reset time has passed, and `current()` asks again. Covered by unit tests. I did not run the passing of a real reset.
4. Unreadable usage denies, with the override named: garbage stdin, a damaged `usage.json`, a missing `claude` and a non-numeric limit each gave exit 2 and a message that names the override.
5. Agents started by a session: `runs/AP-17/evidence/live-stop.txt` shows a real session whose subagent's `Bash` call was denied once usage rose to 81%. The hook is a project hook and so also applies to agents.
6. One call of the smallest model, no self-start, cost recorded: the `PROBE` command uses haiku, `--max-turns 1`, no tools, `AGENT_PERCENT_PROBE=1` and an empty cwd. `usage-log.jsonl` records `cost_usd` (seen in my run).
7. Retro fixes of AP-13 and AP-15 in agents and the `finish` skill: diffs read, and wording is tighter. `tools/board.py promised()` and `ready()` refuse a changed Definition of Done. `board-test-before.txt` and `board-test-after.txt` show the test failing first.
8. Retro opens tickets sparingly: changes in `supervisor.md` and `finish/SKILL.md`, and the session record in `admin/sessions`.
9. Tests seen to fail first, one live stop: `tests-before.txt`, `switch-off-test-before.txt`, `waiting-test-before.txt`, `tests-after.txt` and `live-stop.txt` are all in evidence.

## Evidence

- `python3 -m unittest discover -s tools/tests -p test_usage_guard.py`: 16 tests OK.
- `python3 tools/board.py --self-test`: OK. `board.py validate`: 17 tickets valid.
- Hook run with a fake `claude` on PATH and my own `XDG_CACHE_HOME` (the real cache was not touched):
  - 85% usage: denied (exit 2) with the full message.
  - A command containing the override switch: denied. My own first review script was refused by this guard because its text named the switch, which is a live case of the guard working.
  - The switch split by quotes (`AGENT_PERCENT_USAGE_"OVERRIDE"=1`): not caught by the name check. It was still denied, but only because usage was 85%. The hook's docstring names this limit ("splitting its name"), so it is not blocking.
  - Garbage stdin, a damaged state file, a missing `claude` binary and a non-numeric limit: all denied with the override instruction.
  - A threshold of 500: capped at 80.
- Lock and probe timeouts (40 + 40 seconds) stay below the 90 second hook timeout, so queued calls are no longer let through by a timeout.
- A search of the changed files for private paths and personal data found nothing.

## Decisions and open points

Findings:

- note: `board/backlog/{012-AP-4 -> 010-AP-4, 010-AP-7 -> 012-AP-7, 011-AP-1 -> 013-AP-1}.md`, `board/backlog/011-AP-5.md`, `docs/decisions/2026-12-14-operational-agent.md`, the `STATUS.md` "Next" paragraph and the `admin/sessions` direction line are not needed by any AP-17 Definition-of-Done item. They record the maintainer's operational-agent decision, which travelled along. The new `finish` text asks for such changes to get their own commit. Nothing in them is wrong or private.
- note: `.claude/hooks/usage_guard.py`: the name check can be bypassed by splitting the switch name. The docstring names this limit.
- note: Passing of a real reset and a real parallel lock wait were seen only in unit tests, not live.

Blocking findings: 0.

## Workflow observations

The hook denied my own review script because the script's text contained the override name. A reviewer has to put such scripts in a file.
