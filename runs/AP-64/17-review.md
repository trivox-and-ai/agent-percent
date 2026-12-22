---
ticket: AP-64
stage: review
role: reviewer
result: merge
commit: 8b259fc94647034abc3398d83358b0bbbc487493
model: sonnet
tokens_out: total 48476
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Merge. Every Definition-of-Done item has a test in the pool's suite; CI is green on the commit, including the new job
`worker-pool`. One note: three tests fail under load on this 2-core server (below), as the coordinator saw.

## What was done

Read the ticket, the diff against `base` (18 files outside `runs/`), the build record and the plan decision's
"What would make me revisit". Checked the guide is unchanged, the heavy-slot request, the secret refusal code, the
CI job and the CI-test list. Ran the full suite once, niced.

Definition-of-Done items and proof (all by the suite `infra/worker/test_pool.py`, 178 tests, and the builder's
`runs/AP-64/seen_to_fail.py` table of 179 broken versions; I did not repeat the 35-minute seen-to-fail run, the
table is the builder's and the suite's CI pass is the repeatable part):

| Item | Proof |
|---|---|
| 1 registry | `Registry` tests, rows in the build record |
| 2 BatchMode, connect timeout | `Batch` tests |
| 3 parallel ask, one JSON object, 3 silent workers | `Asking` tests; the real-10 s round passed in my run too |
| 4 listing command | `Listing` tests |
| 5 placing by limits | `Placing` tests (one flaked under load, see note) |
| 6 detached unit, cut connection | `Job` tests, "attempts is 1" added |
| 7 EXIT, killed, disk | `Exit` tests |
| 8 results, checksum, ignored folder | tests plus `open_state` refusing a state folder Git does not ignore |
| 9 record, lost worker, disabled | `Record` tests (two flaked under load) |
| 10-11 cancel, tidy | tests named in the build record |
| 12 one connection only | audit-hook stand-in, `audit_run.py` |
| 13 no secrets | `pool.py` lines 1160-1200 refuse credentials folders, env files, key names, token patterns; `--env` refused |
| 14 no worker: server, under the heavy slot | `NoWorker` tests; `--heavy` without the slot waits (exit 75) |
| 15 no address | redaction tests; no IPv4 outside documentation ranges in new files |
| 16 CI | `ci.yml` job `worker-pool`; `tools/check_ci_tests.py`: "every test file is run or listed: 15 run, 1 listed" |
| 17 guide unchanged, documents name the pool | `git diff --exit-code base -- infra/worker/README.md` empty; `infra/README.md`, `docs/architecture.md`, `STATUS.md` name it |

Revisit lines of `14-plan-decision.md`: the heavy-slot request is filed (`admin/requests/2026-12-22-worker-jobs-and-the-heavy-slot.md`,
`kind: rule-loosening`, no `blocked_by`), and the build is stricter than the plan until it is answered; the round of
three silent workers stayed under 12 s in CI and here; no address seen; no worker run (AP-65). None came true.

## Evidence

- CI on `8b259fc94647034abc3398d83358b0bbbc487493`: run 51106629938 (pull_request), conclusion success; jobs private,
  board, deploy, worker-pool all success.
- `git diff b6316d2 HEAD --stat -- infra/worker .github` is empty: the code the builder ran is the code reviewed.
- `python3 tools/check_ci_tests.py`: 15 run, 1 listed. `python3 tools/check_private.py files`: nothing refused (the
  private list is missing here, so names are not checked).
- My full run, `nice -n 10 python3 -B infra/worker/test_pool.py`, load average 3 to 4 from other work: `Ran 178 tests
  in 431.5s, FAILED (failures=3)`: `Placing.test_free_17_gib_need_6_is_placed` ('server' != 'running'),
  `Record.test_a_lost_workers_job_resumes_on_another_from_the_last_state` ('beta' != 'alpha'),
  `Record.test_a_restart_finds_the_job_by_its_record` (refused: `git check-ignore` could not be run). The coordinator's
  own run saw three failures too, a run alone passed. The `git check-ignore` call has a 30 s timeout that a loaded
  machine can reach; the other two look like the answer timeout under load. Not caught by CI on a free runner.
- Attacks: read the refusal code for secrets (symlinks, pipes, `.env*`, `*.env`, key names, credentials folders,
  content patterns, `--env`): covered. Read, did not run, the seen-to-fail script.

## Decisions and open points

None left to the reviewer beyond the note. Builder's open points for the `pm` (what AP-65 takes) stand.

## Findings

- note: `infra/worker/test_pool.py` (the `Placing` and `Record` tests) and `infra/worker/pool.py` line 461 (30 s
  timeout of `git check-ignore`) fail 3 of 178 tests on this loaded server in two separate runs, a different set each
  time; CI is green. They will make pre-push runs here fail at random. Raise the margins of those tests or run
  the suite under a lighter load; the retro should take it up.
- note: `runs/AP-64/seen_to_fail.py` was not rerun by me (about 35 minutes of two processes on a machine where I may run one).

## Workflow observations

The 30 s limit and 10 s answer time are fixed in the pool and in the tests alike; tests that need real seconds are
fragile on a machine shared with a heavy build.
