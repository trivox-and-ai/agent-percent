---
ticket: AP-63
stage: test
role: tester
result: pass
commit: c486379c58ad74801e4175c29b3e1697d31b6f60
model: sonnet
tokens_in:
tokens_out: total 30325
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Pass. 14 cases run, 0 failed. CI on the commit: success (given by the caller). No heavy slot held; no container,
browser or show started; no outside call. One test process at a time. The change is the retro follow-up (pm.md,
tester.md wording and the untracked-file hint of `tools/check_ci_tests.py`).

## What was done

Cases were run in a scratch clone at the commit; the workflow was edited only there, with the real tree untouched.
No earlier test record says `fail` that applies to this change; the plan-decision conditions on the tester concern the
live lag measurement, which this follow-up does not touch (not run, not in this change).

## Evidence

| # | Run | Expected | Happened |
|---|---|---|---|
| 1 | `python3 -B tools/check_ci_tests.py` on the commit | exit 0 | exit 0, "14 run, 1 listed" |
| 2 | `unittest tools/tests/test_check_ci_tests.py` | all pass | 51 tests OK |
| 3 | Step `python3 -B tools/tests/test_new.py`, file exists, untracked | first line names it with the fixed sentence; still exit 1 | line 1 "tools/tests/test_new.py: named by ci.yml but not tracked by Git; stage it", exit 1, job still uncounted |
| 4 | Same file after `git add` | exit 0 | exit 0, "15 run, 1 listed" |
| 5 | Step names a file that does not exist | no hint, still fails | no hint, exit 1 |
| 6 | Path with `..` (tools/tests/../tests/test_new.py) | no hint, fails | no hint, exit 1 |
| 7 | Path is a folder named dir.py | hint or fail, never crash | hint, exit 1 |
| 8 | Path is a symlink to a system file | strict, no crash, no read of target | hint, exit 1, nothing from the target printed |
| 9 | Step with `&& echo hi` | no hint (not plain), fails | no hint, exit 1 |
| 10 | Step with a trailing argument | no hint, fails | no hint, exit 1 |
| 11 | Path with a space | no hint, fails | no hint, exit 1 |
| 12 | Case 3 run twice | same output | same output both times |
| 13 | Output text checked for workflow command text | only fixed words and plain paths | holds in all cases above |
| 14 | `pm.md` and `tester.md` wording, by reading | pm names tester or reviewer, not the coordinator; the roles table in `docs/workflow.md` (line 66) says the coordinator writes no result; tester says the builder's script is not the step | by reading: holds |

## Decisions and open points

The hint also shows for a symlink or folder named `*.py` (cases 7, 8). It only names the path and the check stays as
strict, so it is a note, not a failure.

## Workflow observations

None.
