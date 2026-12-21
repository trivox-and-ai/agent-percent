---
ticket: AP-68
stage: build
role: developer
result: done
commit:
model: opus
tokens_out: total 264010
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Every run of `deploy` now starts with `settle_units`: missing or different units of the known list are put in place and
a timer the deploy never switched on is switched on, once. It looks again after a deploy that passed. A run whose units
are not in place ends with 1. The bug was reproduced on 1d985de's code first. Conditions 1 to 8 are met; 9 to 12 are
open, for the merge and the tester. The live board is not repaired by this record: only the runs after the merge can do it.

## What was done

- `infra/prod-server/deploy`: `settle_units`, `ended`, `BY_HAND`, `SETTLE_SECONDS`, two result words, one alarm kind; the
  catch in `switch`; `install` notes the timers it switched on. `install_units_needed` moved up unchanged.
- `infra/prod-server/test_deploy.py`: class `Units` (23 tests), the `systemctl` stub's timers, worlds that start with
  their units in place.
- `infra/prod-server/testdata/`: the real old scripts (see "History in CI").
- `infra/prod-server/seen_to_fail_deploy.py`: 31 broken versions named `AP-68 ...`; the script now runs its tests with
  `python3 -B` and `PYTHONDONTWRITEBYTECODE=1` and can put a whole old script in place of a replacement.
- `infra/prod-server/README.md`: "How a unit that a merge adds gets installed and enabled", limit L14, the "To remove it"
  line. `test_readme_commands.py` lists the two new code spans and the longer line. `CHANGELOG.md`, `STATUS.md`.

**Where it is called.** The plan puts the first call into `deploy()`. It is in `main()`, just before `recover()`, so
that a run that only finishes a half-way deploy looks at the units too. That is what condition 2 ("however it ends") asks.

**History in CI.** The plan wanted `fetch-depth: 0` in CI's `deploy` job. `tools/check_ci_tests.py` counts a job's tests
only when its checkout step has no `with:`, so the two conflict. Neither was weakened: `ci.yml` and the checker are
unchanged. `testdata/deploy-1d985de` is the whole script of that commit, and
`testdata/deploy-10c8a4a-to-1d985de.diff` leads back to the script before AP-61. `old_script` fails unless the result has
exactly the Git blob hash of the script at the named commit. The broken versions therefore need no clone with history
either.

## Evidence

### The bug, on the unfixed `deploy` (its content is 1d985de's), before any change to it

`test_deploy.py Units`, the same tests as committed but for the reason in brackets that U6 to U8 now ask for:

    FAIL: test_u1_a_merge_that_adds_a_timer_ends_with_it_on
    AssertionError: Tuples differ: (['deploy.service', 'deploy.timer', 'monitor[160 chars]er'])
                                != (['board-status.service', 'board-status.time[250 chars]er'])
    FAIL: test_u2_the_server_of_today_is_repaired_by_the_run_after_the_fix_arrives (both starts)
    First differing element 1:
    ['deploy.timer', 'monitor.timer']
    ['board-status.timer', 'deploy.timer', 'monitor.timer']
    Ran 23 tests in 70.484s
    FAILED (failures=31)

U1: after the second run neither board status unit is installed. U2: the files are there and the timer is off. 18 of the
23 tests failed (31 counts their subtests). The five that passed describe what the old code did right too (U11, U14, U24,
U27, and `install`).

### After the fix

`seen_to_fail_deploy.py AP-68`: "unchanged copy: 25 tests, OK", then "31 mutations, 0 not caught", exit 0:

    AP-68 U1: 1d985de's script after the merge: FAILED (failures=1)
    AP-68 U1: every unit file of the folder counted as known: FAILED (failures=1)
    AP-68 U2: 1d985de's script as the fix: FAILED (failures=2)
    AP-68 U3: cause 1 put back, no file installed: FAILED (failures=1)
    AP-68 U4, U23: cause 2 put back, nothing new ends the run before the units are looked at: FAILED (failures=2)
    AP-68 U5: cause 3 put back, no timer switched on: FAILED (failures=1)
    AP-68 U6: the result of enable ignored: FAILED (failures=1)
    AP-68 U10: a failure told at every poll: FAILED (failures=1)
    AP-68 U7: the result of the reload ignored: FAILED (failures=1)
    AP-68 U8: a file that could not be written counted as success: FAILED (failures=1)
    AP-68 U9: the error in the switch not caught: FAILED (failures=1)
    AP-68 cond. 3: no reload after a caught error: FAILED (failures=1)
    AP-68 cond. 2: a hold hides a failed repair: FAILED (failures=1)
    AP-68 cond. 2: an unreachable repository hides a failed repair: FAILED (failures=1)
    AP-68 cond. 2: a refusal hides a failed repair: FAILED (failures=1)
    AP-68 U22: the units looked at only when nothing is new: FAILED (failures=6)
    AP-68 U11: no quiet return: FAILED (failures=1)
    AP-68 U12: a repair restarts the show: FAILED (failures=1)
    AP-68 U13: the same commit by hand goes through the health check: FAILED (failures=1)
    AP-68 U14, U15: `on` ignored: FAILED (failures=2)
    AP-68 U16: BY_HAND empty: FAILED (failures=1)
    AP-68 U19: `on` not cut to TIMERS: FAILED (failures=1)
    AP-68 U20: `open` written only at the end: FAILED (failures=1)
    AP-68 U21: the type of `on` not checked: FAILED (failures=5)
    AP-68 U21: units.json read plainly: FAILED (failures=1)
    AP-68 U21: units.json of any type of JSON: FAILED (failures=1)
    AP-68 U24: the units of a failed commit installed: FAILED (failures=1)
    AP-68 U25: the public prefix in a test: FAILED (failures=1)
    AP-68 U26: the caught error printed: FAILED (failures=1)
    AP-68 U27: a timer that a restart of the server does not start: FAILED (failures=1)
    AP-68: an install by hand not noted: FAILED (failures=1)

### Conditions

| # | Evidence |
|---|---|
| 1 | `units.json` holds `on` and `open` only (`test_u21` compares the whole file). Whether a failure was told is read from the open alarms. U10, that check removed: fails |
| 2 | `ended()` turns every end into 1 while the units are not in place: held (3), unreachable (5) and refused (2), each with its own broken version. After a repair that worked, 3, 5 and 2 stay |
| 3 | `switch` reloads after a caught error, before any restart. The last unit is the unwritable one. The case that needs the catch's own reload changes a socket's file, which `changed` does not count as a unit. The planted error text and path are in no output (U26) |
| 4 | U17 and U18 are cut; U1's merge carries the devstate units, and U1 and U2 compare the exact set of files and of enabled timers; U10, U15, U22 and U23 are folded, each with a broken version (U14 and U15 share one, as in the plan; both subtests fail with it); `units.json` is in the loops of `Damaged` and `Shapes` |
| 5 | U2's second start: another merge taken by 1d985de's script first; the timer is on after the run that follows the fix |
| 6 | See "Existing tests" |
| 7 | No unit file is changed. Every path that differs from 1d985de is under the `NOTHING` list, and `changed("1d985de", "HEAD")` of the new script answers `('nothing', False, False)`. To be checked again if `main` moves |
| 8 | The "To remove it" line names three timers. The new section says when the timer is on, not when its first run comes |
| 9 to 12 | **Open.** 9 belongs to the merge, 10 to 12 to the tester |

### Definition of Done

| Item | Cases | Seen to fail |
|---|---|---|
| 1 a merge with a service and timer, from the old script | U1 | 1d985de's script after the merge |
| 2 each cause has its own case | U3, U4, U5 | each with only its own cause put back |
| 3 the server's present state | U2, two starts | 1d985de's script as the fix |
| 4 a failure is said, recorded and tried again | U6 to U10, condition 2 | one version each |
| 5 a quiet run changes and restarts nothing, nor does a repair | U11 (20 polls, bytes and times of every file but `last-poll`), U12, U13 | one version each |
| 6 the public units and state are not touched | U25; stand-ins for `systemctl` in every test | the public prefix |
| 7 the README | the new section | not a behaviour |

### Existing tests

A world with a page now starts with its units in place, `units.json` written and three timers on; otherwise its first run
would be a repair with a record and calls, and the poll tests would no longer mean "nothing new". A world without a page
is a server before `deploy install`, as before. No assertion was changed or removed.

- `ByItself.test_a_held_lock_ends_the_run_at_once`, `ByItself.test_a_merge_during_a_deploy_is_taken_by_the_first_poll_after_it`,
  `Rollback.test_a_live_deploy_that_runs_long_is_not_taken_for_a_dead_one` and `Records.test_the_snapshot_is_private_and_gone_on_every_way_out`: they made the state folder themselves; it
  now exists, so `mkdir` got `exist_ok=True`.
- `Damaged` and `Shapes`: `units.json` added to their loops, nothing else.

### The suites

All on the 2-core server beside another build, one at a time:

- `test_deploy.py`: "Ran 136 tests in 641.933s", OK. The two files it tests were not changed after it.
- `tools/tests/test_devstate.py`: "Ran 74 tests in 20.118s", OK. `test_readme_commands.py`: 8 tests, OK.
- `tools/check_ci_tests.py`: "every test file is run or listed: 13 run, 1 listed". No new test file was added.
- `tools/board.py validate`: "board is valid: 67 tickets". `tools/check_private.py files`: exit 0 (its private list is empty).
- 51 broken versions, 50 of them older ones of the parts this change touches (DoD, L1, L2, L7, L9, L10, cond. 3): "51
  mutations, 0 not caught", none of them by the time limit. **Not run:** the other 96 older ones.

**Cost.** A quiet poll now reads ten units with ten `git show` calls, which the plan foresaw. The test of 1300 polls took 231 s
alone beside the other build, close to the 240 s after which `seen_to_fail_deploy.py` counts a broken version as caught.
Its limit is therefore 900 s now, so that a slow machine is not taken for a caught fault. CI's `deploy` job took 3 min 26 s
to 3 min 55 s in its last three runs, of 12 allowed; its time with this change is not known until CI runs it.

## Decisions and open points

- **A failed commit deployed again by hand.** The failed list is never cleared of a commit, so when a person deploys such
  a commit by hand and it passes, its new timer is not switched on until the next merge, and the run says nothing about
  it. This follows the plan ("nothing for a commit in the `failed` list", U24) and the README says it. The automatic path
  never meets it. For the reviewer to weigh; it was not changed here.
- **Rests on the stub:** a real reload and a real `enable --now` from inside the deploy's own unit. AP-63's first item
  proves them live.
- **Open:** conditions 9 to 12.
- `03-plan-decision.md` had its `tokens_out` filled in by someone else in the working tree while the build ran; it is
  committed as found.

## Workflow observations

- The private-data hook reads the text of a shell command, so test code that names the environment variable of the user's
  configuration folder was refused in a here-document. The file tools took it, as the hook's message says.
- The plan's `fetch-depth: 0` met a guard that the plan had not read. A plan that changes `ci.yml` should be run against
  `tools/check_ci_tests.py`.
