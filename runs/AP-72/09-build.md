---
ticket: AP-72
stage: build
role: developer
result: done
commit: a3b67cebfcc4d8c5d92d297afe416c496e71db81
model: opus
tokens_out: total 80650
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The settled outcomes of AP-72's retro (`runs/AP-72/retro.md`), applied on the process branch `agent/process-ap72-retro`
from `main` at 4e8717a, together with the two wording fixes of AP-82's retro (`runs/AP-82/retro.md` on AP-82's branch,
proposals 1 and 2). Every test file that names a changed file passed, one file at a time at `nice -n 10` beside a live
think run.

## What was done

| Commit | What | From |
|---|---|---|
| 312d85a | finish step 1: pre-push test files run one at a time at `nice -n 10`, at most one test-running agent beside the live show's thinking, the build record names the load at the start of each file | AP-72 proposal 1 (fix) |
| b2108c4 | finish: a Definition-of-Done item proven by a measured time or size uses a committed script that alternates `base` and the new code and prints the median ratio; the checkers rerun it | AP-72 proposal 4 (fix) |
| d17947a | Task AP-83: `board.py new` gives the same key in two clones that have not pushed | AP-72 proposal 3 (ticket) |
| 54b8f0f | Bug AP-84: a deploy that restarts the show fails its health check when test suites run beside it (20:40Z rollback of 23d0a95; the next deploy on a quiet machine passed) | coordinator |
| b4c90a0 | requests `admin/requests/2026-12-22-push-with-failures-in-untouched-code.md` and `2026-12-22-ci-run-in-check-prompts.md` | AP-72 proposals 2 and 5 (maintainer) |
| 6d553c1 | comments on AP-71 (`Record.test_a_clock_step_does_not_declare_a_worker_lost` under load) and AP-80 (`test_cv_live.py` `test_pass_with_the_setting_and_a_broken_copy_fails`, once in AP-82's build) | coordinator |
| d56304b | STATUS.md names AP-83, AP-84 and the two requests | coordinator |
| a3b67ce | finish plan paragraph: the plan runs step 1's test search and lists every caller of what it moves; tester step 3: no shell command sets the home folder | AP-82 proposals 1 and 2 (fix) |

The commits up to d56304b were written by a helper agent (tokens above); a3b67ce by the coordinator with the file tools,
because the privacy guard refuses the variable's name in a shell command, which is the very rule written down.

## Pre-push run

Main merged in (already up to date). One file at a time at `nice -n 10` beside a live think run; the load is the
one-minute average at the start of each file. All passed; nothing failed.

| File | Load | Tests | Result |
|---|---|---|---|
| `tools/tests/test_devstate.py` | 3.85 | 74 | OK |
| `tools/tests/test_board.py` | 4.32 | 42 | OK |
| `tools/tests/test_check_private.py` | 3.24 | 159 | OK |
| `infra/prod-server/test_readme_commands.py` | 3.18 | 8 | OK |
| `infra/prod-server/test_cv_live.py` | 3.18 | 35 | OK |
| `services/runner/test_show.py` | 2.86 | 352 | OK |
| `infra/worker/test_pool.py` | 3.33 | 178 | OK |
| `infra/prod-server/test_deploy.py` | 3.59 | 136 | OK |

After a3b67ce, the one file that names `SKILL.md` or `tester.md`, `tools/tests/test_devstate.py`, was run again: OK.
`test_deploy_live.py` is heavy and runs in CI, not here.

## Not done

- Nothing here loosens a gate; proposals 2 and 5 of AP-72 wait for the maintainer and are not applied.
- AP-82's retro rows say "after this merge"; the fixes are wording only and do not depend on AP-82's code, so they
  travel on this branch before AP-82 merges.
