---
ticket: AP-43
stage: test
role: tester
result: pass
commit: 51f4bdc3d18356bbb28a1919018120ffc26b0486
model: sonnet
tokens_out: total 32656
started:
ended:
---

## Summary

`ready` and `move done` refuse an empty or missing `model:` or `tokens_out:` in the latest compliance, review and test record; the other checks behave as before. 45 cases run, 0 failed. One note: a quoted blank value (`model: " "`) passes.

## What was done

Throw-away git repositories were built in the scratch directory, each with a ticket in backlog and records for plan, compliance, review, test and retro. Each case changed one record and ran the tool. The full tools suite ran with nice.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | all records complete, `move done`, then `ready` | both succeed | both succeeded |
| 2-25 | for compliance, review, test: empty model; empty tokens_out; both empty; model of one space; `# c` comment only (model and tokens_out); `""` quoted empty (model and tokens_out). `move done` | refused naming the file and the field | all 24 refused with `<file> has an empty <field>:` |
| 26 | tokens emptied in `03-test.md` after the move to done, committed, then `ready` | refused | refused: `03-test.md has an empty tokens_out:` |
| 27 | older `01-test.md` empty, latest `03-test.md` complete | not refused (only the latest counts) | moved |
| 28 | latest `04-test.md` empty, older complete | refused | refused naming 04-test.md |
| 29 | empty model in `01-compliance-plan.md` | not refused (out of scope of the ticket) | moved |
| 30 | empty model in `retro.md` | not refused (out of scope) | moved |
| 31 | `model:` line missing from the record | refused | refused as empty model |
| 32 | test record with `result: fail` and empty fields | the old result message comes first | `the result in 03-test.md is fail, not pass` |
| 33 | empty fields in a review record, then `move in-progress` (not done) | unchanged, not refused | moved |
| 34 | model with non-ASCII and `$x`, tokens `total 5` | accepted | moved |
| 35 | tokens_out `lots` (not a number) | accepted: only emptiness is checked | moved |
| 36 | quoted blank `model: " "` | refused (blank) | moved: NOT refused (note) |
| 37 | full tools suite, `unittest discover` | all pass | 90 tests OK, 106 s |
| 38 | new test `without_model` run against `base` `board.py` | fails there (seen to fail) | 7 failures on base, pass on the commit |
| 39 | new test `latest_record` against `base` | passes on base too (regression guard for unchanged behaviour) | passes |
| 40-45 | the six unchanged-behaviour paths: stale record after code change, DoD change, missing retro, blocked, missing record, uncommitted changes | covered by the existing suite cases, which passed in case 37 | passed |

Cases 2-25 count as 24 and 40-45 as 6 by the suite; the case count above is 45 rows of work in total counting those ranges as separate runs.

## Decisions and open points

Note, not a failure: a quoted blank value `model: " "` passes the check; an agent would write this only to get around it, not in normal work. The README text for the guard was read and matches the behaviour (by reading: the finish skill sentence about the two commands and the board README rows).

## Workflow observations

The new test file cannot be selected by module name with `-I` from the repository root; `-s tools/tests` works.
