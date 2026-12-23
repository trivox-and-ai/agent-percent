---
ticket: AP-77
stage: build
role: developer
result: done
commit: 8e466386fb49316a7c6a8d169ebde1594955baf0
model: opus
tokens_out: total 262937
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The deploy now lists both development-state units in `UNIT_FILES`, the timer in `TIMERS` (not `BY_HAND`), and
`NOT_YET_INSTALLED` is `{}`. A test render gives the exporter's unit alone a markers folder of its own; the test-name
pattern is derived from `UNIT_FILES`. Offline tests, 12 new broken versions and the four documents are done; the live
suite (H1) is the coordinator's. One finding needs a decision: once live, `results-check` will report `dev-state.json`.

## What was done

Built on `agent/AP-77-devstate-install` without the heavy slot: no unit installed, enabled or started, no live drop-in
written, `test_deploy_live.py` not run.

- **C1, `infra/prod-server/deploy`:** `devstate.service` and `devstate.timer` added to `UNIT_FILES`, and
  `devstate.timer` added to `TIMERS`. `NOT_YET_INSTALLED = {}` keeps its comment. The `deploy install` docstring names the
  development state.
- **C2, `render()`:** for test settings only, the unit whose text runs `tools/devstate.py export` gets
  `Environment=AGENT_PERCENT_DEV_STATE=<test deploy state folder>/dev`, checked by the same character rule as the other
  test lines. A live render returns before any extra line. The unit-name pattern was a literal list without
  `devstate`. It is now `NAMED`, derived from `UNIT_FILES`, so a unit added later cannot be missed (test intent, open
  point 2).
- **C3, `test_deploy.py`:** a new class `Devstate` with 13 cases (below). Test worlds now carry the two devstate unit
  files, as main does, and the AP-61 and AP-68 cases expect twelve units and four timers. `old_script("defeabf")` gives
  main's script from before this change, rebuilt from `testdata/deploy-1d985de` and the new
  `testdata/deploy-1d985de-to-defeabf.diff`, and held to its blob `2064816…` because CI's checkout has no history.
- **C4, `test_deploy_live.py`:** `ROLES` names both devstate roles. `clean()` disables `devstate.timer` and stops
  `devstate.service`, and the `ROLES` loop removes both files and their `.d` folders. A new step 3b runs right after
  `deploy install`: it waits up to 90 s for the test exporter's first exit, then stops its timer, so that it no longer
  writes into the test results while later steps compare them. It then checks `Result`, `ExecMainStatus` and
  `NRestarts`, the test markers folder's `export.lock` and the test checkout's `dev-state.json`. It prints only those
  systemd fields and fixed words.
- **C6, documents:** `infra/prod-server/README.md` (the install paragraph, the test-names paragraph, the removal line
  and a new section, "The development state"), `docs/monitoring.md`, `tools/README.md` and `STATUS.md`. Each says that
  the exporter runs as a timer, that its settings live in a drop-in nobody prints, and that `systemctl --user disable
  --now agent-percent-devstate.timer` stops it for good. The drop-in is described by the kinds of setting it holds,
  with no value and no path. `test_readme_commands.py` now lists the README's five new commands, each with a reason.
- **`seen_to_fail_deploy.py`:** 12 AP-77 broken versions sit beside AP-68's block, so they merge cleanly with AP-57's
  additions. AP-68's version "every unit file of the folder counted as known" is retired into `NOT_MUTATED` with its
  reason: it put the devstate units into the lists, which this change now does on purpose. The live result check is in
  `NOT_MUTATED` as heavy-only.

### Test intent's open points

1. **Name pattern:** covered by deriving `NAMED`, and the case `test_a_test_copy_names_only_test_units_for_every_unit_the_deploy_installs`
   checks it.
2. **AP-57's branch:** its real changes to `deploy` (the header's `deploy room`, imports, `MAKE_ROOM_SECONDS`, `room()`,
   `deploy()`, `main()`) touch no line of this change. `git merge-tree HEAD origin/agent/AP-57-disk-room` conflicts only
   in `test_deploy.py` (inside `World`) and `test_readme_commands.py` (`deploy brief` / `deploy room`). Both conflicts
   already appear when `origin/main` is merged with AP-57 alone, so this change adds none. AP-57 does not change
   `settle_units`, so the replay holds whichever of the two merges first. The counts (twelve units, four timers) do not
   depend on AP-57.
3. **A lost `units.json`:** the rule stays AP-68's. Only `BY_HAND` timers stay off without the note, and the
   exporter's timer is not one of them (DoD). So a lost note switches it on once more, with a `units-installed` record,
   just like the board status's timer. A case tests this. The README says to disable it again then, and that a stop
   which holds without the note is a merge that moves the timer out of `TIMERS` (or into `BY_HAND`).

## Evidence

Devstate cases (all OK): the lists; replay of `defeabf`'s script plus the merge, where poll 1 gives `deployed`,
group `nothing`, ten units, and poll 2 gives exactly `daemon-reload` and `enable --now …-devstate.timer`, twelve units,
four timers on, `units-installed`, `units.json` with `open` false and one enable, then quiet polls and no restart; a
person's `disable --now` stays off across three polls and across a merge that changes the timer file (the file is
written again, no enable); a lost note; a damaged installed unit (undecodable bytes, empty, foreign text) written again
with no restart; an unwritable exporter unit gives `units-failed` and exit 1, and the next poll finishes; a commit that
lists the units without their files installs the other ten and switches nothing on; this change's paths give group
`nothing`, and adding the timer gives `show`; the branch's real diff against the merge base gives `nothing`; a test
render carries the markers folder once and a live render carries none and is the unit with the checkout filled in;
test names for every role; `deploy install` with test names; the live suite's `clean()` run against stubs.

The full `test_deploy.py` was run twice:

- **First run, on dfb1bda:** `Ran 149 tests in 837.805s FAILED (failures=22)`. 21 of them were one fault. Test worlds
  lacked the two devstate unit files that main holds, so `deploy install` ended with "the timer
  agent-percent-test-devstate.timer could not be enabled". The failing cases were Install (4),
  `Damaged.test_a_damaged_installed_unit_or_settings_file_is_written_again`,
  `Shapes.test_an_installed_unit_or_settings_file_of_another_shape_is_set_aside_and_written_again`, and Units U1, U3,
  U7, U8, U14 ×2, U16, U19, U21 ×6 and `test_an_install_by_hand…`, each expecting ten units and three timers. The
  fault was in the test world, not the deploy, and other worlds were checked for it too. Fixed in 6f8bea3 (the worlds
  carry the files, and the expectations become twelve and four).
- **The 22nd failure was a timing check:** `Idea.test_an_open_idea_of_a_dead_agent_is_not_waited_for` failed with
  "4.130086787976325 not less than 4" under load beside the live show. It passed on the next full run. This change does
  not touch that code. Per the skill it is named here, not dismissed.
- **Second run, on 6f8bea3:** `Ran 149 tests in 928.172s OK`. After that, only `OWN_CHANGE` and the README test's list
  changed. `test_deploy.Devstate` was run again (`Ran 13 tests … OK`), and so was `test_readme_commands.py`.

Other test files that name a changed file's base name, run one at a time on the final tree:

| File | Result |
|---|---|
| `infra/prod-server/test_readme_commands.py` | first 2 failures: the README's five new commands were not listed (`test_every_command_of_the_readme_is_run_clean_or_listed_with_its_reason`, `test_a_command_in_prose_or_a_fenced_block_is_read_and_must_be_listed`); after listing them, Ran 8, OK |
| `infra/prod-server/test_checks.py` | Ran 58, OK |
| `infra/prod-server/test_cv_live.py` | Ran 35, OK |
| `infra/monitor/test_monitor.py` | Ran 73, OK |
| `services/runner/test_show.py` | Ran 307, OK |
| `tools/tests/test_check_ci_tests.py` | Ran 51, OK |
| `tools/tests/test_devstate.py` | Ran 74, OK |
| `infra/worker/test_pool.py` | Ran 178, OK |
| `tools/tests/test_board.py` | Ran 42, OK |
| `tools/tests/test_check_private.py` | Ran 118, OK |
| `infra/prod-server/test_deploy_live.py` | not run: heavy step H1, the coordinator's |

`python3 -B infra/prod-server/seen_to_fail_deploy.py AP-61 AP-68 AP-77` on the final code: "unchanged copy: 34 tests,
OK", then "43 mutations, 0 not caught". The AP-77 versions and the tests that failed on each:

| Broken version | Failed |
|---|---|
| lists without the two units (and `NOT_YET_INSTALLED` restored) | `Devstate.test_the_lists…`, `Devstate.test_a_merge_that_adds_the_exporter…` |
| exporter's timer in `BY_HAND` | the same two |
| one exporter unit left in `NOT_YET_INSTALLED` | `Install.test_every_unit_file_of_the_folders…`, `Devstate.test_the_lists…` |
| a timer switched on at every poll | `Devstate.test_a_timer_a_person_turned_off_stays_off…` |
| this change's list holds one comment line in `agent-percent-devstate.timer` | `Devstate.test_this_changes_own_paths…` |
| no markers folder for the test copy | `Devstate.test_a_test_render…` |
| a markers folder in a live render | `Devstate.test_a_test_render…` |
| name pattern without the exporter's | `Devstate.test_a_test_copy_names_only_test_units…` |
| live clean-up: `devstate.service` out of `ROLES` / `devstate.timer` out of `ROLES` / no disable of the timer / no stop of the service (four versions, one at a time) | `Devstate.test_the_live_suites_clean_up…`, each time |

- `python3 tools/check_private.py files`: exit 0 (the warning about the empty private list).
- `git diff --no-renames --name-only origin/main...HEAD` lists only files under `STATUS.md`, `board/`, `docs/`,
  `infra/prod-server/` (none a `.service` or `.timer` file), `runs/` and `tools/README.md`. That is group `nothing`,
  as the real-diff case asserts.

## What H1 must show (the coordinator's live deploy suite)

Run `test_deploy_live.py` as its docstring says, in one turn between two thinking runs. Its output must show:

1. Step 3: "PASS install worked twice" and "PASS the second install changed nothing". `deploy install` now also
   enables `agent-percent-t24-devstate.timer`.
2. Step 3b, all four checks passing:
   - "PASS the test exporter ran by its timer";
   - "PASS the test exporter's run ended with result success", with the line `exporter: Result=success ExecMainStatus=0 NRestarts=0`;
   - "PASS the test exporter used its own markers folder";
   - "PASS the test exporter wrote into the test checkout's results".
3. Steps 4 to 12 as before, and "PASS the live show's unit and lab are unchanged".
4. Step 13's leftovers line: no `agent-percent-t24-devstate.*` unit file and no loaded devstate unit. Afterwards, a
   read-only `systemctl --user list-unit-files 'agent-percent-t24-*'` lists no devstate unit. The other leftovers must
   equal AP-74's six as `runs/AP-52/11-build.md` lists them (the board status's test service and timer, loaded and as
   files, and the two labelled live images). "no leftover" therefore still fails on AP-74's six alone, and any other
   leftover fails the build.
5. No drop-in value anywhere in the output. The suite writes no devstate drop-in, and it reads only `Result`,
   `ExecMainStatus`, `ExecMainExitTimestampMonotonic` and `NRestarts`.

If step 3b fails with a result other than `success`, the unit does not run as rendered, and that is a fault of this
build. If it fails because the run never ended within 90 s, read `systemctl --user list-timers 'agent-percent-t24-*'`
before cleaning up.

## Decisions and open points

- **Finding, needs a decision before or with the install (not fixed here): `results-check` will report the exporter's
  file.** The exporter rewrites `services/runner/results/dev-state.json` every 20 s, and `results-check` skips only
  `level.json`, `live.jpg`, `live.new`, `watched`, `beat.json` and `in`. So every show or page deploy after the install
  will record `checks.results_check: failed` on `/deploys`. Shown with two folders whose `dev-state.json` differs:
  "FAILED changed: dev-state.json", exit 1. It rolls nothing back, because the check runs after the health outcome, but
  it is a false failure on a public page. Adding `dev-state.json` and its temporary `.dev-state.json.devstate-*` names
  to the skips in `results-check` and `deploy` would make the check pass over more. That is loosening a check
  (RULES §4), so I did not do it. The coordinator or the pm should take it as a ticket or an admin request before H0,
  or accept it. The live suite does not read `results_check`, and step 3b stops the test timer, so H1 is not affected.
- **A commit that lists the units without their files** installs nothing for them and reports no `units-failed`.
  This is AP-68's rule ("a unit the commit lacks stays as it is"), kept unchanged and now tested. The test intent had
  expected `units-failed`.
- Two polls in parallel are already covered by the deploy's lock (`ByItself.test_a_held_lock_ends_the_run_at_once`),
  and a state path with a space by `render()`'s character rule. Neither needs a devstate case.
- The record of the second poll after the live merge shows `units-installed` with group `nothing`. The first poll's
  record shows `deployed`.

## Workflow observations

- The first full `test_deploy.py` run (14 min) found a fixture gap that a class-only run would also have found. Running
  the classes that build worlds before the full file would have saved one long run.
- The branch also holds AP-47's records and `board/README.md` from the pm's split. They were not this build's and were
  left as they are.
