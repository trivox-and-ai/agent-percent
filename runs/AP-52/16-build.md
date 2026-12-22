---
ticket: AP-52
stage: build
role: developer
result: done
commit: 80202a705a727a70ba9e5379ecad0db3212d1186
model: opus
tokens_out: total 122102
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The settled outcomes of AP-52's retro, applied on the process branch `agent/process-ap52-retro` from `main` at 9f8daab:
proposals 1 to 3 (fixes), the CI split from the coordinator note, Bugs AP-78 (proposal 4) and AP-79, and the retro's
Outcome column. Every test that names a changed file passed, except one known random failure each in `test_pool.py`
(AP-71) and `test_cv_live.py`; the latter passed on `main` and on two reruns of the branch.

## What was done

| Commit | What |
|---|---|
| 6219146 | Proposal 1: `.claude/skills/finish/SKILL.md` step 2. When the reviewer waits for the test, its prompt names the test record's path. A review started before that record is in does not count, and it is started once, after the test |
| a5264ef | Proposal 2: `services/runner/README.md`, end of the test-show paragraph. A test show's films stay in its checkout's `services/runner/results/`, and `show forget` only renames it. Whoever ran the test show deletes that folder and every `results-*` beside it once its record has the counts. A clone made only for the run is deleted whole |
| 6ecb7f8 | Proposal 3: finish, plan paragraph. The decider checks that each command it sets exists on the decision's commit. A step ordered before the build names a command that exists then, or allows a throwaway script and says how the reviewer checks it |
| 80202a7 | CI split: `services/runner/test_show.py` left the `board` job for a new job `show` (`runs-on: ubuntu-latest`, `timeout-minutes: 5`, a checkout and the one step). No job's limit changed. `tools/check_ci_tests.py` counts the new job without a change: its shape is a counted one (checkout, then one plain `python3 <path>` step) |
| c57daf5 | `board/backlog/041-AP-78.md` (Bug, P2, EPIC-06, `agent:supervisor`): the usage guard finds its probe `claude` through the caller's `PATH`. `board/backlog/042-AP-79.md` (Bug, P2, EPIC-06, `agent:coordinator`): the deploy's `results_check` was `failed` after AP-52's deploy with nothing kept to say why. `board/README.md`: next free key AP-80 |
| 2677709 | `runs/AP-52/retro.md`: each proposal's Outcome names the commit or ticket, and the coordinator note names 80202a7 |

`board.py new` gave the keys AP-78 and AP-79 itself, because it counts the keys on other branches, and ranks 039 and
040. Other branches hold backlog ranks 037 (AP-77), 039 (AP-76) and 040, so the files were moved
by hand to 041 and 042. No rank on this branch or on another known branch uses those numbers. `board.py rank` was not
run. Both tickets are EPIC-06: AP-36, the guard's only other open ticket, is there.

## Evidence

The checker of CI's test files:
- `python3 -B tools/check_ci_tests.py`: exit 0, `every test file is run or listed: 15 run, 1 listed`.
- `--table`: `services/runner/test_show.py	job show, step 2: python3 services/runner/test_show.py`.

Tests that name a changed file's base name (`git grep -l -F -e "<base name>" -- '*test_*.py'` for `SKILL.md`,
`README.md`, `ci.yml`, `retro.md`, `041-AP-78.md`, `042-AP-79.md` and `16-build.md`; the last three are named by no test). They
were run one at a time with `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`, at commit 2677709, without `test_deploy_live.py`:

| Test file | Result | Time |
|---|---|---|
| `tools/tests/test_devstate.py` | 74 tests, OK | 32 s |
| `tools/tests/test_board.py` | 42 tests, OK | 71 s |
| `tools/tests/test_check_private.py` | 118 tests, OK | 188 s |
| `tools/tests/test_check_ci_tests.py` | 51 tests, OK (also run once before the CI commit, OK) | 18 s |
| `infra/prod-server/test_readme_commands.py` | 8 tests, OK | 4 s |
| `infra/prod-server/test_cv_live.py` | 35 tests, **1 failure** | 18 s |
| `services/runner/test_show.py` | 352 tests, OK | 243 s |
| `infra/prod-server/test_deploy.py` | 136 tests, OK | 929 s |
| `infra/worker/test_pool.py` | 178 tests, **1 error** | 521 s |

The failures:
- `test_cv_live.py`, `RowX_Elsewhere.test_nowhere`: `AssertionError: Tuples differ: (0, 'show.env: 0; this shell: 0;
  show process: 0 (no show process read)\n') != (0, 'show.env: 0; this shell: 0; show process: 0\n')`. The tool could
  not read the environment of the child process the test had just started. The live show was thinking on this 2-core
  machine at the time. The file passed on `main` at 9f8daab in a scratch clone, and passed twice more on this branch.
  No changed file is read by this test (it names `README.md` only to write a made-up one in its own folder). It is a random failure under load, not
  this change, and no ticket covers it yet.
- `test_pool.py`, `Record.test_a_lost_workers_job_resumes_on_another_from_the_last_state`: `FileNotFoundError: [Errno
  2] No such file or directory: '/tmp/ap64-.../state/jobs/ap-.../last/count'`. This is one of the random failures that
  AP-71 names by test, on a loaded server. The test reads `ci.yml` only to check that the `worker-pool` job and its step
  are present, and they are unchanged.

`python3 tools/board.py validate`: `board is valid: 74 tickets`, after the tickets and after the retro edit.
`python3 tools/check_private.py files`: exit 0, with its warning that the private list is missing or empty on this
server, so names and streets were not checked.

## Decisions and open points

- The sentences follow the proposals word for word, with one change: proposal 1's last clause, "start it once, after the
  test", is followed by the step's existing "compliance may run beside the tester".
- The CI split needs no change to the checker or its tests. The private-data step's name says that the `board` job's
  shape is counted. The checker counts every job of an allowed shape, and the real-workflow tests assert only that
  `test_devstate.py` and `test_check_ci_tests.py` run in `board`.
- The branch is not pushed. The next check is finish step 2, once on these commits (finish step 4).

## Workflow observations

- `test_cv_live.py`'s `test_nowhere` fails at random under load, the same way AP-71 describes for the pool. A finish
  step 1 that hits it on an unrelated branch can teach a rerun.

## Coordinator note

The random failure of `test_cv_live.py` is filed as AP-80 (P2), in its own commit on this branch, so it is not lost to
a rerun. The `test_pool.py` error is one AP-71 already names.
