---
ticket: AP-60
stage: test
role: tester
result: pass
commit: de20963a33c34705730b319e9e665fb995eff42f
model: sonnet
tokens_out: total 44979
started: 2026-12-22
ended: 2026-12-22
---

## Summary

All light cases pass on the tested commit; CI on it is `success`. My own mutations of the page were all caught. The browser
re-run was not run: the heavy slot was not given to this stage, so the reviewer, who holds it after me, may do it.

## What was done

Read the ticket, the diff, and the conditions of `09-plan-decision.md` (14 to 19) and of `06-plan-decision.md` (12, the tester's
condition). Ran the suites one at a time in a clone, with `AGENT_PERCENT_DEV_STATE` set to a scratch folder. Wrote
four mutations of the page in a second copy, each aimed at a Definition-of-Done item, and ran the Lab classes against each.
Read the screenshots. No earlier test record exists, so no failed case was carried over.

## Evidence

CI on `de20963`: success (from the prompt).

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | `python3 -B services/runner/test_show.py` (condition 12, full) | all pass | 307 tests, OK, 137 s |
| 2 | `python3 -B tools/tests/test_devstate.py` (09, the writer is unchanged and green) | pass | 74 tests, OK |
| 3 | `python3 -B runs/AP-60/seen_to_fail.py` (condition 12) | the unchanged copy passes, every broken version caught | unchanged copy OK; `31 broken versions, 0 not caught` |
| 4 | `python3 -B infra/prod-server/test_board_lag.py` (file in the diff) | pass | 41 tests, OK |
| 5 | `python3 tools/board.py validate` | valid | `board is valid: 70 tickets` |
| 6 | `tools/check_private.py files` | no refusal | no refusal (it warns that the private name list is not installed here) |
| 7 | DoD 5/6, mine: the file accepted when `state` is not `resting` (so `tokens` marks work), in a copy | a Lab test fails | 2 failures in `LabTable`, `LabWork`, `LabPage` |
| 8 | DoD 4, mine: the Bug colour made dark `#553331` | the contrast check fails | 4 failures |
| 9 | DoD 2, mine: `table-layout: auto` | the alignment check fails | 1 failure |
| 10 | DoD 6, mine: the agent-name pattern widened to `/.*/` | the name-shape tests fail | 6 failures in `LabWork` |
| 11 | DoD 8: screenshots at 1280 and 390 px, with a ticket in work and each type | present and matching | `lab-1280.png`, `lab-390.png`, `lab-1280-board.png` are in `runs/AP-60/`; seen |
| 12 | Browser checks A, B, D, E, G (`lab_table_browser.mjs`, `browser_run.py`) | re-run only with the heavy slot | **not run**: no heavy slot at the test stage. The build's own output is in `browser_run-output.txt`; I did not reproduce it. |

Mapping of the Definition of Done:
- Header "Backlog": the static test A, and a broken version of it caught (cases 1, 3).
- Table and aligned columns: case 9, and the check in cases 1 and 3. Pixel measures at 1280 and 390 px are the browser run's, and so are the nav centring at 390, 600 and 760 px. Both are cases 12, not reproduced here.
- Colours and contrast: cases 1, 3 and 8.
- A ticket in work: cases 1, 3 and 7.
- The agent from the state file, absent or missing: cases 1, 3, 7 and 10.
- AP-28's checks: the whole `LabPage` class passes inside case 1.
- Screenshots: case 11.

The maintainer's four sentences, read on the fixture screenshots:
- The backlog header: seen ("Backlog" bar above the table).
- A table with aligned columns: seen. A header row and aligned cells at both widths. At 390 px the Title column is narrow and wraps hard but nothing scrolls sideways.
- Types in colour: seen. Story is green, Task blue and Bug red, each with a shape and the word.
- A ticket in work with its status and agent: seen. The row has the amber background, the edge, "in progress", "stage: build" and "agent: developer".

Condition 10: on the live page a ticket is marked in work, with its agent, only once AP-25's follow-up installs the exporter on the server
(AP-47). Until then the live list shows the board's columns. Nothing in this record is proven about the live server.

## Decisions and open points

- Result `pass`: every item that a command could prove was run, except the browser re-run of case 12. Condition 12 calls it wanted, not required, and the heavy slot was not mine.
- The pixel and 1 px measures and the nav centring (DoD 2 and 3) rest on the builder's browser output and on the tests that check their rules; the reviewer may re-run them with the heavy slot.

## Workflow observations

- The full `test_show.py` takes about 2.5 minutes on two shared cores; running it as one process was fine.
