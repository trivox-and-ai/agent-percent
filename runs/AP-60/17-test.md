---
ticket: AP-60
stage: test
role: tester
result: fail
commit: 4bc63ae7585131aab8890e1d0aa3ee12d473531f
model: sonnet
tokens_out: total 35921
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Checked the retro follow-up (proposals 1, 2 and 4 of `retro.md`). Proposal 1's command, followed as the words say ("for each path"),
does not find `test_board_lag.py`, the test whose miss caused it. Proposals 2 and 4 hold. CI on the commit: success (from the prompt).

## What was done

Read the diff of `base...HEAD` (two files) and `retro.md`. Ran greps in a clone, then the two suites that name the changed files, one at a
time, with `AGENT_PERCENT_DEV_STATE` set to a scratch folder. No browser, container or show was started. There are no
plan-decision conditions for this follow-up and no earlier failed test record for it.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | The incident: the AP-60 branch changed `services/web/live/index.html`. Run the proposal's command with the whole path: `git grep -l -F -e services/web/live/index.html -- '*test_*.py'` | lists `infra/prod-server/test_board_lag.py` (the test that failed in CI) | FAIL: lists only `infra/prod-server/test_deploy.py`. The test writes the path in parts, `ROOT / "services" / "web" / "live" / "index.html"` |
| 2 | Same with the base name: `git grep -l -F -e index.html -- '*test_*.py'` | lists `test_board_lag.py` | pass: lists `test_board_lag.py`, `test_deploy.py`, `test_show.py`, `test_devstate.py` |
| 3 | The wording of the step: "for each path in `git diff --name-only base...HEAD`" next to `<file name>` | one reading only | FAIL: "each path" with `<file name>` can be read both ways; the path reading (case 1) misses the incident |
| 4 | Name matches nothing (`nosuchfile_zz.xyz`) | no crash text in the step | `git grep` exits 1. A builder's loop under `set -eu` would stop on the first changed file with no test. Note: the step does not say to ignore that exit code |
| 5 | The change's own files through the base-name grep | tests found, if any | `pm.md` finds `tools/tests/test_board.py` (names `01-pm.md`) and `test_devstate.py`; `SKILL.md` finds `test_devstate.py`. Ran `test_board.py` (42 tests, OK) and `test_devstate.py` (74 tests, OK) |
| 6 | `python3 tools/board.py validate` | valid | pass: "board is valid: 70 tickets" |
| 7 | Proposal 4: `base` exists in a checker's clone, and the diff says `base` and never `main` | step 2 creates `base` | pass by reading: step 2 line `fetch ... refs/remotes/origin/main:refs/heads/base` and `remote remove origin` leave a `base` ref and no `main`; this clone has `base` |
| 8 | Proposal 2 wording in `pm.md`: names the stage `plan-decision`, the trigger (a ticket in "What would make me revisit" merged since), and forbids giving the check to the builder | all three present | pass by reading. The stage name is one of the 15 valid stages (`runs` records use `plan-decision`) |
| 9 | Diff touches only the two files named in the retro, and wording matches proposals 1, 2 and 4 | no extra change | pass |

## Decisions and open points

Failure kind: a rule whose command, read one plausible way, misses the case it was written for. Members: case 1 and case 3 (one
sentence). The fix: write the grep on the base name, for example `git grep -l -F -e "$(basename <path>)" -- '*test_*.py'`, and say that
exit 1 means no test names it. Note on case 4 belongs to the same fix.

## Workflow observations

The retro's own evidence says line 32 "names `services/web/live/index.html`", which is true only by its parts; the proposal was
not run against the incident before it was applied.
