---
ticket: AP-57
stage: build
role: developer
result: done
commit:
model: opus
tokens_out: total 198309
started: 2026-12-17
ended: 2026-12-17
---

## Summary

The plan addendum `05-plan.md` is built under the seven conditions of `07-plan-decision.md`, which win where they differ
from the plan. Delta 1: a hold of the monitor at disk critical ends only when the main disk has room for a lab build
again (need plus margin), is not critical and fills at no warning pace. Delta 2: the scratch clean-up at critical takes
only the folder named, exactly, after a checkout the levels file lists. Nothing heavy ran: no prune, no build, no show,
no container, no daemon command at all; the live show's checkout, service, timers and results were not touched. Steps
3 and 6 of the plan stay for the heavy slot, and the close and the merge wait for R2.

**Ruling 3 of `03-plan-decision.md` (the whole-cache prune at the room level) is withdrawn** by ruling 5 of
`07-plan-decision.md`, after the maintainer's direction that clean-up stays within what is provably this project's.
No step prunes the build cache; 03 is not rewritten.

## What was built

| Part | Where |
|---|---|
| `hold_may_end()`: every holding filesystem, `main` included, has a finding this round, none is critical, none has a pace warning, then `room_regained()`. `act_on_disks()` keeps the critical test first and on its own, and asks only while a hold stands | `infra/monitor/monitor.py` |
| `room_regained(state)`: its own reading of the main disk, judged with `disk_level()` (critical is False), then free >= need + margin with the kept image size or `IMAGE_UNKNOWN`; any error, or no reading, is False | `monitor.py` |
| The brief: "held until the disk has room for a lab build again (need plus margin), never while it is critical or filling fast" | `monitor.py` |
| `scratch_checkouts` in `[cleanup]` (`["~/work/agent-percent"]`), required by `CONFIG_SHAPE`; `load_config()` refuses a non-list, a non-string, a path that does not start with `~/` or `/`, and any `*`, `?` or `[`; an empty list removes nothing | `thresholds.toml`, `monitor.py` |
| `scratch_name(path)`: the agent tool's naming rule (every character but a letter or digit becomes `-`); `scratch_names()`: one name per listed path that exists as a folder; `clean_scratch()` keeps and counts every other first-level entry, unnamed | `monitor.py` |
| Tests: `Hold` rewritten and extended (cases M, N, O, P, Q, S, T and the image size), `CleanUp` case R and three more; the test world lists its own checkout and names its scratch folder by the rule | `infra/monitor/test_monitor.py` |
| 18 new rows in the monitor's `seen_to_fail.py`, 1 in the deploy's; two stale rows repaired (below); the deploy's L5 budget test uses the test world's own scratch folder | `infra/monitor/seen_to_fail.py`, `infra/prod-server/seen_to_fail_deploy.py`, `infra/prod-server/test_deploy.py` |
| Documents: `docs/monitoring.md` (scratch row, room row, hold end, scratch clean-up), `infra/monitor/README.md` (hold end, scratch by exact name), `thresholds.toml` comments, `STATUS.md` (the disk item) | see the commit |

## The conditions of `07-plan-decision.md`, one by one

1. **The hold ends only when all hold in the same round.** `hold_may_end()` returns False when the main disk has no
   finding this round, when a holding finding is critical, or when it carries a pace warning; only then does it call
   `room_regained()`. `room_regained()` takes its own `statvfs` reading, judges it with `disk_level()` and returns False
   when it is critical, and returns False on any exception or unreadable disk. The critical branch of `act_on_disks()`
   stays first and alone. Tests: `Hold.test_n_...` (its own reading), `test_s_...`, `test_t_...`, `test_p_...`.
2. **Seen to fail, case by case.** One test and at least one row each, every row run against a copy, its text asserted
   to occur once (the script's `assert text.count(old) == 1`); the unchanged copy passes first (the whole suite, 110
   tests, OK):

   | Case | Test | Broken version (row) | Seen |
   |---|---|---|---|
   | M | `Hold.test_m_the_hold_ends_at_the_room_level_above_the_warning_level` (5620 MB free, 85.2 % used: warning, lifted) | the old rule, a hold lifts below the warning level | `FAILED (failures=1)` |
   | N | `Hold.test_n_no_room_figure_ends_a_hold_while_the_disk_is_critical` (no headroom, no margin, exactly 92 % used) | a hold lifts on room alone while critical; and `room_regained` does not judge its own reading | `FAILED (failures=1)` each |
   | O | `Hold.test_o_between_the_need_and_the_target_the_hold_stays` | the lift compares with the need | `FAILED (failures=1)` |
   | P | `Hold.test_p_a_room_that_cannot_be_worked_out_keeps_the_hold` (disk unreadable; `build_need()` raises) | lifts on an error; lifts when the disk cannot be read | `FAILED (failures=1)` each |
   | Q | `Hold.test_q_the_brief_names_the_room_not_the_warning_level` | the old brief line | `FAILED (failures=1)` |
   | S | `Hold.test_s_a_pace_warning_keeps_the_hold_until_it_clears` | the pace ignored in the lift | `FAILED (failures=1)` |
   | T | `Hold.test_t_no_reading_of_the_main_disk_this_round_keeps_the_hold` (the round's reading fails, the room's succeeds) | a lift without this round's finding | `FAILED (failures=1)` |

   `test_at_critical_builds_are_refused_until_below_warning` is rewritten, not deleted, as
   `test_at_critical_builds_are_refused_until_the_room_is_back` (88 % used stays held, now below the room; 80 % lifts);
   the AP-40 row that named it now names the new test, and the M row names it too. AP-40's other `Hold` cases and every
   `Room` case pass unchanged.

   The first run of the rows caught all but N: the fake counts each byte written under the home folder as a megabyte,
   so the hold marker took 141 MB off "exactly 92 %". `test_n` now counts no bytes of the home folder, and both N rows
   fail: `FAILS | AP-57 N: a hold lifts on room alone while critical | ... | FAILED (failures=1)`. Cases M and O give
   140 MB more for the same reason, and say so.
3. **The image size.** `room_regained()` uses `state["room"]["image"]`, else `IMAGE_UNKNOWN` (1 GB), and calls no
   daemon. Test `Hold.test_the_end_of_a_hold_uses_the_kept_image_size_and_asks_no_daemon` (6.5 GB free: enough for 1 GB,
   not for a kept 2 GB; no probe call). Rows: the kept size ignored, the daemon asked: both `FAILED (failures=1)`.
   **The second gate** is the deploy's `held()`: after `allows-build` answers 0 it computes the need again with the
   image size it measures itself (`room()`, 1 GB when there is none) and holds below it. The test that shows it is
   `infra/prod-server/test_deploy.py`, `Hold.test_too_little_room_for_the_build_is_a_hold` (the real monitor in the
   test world allows the build; the measured image is 10^14 bytes; the deploy ends 3 with "too little room" and runs no
   build). Its new row "AP-57 cond. 3: held() trusts the monitor alone" (the `TOO_LITTLE_ROOM` check made `if False`)
   fails it: `FAILED (failures=1)`.
4. **Scratch by exact name.** As listed under "What was built". Case R,
   `CleanUp.test_r_scratch_folders_are_taken_only_by_the_exact_name_of_a_listed_checkout`: old folders
   `-x-other-project`, `-x-other-agent-percent`, `-x-work-agent-percent-fork` and the project's own name plus `-fork`
   (a sibling clone) are kept whole, older than ours so that an unfiltered step would take them first; the tool's own
   file at that level is kept; our old session is removed and our fresh one kept; no folder name, derived name or path
   is in any log. Rows, each `FAILED`: the filter removed, a substring match, a suffix match (R);
   `test_an_empty_list_or_a_listed_path_that_is_not_there_removes_nothing`: an empty list means everything, a listed
   path that is not a folder still names one; `test_the_levels_file_lists_exact_checkouts_and_refuses_a_pattern`: a
   wildcard accepted (`FAILED (failures=3)`), the key not required (`FAILED (errors=1)`). The owner, mode, device, link
   and age checks of AP-40 are unchanged and their rows still fail.
   **The naming rule against the tool's observed naming:** a read-only listing of the first level of the user's
   scratch root, counts only: of the project's six checkouts, only the main checkout has a folder there, and its name
   is the one the rule derives; the ticket clones have none (sessions start in the main checkout). So
   `scratch_checkouts` lists that one path. The fallback (no scratch step) was not needed. Residual, recorded: two
   paths that differ only in a character the tool maps to `-` (for example `~/work/agent/percent`) share one folder by
   the tool's own rule. That is the tool's naming, not a pattern of ours; the retro may weigh it.
5. **Documents and propagation.** Grepped `warning level`, `below its warning`, `hold ends`, `hold lifts`, `scratch`
   across `STATUS.md`, `docs/`, `board/`, `infra/` and the service READMEs. Updated: `docs/monitoring.md` (hold end with
   the pace, the room row, the scratch row and the clean-up text "this project's own, by exact folder name"),
   `infra/monitor/README.md`, the `thresholds.toml` comments (`build_room_margin_gb`, `scratch_checkouts` with its
   reason), `STATUS.md`'s disk item. Left as they are: the alarm clearing below the warning level
   (`docs/monitoring.md`, a different rule), the ticket's DoD text (it quotes the old line on purpose), records and the
   decision.
6. **Nothing heavy, nothing live.** No prune, build, show or container; no daemon command (not even a listing: no figure
   was re-measured). The show's checkout, service, timers and results were not touched. Tests use fakes and temporary
   folders. This record, the tests and the logs carry no host name, home path, user number or scratch folder name;
   commands use `~` and `$(id -u)`.
7. **Order with R2.** Built, tested and committed on the branch only. No close, no merge, no push.

## Two stale rows of the monitor's `seen_to_fail.py`, repaired

The whole file had not been run since 04 changed the unit's time (300 to 600 s): "kind 2: a unit that ends before its
commands" looked for `TimeoutStartSec=300` and stopped the script with its assertion. It now breaks `600` to `200`
and fails `Limits.test_every_command_of_a_round_ends_before_the_unit_does`. "cond. 6: the marker written only once"
anchored on `write_hold(state)` followed by `def write_hold`; `hold_may_end` now sits between them, so its anchor moved
there. Both now fail as they must.

## Checks run

| Check | Result |
|---|---|
| `python3 infra/monitor/seen_to_fail.py` (the whole file, 122 rows, in two runs: 111 to the stale row, then "kind 2: a unit" and the AP-48 rows) | every row `FAILS`, `0 not caught` |
| `python3 infra/prod-server/seen_to_fail_deploy.py AP-57` | `unchanged copy: 12 tests, OK`; `15 mutations, 0 not caught` |
| `infra/monitor/test_monitor.py` | 110 tests, OK (98 before; 12 new) |
| `services/runner/test_show.py` | 203 tests, OK |
| `infra/prod-server/` `test_deploy`, `test_checks`, `test_readme_commands`, `test_show_checkout` | 120, 58, 8 and 24 tests, OK. The first run of `test_deploy` had one error: its L5 budget test built its scratch entries in the old test world's `project` folder, which the world no longer makes; it now uses the world's own scratch folder (`test_deploy.Monitor`: 2 tests, OK; the other 119 passed in that run) |
| `python3 tools/board.py validate` | `board is valid: 60 tickets` |
| `python3 -m unittest discover -s tools/tests` | 96 tests, OK |
| `python3 tools/check_private.py files` | exit 0 (its private list is empty on this server, so names are not checked by it) |

## What still waits

- **On R2** (`admin/requests/2026-12-17-disk-room-for-lab-builds.md`): DoD item 2 (free above the need by a measured
  margin, and the days it lasts), item 5 (`held()` reports no hold for a lab-changing target), item 1's "after" figures
  showing the room, the close, the merge, and AP-55. On today's disk the new hold-end level (about 5.6 GB free) is above
  the free space (4.4 GB at measurement 1): the rule makes the end of a hold reachable, R2 provides the room.
- **Heavy slot:** step 3 (the one-off `make-room`, labelled dangling images only, about nothing to free) and step 6 (the
  rolling release's deploy), in the order of 03.
- **Measurement 2**, 24 hours or more after measurement 1 (2026-12-17T14:18Z).
- The ticket's DoD boxes are left for the reviewer and the tester.
