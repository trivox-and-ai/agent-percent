---
ticket: AP-62
stage: test
role: tester
result: pass
commit: 886d670491adc6bd699b6a156e2b2aaf025410bf
model: sonnet
tokens_out: total 56063
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Pass. All six Definition-of-Done items hold, and the plan decision's tester conditions (10, 11, 13) were run or read. 55 case rows, 0 failed, plus the 43 mutations of the committed script, 0 not caught.
Two notes on the checker's limits (a multi-line `run:` block can hide a line); neither is something the ticket promised to stop.

## What was done

Cases written first, run in a clone of the branch (and in a `--depth 1` clone, and in a worktree of `base` = main), nothing pushed. The heavy slot was not held and none of the cases needs it.
CI: run 50307908120 (pull request #59), conclusion success; jobs board 1m53s, private 30s, deploy 3m41s.

## Evidence

CI run 50307908120 (read-only, `gh run view --log`):

- devstate step: `Ran 73 tests in 5.482s`, passed. Checker's own tests step: `Ran 38 tests in 2.402s`, passed.
- The checker's line: `every test file is run or listed: 13 run, 1 listed`.
- Board job 1m53s, against 1m59s of run 50264802808 and the 5-minute limit: inside both.
- Python on the runner: the log shows `/usr/lib/python3.14/...`, the same series as here (3.14.4), so there is no older-Python gap.

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | `env -i PATH=/usr/bin:/bin python3 -B tools/tests/test_devstate.py` on the branch (cond. 10) | pass | Ran 73, OK |
| 2 | same for `test_check_ci_tests.py` | pass | Ran 38, OK |
| 3 | `env -i PATH=/usr/bin:/bin python3 tools/check_ci_tests.py` | exit 0 | `13 run, 1 listed`, rc 0 |
| 4-6 | the three above in a `--depth 1` clone | pass | 73 OK, 38 OK, rc 0 |
| 7 | devstate test on base (main), DoD 1 | fails with `['close'] != []` | `AssertionError: Lists differ: ['close'] != []`, 67 tests, 1 failure |
| 8 | every `stage:` and `role:` value of committed `runs/*/*.md` against `STAGES` and `ROLES` (own script) | none refused | both difference sets empty |
| 9 | `devstate.py begin AP-62 close coordinator`, twice | accepted, repeatable | rc 0, rc 0 |
| 10 | `begin AP-62 close bogus`; `begin AP-62 closer coordinator` | refused | refused, rc 2 both |
| 11 | `end AP-62 close` twice | no error | rc 0, rc 0 |
| 12 | template stage list vs workflow path vs `STAGES` | same names, `close` present | present; order matches the table (deploy, close, retro) |
| 13 | committed `seen_to_fail_ci_tests.py` (43 broken versions: DoD 2, 3, 5; conditions 1, 2, 3, 7, 8) | each caught | `43 mutations, 0 not caught`; close out of STAGES, coordinator out of ROLES, close out of template, the plan's STEPS order, a table row dropped, a role-less record each fail a named test |
| 14 | `check_ci_tests.py --table` | 14 rows = tracked `test_*.py` | 14 rows; `git ls-files` count 14 |
| 15 | cond. 13: devstate line as `run: echo python3 ...` | exit 1, names file | rc 1, `tools/tests/test_devstate.py: is neither run ...` |
| 16 | devstate line with ` \|\| true` appended | exit 1 | rc 1, same sentence |
| 17 | `continue-on-error: true` on that step | exit 1 | rc 1, fixed sentence naming the key |
| 18 | step rewritten as `discover -s tools/tests -p "test_*.py"` | exit 1 | rc 1, names the file |
| 19 | step removed, then `git checkout -- .github/workflows/ci.yml` | exit 1, then 0 | rc 1, then rc 0 |
| 20 | empty `tools/tests/test_zzz_new.py` added with `git add` | exit 1 | rc 1, names the file |
| 21 | the new file listed in the not-run list with a 20+ character reason | exit 0 | rc 0, `2 listed` |
| 22 | the same entry listed twice | exit 1 | rc 1, `is listed twice` |
| 23 | `git rm --cached`, file deleted, list restored | exit 0, clean tree | rc 0, `git status` empty |
| 24-30 | devstate line followed by `; true`, `# x`, ` &`, a pipe to `cat`, `$(true)`, `\|\| exit 0`; whole line quoted | each exit 1 | all rc 1 |
| 31-33 | path `./tools/...`; `test_devstate.py.bak`; flow-style step `{name, continue-on-error, run}` | exit 1 | all rc 1 |
| 34-37 | `if: always()`, `shell: bash`, a quoted `"continue-on-error"` key on the step; `continue-on-error` on the job | exit 1 | all rc 1 with a fixed sentence |
| 38 | fixture repository: list file missing | exit 1 | rc 1, `cannot be read` |
| 39 | `ci.yml` random bytes | exit 1 | `is not UTF-8 text` |
| 40 | `ci.yml` a named pipe (10 s timeout) | exit 1, no hang | `is not a regular file` |
| 41 | `ci.yml` a link to nowhere | exit 1 | `cannot be read` |
| 42 | list file is a folder | exit 1 | `is not a regular file` |
| 43 | root not a Git repository | exit 1 | `git could not list the tracked files` |
| 44 | 5 MB `ci.yml` | exit 1 | `is larger than 1 MiB` |
| 45 | list file with non-UTF-8 bytes and a line without `: ` | exit 1 | `is not UTF-8 text` |
| 46 | list entries: glob, folder, reason under 20 characters | each refused | three fixed sentences, rc 1 |
| 47 | listed path that is not tracked | exit 1 | `is not a tracked file` |
| 48 | test files named `test_$(id).py` and `test_a b.py` | exit 1, odd name not echoed | `(a path that is not plain)` twice, nothing expanded |
| 49-50 | `--bogus`; `--root` with no value | exit 2 usage | rc 2, rc 2 |
| 51 | `board.py validate` | valid | `board is valid: 62 tickets` |
| 52 | `finish` skill step 5, by reading the diff | begin and end close coordinator, with the "a refused mark does not stop" rule | present |
| 53 | multi-line `run: \|` block with `exit 0` before the devstate line | ideally exit 1 | rc 0, accepted (note) |
| 54 | multi-line block with the line inside `cat <<EOF >/dev/null ... EOF` | ideally exit 1 | rc 0, accepted (note) |
| 55 | extra `env:` block after the run line | still exit 0 | rc 0 |

A second `run:` key on one step also passed (rc 0); GitHub rejects duplicate keys, so it is not counted.

Tester conditions of the plan decision: 10 run (cases 1-7; the base failure `['close'] != []` was seen), 11 read (CI block above), 13 run (cases 15-23). The other conditions are covered by the committed script (case 13) and cases 8-14.

Definition of Done: item 1 by cases 1, 7; item 2 by cases 8, 13; item 3 by cases 12, 13; item 4 by the CI log (step passed; `ci.yml` triggers on every pull request and on push to `main`); item 5 by cases 15-23 and 13; item 6 by the CI result above and the table of case 14, which names every file and its step.

## Decisions and open points

Notes, not failures. The guard stops mistakes, and the plan decision (ruling 3) says a reviewer reads a pull request:

- Case 53: a line after `exit 0` in a multi-line `run: |` block counts as run.
- Case 54: a line inside a heredoc counts as run.
  Both make sense only as a way to hide the test, not as ordinary work. A one-command-per-step rule would close them; the retro may weigh it.
- The 7 `seen_to_fail*.py` scripts stay outside the checker, as ruling 5 says.

## Workflow observations

- `gh run view` needs a clone with a remote; it was run from the main checkout.
- A guarded hook refused a Bash heredoc that wrote this record; the Write tool was used instead.
