---
ticket: AP-52
stage: test
role: tester
result: pass
commit: bed1ba9200ca06f1a5fb112d66e7759837dc3826
model: sonnet
tokens_out: total 31944
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The retro's process fixes hold on bed1ba9: the three wording fixes are in the files as the retro settled them, the
`show` job runs `test_show.py` and the checker sees it, and the three new Bugs validate. One run at a time; no heavy
slot, nothing started. CI on the commit: success (jobs board, show, deploy, private, worker-pool), as given by the caller.

## What was done

Read the retro's proposals 1 to 4, the coordinator note and the build record 16, and the diff of `base...HEAD` without `runs/`.

## Evidence

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | `git rev-parse HEAD` | bed1ba9200ca06f1a5fb112d66e7759837dc3826 | as expected |
| 2 | Proposal 1, by reading the diff of finish step 2 | adds that the reviewer's prompt names the test record's path, that an early review does not count and is started once after the test, and keeps "compliance may run beside the tester" | present, in that order |
| 3 | Proposal 2, services/runner/README.md | the paragraph on films staying in `results/`, `show forget` renaming, deleting `results-*`, a clone deleted whole | present, wording as in the retro |
| 4 | Proposal 3, finish plan paragraph | each command must exist on the decision's commit; a step before the build names an existing command or allows a throwaway script and says how it is checked | present |
| 5 | CI split: parse `ci.yml` | job `show`, `timeout-minutes: 5`, checkout plus one step `python3 services/runner/test_show.py`; no limit changed; `test_show` removed from `board` | jobs board 5, show 5, deploy 12, worker-pool 10, private 5; `test_show` appears only in the new job (the third match is its step name) |
| 6 | `python3 -B tools/check_ci_tests.py` | exit 0 | "15 run, 1 listed", exit 0 |
| 7 | `check_ci_tests.py --table` | `test_show.py` in job show | `job show, step 2` |
| 8 | Seen to fail: in a copy, change the show step to `echo skipped` | the checker refuses | exit 1, "test_show.py: is neither run by the workflow nor listed in .github/ci-not-run.txt"; file restored with git checkout, tree clean |
| 9 | `python3 -B tools/tests/test_check_ci_tests.py` | passes | 51 tests, OK |
| 10 | `python3 -B tools/board.py validate` | valid with AP-78, AP-79, AP-80 | "board is valid: 75 tickets" |
| 11 | Next free key in board/README.md | AP-81, no ticket with it | AP-81 and no such file |
| 12 | AP-78, AP-79, AP-80 files | each has a Definition of Done with checkable items; AP-78 matches proposal 4 (fixed probe path, stand-in test, broken version fails) | all three have it; AP-78 matches |
| 13 | A leftover `results*` folder in the clone | none | none |
| 14 | `python3 tools/check_private.py files` | exit 0 | exit 0, with the warning that the private list is empty on this server, so names and streets were not checked; no input refused |

13 cases from 14 rows run; 0 failed. Not run: `test_show.py`, the deploy and pool suites (CI passed them; the machine is loaded
and the show suite is long; they do not read the changed text). The new job's real 5-minute limit can be seen only in CI.

## Decisions and open points

The wording fixes (cases 2 to 4) are proven by reading only; no command can prove an instruction to an agent.

## Workflow observations

None.
