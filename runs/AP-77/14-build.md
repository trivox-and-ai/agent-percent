---
ticket: AP-77
stage: build
role: developer
result: done
commit: 68703af24e2640d11e52f6fa411297f3d96f802b
model: opus
tokens_out: total 94924
started: 2026-12-23
ended: 2026-12-23
---

## Summary

The settled outcomes of AP-77's retro (`runs/AP-77/retro.md`), applied on the process branch `agent/process-ap77-retro`
from `main` at 2ae49c2: proposals 1 and 2 (fixes to the finish skill), proposal 3 (Bug AP-89, P1), proposal 4 (a request
for the maintainer), and the STATUS lines the AP-77 records promised. Every test file that names a changed file passed.

## What was done

| Commit | What | From |
|---|---|---|
| a3c2047 | finish step 2: the reviewer starts from a clone of the committed test record, and its prompt names the record's path and commit, whenever the builder or the tester ran a heavy step | proposal 1 (fix) |
| d3ceece | finish plan paragraph: a plan that moves, installs or starts a writer of a file lists every check that reads that folder and how it treats the file | proposal 2 (fix) |
| c4498e3 | Bug AP-89 (P1): the live deploy suite's step 7 fails by a race in `remedy()` | proposal 3 (ticket) |
| ee01037 | `admin/requests/2026-12-23-heavy-run-at-an-earlier-commit.md` | proposal 4 (maintainer) |
| 817ad67 | STATUS: the second stale sentence of the exporter unit (two settings named, three exist), AP-89 and the request; the "for good" stop sentences in `STATUS.md`, `tools/README.md` and `docs/monitoring.md` say that `deploy install` undoes it | review 10 note 3, compliance 11 note 1, review 13 note 3 |
| (rank) | AP-89 moved to rank 051, clear of the ranks AP-85 to AP-88 use on the open branch of pull request 86 | coordinator |

The commits up to 817ad67 were written by a helper agent (tokens above).

## Pre-push run

One file at a time at `nice -n 10`. The load is the one-minute average at the start of each file. All passed.

| File | Load | Tests | Result |
|---|---|---|---|
| `infra/prod-server/test_readme_commands.py` | 5.48 | 8 | OK |
| `tools/tests/test_devstate.py` | 5.54 | 92 | OK |
| `tools/tests/test_board.py` | 6.40 | 42 | OK |
| `tools/tests/test_check_private.py` | 6.31 | 159 | OK |
| `infra/prod-server/test_cv_live.py` | 5.46 | 35 | OK |
| `services/runner/test_show.py` | 5.40 | 352 | OK |
| `infra/worker/test_pool.py` | 9.20 | 178 | OK |
| `infra/prod-server/test_deploy.py` | 4.18 | 152 | OK |

**The load was too high, and that was the coordinator's fault.** The loop waited for any other test file by matching
`python3 -B .*test_`. The tester of pull request 86 ran its suites without `-B`, so the loop never waited, and two
test-running jobs shared the two cores with a think run (load 9.20 at its peak). Finish step 1 asks for at most one. From
now on the coordinator matches any `test_*.py` process (`pgrep -f 'test_[a-z_]*\.py'`). No test failed.
