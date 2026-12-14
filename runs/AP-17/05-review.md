---
ticket: AP-17
stage: review
role: reviewer
result: merge
commit: e604cadaf5b58433b7817c17a8692e4fa89c1c26
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 34952
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Every Definition-of-Done item has a proof I could check or run. No blocking finding; four notes.
The guard denied one of my own commands that named its switch, which is the behaviour the last test round asked for.

## What was done

Read the ticket, the diff without `runs/`, the build record and the evidence files. Ran the tests and my own cases
against `.claude/hooks/usage_guard.py` with `XDG_CACHE_HOME` set to a directory of my own.

## Evidence

Definition of Done:

| Item | Proof |
|---|---|
| Last known usage of both windows, asked again after five minutes | `current()` in the hook keeps `usage.json` and asks again when older than 300 s or a window was reset; covered by the unit tests, which pass |
| At or above 80% of either window: denied with window, percentage and reset time | My case: 85% in the 5-hour window gives rc=2 and "Paused: 85% of the 5-hour limit ... resets at 2026-12-14 14:10 CET" |
| Work goes on at the next call after the reset | `over()` ignores a window whose reset has passed, and `current()` asks again; unit test passes; with 50% stored and limit 999 my case gives rc=0 |
| Unreadable usage denies, message names the override | My cases: garbage stdin, a bad `AGENT_PERCENT_USAGE_LIMIT`: rc=2, message names `AGENT_PERCENT_USAGE_OVERRIDE=1` |
| Agents started by a session are stopped by the same guard | The hook matches `*` in `.claude/settings.json`; `evidence/live-stop.txt` case 2 shows a subagent's Bash call denied after usage rose. Not rerun live by me |
| One call of the smallest model, cannot start itself, cost recorded | `PROBE` uses `--model haiku --max-turns 1 --tools ""`; the probe sets `AGENT_PERCENT_PROBE` and runs in an empty directory; each question is logged with `cost_usd` to `usage-log.jsonl` |
| Retro fixes of AP-13 and AP-15 applied, gate on a changed Definition of Done | Diffs of `reviewer.md`, `tester.md`, `supervisor.md`, `finish/SKILL.md`; `Board.promised()` and the new refusal in `ready()` with tests in `tools/tests/test_board.py`; `python3 tools/board.py --self-test` passes (24 tests) |
| The retro fixes small things at once and opens a ticket only when none is about the same | `supervisor.md` (kind `ticket`) and `finish/SKILL.md` step 4 say it |
| Each denial has a test seen to fail first, one live stop below present usage | `evidence/tests-before.txt` and `switch-off-test-before.txt` show failures, `tests-after.txt` passes; `live-stop.txt` case 1 shows a real stop at a 5% threshold |

Things I tried:

| Case | Result |
|---|---|
| `python3 -m unittest discover -s tools/tests -p test_usage_guard.py` | 14 tests OK |
| `tools/board.py --self-test`, `validate` | 24 tests OK, board valid |
| 85% stored | denied, rc=2 |
| Switch name inside a command | denied, rc=2 |
| The switch name split by quotes in a command | rc=0; the name is not found. Without the variable in the hook's own environment this changes nothing for the session. The guard file names "hiding a switch in a script" as a limit |
| Garbage on stdin | denied, rc=2 |
| `AGENT_PERCENT_USAGE_LIMIT=abc` | denied, rc=2 |
| `AGENT_PERCENT_USAGE_LIMIT=999` | the limit stays 80 (cannot raise) |
| Limit 10 with 50% five-hour and 10% weekly | both windows reported, rc=2 |
| Override set in the hook's own environment | rc=0, as the guard documents |
| A Read tool call at the low limit | denied, so the guard covers all tools |

## Findings

Blocking: none.

Notes:

1. `.claude/settings.json`, the hook command: `[ ! -f "$f" ] || python3 "$f"` lets every call through when the file is
   missing. Deleting or moving the file is "changing this file", which its docstring names as a limit, and the build
   record says it is there so that older branches without the file keep working. It ends once all branches have it.
2. `board/backlog/010-AP-4.md`, `011-AP-5.md`, `012-AP-7.md`, `013-AP-1.md`, `docs/decisions/2026-12-14-operational-agent.md`,
   `admin/sessions/2026-12-14-bootstrap.md` (the operational-agent line), `STATUS.md` (the "Next" text): no
   Definition-of-Done item of AP-17 needs them. They record a maintainer decision about AP-5 and the board order and
   rode along in this change. `011-AP-5.md` does contain one line about both agents stopping at the same usage limit.
3. `.claude/agents/reviewer.md` and `tester.md`, `board/README.md`, `CHANGELOG.md`, `tools/README.md`: used by the
   retro-fix and documentation parts of the ticket; `.github/workflows/ci.yml` runs the new tests. Needed.
4. `.claude/agents/tester.md`: the new Result sentence is split by a line break in the middle of a sentence. This is a
   wording nit.

## Decisions and open points

None for the maintainer beyond the notes.

## Workflow observations

The guard denied my first test command because the command text contained the switch name. I moved the cases into a
script file written with the file tools, as the guard's message says.
