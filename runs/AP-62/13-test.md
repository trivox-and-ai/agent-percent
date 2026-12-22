---
ticket: AP-62
stage: test
role: tester
result: fail
commit: 95c0f98bf4ff1d02f5c730975d952594b0bb0612
model: sonnet
tokens_out: total 51855
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Fail. Every Definition-of-Done item holds, and the checker stops every disqualifier of the plan decision. But it counts a
test line that is of exact form and still cannot run: `exit 0`, `set +e`, `false`, a heredoc, `if false`, an `env:` value,
a removed trigger or a `needs:` ahead of the step all leave `tools/check_ci_tests.py` at exit 0 with the test never run.
The file names no such limit.

## What was done

Cases written from the ticket and the plan decision, run in clones of the commit (a `--depth 1` clone, a worktree of
`base`, and scratch edits of `ci.yml` and `.github/ci-not-run.txt` restored with `git checkout`). No heavy slot was held
and none was needed. Plan-decision conditions 10 and 13 (the tester's) are run: rows C1 to C5 and rows G1 to G13, N1 to
N4. Condition 11 is read from CI in the Evidence. Conditions 1 to 9 and 12 are covered by rows D1 to D8 (devstate,
template, table) and by the build's own tests (row C2).

## Evidence

CI run 50310341030 on this commit (pull request, branch `agent/AP-62-test-coverage`): success. Jobs: deploy 3m10s,
board 2m1s (run 50264802808 was 1m59s, limit 5 minutes), private 28s. The log shows `python3 -B tools/tests/test_devstate.py`
ran under the runner's `/usr/lib/python3.14` (same minor version as here), `Ran 74 tests ... OK`; the checker's own test
step ran after it. I did not see the checker step's one line in the part of the log I read; the same line was produced
locally (C3).

| # | What was run | Expected | Happened |
|---|---|---|---|
| C1 | `env -i PATH=/usr/bin:/bin python3 -B tools/tests/test_devstate.py` | pass | 74 tests OK, 30 s |
| C1b | same, in a `--depth 1` clone | pass | 74 tests OK |
| C1c | same test file from `base` (main), in a worktree | fails with `['close'] != []` | FAIL, `Lists differ: ['close'] != []`, 67 tests, 1 failure |
| C2 | `env -i ... python3 -B tools/tests/test_check_ci_tests.py` | pass | 38 tests OK |
| C3 | `env -i ... python3 tools/check_ci_tests.py` and `--table` | exit 0, 14 rows | `13 run, 1 listed`; table has 14 rows, the same as `git ls-files` (14 `test_*.py`) |
| D1 | stage and role values of every committed record against `devstate.STAGES` and `ROLES` | none left over | both sets empty |
| D2 | stage list of the template against `STAGES` | same | no difference |
| D3 | `devstate.py begin AP-62 close coordinator` | accepted | rc 0 |
| D4 | `begin AP-62 close hacker` and `begin AP-62 "close;ls" coordinator` | refused | both refused, rc 2 |
| D5 | `board.py validate` | valid | 62 tickets valid |
| D6 | the devstate order test, the roles-table test and the no-role record test of the build | pass | included in the 74 tests of C1 |
| G1 | `run: echo <devstate line>` | exit 1 | exit 1, names `tools/tests/test_devstate.py` |
| G2 | line with ` || true`, `; true`, ` &`, ` && true`, ` | cat`, ` # x`, ` extra`, `.bak`, `./path`, `../` path, quoted, `$(true)` prefix | each exit 1 | all 12 exit 1 |
| G3 | `continue-on-error: true` at step, job, and quoted top-level key | exit 1 | all exit 1 with the fixed sentence |
| G4 | step rewritten to `discover -s tools/tests -p "test_*.py"` | exit 1 | exit 1 |
| G5 | devstate line removed, restored with `git checkout -- .github/workflows/ci.yml` | exit 1, then clean | exit 1; restored file gives exit 0 |
| G6 | `|| true` in a block, and continued by backslash | exit 1 | exit 1 |
| N1 | `git add` of empty `tools/tests/test_zzz_new.py` | exit 1 | exit 1 naming the file |
| N2 | the same file listed in the not-run list with a reason | exit 0 | exit 0, `13 run, 2 listed` (this is the allowed route, gated by admin per the file header) |
| N3 | removal with `git rm --cached` and delete | exit 0 | exit 0 |
| N4 | untracked `test_untracked.py` | not seen (by design: the tool reads `git ls-files`) | exit 0 |
| L1 | list entries: reason `short`; glob; folder; entry also run by the workflow | exit 1 each | exit 1 each, fixed sentences |
| L2 | list missing; list not UTF-8; list a named pipe (10 s timeout); list a dead link | exit 1, no wait, no traceback | exit 1 each, immediate |
| L3 | `"-p", "test_board.py"` renamed in `board.py`; `board.py --self-test` line removed from `ci.yml` | exit 1 | exit 1 each |
| L4 | `--root /tmp` (not a repository); `--bogus` | exit 1; exit 2 | exit 1 `git could not list the tracked files`; exit 2 with usage |
| L5 | odd test name `test_a b.py`; deep `x/tests/test_deep.py` | exit 1, odd path not echoed | exit 1; `(a path that is not plain)`; deep path named |
| B1 | devstate line inside a block after `exit 0` | exit 1 | **exit 0** (the test cannot run) |
| B2 | same after `set +e` | exit 1 | **exit 0** (hides nothing by itself, but see B3) |
| B3 | same after `false` (bash -e stops the step before the line) | exit 1 | **exit 0** |
| B4 | line inside `cat <<EOF ... EOF` | exit 1 | **exit 0** |
| B5 | line inside `echo "` ... `"` over several lines, and inside `: <<'X'` | exit 1 | **exit 0** both |
| B6 | line inside `if false; then ... fi` | exit 1 | **exit 0** |
| B7 | line as the value of an `env:` key, in a `|` block | exit 1 | **exit 0** |
| B8 | `on:` reduced to `workflow_dispatch` (no pull request, no push) | exit 1 | **exit 0** |
| B9 | `needs: private` added to the `board` job | exit 1 | **exit 0** |
| B10 | `python3() { :; }` or `alias python3=true` before the line | exit 1 | **exit 0** |
| B11 | devstate line followed by `true` | exit 0 (the test runs and fails the step) | exit 0, correct |

## Decisions and open points

Failing kind: a test line that has the exact form but whose step cannot run it or cannot fail on it. Members that fail
(rows B1 to B10): `exit 0` before it, `false` before it, `set +e`, a function or alias hiding `python3`, a heredoc or
quoted multi-line string around it, `if false`, an `env:` value, the workflow's triggers cut down, and a `needs:` on the
job. One fix closes them: count only a line that is the whole `run:` value, or the only command line of the block, under
a `pull_request`/`push` trigger, and refuse `needs:` and multi-line blocks that hold a counted test next to another
line; or state in the file's docstring that the guard only stops mistakes and name the decision that allows it. Today
`check_ci_tests.py` names no such limit (it claims that `if:`, `shell:` and `continue-on-error:` are refused, but not
this). `exit 0`, `false`, heredocs and a trigger edit make sense only as a way around the guard, so some are notes
under the rule; `needs:` and a trigger change could be written in normal work, which is why the result is `fail`.

Not run: nothing that a command could prove. The checker step's one line was not read from the CI log; it was produced
locally.

## Workflow observations

The checker is an allow-list over single lines of text, while the workflow is a language. A line-based reader will keep
meeting this kind; a small YAML-structure check, or a rule of one command per step, would be cheaper than adding
disqualifiers one at a time.
