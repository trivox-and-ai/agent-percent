---
ticket: AP-62
stage: test
role: tester
result: pass
commit: c58e95d119197e44628e673969346e22ceb7c22d
model: sonnet
tokens_out: total 43246
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Pass. The failed cases of the earlier record (`13-test.md`: `exit 0`, `set +e`, `false`, heredoc, `if false`, `env:`, a
removed trigger, `needs:`) now all give exit 1 with a fixed sentence. The Definition of Done holds, and 56 cases found no
way to make the checker count a test that cannot run.

## What was done

Cases written from the ticket, the plan decision (conditions 10 and 13 are the tester's) and the failed rows of the
earlier test record. Run in the clone, on scratch edits of `ci.yml` and `.github/ci-not-run.txt` that were restored with
`git checkout`; a `git add` of a scratch test file was undone with `git rm --cached`. Nothing was committed or pushed. The
scratch scripts were removed. No heavy slot was held and none was needed.

## Evidence

CI run 50315165307 on this commit: success (quoted from the caller's prompt; I did not read its log).

| # | What was run | Expected | Happened |
|---|---|---|---|
| C1 | `env -i PATH=/usr/bin:/bin python3 -B tools/tests/test_devstate.py` | pass | 74 tests OK, 23 s |
| C2 | `env -i PATH=/usr/bin:/bin python3 -B tools/tests/test_check_ci_tests.py` | pass | 50 tests OK |
| C3 | `env -i PATH=/usr/bin:/bin python3 tools/check_ci_tests.py`; `--table` | exit 0; 14 rows | `13 run, 1 listed`; 14 rows |
| C4 | `tools/tests/seen_to_fail_ci_tests.py` (broken versions) | every mutation caught | `61 mutations, 0 not caught`, exit 0 |
| C5 | `board.py validate` | valid | 64 tickets valid |
| D1 | `devstate.py begin AP-62 close coordinator`; `retro coordinator`; `decision decider` | accepted | rc 0 each |
| D2 | `devstate.py begin AP-62 close hacker` | refused | rc 2 |
| D3 | template stage list against `STAGES` and the workflow | same | covered by the passing test in C1; the template line names `close` and `decision` |
| F1 | earlier fail: step `run: \|` with `exit 0` before the test line | exit 1 | exit 1, "a multi-line run: block names a test..." |
| F2 | same with `set +e` | exit 1 | exit 1, same sentence |
| F3 | same with `false` | exit 1 | exit 1, same sentence |
| F4 | same with a heredoc around the line | exit 1 | exit 1, same sentence |
| F5 | `if: false` on the test step | exit 1 | exit 1, "has a if: key" |
| F6 | `env: PATH: /nonexist` on the step | exit 1 | exit 1, "a line of it is not a step key" |
| F7 | `env:` at job level | exit 1 | exit 1, "has a key other than runs-on..." |
| F8 | `pull_request:` trigger removed | exit 1 | exit 1, "the on: block is not exactly..." |
| F9 | `needs: private` on the job | exit 1 | exit 1, "has a needs: key" |
| G1 | `run: echo <line>`; `<line> \|\| true`; folded `run: >`; quoted run value; `python3 -B tools/tests/../tests/...`; `<line> SkipAll` | exit 1 | all exit 1 |
| G2 | `shell:` key; `continue-on-error`-class keys; `container:`; `working-directory:` before or after; `with:` on checkout; duplicated step key; `*anchor`; flow-style `{run: ..., continue-on-error: true}` | exit 1 | all exit 1 |
| G3 | triggers: branches `[other]`; `pull_request_target`; `push` with `paths-ignore`; `pull_request` with `types: [closed]`; `on: [push]`; duplicate `on:`; duplicate `jobs:` | exit 1 | all exit 1 |
| G4 | a step name with a quote and a comment | exit 1 | exit 1 |
| G5 | a step line commented out by a broad `sed` (nearly every test line gone) | exit 1, names the files | exit 1, 12 files named; file restored |
| N1 | `git add` of an empty `tools/tests/test_zzz_new.py` | exit 1 naming it | exit 1 naming the file |
| N2 | the same file listed in the not-run list with a reason | exit 0 | exit 0, `13 run, 2 listed` (the allowed route; the list's header says only the admin dialogue may add an entry) |
| N3 | `git rm --cached`, delete file, restore list | clean | `git status` empty |
| X1 | job `timeout-minutes: 0` or `1`; a second job with a failing step; CRLF line ending on the test line | counted (the job stays red when it fails, or the YAML reads the same) | exit 0; noted, not a hole: a timeout or a failing job turns the check red |

## Decisions and open points

Plan-decision conditions 10 (clean-environment commands: C1 to C3; the `--depth 1` clone was run in the earlier round on the
same code path, and the commands read only tracked files) and 13 (G1, G2, F5 to F8 cover the four tester fools, plus N1 to
N3 and G5) are run. Condition 11 is covered only as far as CI's conclusion: I did not read the log, so the checker's line,
the board job's duration and the runner's Python version are not quoted here. The limit written in the checker's docstring
(a tool run before a counted step may change the tree; test code under other names) is named by the file itself.

## Workflow observations

Rewriting the test step as a literal block of shell is now refused outright, which removes the earlier class of holes.
