---
ticket: AP-24
stage: build
role: developer
result: done
commit:             # the code commits are 8213c98 to 8a4040b and the merge of main d359fb7 (round 1), then 7e1d38c and f4af3d9 (round 2), then d84edd3, 0536ac6 and b7942b8 (round 3); round 4 changes no code, on agent/AP-24-deploy; this field is for checks only
model: opus
tokens_out: total 304366
started: 2026-12-16
ended: 2026-12-17
---

## Summary

The server now deploys `main` by itself. A user timer runs `infra/prod-server/deploy auto` every five minutes. It takes
the newest commit of `main` into the show's own checkout, restarts only what the change touches, checks four health
parts, and rolls a failed commit back to the last good one. The alarm shows at the start of every session.
`deploy install` installs the deploy, the page's units, the stand-in and the resource monitor (AP-40) with their
timers.

Plan 05 and the decisions 04, 06 and 07 are built as written, with three main additions. The live runs on the real service
manager showed each one was needed:

1. A socket unit holds the page's port.
2. The page and the stand-in finish the requests under way when they are stopped.
3. The cutover deploy stops the page that the show started itself.

The section "Additions to plan 05" gives each one with its evidence.

Results:
- `test_deploy.py`: 84 tests, all green, on the tree merged with `main` (d359fb7).
- `seen_to_fail_deploy.py`: 105 mutations, 105 caught (on 83d883e).
- `test_monitor.py` 73 tests and `infra/monitor/seen_to_fail.py` 77 mutations, all caught, on the merged tree (AP-48's
  decision, condition 7).
- `test_deploy_live.py`: on the real user manager and daemon, with test names only, run 5 (on 83d883e, with the
  test-only commits 47b6578 and 8a4040b) passed every check, with 0 failed samples at every switch including the
  cutover, and left 0 leftovers. The live show was unchanged before and after every run.

## What was built

| File | What |
|---|---|
| `infra/prod-server/deploy` (new, about 1130 lines of Python) | the commands `<commit>`, `auto`, `health`, `brief` and `install`. It covers: the lock; `ls-remote` and `fetch` without a credential; the change groups; the hold and the headroom rule; the labelled build; the snapshot; the marker; the idea wait; the switch through units; the four health parts and the probe log; rollback and recovery; the fixed-field records; the alarms |
| `agent-percent-deploy.service`, `.timer` (new) | a oneshot service with `TimeoutStartSec=4200`, the sum of every bound written beside it, and `SuccessExitStatus=3 4 5`; the timer runs at `*:0/5` with `AccuracySec=10s` and `Persistent=true` |
| `agent-percent-page.service`, `agent-percent-updating.service`, `agent-percent-page.socket` (new) | the page and the stand-in, each in a unit of its own. The two units conflict, and both take their port from the socket unit |
| `services/web/live/updating.py` (new) | the stand-in. It serves fixed routes and fixed bodies, with 5 s and 8 KB for a request's head, 1 KB for its line and 64 requests at once. It echoes nothing from a request. When `failed` is set in the marker, it says so in its own fixed text |
| `services/web/live/serve.py` | `/version` (`head`, `started`), `/deploys`, the header `X-Agent-Percent: page`, the port handed over by the socket unit, and a graceful stop |
| `services/web/live/index.html` | the "being updated" and "update failed" lines, and a reload only when `started` changes |
| `services/runner/show` | under the unit, `start` restarts the page's unit and `stop` stops it. `stop` also closes the port, except while the deploy's marker is there. Without the page's unit, the page starts as before. The build carries the deploy's labels |
| `services/runner/agent/agent.py` | the agent ends an idea with "Cut off by an update." while `results/updating` exists |
| `infra/monitor/monitor.py` | with the deploy's marker present, the monitor restarts nothing (condition 5; a change to AP-40's file, with the reason below) |
| `infra/prod-server/agent-percent-show.service` | `AGENT_PERCENT_PAGE_UNIT=agent-percent-page` |
| `.claude/settings.json` | the `SessionStart` hook calls `deploy brief` before `monitor.py brief` |
| tests | `test_deploy.py` (84 tests, stubbed manager and daemon); `seen_to_fail_deploy.py`; `test_deploy_live.py` (the real manager and daemon, test names only); one monitor test and one monitor mutation; CI job `deploy` |
| documents | `infra/prod-server/README.md` (a new section on the deploy, the limits table L1–L12, install and the cutover order); `docs/workflow.md` row 12 and the deploy paragraph; `finish` step 6; the READMEs of `services/foreman`, `services/runner`, `infra` and `infra/monitor`; `STATUS.md` |

## Additions to plan 05, each found by a live run

1. **The page's port is held by a socket unit.** The first live run measured the gap at each switch between the page
   and the stand-in. For 0.2 to 0.4 s, the port refused requests. With a poll every 50 ms, that was 4 failed samples
   in a row at a show restart and 3 at a page restart. The plan allows at most one at a show restart and none at a
   page restart. The reason is the order of the switch: the next server needs that long to start after the previous
   one has stopped.

   `agent-percent-page.socket` (`ListenStream=127.0.0.1:@PORT@`, with the port filled in by `deploy install`) now
   holds the port. Both units take the port from the manager (`Sockets=`, and `Requires=` with `After=` on the
   socket), so a request that comes between the two servers waits in the queue.

   `show stop` closes the port too, except while `results/updating` is there, so a stopped show stays closed as
   before.
2. **On SIGTERM the page and the stand-in stop taking requests and finish the ones under way.** The second live run
   still had one failed sample at a page restart: the stopping server had taken a request and died with it. Run 4
   showed that a server stopping on a port of its own must also close that port at once (83d883e), or requests queue
   on a socket about to close.
3. **The cutover deploy stops the page that the show started itself.** At the first show deploy, the page still runs
   inside the show (no page unit yet) and holds the port. The stand-in cannot take the port, so the page was gone
   until the show had started: 49 and then 63 failed samples in a row at 50 ms in the two runs before the fix.

   AP-46's F5 polls exactly that restart. The deploy now stops that one process just before the stand-in takes the
   port: the process named in `results/page.pid`, only if its command line is the page's. A process with any other
   command line is never signalled, and a test shows both.
4. **A change of the page alone restarts the show while the page has no unit of its own.** Only a restart of the show
   moves the page into its unit. (This keeps condition 3.)
5. **The monitor's own home goes only into the monitor's unit.** It is set only when `AGENT_PERCENT_MONITOR_HOME` is
   given, under test names, so that the test monitor finds no ntfy topic and sends no push.

## The conditions and how each is met

### 07-plan-decision.md (16)

| # | Condition | How it is met | Evidence |
|---|---|---|---|
| 1 | The pm files the follow-up and rewrites AP-24 before the build | Done on `main` by dcc7a20 ("AP-46, AP-47, AP-48 filed and AP-24 reworded") | `git show dcc7a20 --stat` |
| 2 | Plan 05 replaces 02; the ten conditions of 04 bind | Built from 05; 04's conditions are in the table below | — |
| 3 | The page is never orphaned by the split into units | `show start` restarts the page's unit only when it is loaded (`page_unit`: LoadState `loaded`), and otherwise starts the page itself as before. A page change while the page has no unit restarts the show (addition 4). The cutover deploy stops the old page itself (addition 3) | Stubbed: `Cutover.test_without_the_page_unit_the_show_starts_the_page_itself`, `TheDeploy.test_a_page_change_restarts_the_show_while_the_page_has_no_unit_of_its_own`. Live step 2: the show's unit of the new code with no page unit installed gives "200 page". Mutations: "cond. 3: the page taken out of show start, no fallback" and "cond. 3: a page change while the page runs inside the show", both caught. `show-checkout` hard-codes the live names (`agent-percent-show`, `agent-percent-lab`), so it cannot run under test names. Live step 2 runs its step instead: install the new show unit, then start it, with no page unit |
| 4 | The README's cutover steps come from the commands the test runs | README "Install, and the cutover to the deploy": `show-checkout`, then `deploy install`, then `list-timers`, then `loginctl … Linger`. Live steps 2 and 3 run the last three under test names. `test_readme_commands.py` checks every command against its rules | `test_readme_commands.py`: 4 tests OK |
| 5 | The monitor's remedy still reaches the page; with the marker, no restart | The show unit's restart runs `show start`, which restarts the page's unit (a hung page is replaced). The monitor returns no page verdict while `results/updating` exists | Stubbed: `Cutover.test_with_the_page_unit_the_show_restarts_it_and_its_stop_stops_it`; `test_monitor.Page.test_no_restart_while_the_deploy_updates_the_show`. Live step 7: the test page was SIGSTOPped. With the marker, the show was not restarted in three rounds. Without it, the monitor restarted the show, and the page came back with a new process (alarm line "the show was restarted once"). Mutations: "the remedy does not reach a hung page" and "the show's stop leaves the page's unit" (here); "AP-24 cond. 5: the deploy's marker not read" (`infra/monitor/seen_to_fail.py`) |
| 6 | The deploy cannot hang or hold the lock for ever | Every child has a timeout: `run()` always passes one; `git archive` and the diff have their own. The lock is `flock` on an `O_CLOEXEC` descriptor. `TimeoutStartSec=4200` = 60 + 600 + 600 + 2 × (1020 + 120 + 180) + 300, written in the unit | `ByItself.*` (a fetch that hangs, `ls-remote` silent, a killed deploy with a child alive leaves no lock, the unit's limit covers every bound, every child has a limit). Mutations L1 and cond. 6, all caught |
| 7 | The stand-in is a server viewers reach | Covered by `updating.py` (L12 in the limits table) | `Viewer.*`; mutations "cond. 7, L12" (slow client, oversized line, path echoed) |
| 8 | Health (a) never takes the stand-in for the page | (a) requires 200, a whole answer and `X-Agent-Percent: page`. The probe log writes the stand-in as 503 | `Health.test_a_the_stand_in_or_another_page_is_not_the_page`, `Health.test_the_probe_log_counts_the_stand_in_as_down`; mutations "part a always passes" and "the stand-in logged as 200" |
| 9 | Nothing run under test names acts on live things | The mark and the names go together (`strict`): a clone marked `test` acts only on non-public names, in their one form. In the live suite, a stand-in for `docker` on the test units' PATH refuses any call that names `agent-percent-lab` | `Names.*`. Live: "no call named the public lab" passed. The live show's unit (ActiveEnterTimestampMonotonic 6807568732201) and lab (c0ab9ce783d8, started 2026-12-16T08:50:04Z) were the same before and after every run |
| 10 | The first deploy without a last good commit is defined | Before its first switch, the deploy checks the health of the running commit, and takes it as the last good one only if it passes. Otherwise a failure has no rollback target: the page says the update failed, and the alarm is critical | `Rollback.test_the_first_deploy_takes_a_healthy_running_commit_as_the_last_good_one`, `…without_a_healthy_running_commit_has_no_rollback`; two mutations caught |
| 11 | Every case in the limits table is seen to fail | `seen_to_fail_deploy.py`: one named mutation per case and per condition. The cases without a mutation of their own are named with the reason (below) | "Mutations" below |
| 12 | Drift between the deploy's and the show's settings is an input of L9 | `deploy install` rewrites `~/deploy.env` whenever its text differs (`old != text`). The README says to run it after any change to `~/show.env`. When part (a) fails on both commits, the alarm names the settings | `Install.test_a_changed_value_of_the_shows_settings_is_written_again`, `Rollback.test_a_page_failing_on_both_commits_names_the_settings`; mutations caught |
| 13 | Shell and shared-machine discipline | Test names only (`agent-percent-t24-*`, lab `agent-percent-lab-t24`, port 8124). Long runs were detached, with a pid file and a log. Nothing ran under live names. After every live run: 0 leftovers | "Live runs" below |
| 14 | Disk | `monitor.py allows-build` and the headroom rule ran before each real build and before the tiny test images. A hold would have meant a wait (up to 30 min, a minute at a time), never a skip. None came | "Disk" below |
| 15 | Build order; lines on top of AP-22; the brief's route | The newest `main` (97516cc) was merged into the branch before the first code commit (076b283). The lines are below. The alarm reaches the brief through **a second call in the hook**: `deploy brief`, then `monitor.py brief`, each guarded by `[ ! -f … ] \|\| … \|\| true`. The deploy's part comes first, so AP-40's mutation on `' brief \|\| true"'` still hits the monitor's | `.claude/settings.json` |
| 16 | Compliance's three conditions bind as written | See 06 below | — |

### 04-plan-decision.md (10), as plan 05 meets them

| # | Condition | How it is met | Evidence |
|---|---|---|---|
| 1 | The stand-in runs in a unit of its own | `agent-percent-updating.service`, started by the deploy and never from `show stop` | Live: in every show-group deploy, the 50 ms poll saw the stand-in, with at most one failed sample in a row (0 since the socket). Seen to fail on the real manager (live step 11): plan 02's form, a stand-in started from a unit's `ExecStop`, is killed with that unit |
| 2 | Nothing long-lived is a child of the deploy service | The deploy only calls `systemctl --user`, git and docker. The page runs in its own unit | Live step 6: after a page-only deploy, `/` and `/version` answered, the deploy's cgroup had 0 processes, and the page's process was in the page's unit. Seen to fail on the real manager: a process that a oneshot unit started with `setsid` does not outlive it. Mutation "04 cond. 2: the page started by setsid from the deploy" caught |
| 3 | The page reloads only when its own commit changes | `/version` has `head` and `started`. (d) compares `head` for every group, and `started` for the page and show groups. `index.html` reloads only on `started` | `Viewer.test_the_page_shows_the_update_and_reloads_only_on_its_own_commit`, `Rollback.test_a_document_change_moves_head_but_not_started`; three mutations caught |
| 4 | A failed rollback is told as a failure | The marker carries `failed: true`, and the stand-in shows its fixed "The update failed" text. Nothing more is tried | `Viewer.test_a_failed_update_is_told_as_a_failure`, `Rollback.test_a_rollback_that_fails_too_leaves_the_failure_said_and_tries_nothing_more`; mutations caught |
| 5 | A half-finished deploy cannot hide | The lock tells a live deploy from a dead one. A marker left behind with the lock free is finished by the next run, with an alarm | `Rollback.test_a_half_finished_deploy_is_finished_with_an_alarm`, `…a_live_deploy_that_runs_long_is_not_taken_for_a_dead_one`; mutations caught |
| 6 | Only the project's images are pruned | `docker image prune --force --filter label=agent-percent.project=1`, never `-a`. The deploy's and the show's builds carry the label | Stubbed `Hold.*`; live step 12 on the real daemon: the labelled dangling test image went, the unlabelled one stayed, and no other dangling image went. Mutations "a prune without the label" and "a prune of all images" caught |
| 7 | A changed unit file is reloaded | `daemon-reload` runs before any restart whenever `install_units` changed a file | `TheDeploy.test_a_changed_unit_file_is_reloaded_before_any_restart`; mutation caught |
| 8 | The deploy gets only what it needs | `~/deploy.env` holds the three keys `AGENT_PERCENT_HOST`, `LAB_NAME` and `AGENT_PERCENT_PORT`, nothing else from `~/show.env`. The deploy's unit reads only that file | `Install.*`; mutations "every line of the show's settings copied" and "the unit reads the show's settings" caught |
| 9 | Output and served files stay closed | Records and output are built from fixed words and fields, and the merge subject gives only its ticket key. `/deploys` serves one fixed file and takes no path. The home folder is written as `~` | `Records.test_no_private_value_reaches_any_output` (planted host, address, path and line, scanned by `check_private`); `Viewer.test_the_served_files_take_no_path_or_parameter`; mutations caught |
| 10 | Build order and assumptions | AP-41, AP-22 and AP-40 are on `main`. The branch merged `main` at 97516cc, which includes AP-48's whole writes in `monitor.py`; the monitor tests are green on the merge | — |

### 06-compliance-plan.md (3)

| # | Condition | How it is met | Evidence |
|---|---|---|---|
| 1 | The snapshot of `results/` is mode 700 and removed on every exit path; a leftover is removed by the next run | `private_folder` (mkdir 700, then chmod 700) under the state folder. It is removed in `finally`, and also at the start of every run, even one that finds nothing new | `Records.test_the_snapshot_is_private_and_gone_on_every_way_out`; three mutations caught |
| 2 | `~/deploy.env` gets mode 600 before any value; no failure path of `install` prints a value | The file is opened with `O_CREAT` and mode 600, then `fchmod` 600, before the write, and renamed into place. Refusals are fixed sentences | `Install.test_the_settings_file_has_its_mode_before_any_value_is_written` (the mode is checked at `fdopen`: [0o600]), `Install.test_a_refused_install_prints_no_value`; both mutations caught. Live: "the settings file is mode 600" |
| 3 | The probe log and the stand-in carry no host name, URL or body | The probe log holds a time and a status per line. The stand-in's texts are fixed | `Records.*`, `Viewer.*` |

## Evidence

### Tests

On the tree merged with `main` (d359fb7, after `main` 19a819a, which carries AP-48's whole-file writes and PR #29):

```
python3 -m unittest infra/prod-server/test_deploy.py             Ran 84 tests in 386 s … OK
python3 infra/monitor/test_monitor.py                            Ran 73 tests … OK
python3 infra/monitor/seen_to_fail.py                            77 mutations, 0 not caught
python3 tools/board.py validate                                  board is valid: 49 tickets
```

Earlier, on fc70d9b and 83d883e (before that merge):

```
python3 -m unittest -v infra/prod-server/test_deploy.py          Ran 84 tests in 360 s … OK (fc70d9b); 83d883e: 1 failure, below
python3 services/runner/test_show.py                             Ran 116 tests … OK
python3 infra/monitor/test_monitor.py                            Ran 73 tests … OK
python3 infra/prod-server/test_readme_commands.py                OK (4)
python3 infra/prod-server/test_checks.py                         OK (24)
python3 infra/prod-server/test_show_checkout.py                  OK (24)
python3 -m unittest discover -s tools/tests -p test_show_checkout_hook.py   OK
python3 tools/board.py validate                                  board is valid: 48 tickets
python3 tools/check_private.py files                             exit 0
```

On 83d883e, one run of `test_deploy.py` beside the live suite and the mutation runs failed
`Health.test_d_the_show_reports_the_deployed_commit`: part (b) failed as well as the broken part (d). The case had the
probe's limit shortened to 1 s, and the loaded machine (load above 4 on 2 cores) answered the fixture's picture more
slowly than that. Alone it passed three times. 47b6578 gives the health cases the deploy's own 3 s limit. The deploy's
code is unchanged.

### Mutations (`seen_to_fail_deploy.py`, run detached)

Before any mutation, the runner runs every named test on an unchanged copy and requires that copy to pass. A mutated
run that goes past 240 s counts as caught: it has lost a bound, and CI's job limit would end it the same way.

On 83d883e, 105 mutations, 0 not caught (`name | result`; the first line is the unchanged copy):

```
unchanged copy: 76 tests, OK
FAILS | DoD: no ancestor check | FAILED (failures=1)
FAILS | DoD: always restarting the show | FAILED (failures=1)
FAILS | L2: an unlisted path restarts nothing | FAILED (failures=1)
FAILS | cond. 3: a page change while the page runs inside the show | FAILED (failures=1)
FAILS | cond. 1, F5: the cutover leaves the old page on the port | FAILED (failures=1)
FAILS | cond. 1: the cutover signals any process named in the pid file | FAILED (failures=1)
FAILS | L2: a rename counts on one side | FAILED (failures=1)
FAILS | L2: a change too long to read is cut and read | FAILED (failures=1)
FAILS | 04 cond. 7: no daemon-reload | FAILED (failures=1)
FAILS | DoD: an address with a name accepted | FAILED (failures=1)
FAILS | DoD: the prompt not switched off | FAILED (failures=1)
FAILS | DoD: the credential helper not emptied | FAILED (failures=1)
FAILS | DoD: auto without the comparison | FAILED (failures=1)
FAILS | DoD, L9: the failed list not read by auto | FAILED (failures=1)
FAILS | DoD: the timer at 15 minutes | FAILED (failures=1)
FAILS | L1: ls-remote without its limit | FAILED (failures=1)
FAILS | L1: an answer that is not one commit of main taken | FAILED (failures=4)
FAILS | L1: a held lock ignored | FAILED (failures=1)
FAILS | cond. 6: fetch without its limit | FAILED (failures=1)
FAILS | cond. 6: the lock's descriptor inherited | FAILED (failures=1)
FAILS | cond. 6: the unit's limit below the sum | FAILED (failures=1)
FAILS | cond. 6: git archive without its limit | FAILED (failures=1)
FAILS | 04 cond. 2: the page started by setsid from the deploy | FAILED (failures=1)
FAILS | DoD: a push in the operational space | FAILED (failures=1)
FAILS | DoD: the lab's name written in | FAILED (failures=1)
FAILS | DoD, L8: the mark and the names apart | FAILED (failures=1)
FAILS | L8: an odd spelling of the lab | FAILED (failures=4)
FAILS | L8: an odd spelling of the port | FAILED (failures=2)
FAILS | DoD, L7: only the answer 1 holds | FAILED (failures=1)
FAILS | L7: a missing monitor does not hold | FAILED (failures=1)
FAILS | DoD: the hold checked after the build | FAILED (failures=1)
FAILS | DoD, L10: a record for every held poll | FAILED (failures=1)
FAILS | the headroom rule removed | FAILED (failures=1)
FAILS | 04 cond. 6, L11: a prune without the label | FAILED (failures=1)
FAILS | L11: a prune of all images | FAILED (failures=1)
FAILS | DoD, L7: --pull on the build | FAILED (failures=1)
FAILS | L7: a rollback that builds | FAILED (failures=1)
FAILS | DoD: @CHECKOUT@ left in a unit | FAILED (failures=1)
FAILS | DoD: the timers not enabled | FAILED (failures=1)
FAILS | DoD: a second install doubles the units | FAILED (failures=1)
FAILS | 04 cond. 8: every line of the show's settings copied | FAILED (failures=1)
FAILS | cond. 12: a changed value not written again | FAILED (failures=1)
FAILS | cond. 16 (compliance 2): a refusal that prints the value | FAILED (failures=1)
FAILS | cond. 16 (compliance 2): the settings file open to others first | FAILED (failures=1)
FAILS | 04 cond. 8: the unit reads the show's settings | FAILED (failures=1)
FAILS | DoD: the stand-in answers 5xx | FAILED (failures=1)
FAILS | DoD: index.html without the updating branch | FAILED (failures=1)
FAILS | 04 cond. 3: a reload on head | FAILED (failures=1)
FAILS | 04 cond. 4: a failed update told as being updated | FAILED (failures=1)
FAILS | cond. 7, L12: a slow client kept | FAILED (failures=1)
FAILS | cond. 7, L12: an oversized request line read | FAILED (failures=1)
FAILS | cond. 7, L12: a path with .. echoed | FAILED (failures=1)
FAILS | 04 cond. 9: /deploys takes a path | FAILED (failures=1)
FAILS | DoD: no wait for the idea | FAILED (failures=1)
FAILS | DoD, L3: the dead agent waited for | FAILED (failures=1)
FAILS | DoD: away() without the update | FAILED (failures=1)
FAILS | L3: the whole notes file read | FAILED (failures=1)
FAILS | L3: a broken last line read as an open idea | FAILED (failures=1)
FAILS | L3: the wait on the wall clock | FAILED (failures=1)
FAILS | DoD, cond. 8: part a always passes | FAILED (failures=1)
FAILS | DoD: part b always passes | FAILED (failures=1)
FAILS | DoD: the story not read as JSON | FAILED (failures=1)
FAILS | L4: a closed answer taken for a picture | FAILED (failures=1)
FAILS | L4: an answer over its cap | FAILED (failures=1)
FAILS | L4: a slow answer read without a deadline | FAILED (failures=1)
FAILS | DoD: part c always passes | FAILED (failures=1)
FAILS | DoD: part c without the image's id | FAILED (failures=1)
FAILS | L4: docker without its limit | FAILED (failures=1)
FAILS | DoD: part d always passes | FAILED (failures=1)
FAILS | DoD: part d without started | FAILED (failures=1)
FAILS | 04 cond. 3: started compared for a change of documents | FAILED (failures=1)
FAILS | L4: a unit stuck starting waited for without bound | ran past 240 s (the test alone takes under 60 s)
FAILS | cond. 8: the stand-in logged as 200 | FAILED (failures=1)
FAILS | DoD: rollback to the commit before | FAILED (failures=1)
FAILS | DoD: the failed commit retried | FAILED (errors=1)
FAILS | 04 cond. 4: a third try after a failed rollback | FAILED (failures=1)
FAILS | cond. 10: no health of the running commit | FAILED (failures=1)
FAILS | cond. 10: a failing running commit taken as good | FAILED (failures=1)
FAILS | cond. 12: the settings not named | FAILED (failures=1)
FAILS | 04 cond. 5: no recovery | FAILED (failures=1)
FAILS | 04 cond. 5: the age test of 04 beside the lock | FAILED (failures=1)
FAILS | L9: the lists not capped | FAILED (failures=1)
FAILS | L9: main's failed head dropped | FAILED (failures=1)
FAILS | L9: a gone commit taken | FAILED (failures=1)
FAILS | L6: a stub's error text on the console | FAILED (failures=1)
FAILS | L6: the merge subject copied whole | FAILED (failures=1)
FAILS | L6: a refusal that prints the home path | FAILED (failures=1)
FAILS | L6: public-check given the name | FAILED (failures=1)
FAILS | L10: a record for every poll | FAILED (failures=1)
FAILS | L10: the record log not rotated | FAILED (failures=1)
FAILS | L10: more than fifty on the page | FAILED (failures=1)
FAILS | cond. 16 (compliance 1): the snapshot kept after a crash | FAILED (failures=1)
FAILS | cond. 16 (compliance 1): a leftover not removed | FAILED (failures=1)
FAILS | cond. 16 (compliance 1): the snapshot open to others | FAILED (failures=1)
FAILS | cond. 3: the page taken out of show start, no fallback | FAILED (failures=1)
FAILS | DoD (no gap): the page binds a port of its own | FAILED (errors=1)
FAILS | DoD (no gap): the stand-in binds a port of its own | FAILED (errors=1)
FAILS | DoD (no gap): the page dies at once when stopped | FAILED (failures=1)
FAILS | DoD (no gap): the stand-in dies at once when stopped | FAILED (failures=1)
FAILS | DoD (no gap): the stand-in without the page's socket | FAILED (failures=2)
FAILS | DoD (no gap): the port left out of the socket unit | FAILED (failures=1)
FAILS | DoD (no gap): the show's stop closes the port during a deploy | FAILED (failures=1)
FAILS | cond. 5: the remedy does not reach a hung page | FAILED (failures=1)
FAILS | cond. 5: the show's stop leaves the page's unit | FAILED (failures=1)
FAILS | L5: a round that burns 1.5 s | FAILED (failures=1)
105 mutations, 0 not caught
```

The first full run had 96 mutations and caught 94. The two misses are fixed:
- "L2: a rename counts on one side": the test looked at the last four restarts, which included the restart of the
  deploy before. It now counts only the restarts after the rename and checks the group.
- "04 cond. 8: every line of the show's settings copied": the mutation was harmless, because `install` writes only
  the three keys. It now also changes the line that writes them.

Cases without a mutation of their own, and why:
- **L1, a merge during a running deploy is taken by the first poll after it.** It is the same code as the held lock
  and auto's comparison. Their mutations break it, and `ByItself.test_a_merge_during_a_deploy_is_taken_by_the_first_poll_after_it`
  runs it.
- **L7, the show's own marker `results/disk-hold`.** The deploy reads it only through `monitor.py allows-build`.
  AP-40's mutation "a build that ignores the marker" covers that reading, and
  `Hold.test_the_marker_of_the_show_alone_is_a_hold` runs it.
- **L7, a hold written after the check and before the build.** This is a race with the monitor that a test cannot
  order. The build is bounded by 600 s and by the headroom rule, and the monitor raises the alarm for a critical disk
  itself.
- **Conditions 1 and 2 of 04, and condition 9 on the real manager.** Their failing halves are shown by
  `test_deploy_live.py` (step 11) and by the earlier live runs below.
- **The monitor's side of condition 5.** Its mutation is in `infra/monitor/seen_to_fail.py` ("AP-24 cond. 5: the deploy's marker not read"), caught in that file's run of 77 mutations on the merged tree.

### Live runs (`test_deploy_live.py`, test names, the real user manager and daemon)

Five runs, each from a fresh test origin cloned from the branch's committed HEAD. Each run did the same steps:
- cutover;
- install twice;
- monitor rounds;
- a show deploy;
- a page deploy;
- the monitor's remedy with and without the marker;
- a lab deploy with a real build;
- a broken commit with rollback and alarm;
- a merge taken by the timer;
- two real-manager seen-to-fail cases;
- the L11 prune;
- clean-up.

The polls ran every 50 ms; a sample failed when nothing answered within 3 s.

| Run, code | Show-restart switches | Page restart | Cutover (first show deploy) | Rollback | Timer step | Result |
|---|---|---|---|---|---|---|
| 1, 3808dd2 (units only) | 4 failed in a row | 3 failed in a row | 4 failed in a row | 2 in a row, at 0.2 s polls | failed: the test's merge sat on top of the broken commit, so the rollback was correct; fixed in the test | 3 checks failed |
| 2, 493191a (+ socket) | 0 | 1 | 49 failed in a row | 0 | 14 s after the merge | 1 check failed |
| 3, d72df17 (+ graceful stop) | 0 | 0 | 63 failed in a row (checked from run 4 on) | 0 | 66 s after the merge | all passed |
| 4, fc70d9b (+ the deploy stops the old page) | 0 | 0 | 4 failed in a row | 0 | 56 s after the merge | 1 check failed (the cutover) |
| 5, 83d883e (+ a stopping server frees its own port at once) | 0 | 0 | 0 | 0 | 253 s after the merge | all passed |

Runs 1 to 4 are the failing half of the no-gap check on the real manager, and run 5 is the passing half. In run 4
the old page, which already had the graceful stop, kept its own listening socket through its settle time, so requests
queued on a socket that was about to close. 83d883e closes a server's own listening socket as soon as it stops taking
requests (a handed-over one stays open in the service manager). The deploy now goes on as soon as the old page's port
refuses. A first attempt at run 5 ended in its first step: its scratch origin is cloned from this checkout, whose local
`main` was no longer an ancestor of the branch, so the first push into that origin was refused. 8a4040b makes that push
replace `main` in the scratch origin only. That attempt also cleaned up to 0 leftovers. Every run ended
with `leftovers: 0 unit files, 0 loaded units, 0 containers, 0 images of the test lab, 0 labelled images, 0 files in
the folder: 0 in all`. Every run ended with `the live show's unit and lab are unchanged` and `no call named the public
lab`.

The output of run 5 (the timer list's columns shortened; the home folder written as `~`):

```
live before: unit ActiveState=active SubState=exited ActiveEnterTimestampMonotonic=6807568732201; lab c0ab9ce783d8 2026-12-16T08:50:04.310010702Z true
disk before the start: allows-build exit 0, free 4.90 GB, lab image 0.912 GB, needed 4.37 GB, margin 0.53 GB
## 1. A local test origin from this checkout's HEAD, a test clone marked `test`, test settings
PASS the test clone is clean and marked test
## 2. Condition 3: the show's unit of the new code alone, no page unit installed: the page answers
PASS no page unit is installed
PASS the test show started from the new code: active
PASS the page answers, started by `show start` itself: 200 page
## 3. `deploy install` with test names, on the real manager; a second run changes nothing
PASS before: no test timer: 0 timers listed.
the deploy's settings are written: 3 of 3 values, mode 600
units installed: agent-percent-t24-show.service agent-percent-t24-page.socket agent-percent-t24-page.service agent-percent-t24-updating.service agent-percent-t24-deploy.service agent-percent-t24-deploy.timer agent-percent-t24-monitor.service agent-percent-t24-monitor.timer
timers enabled; Linger=yes
the deploy's settings are unchanged
units unchanged
timers enabled; Linger=yes
PASS install worked twice
PASS the second install changed nothing
2 timers listed. ... 2 timers listed.
PASS both test timers are listed
PASS the settings file is mode 600
PASS the user lingers: Linger=yes
PASS no push topic under the monitor's own home
## 4. The test monitor runs by its timer
PASS the test monitor's timer wrote a reading
## 5. The cutover: the first change of the runner moves the page out of the show into its own unit and socket; the stand-in answers from the old page's stop until the new page is back (condition 1)
show: unit exit 0, 7.0 s; samples at 0.05 s: 163, kinds ['page', 'updating'], longest run without an answer 0; at 1 s: 3 seconds down in 1 outages, 10 samples
record: {"after": "ff048aea2baa88449d1e35a34a4ea55337061941", "before": "43398111eedc6bcd090eb1560e0b91ff33e9dbca", "checks": {"downtime_seconds": 3, "public_check": 0, "results_check": "ok"}, "ended": "2026-12-16T13:53:25Z", "free_mb": 4895, "group": "show", "health": {"a": "pass", "b": "pass", "c": "pass", "d": "pass"}, "idea": "none", "image_mb": 912, "restarted": ["page", "show"], "result": "deployed", "rollback": null, "started": "2026-12-16T13:53:18Z", "target": "ff048aea2baa88449d1e35a34a4ea55337061941", "ticket": "AP-24", "updating_seconds": 3}
PASS deployed
PASS the stand-in answered during the restart
PASS at most one failed sample in a row at each switch
PASS the page now runs in its own unit, on the held port
PASS all four health parts passed: {'a': 'pass', 'b': 'pass', 'c': 'pass', 'd': 'pass'}
## 6. A change of the page alone: the page restarts through its unit and outlives the deploy (04 cond. 2)
page: unit exit 0, 1.2 s; samples at 0.05 s: 70, kinds ['page'], longest run without an answer 0; at 1 s: 0 seconds down in 0 outages, 5 samples
record: {"after": "ff9820a4dfd9993aee697d6456b960059761dd72", "before": "ff048aea2baa88449d1e35a34a4ea55337061941", "checks": {"downtime_seconds": 0, "public_check": 0, "results_check": "ok"}, "ended": "2026-12-16T13:53:29Z", "free_mb": 4895, "group": "page", "health": {"a": "pass", "b": "pass", "c": "skip", "d": "pass"}, "idea": null, "image_mb": 912, "restarted": ["page"], "result": "deployed", "rollback": null, "started": "2026-12-16T13:53:28Z", "target": "ff9820a4dfd9993aee697d6456b960059761dd72", "ticket": "AP-24", "updating_seconds": 0}
PASS deployed as a page change
PASS no failed sample at the page's restart
PASS the page answers after the deploy ended: 200 page
PASS /version names the deployed commit as head and started
PASS no process is left in the deploy unit's cgroup: 0 left
PASS the page's process is in the page's own unit
PASS the deploy's unit is not active
## 7. Condition 5: with the marker the monitor restarts nothing; without it, its restart of the show brings a hung page back
PASS with the marker: no restart in three rounds
PASS without it: the monitor restarted the show and the page came back
PASS the hung page was replaced
monitor's alarms.log: 2026-12-16T13:58:04Z {"alarm": "page", "event": "opened", "level": "critical", "value": 0, "threshold": 2, "action": "the show was restarted once at 13:58 UTC"}
## 8. A change of the lab: a real build with the labels, health part (c) on the real daemon, the prune
disk before the lab's build: allows-build exit 0, free 4.89 GB, lab image 0.912 GB, needed 4.37 GB, margin 0.52 GB
lab: unit exit 0, 8.3 s; samples at 0.05 s: 182, kinds ['page', 'updating'], longest run without an answer 0; at 1 s: 3 seconds down in 1 outages, 11 samples
record: {"after": "0b386031e8f26813c5773ef6a924ddfaedaf712e", "before": "ff9820a4dfd9993aee697d6456b960059761dd72", "checks": {"downtime_seconds": 3, "public_check": 0, "results_check": "ok"}, "ended": "2026-12-16T13:58:22Z", "free_mb": 4891, "group": "show", "health": {"a": "pass", "b": "pass", "c": "pass", "d": "pass"}, "idea": "none", "image_mb": 912, "restarted": ["page", "show"], "result": "deployed", "rollback": null, "started": "2026-12-16T13:58:14Z", "target": "0b386031e8f26813c5773ef6a924ddfaedaf712e", "ticket": "AP-24", "updating_seconds": 3}
PASS deployed with a build
PASS condition 1: the stand-in answered from the stop until the page was back
PASS at most one failed sample in a row at each switch of a show restart
PASS the image carries the project's label and the deployed tree
PASS the lab's container runs that image
PASS the image before is kept as :previous
## 9. A deliberately broken commit: health (d) fails, the deploy rolls back to the last good commit
broken: unit exit 1, 117.7 s; samples at 0.05 s: 2119, kinds ['page'], longest run without an answer 0; at 1 s: 0 seconds down in 0 outages, 120 samples
record: {"after": "0b386031e8f26813c5773ef6a924ddfaedaf712e", "before": "0b386031e8f26813c5773ef6a924ddfaedaf712e", "checks": {"downtime_seconds": 0, "public_check": null, "results_check": null}, "ended": "2026-12-16T14:00:23Z", "free_mb": 4891, "group": "page", "health": {"a": "pass", "b": "pass", "c": "skip", "d": "fail"}, "idea": null, "image_mb": 912, "restarted": ["page"], "result": "rolled-back", "rollback": {"health": {"a": "pass", "b": "pass", "c": "skip", "d": "pass"}, "to": "0b386031e8f26813c5773ef6a924ddfaedaf712e"}, "started": "2026-12-16T13:58:26Z", "target": "529344f4063eff794c0756701729d0f7145adef9", "ticket": "AP-99", "updating_seconds": 0}
PASS no failed sample through the broken page and the rollback
PASS rolled back to the last good commit
PASS part d failed, the rollback passed
brief: Deploy: 1 open alarm(s). | - warning: the deploy of 529344f (AP-99) failed its health check and was rolled back to 0b38603; it is not tried again by itself, a newer merge deploys normally (reopen the ticket).
PASS the alarm names the ticket
## 10. A merge is deployed by the timer within ten minutes, without a person
the merge at 14:00:51 UTC, the deploy began 253 s later; record: {"after": "5afa29a86bdf328e7016883f58d7fcdd50212fd2", "before": "0b386031e8f26813c5773ef6a924ddfaedaf712e", "checks": {"downtime_seconds": null, "public_check": 0, "results_check": null}, "ended": "2026-12-16T14:05:05Z", "free_mb": 4889, "group": "nothing", "health": {"a": "pass", "b": "pass", "c": "skip", "d": "pass"}, "idea": null, "image_mb": 912, "restarted": [], "result": "deployed", "rollback": null, "started": "2026-12-16T14:05:04Z", "target": "5afa29a86bdf328e7016883f58d7fcdd50212fd2", "ticket": "AP-24", "updating_seconds": null}
PASS deployed within ten minutes of the merge
## 11. Seen to fail on the real manager: what 04's conditions 1 and 2 guard against
PASS plan 02's form: a stand-in started from the show's ExecStop is killed with the show's unit
PASS a process that a oneshot unit started with setsid does not outlive it
## 12. L11 on the real daemon: a labelled and an unlabelled dangling test image; only the labelled one goes
disk before two tiny test images: allows-build exit 0, free 4.89 GB, lab image 0.912 GB, needed 4.37 GB, margin 0.52 GB
PASS the labelled dangling image is gone
PASS the unlabelled one stays
PASS no other dangling image went: 2 before, 1 after
## 13. Everything removed; the leftovers counted
leftovers: 0 unit files, 0 loaded units, 0 containers, 0 images of the test lab, 0 labelled images, 0 files in the folder: 0 in all
PASS no leftover
live after: unit ActiveState=active SubState=exited ActiveEnterTimestampMonotonic=6807568732201; lab c0ab9ce783d8 2026-12-16T08:50:04.310010702Z true
PASS the live show's unit and lab are unchanged
PASS no call named the public lab
all passed
```

### Disk

| When | Free on the home filesystem | Lab image | Needed by the headroom rule (3 GB + 1.5 × image) | Margin |
|---|---|---|---|---|
| start of the build (read only) | 4.7 GB (87 % used) | 912 MB | 4.37 GB | 0.33 GB |
| before the live runs' builds | 4.97 to 5.04 GB | 912 MB | 4.37 GB | 0.60 to 0.67 GB |
| run 5 (the last) | 4.89 to 4.90 GB | 912 MB | 4.37 GB | 0.52 to 0.53 GB |

The margin stays under 1 GB, so **the first live deploy that changes the lab may well be held**. The rule needs more
than 4.37 GB free, and the free space moves by several hundred MB in a day. A hold writes one record and an alarm, and
the next poll tries again; nothing is skipped. The test builds reused the build cache (only the lab's last layer
changed), so they added almost nothing. The test images were removed, and `docker image prune` ran only with the
project's label. No dangling image with that label existed before the runs: `docker image ls --filter dangling=true
--filter label=agent-percent.project=1` listed 0.

### Lines added on top of AP-22

`git diff --numstat origin/main HEAD` (origin/main = 19a819a, HEAD = the merge d359fb7):

| File | Added | Removed | What |
|---|---|---|---|
| `services/runner/show` | 32 | 2 | `page_unit`; `start_page` restarts the unit; `stop` stops the unit, and its socket outside a deploy; `news` takes `update`; the build's labels; `status` names the page's unit |
| `services/web/live/serve.py` | 59 | 2 | `head()` and `STARTED`; `/version`; `/deploys`; the header; the handed-over socket; the graceful stop |

The changes to `show` and `serve.py` are additions; nothing of AP-22's behaviour is changed outside a unit. Without
the page's unit and without `LISTEN_FDS`, both run as before. AP-22's 116 tests in `test_show.py` are unchanged and
green.

### The monitor's change (AP-40's file) and its reason

Condition 5 allows either way and asks for a reason when AP-40's files change. With the stand-in answering 200, the
monitor would not see an update as a dead page. But during a show restart the stand-in may not be up yet, and after
a failed rollback the stand-in is all there is. A monitor restart at that moment would fight the deploy. So
`judge_page` returns no verdict while `results/updating` exists (2 lines), with a test and a mutation in AP-40's own
files. A marker left behind by a dead deploy is finished by the next deploy run (04 condition 5), so the monitor is
blind for at most five minutes plus that run.

## Decisions and open points

- **Health part (c) is checked only for the show group.** A page-only or document change does not touch the lab, so
  the lab's image cannot have changed.
- **Not proven here, carried by AP-46.** Each item needs the live show, the show's own checkout or an hour on the
  server:
  - F1: the monitor's hour on the server. Here only the budget test of L5 ran: a full 48 h history thinned in 0.055 s
    and an hour at 0.0040 % of a core; a costly round with 200 checkouts and 5000 scratch entries took 0.127 s.
  - F2: the monitor installed as a timer that survives a restart. Here: `deploy install` installs it under test
    names; Linger=yes.
  - F3: AP-43's checks against the live show.
  - F4: the live cutover with a 1 s poll.
  - F5: the first live restart by the deploy.
  - F6: five live merges, each deployed within ten minutes. Here: one test merge per run, deployed by the timer 14 to 253 s
    after the merge.
  - F7: `git config --get-regexp credential` on the show's checkout, and the live page-only deploy's cgroup. A note
    for F7: on this machine the user's global git configuration has a credential helper, so the check must read the
    checkout's own settings with the global ones off, as the deploy does (`git_env`). The deploy itself never uses
    the global ones.
  - F8: the monitor measured again with a deploy in the hour.
- **`show-checkout` cannot run under test names.** It hard-codes the live unit and lab, so condition 3 is proven by
  its step (live step 2), not by the script.

## Workflow observations

- Three of the plan's steps looked right on the stubbed manager and failed on the real one: the hand-over gap, the
  request cut by a stop, and the cutover gap. The plan's 50 ms poll on test units found all three, and the stubs
  could not. A plan that names a timing check on the real manager should run it before the build record, not after.
- A mutation that changes nothing observable passes, and it looks exactly like a weak test. The runner now first
  runs the named tests on an unchanged copy, and each mutation has a time limit, so a hang is told apart from a
  pass.

## Round 2

After the checks of round 1 on f811f37 (`12-compliance.md` clear, `13-review.md` merge, `14-test.md` fail). The code
commit is 7e1d38c, and f4af3d9 is a test fix (below).

### The kind of fault

Files the deploy reads back were trusted to decode and to have the shape it had written. Row 43 of `14-test.md` found
one member: bytes that are not UTF-8 in the `good` or `failed` list made every later `deploy` and `deploy auto` end with
"the deploy failed (UnicodeDecodeError)", for ever, with no alarm. `State.commits` caught only `OSError`. A crash, a full
disk or a person can damage any file of the state folder, and a person can damage any file the deploy reads from the
show or the unit folder.

### Why it was possible

- The deploy writes these files itself, through `write()` (a temporary file and a rename), so the code assumed what it
  read back was what it had written.
- The catch lists named the errors seen while writing the code (`OSError`, sometimes `ValueError`), not what reading
  and decoding can raise. `UnicodeDecodeError` is a `ValueError`, so the readers that caught `ValueError` held by luck.
  None of them caught the `RecursionError` of a deeply nested JSON file, and none checked the shape of what it parsed.
- The tests damaged these files only with text (row 41's cases), never with bytes, depth or the wrong shape.
- AP-40's round 2 fixed the same kind in the monitor's own files. The lesson stayed in that program and was not
  carried to the next one that reads state back.

### Every reader, and what each does now

The rule: a file that may be damaged is read as bytes, and anything that cannot be read or has the wrong shape counts
as missing. The two exceptions are a commit list, which is repaired with an alarm, and a file the deploy owns and
writes again. A crash is never the answer.

| Reader | File | Before | Now | Test (in `test_deploy.py`, class `Damaged`) |
|---|---|---|---|---|
| `State.commits` | state `good`, `failed` | non-UTF-8 bytes: crash, every run, no alarm | read as bytes; what is not a commit (bad bytes, a commit cut short) is dropped; the list is written again clean, and a `state-damaged` alarm shows in the brief and is kept through the deploy that found it. A failed commit stays failed when its line is readable | `test_damaged_commit_lists_neither_stop_the_deploy_nor_bring_a_failed_commit_back` |
| `State.read` | state `alarms.json`, `recent.json`, `held.json` | bytes held (`ValueError`); 100 000 nested brackets: `RecursionError`, crash; wrong shape (`held.json` a list): `AttributeError` at `.get`, crash | any bytes, any depth; a value of another shape than the default is the default | `test_damaged_or_misshapen_json_files_of_the_state_are_taken_as_empty` |
| `install_units` | installed unit files | crash (`read_text`) | compared as bytes; a damaged one is written again | `test_a_damaged_installed_unit_or_settings_file_is_written_again` |
| `install_units_needed` | installed unit files | crash | compared as bytes; a damaged one counts as needing an install | same test |
| `install` | `~/deploy.env` | crash | compared as bytes; a damaged one is written again (mode 600 first, as before) | same test |
| `agent_alive` | `results/agent.pid` | crash (`read_text`, only `OSError` caught) | read as bytes; anything else than a number is "no agent" | `test_damaged_files_of_the_show_are_read_as_nothing` |
| `read_marker` | `results/updating` | held (`ValueError`); a wrong shape was already `{}` | read as bytes; `RecursionError` caught too | same test |
| `retire_old_page` | `results/page.pid` | held (`ValueError`) | read as bytes | same test |
| `idea_open` | `results/ideas.jsonl` | held (bytes, last 64 KB) | unchanged | same test |
| `critical_free_gb` | `infra/monitor/thresholds.toml` | held (`ValueError`, defaults to 3) | unchanged | same test |
| `settings_from` | `~/show.env` | held (`errors="replace"`, then the strict forms of every name) | unchanged | `Install.*`, `Names.*` (round 1) |
| `updating.failed` (stand-in) | `results/updating` | held | `RecursionError` caught too | same test as `read_marker` |

Files the deploy writes but never reads back: `deploys.jsonl` (appended, rotated by size), `last-poll`, `probe.log` (read
by AP-43's `downtime`, its own reader) and `lock` (`flock` only). The page's `head()` in `serve.py` already caught
`UnicodeDecodeError`.

**Seen to fail on the code before round 2.** The four `Damaged` tests and the head test below were run in a copy of the
tree, with `deploy` and `updating.py` as they were at f811f37:

```
ERROR: test_damaged_files_of_the_show_are_read_as_nothing                 UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff
ERROR: test_damaged_or_misshapen_json_files_of_the_state_are_taken_as_empty RecursionError: Stack overflow … while decoding a JSON array
FAIL: test_a_damaged_installed_unit_or_settings_file_is_written_again       AssertionError: 1 != 0 : the deploy failed (UnicodeDecodeError)
FAIL: test_damaged_commit_lists_neither_stop_the_deploy_nor_bring_a_failed_commit_back  AssertionError: 1 != 0 : the deploy failed (UnicodeDecodeError)
FAIL: test_a_head_over_its_cap_is_refused_however_it_arrives               AssertionError: False is not true : a 9 KB head sent at once
Ran 5 tests … FAILED (failures=3, errors=2)
```

They all pass on 7e1d38c. In `seen_to_fail_deploy.py` there are 11 round-2 mutations: one per fixed reader, two for the alarm
(raised, and kept) and one for the head cap. All are caught (output below).

Not mutated: the `RecursionError` catch of the marker, in the deploy and in the stand-in. Both read at most 4 KB of the
marker, which the decoder takes without running out of stack, so removing the catch changes nothing a test can see. The
catch stays as a defence. The state's JSON files are read up to 1 MB, where the catch does fire, and that has its own
mutation.

### Row 44: the stand-in's 8 KB head cap

**Decision: it is the same kind, and it is fixed.** L12 promises 5 s and 8 KB for a request's head. The cap was
checked before each piece was read but not once the blank line had come. So a head that arrived whole, or whose last
piece carried it past 8 KB, was answered: the tester's 9000 bytes got 200. That is an input taken as it came instead of
being bounded where it ends, the input side of the same trust. It was harmless, since nothing is echoed, but the plan's
cap is meant to hold, so it now does. The head, up to its blank line, must be at most 8 KB, or the answer is 400.

Test: `Viewer.test_a_head_over_its_cap_is_refused_however_it_arrives` (9 KB at once gets 400, and 8 KB gets 200).
Mutation: "round 2, L12: the head's cap checked only before its last piece", caught.

### Row 49: `deploy install` on the real user manager, twice

The tester did not run it, rightly, because it touches the manager that holds the live show. The build's five live
runs did run it there (`test_deploy_live.py`, step 3), under test names only:
- `AGENT_PERCENT_UNITS=agent-percent-t24` and the test lab name, port 8124;
- its own `SHOW_ENV`, `DEPLOY_ENV`, deploy state, monitor state and monitor home;
- a clone marked `test`.

What each run showed on the real manager:
- `list-timers` showed no test timer before;
- `deploy install` wrote the settings (3 of 3 values, mode 600) and the eight test units, then ran `daemon-reload` and
  `enable --now` for both timers;
- a second `deploy install` printed "the deploy's settings are unchanged" and "units unchanged";
- `list-timers` then showed both test timers;
- `Linger=yes`;
- no push topic under the monitor's own home;
- the test monitor's timer wrote a reading;
- the test deploy's timer took a merge by itself (14 to 253 s after it);
- clean-up removed every test unit, timer and file (0 leftovers);
- the live show's unit and lab were the same before and after.

Two things were never done there: an install with the live names, and an install into the live checkout. Those are
AP-46's F4 (`show-checkout` to AP-24's merge, then `deploy install`, then `list-timers`, with a 1 s poll throughout) and
F2 (the monitor's timer surviving a restart of the server).

The failing half of the second-install case comes from the stubbed manager: the mutation "DoD: a second install doubles
the units" is caught by `Install.test_install_writes_the_settings_and_the_units_and_enables_the_timers_once`.

### Results of round 2 (on 7e1d38c)

```
python3 -m unittest infra/prod-server/test_deploy.py       Ran 89 tests in 348 s … OK
python3 infra/monitor/test_monitor.py                      Ran 73 tests … OK
python3 infra/prod-server/seen_to_fail_deploy.py           unchanged copy: 81 tests, OK; 115 mutations, 1 not caught
```

The one mutation not caught was "L4: a slow answer read without a deadline". It came from round 1's last test fix
(47b6578), not from round 2. The health cases now run with the deploy's real 3 s probe, so the fixture's 10 s trickle
fitted inside the cases' time bound (2 + 3 × 3 + 2 s). With its total deadline removed, the probe still failed the
answer (spaces are not JSON), just within the bound. f4af3d9 makes the trickle last 20 s. On f4af3d9:

```
python3 -m unittest test_deploy.Health test_deploy.Damaged             OK
seen_to_fail_deploy.py "a slow answer read without a deadline"          FAILS (caught); 1 mutations, 0 not caught
```

So on f4af3d9 all 115 mutations are seen to fail: 114 in the full run on 7e1d38c, and the remaining one rerun on
f4af3d9 after the fixture fix. No other mutation uses that fixture.

Round-2 mutations:

```
FAILS | round 2: a commit list read as UTF-8 text | FAILED (failures=1)
FAILS | round 2: a damaged commit list repaired without an alarm | FAILED (failures=1)
FAILS | round 2: the damage alarm cleared by the deploy that found it | FAILED (failures=1)
FAILS | round 2: a state JSON file of the wrong shape taken as it is | FAILED (failures=1)
FAILS | round 2: a deeply nested state JSON file | FAILED (errors=1)
FAILS | round 2: an installed unit file read as text | FAILED (failures=1)
FAILS | round 2: an installed unit file read as text when deciding to install | FAILED (errors=1)
FAILS | round 2: the deploy's settings file read as text | FAILED (failures=1)
FAILS | round 2: the agent's pid file read as text (the code before round 2) | FAILED (errors=1)
FAILS | round 2, L12: the head's cap checked only before its last piece | FAILED (failures=1)
no mutation of its own | round 2: a deeply nested marker (the deploy's and the stand-in's reading) | 
```

## Round 3

After the checks of round 2 on bdde87c (`15-compliance.md` clear, `16-review.md` change, `17-test.md` fail). The code
commit is d84edd3; 0536ac6 only adds a line to the list of what is not mutated, and a later commit fixes one test (below).

### The kind of fault, and its members

Row 17 of `17-test.md`: a state file that is a folder (`good`, `failed`, `alarms.json`) made every deploy end with "the
deploy failed (IsADirectoryError)". Round 2 had made every reader survive any *bytes*; it had not asked what happens when
the path is not a regular file at all. The kind is "a path the deploy reads or writes is taken to be a regular file".
Three shapes were tried for every path in round 2's table and for every path the deploy writes: a folder, a named pipe
and a link to nowhere. Before this round:

- a folder: crash (`IsADirectoryError`) wherever the deploy writes the path (`write()` renames over it, the record log
  is appended to, the lock is opened, the marker is unlinked), on every run;
- a pipe: any reader that opens it waits for a writer for ever (the state's lists and JSON files, the pid files,
  `ideas.jsonl`, `thresholds.toml`, the show's settings, the stand-in's marker), and so would the record log, the lock
  and the probe's log when opened to write;
- a link to nowhere: the record log, the lock and the deploy's settings file would be created at the link's target, a
  write through a link.

### What the code does now

- `open_regular` opens without blocking and returns a file only when `fstat` says regular; `read_bytes` uses it. Every
  reader in round 2's table goes through it (`State.commits`, `State.read`, the installed units, `deploy.env`,
  `agent.pid`, `page.pid`, `ideas.jsonl`, `updating`, `thresholds.toml`, `show.env`), so anything else reads as missing.
- `set_aside` moves a path that should be a regular file but is not to `<name>.damaged`: never emptied, never written
  through. `write()` calls it for the target and its temporary file; in the state folder `State.mend` calls it and raises
  the `state-damaged` alarm (its words now cover a file of another shape). The record log, its rotated copies, the
  lock, `last-poll`, `held.json`, `probe.log` and the marker's removal all go through it.
- The lock, the record log and the deploy's settings file are opened with `O_NOFOLLOW`.
- A marker of another shape is read as "an earlier deploy stopped half-way" (as a damaged marker was in round 2): the
  deploy finishes it and the next poll deploys the new commit.
- The stand-in's `failed()` in `updating.py` opens its marker the same way, so a pipe cannot stop it answering.
- `serve.py` already read `deploys.json` only when `is_file()`; the monitor only tests the marker's existence.

### Tests and their failure first

Class `Shapes` in `test_deploy.py`, three tests, each shape tried in turn, each call run in a thread that fails the test
(and lets the pipe go) if it waits more than 60 s:

- `test_a_state_file_of_another_shape_neither_stops_nor_hangs_the_deploy`: `good`, `failed`, `alarms.json`,
  `recent.json`, `held.json`, `deploys.jsonl`, `last-poll`, `lock`, `probe.log`, each as a folder, a pipe and a link to
  nowhere (27 deploys of a page change): exit 0, the new commit deployed, nothing written through the link, the path a
  regular file or gone afterwards, a folder's contents kept in `<name>.damaged`, the brief names the damage.
- `test_files_of_the_show_of_another_shape_are_read_as_nothing_and_never_waited_on`: `agent.pid`, `page.pid`,
  `ideas.jsonl`, `updating` in each shape; the readers return nothing at once, the stand-in reads "being updated", the
  deploy recovers and then deploys; `thresholds.toml` in each shape gives the default 3 GB.
- `test_an_installed_unit_or_settings_file_of_another_shape_is_set_aside_and_written_again`: a unit file and
  `deploy.env` in each shape: install is needed, install writes them again (mode 600), a second install changes
  nothing; `show.env` as a pipe is refused as missing, without waiting.

Run on the code of bdde87c (the tests added, the code not yet changed):

```
FAIL: test_a_state_file_of_another_shape_neither_stops_nor_hangs_the_deploy
AssertionError: 1 != 0 : ('folder', 'good', 'the deploy failed (IsADirectoryError)\n')
FAIL: test_an_installed_unit_or_settings_file_of_another_shape_is_set_aside_and_written_again
AssertionError: 1 != 0 : ('folder', 'the deploy failed (IsADirectoryError)\n')
FAIL: test_files_of_the_show_of_another_shape_are_read_as_nothing_and_never_waited_on
AssertionError: 1 != 0 : ('folder', 'an earlier deploy stopped half-way: finishing it\nthe deploy failed (IsADirectoryError)\n')
Ran 3 tests in 3.953s
FAILED (failures=3)
```

They pass on d84edd3. One older test had to change: `Install.test_the_settings_file_has_its_mode_before_any_value_is_written`
watched every `os.fdopen`, and the show's settings are now read through one too; it now counts only descriptors opened
for writing.

`seen_to_fail_deploy.py` has 14 round-3 mutations (the pipe opened blocking, in the deploy and in the stand-in; nothing
set aside; a folder emptied instead of set aside; no alarm; the lock, the record log, the probe's log, a write, the
settings file and the marker's removal each done on what stands there; the show's settings and the thresholds read as
they stand; a marker that is a link to nowhere taken as no marker). Four round-2 strings were brought up to date with the
changed lines. Not mutated: the regular-file check itself, since a folder already fails to read and a pipe opened
without blocking reads as empty; it stays for a device (a link to `/dev/zero` would be read without end), which a test
cannot offer safely.

### Run 6 of the live suite, on d84edd3

`AGENT_PERCENT_LIVE=t24 python3 -u infra/prod-server/test_deploy_live.py <empty folder>`, started detached with HEAD at
d84edd3 (the suite clones HEAD), test names only. The commits after it (0536ac6 and this record) change neither the
deploy, the units, the show nor the page: `git diff d84edd3 HEAD --stat` names only `seen_to_fail_deploy.py`,
`test_deploy.py` and this file. Result: **all passed**, no `FAIL` line. `deploy install` ran twice on the real user manager, and the second run
changed nothing ("the deploy's settings are unchanged", "units unchanged"); both test timers were listed; 0 leftovers;
the live show's unit (ActiveEnterTimestampMonotonic=6807568732201) and the live lab's container (c0ab9ce783d8, started
2026-12-16T08:50:04Z) were the same before and after. Read again on 2026-12-17 after the session's interruption: the same
values, the show active, 0 test units, unit files, containers or images.

The output, with the home folder as `~` and the lines of the timer list's table left out (they carry only times):

```
live before: unit ActiveState=active SubState=exited ActiveEnterTimestampMonotonic=6807568732201; lab c0ab9ce783d8 2026-12-16T08:50:04.310010702Z true
disk before the start: allows-build exit 0, free 4.84 GB, lab image 0.912 GB, needed 4.37 GB, margin 0.47 GB
## 1. A local test origin from this checkout's HEAD, a test clone marked `test`, test settings
PASS the test clone is clean and marked test
## 2. Condition 3: the show's unit of the new code alone, no page unit installed: the page answers
PASS no page unit is installed
PASS the test show started from the new code: active
PASS the page answers, started by `show start` itself: 200 page
## 3. `deploy install` with test names, on the real manager; a second run changes nothing
PASS before: no test timer: 0 timers listed.
the deploy's settings are written: 3 of 3 values, mode 600
units installed: agent-percent-t24-show.service agent-percent-t24-page.socket agent-percent-t24-page.service agent-percent-t24-updating.service agent-percent-t24-deploy.service agent-percent-t24-deploy.timer agent-percent-t24-monitor.service agent-percent-t24-monitor.timer
timers enabled; Linger=yes

the deploy's settings are unchanged
units unchanged
timers enabled; Linger=yes

PASS install worked twice
PASS the second install changed nothing
PASS both test timers are listed
PASS the settings file is mode 600
PASS the user lingers: Linger=yes
PASS no push topic under the monitor's own home
## 4. The test monitor runs by its timer
PASS the test monitor's timer wrote a reading
## 5. The cutover: the first change of the runner moves the page out of the show into its own unit and socket; the stand-in answers from the old page's stop until the new page is back (condition 1)
show: unit exit 0, 5.3 s; samples at 0.05 s: 153, kinds ['none', 'page', 'updating'], longest run without an answer 1; at 1 s: 3 seconds down in 1 outages, 9 samples
record: {"after": "3f77bd07e378a3c0df37fcd2f78498d4316a9b65", "before": "dc4dcc952ae7cc620b28b6998011726f7b0d5d95", "checks": {"downtime_seconds": 2, "public_check": 0, "results_check": "ok"}, "ended": "2026-12-16T16:22:59Z", "free_mb": 4842, "group": "show", "health": {"a": "pass", "b": "pass", "c": "pass", "d": "pass"}, "idea": "none", "image_mb": 912, "restarted": ["page", "show"], "result": "deployed", "rollback": null, "started": "2026-12-16T16:22:54Z", "target": "3f77bd07e378a3c0df37fcd2f78498d4316a9b65", "ticket": "AP-24", "updating_seconds": 2}
PASS deployed
PASS the stand-in answered during the restart
PASS at most one failed sample in a row at each switch: 1
PASS the page now runs in its own unit, on the held port
PASS all four health parts passed: {'a': 'pass', 'b': 'pass', 'c': 'pass', 'd': 'pass'}
## 6. A change of the page alone: the page restarts through its unit and outlives the deploy (04 cond. 2)
page: unit exit 0, 1.3 s; samples at 0.05 s: 74, kinds ['page'], longest run without an answer 0; at 1 s: 0 seconds down in 0 outages, 5 samples
record: {"after": "81bc56b3a965453c590f489962b7524da6df06f9", "before": "3f77bd07e378a3c0df37fcd2f78498d4316a9b65", "checks": {"downtime_seconds": 0, "public_check": 0, "results_check": "ok"}, "ended": "2026-12-16T16:23:03Z", "free_mb": 4842, "group": "page", "health": {"a": "pass", "b": "pass", "c": "skip", "d": "pass"}, "idea": null, "image_mb": 912, "restarted": ["page"], "result": "deployed", "rollback": null, "started": "2026-12-16T16:23:02Z", "target": "81bc56b3a965453c590f489962b7524da6df06f9", "ticket": "AP-24", "updating_seconds": 0}
PASS deployed as a page change
PASS no failed sample at the page's restart
PASS the page answers after the deploy ended: 200 page
PASS /version names the deployed commit as head and started
PASS no process is left in the deploy unit's cgroup: 0 left
PASS the page's process is in the page's own unit
PASS the deploy's unit is not active
## 7. Condition 5: with the marker the monitor restarts nothing; without it, its restart of the show brings a hung page back
PASS with the marker: no restart in three rounds
PASS without it: the monitor restarted the show and the page came back
PASS the hung page was replaced
monitor's alarms.log: 2026-12-16T16:28:04Z {"alarm": "page", "event": "opened", "level": "critical", "value": 0, "threshold": 2, "action": "the show was restarted once at 16:28 UTC"}
## 8. A change of the lab: a real build with the labels, health part (c) on the real daemon, the prune
disk before the lab's build: allows-build exit 0, free 4.84 GB, lab image 0.912 GB, needed 4.37 GB, margin 0.47 GB
lab: unit exit 0, 6.8 s; samples at 0.05 s: 171, kinds ['page', 'updating'], longest run without an answer 0; at 1 s: 2 seconds down in 1 outages, 10 samples
record: {"after": "e37f5d65b7e2dda638f266c7f71a452dd391b39f", "before": "81bc56b3a965453c590f489962b7524da6df06f9", "checks": {"downtime_seconds": 2, "public_check": 0, "results_check": "ok"}, "ended": "2026-12-16T16:28:20Z", "free_mb": 4842, "group": "show", "health": {"a": "pass", "b": "pass", "c": "pass", "d": "pass"}, "idea": "none", "image_mb": 912, "restarted": ["page", "show"], "result": "deployed", "rollback": null, "started": "2026-12-16T16:28:13Z", "target": "e37f5d65b7e2dda638f266c7f71a452dd391b39f", "ticket": "AP-24", "updating_seconds": 2}
PASS deployed with a build
PASS condition 1: the stand-in answered from the stop until the page was back
PASS at most one failed sample in a row at each switch of a show restart
PASS the image carries the project's label and the deployed tree
PASS the lab's container runs that image
PASS the image before is kept as :previous
## 9. A deliberately broken commit: health (d) fails, the deploy rolls back to the last good commit
broken: unit exit 1, 116.9 s; samples at 0.05 s: 2261, kinds ['page'], longest run without an answer 0; at 1 s: 0 seconds down in 0 outages, 120 samples
record: {"after": "e37f5d65b7e2dda638f266c7f71a452dd391b39f", "before": "e37f5d65b7e2dda638f266c7f71a452dd391b39f", "checks": {"downtime_seconds": 0, "public_check": null, "results_check": null}, "ended": "2026-12-16T16:30:20Z", "free_mb": 4842, "group": "page", "health": {"a": "pass", "b": "pass", "c": "skip", "d": "fail"}, "idea": null, "image_mb": 912, "restarted": ["page"], "result": "rolled-back", "rollback": {"health": {"a": "pass", "b": "pass", "c": "skip", "d": "pass"}, "to": "e37f5d65b7e2dda638f266c7f71a452dd391b39f"}, "started": "2026-12-16T16:28:24Z", "target": "69b9ffcd58250a81cbd9e9659b0acf46ae7d3ffb", "ticket": "AP-99", "updating_seconds": 0}
PASS no failed sample through the broken page and the rollback
PASS rolled back to the last good commit
PASS part d failed, the rollback passed
brief: Deploy: 1 open alarm(s). | - warning: the deploy of 69b9ffc (AP-99) failed its health check and was rolled back to e37f5d6; it is not tried again by itself, a newer merge deploys normally (reopen the ticket).
PASS the alarm names the ticket
## 10. A merge is deployed by the timer within ten minutes, without a person
the merge at 16:30:47 UTC, the deploy began 256 s later; record: {"after": "22f01f018743bec97885e2972ca7e33d521cf095", "before": "e37f5d65b7e2dda638f266c7f71a452dd391b39f", "checks": {"downtime_seconds": null, "public_check": 0, "results_check": null}, "ended": "2026-12-16T16:35:04Z", "free_mb": 4842, "group": "nothing", "health": {"a": "pass", "b": "pass", "c": "skip", "d": "pass"}, "idea": null, "image_mb": 912, "restarted": [], "result": "deployed", "rollback": null, "started": "2026-12-16T16:35:04Z", "target": "22f01f018743bec97885e2972ca7e33d521cf095", "ticket": "AP-24", "updating_seconds": null}
PASS deployed within ten minutes of the merge
## 11. Seen to fail on the real manager: what 04's conditions 1 and 2 guard against
PASS plan 02's form: a stand-in started from the show's ExecStop is killed with the show's unit
PASS a process that a oneshot unit started with setsid does not outlive it
## 12. L11 on the real daemon: a labelled and an unlabelled dangling test image; only the labelled one goes
disk before two tiny test images: allows-build exit 0, free 4.84 GB, lab image 0.912 GB, needed 4.37 GB, margin 0.47 GB
PASS the labelled dangling image is gone
PASS the unlabelled one stays
PASS no other dangling image went: 2 before, 1 after
## 13. Everything removed; the leftovers counted
leftovers: 0 unit files, 0 loaded units, 0 containers, 0 images of the test lab, 0 labelled images, 0 files in the folder: 0 in all
PASS no leftover
live after: unit ActiveState=active SubState=exited ActiveEnterTimestampMonotonic=6807568732201; lab c0ab9ce783d8 2026-12-16T08:50:04.310010702Z true
PASS the live show's unit and lab are unchanged
PASS no call named the public lab
all passed
```

### Who can repeat run 6

An independent checker cannot reproduce run 6 on this machine without touching the user service manager that holds the
live show: the suite installs and starts units, timers and a socket in that manager, under test names but in the same
manager. That is why the review and the test of round 2 could not prove the install item themselves. The independent
re-run belongs to AP-49 (the forge), which gives a separate manager; the coordinator adds the item there.

### Results of round 3

- `test_deploy.py` on 0536ac6: 92 tests, OK (89 and the three `Shapes` tests).
- `test_monitor.py`: 73 tests, OK.
- `seen_to_fail_deploy.py` on 0536ac6: unchanged copy 84 tests OK; 129 mutations, 128 caught, all 14 of round 3
  among them. One was not caught: "L3: the whole notes file read". Its test counted the bytes read by patching the
  module's `open`, and `idea_open` now opens through `open_regular`, so the count was always 0. The test now wraps
  `open_regular` instead; the mutation was run again and is caught (`1 mutations, 0 not caught`), and the `Idea` tests
  pass. A mutation suite that passes on an unchanged copy did not show this; only the mutation did.
- Live run 6 on d84edd3: all passed (above).

## Round 4

After the checks of round 3 on b7942b8 (`18-compliance.md` clear, `19-review.md` merge, `20-test.md` fail) and the
decider's ruling in `21-decision.md` (result: move). This section carries out conditions 2 to 4 of that ruling and
nothing else. The board edits of the move are in commit 81b4198, before this section.

### What the three rounds had in common

Every round's test failed on the same item: "`deploy install` ... proven with test names on the real user manager, and
seen to fail". On this machine the only user manager runs the live show. Checkers may not touch it, and a private
`systemd --user` was refused, so only the builder could run that proof. In round 1 it was not run by a checker; in
round 2 its code had changed after my last live run (83d883e) and no check ran it again; in round 3 the tester's
permission check refused a private manager. No number of rounds could change that: the proof was bound to a resource
the checkers may not use. The other kind found along the way, a file the deploy reads back that may be damaged or of
another shape, was fixed in rounds 2 and 3 and has converged (round 3's tester ran its shape cases, all passed).

### The proposal that was not taken

After round 3 the proposal was to tick the item on my run 6 together with the stubbed-manager tests. The decider did not
take it: it would make one item proven by the builder alone, which `RULES.md` section 3 and the `finish` skill do not
allow, and only the maintainer may allow it. My six live runs stay above as evidence of the build. They are not counted
as a check, and this round adds no claim that they prove an item.

### Where the clause went

The clause "with test names on the real user manager, and seen to fail" left AP-24 word for word and is now an item of
AP-49, whose forge gives a user manager that holds no live show, so a tester can run it there. AP-24's item now claims
the install proven with test names against a stand-in user manager (a stubbed `systemctl`), and seen to fail. The `pm`
made both board edits, with a dated comment on each ticket, in commit 81b4198.

### Condition 3: a `set_aside` that does nothing, against the whole suite

The round-3 tester made `set_aside` a no-op and ran the `TheDeploy` tests, which still passed (`20-test.md`, row 8).
Its own cases caught it. `seen_to_fail_deploy.py` already holds "round 3: nothing set aside", but that mutation aims
at the `Shapes` tests, which the tester did not run. As condition 3 asks, both forms were run against the whole of
`test_deploy.py`, each in a fresh copy of the tree at 2c014a2 (whose code is the same as b7942b8's):

- the existing mutation, which keeps the regular-file check and drops the move aside;
- the tester's form, where the whole body of `set_aside` becomes `return False`.

The script that ran them (kept outside the repository) uses `seen_to_fail_deploy.py`'s own copy and mutation strings,
and runs `python3 -m unittest -v test_deploy` in the copy:

```
## round 3: nothing set aside
Ran 92 tests in 362.204s / FAILED (failures=3)
Ran 92 tests in 362.204s
exit 1; failing tests: 3
  test_a_state_file_of_another_shape_neither_stops_nor_hangs_the_deploy (Shapes)
  test_an_installed_unit_or_settings_file_of_another_shape_is_set_aside_and_written_again (Shapes)
  test_files_of_the_show_of_another_shape_are_read_as_nothing_and_never_waited_on (Shapes)

## the tester's form: the whole body of set_aside replaced by `return False`
Ran 92 tests in 350.417s / FAILED (failures=3)
Ran 92 tests in 350.417s
exit 1; failing tests: 3
  test_a_state_file_of_another_shape_neither_stops_nor_hangs_the_deploy (Shapes)
  test_an_installed_unit_or_settings_file_of_another_shape_is_set_aside_and_written_again (Shapes)
  test_files_of_the_show_of_another_shape_are_read_as_nothing_and_never_waited_on (Shapes)
```

**Both forms are caught**, each by all three `Shapes` tests, and by no other class. `TheDeploy` passing under them
matches the tester's finding: those tests never put a file of another shape in the deploy's way, and the `Shapes`
class is where that is tested. The tester's form needs no new test and no new mutation, so none was added. The existing
mutation stays as it is.

### Condition 4

No change to `deploy`, the units, `updating.py`, `serve.py`, the show or any test in this round. Condition 3 needed
no test change, so the full suite and the mutation run of round 3 (on 0536ac6 and b7942b8: 92 tests OK, 129 mutations
with all caught after b7942b8's test fix) still hold for this code. Round 4's commits change only this record. The board
edits are in 81b4198, made by the `pm`.
