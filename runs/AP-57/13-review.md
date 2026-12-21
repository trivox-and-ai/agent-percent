---
ticket: AP-57
stage: review
role: reviewer
result: change
commit: 717b7a1d2c3dddfc14e895e849409e6f83096040
model: claude-sonnet-5-5
tokens_out: total 33431
started: 2026-12-17
ended: 2026-12-17
---

## Summary

The code, tests and documents for the hold-end rule and the exact-name scratch clean-up look sound and the monitor suite passes. The server-side items (measured figures, margin, `held()` output, "after" figures) are not done: the build record itself says they wait for R2 and the heavy slot. Change: four items are unproven.

## What was done

Read the ticket, the diff `base...HEAD` outside `runs/`, `runs/AP-57/08-build.md` and `04-build.md`, and `hold_may_end()` and `room_regained()` in `infra/monitor/monitor.py`. Ran the monitor suite myself.

## Definition of Done

| Item | Proof | State |
|---|---|---|
| 1. Record holds free space and the build's need, with commands, before and after | Measurement 1 ("before") is in `04-build.md`, made by the builder on 2026-12-17T14:18Z. There is no "after" figure. I may not run docker, so I could not repeat the measurement. | unproven |
| 2. Free space above the need by a measured margin; growth per day from two dated measurements; days the margin lasts | Only one measurement exists. `08-build.md`: measurement 2 is due 24 h or more later, and the free space (4.4 GB) is below the new level (about 5.6 GB). | unproven |
| 3. Room freed by itself; an alarm before a hold; each part seen to fail | The `room` alarm and the clean-up under the deploy lock are built, with tests and mutation rows. The builder's `seen_to_fail` runs are not repeated here. The part that frees room does nothing today, because only labelled dangling images are pruned. | partly proven (code and tests); not shown to free the margin |
| 4. Only this project's data removed, by name or label; list of what was removed with sizes | Label filter and exact-name scratch (cases R and others) are in the code and tests. No removal has been run, so there is no list of removals with sizes. R2 (`admin/requests/2026-12-17-disk-room-for-lab-builds.md`) is open. | partly proven; list missing |
| 5. On the server, `held()` reports no hold for a lab-changing target, output in the record | Not run (heavy slot, and the room is short by about 1.1 GB). | unproven |
| 6. Hold ends at the room level and never while critical; warning and critical levels unchanged; seen to fail against the old rule and a lift-while-critical version; docs state the rule | `hold_may_end()` and `room_regained()` are read and correct. `python3 -m unittest discover -s infra/monitor` gave 110 tests, OK. `docs/monitoring.md` and `infra/monitor/README.md` are updated in the diff. Rows for cases M, N and others are claimed by the builder in `08-build.md`. I did not re-run `seen_to_fail.py`. | proven by the suite; the failing rows rest on the builder's run |

## Evidence

- `python3 -m unittest discover -s infra/monitor`: 110 tests, OK, 14.9 s.
- `infra/prod-server` suite (120 tests in `test_deploy` and others): started, did not finish within about 6 minutes. I saw no result. I did not run `services/runner/test_show.py` after that, so both are unconfirmed here.
- Read `hold_may_end()`. A hold ends only when each holding filesystem has a finding this round, none is critical, none has a pace warning, and `room_regained()` is true. `room_regained()` takes its own reading, returns False when critical, and returns False on any exception. The logic holds up. I found no way around it by editing the state alone, because the critical check uses a fresh reading.
- Grepped the monitor, deploy and show files for `the home path` and for a user number: no private paths.
- Changed files not needed by any item: none found. `board/backlog/015-AP-23.md` gets one line (AP-23 takes over what this installs), which is justified by the ticket's Related section.

## Findings

1. **Blocking.** Items 1 and 2 (`runs/AP-57/04-build.md`, "Measurement 1"; no second measurement). The growth per day and the days the margin lasts are not in any record. One dated measurement cannot give a rate. Needed: a second measurement of the disk at least 24 h after 2026-12-17T14:18Z, and the margin computed from it.
2. **Blocking.** Item 5 (no file). There is no recorded `held()` output for a lab-changing target, and the free space is currently below the room the build needs. Needed: R2 answered, the room freed, then `held()` run on the server (the deploy's `room` command, exit 0) and its output recorded.
3. **Blocking.** Item 4 (`runs/AP-57/08-build.md`, "What still waits"). No list of what was removed with sizes, because the one-off `make-room` (step 3) has not run. Needed: the heavy slot, then the run and the list.
4. **Blocking.** Item 3: the self-running clean-up does not free the margin on today's disk. The builder says the project alone can free about nothing, and R2 asks the maintainer. Until R2 is answered and the room exists, "the free space stays there without a hand step" is unproven for the live disk.
5. **Note.** The prod-server and runner suites were not confirmed by me (timeout). The builder reports 120, 58, 8, 24 and 203 tests OK. The merge gate should run them.
6. **Note.** `08-build.md` says the ticket's boxes are left for the reviewer and the tester, and the ticket's status is already in-review while it is `blocked_by` R2. The close waits for R2, as the build record says.

## Decisions and open points

The ticket is not wrong. It needs the heavy slot (steps 3 and 6), R2 answered, and measurement 2, then a fresh review of the measured items.

## Workflow observations

The builder ran the whole `seen_to_fail.py` file (122 rows) and found two stale rows. This shows that a gate file can drift unseen when its rows are not run in CI.
