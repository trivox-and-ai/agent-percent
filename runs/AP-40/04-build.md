---
ticket: AP-40
stage: build
role: developer
result: done
commit: 6feebd7
model: claude-opus-5-5
tokens_in:
tokens_out: total 217541
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The monitor is built in `infra/monitor/`: measuring, levels for each filesystem, the state folder with capped history,
alarms (session brief, request outbox and the `file-requests` command, ntfy with a neutral client) and the clean-up
with every safety check. There are 45 tests with fake probes, and all 41 deliberate mutations are caught. Not
installed, and the clean-up was never run for real. The hooks into AP-22's film writer, AP-41's show and the page line
wait for those tickets. The interface they will use is the hold marker `services/runner/results/disk-hold`.

## What was done

Built to `01-plan.md`, under conditions 1 to 9 and the rulings of `03-plan-decision.md`, and the notes of
`02-compliance-plan.md`. Main has neither AP-22 nor AP-41 yet, so the order the decider allows was followed.

| Commit | What |
|---|---|
| `d5e3ecd` | `monitor.py`, `thresholds.toml`, `test_monitor.py`, the user service and timer (written, not installed), the `SessionStart` hook in `.claude/settings.json`, the `server` kind in `docs/templates/human-request.md` |
| `930048b` | `docs/monitoring.md`, `infra/monitor/README.md` (install steps until AP-23), `infra/README.md`, `admin/README.md`, `STATUS.md`, a CI step for the tests |
| `b9a0352` | `infra/monitor/seen_to_fail.py`: 41 mutations, each with the tests that must catch it |
| `676ef53` | (the coordinator's merge of the board branch, carrying main with AP-18; no conflict) |
| `6feebd7` | the no-model grep leaves out the two test files, which name a model client on purpose |

The commands are `monitor.py run | measure | brief | allows-build | file-requests CHECKOUT`. The design follows the
plan. Where the build chose a detail:

- **Levels for each filesystem** (condition 1). `[filesystems.main]` (the home folder, with container data, checkouts
  and results) has 85/92 % and 3 GB, and `holds = true`. `[filesystems.scratch]` (`/tmp`, 1.9 GB) has the percentages
  only and `holds = false`. A filesystem that two entries share is watched once.
- **Page restart.** The checks within 3 minutes of a restart are not counted (`restart_grace_minutes`), so the show
  has time to start. Without that grace, the first check after the restart would be the "second failure".
- **Load and memory "not ours"** is judged only when the game's share is known. With the game running and no
  processor sample yet, no request is written.
- **Request outbox** (condition 5). There is one text for each condition key (`disk-main`, `disk-scratch`, `memory`,
  `load`, `page`). `file-requests` writes `admin/requests/<date>-server-<key>.md` only when no request of that key is
  open in the checkout, and only after `check_private.Scan` finds nothing. The text then moves to `filed/`. While a
  request is filed and open, a return of the condition adds a "seen again" line and makes no new text. The text is
  filled into the template file itself, and a test checks that its fields and headings match the template.
- **The clean-up runs at most once every 15 minutes for each filesystem** while critical, so a prune does not run
  every minute.
- **The state folder** is `$XDG_STATE_HOME/agent-percent-monitor` (default `~/.local/state/…`). The environment
  variable `AGENT_PERCENT_MONITOR_STATE` overrides it for tests. `state.json` holds the cached cgroup folder of the
  game. It is never printed and is left out of the outputs checked for private values.

## Evidence

### Tests (all with `nice -n 19`)

```
$ python3 infra/monitor/test_monitor.py            (on the merged tree, after 676ef53)
Ran 45 tests ... OK
$ python3 infra/monitor/seen_to_fail.py
41 mutations, 0 not caught
(Counts corrected in round 2: the review of round 1 found 45 tests and 41 mutations here, not 46 and 43.)
$ python3 tools/check_private.py files             rc=0
$ python3 tools/board.py validate                   board is valid: 41 tickets
```

A first mutation, "push not off without a topic", was not caught. It was an equivalent mutation: with no topic the
queued messages are dropped anyway. It was replaced by two that make real faults: the brief says "push on", and a
missing topic breaks the run. Both are caught.

### One read-only reading on the server (numbers only, nothing written; the state folder was pointed at an empty path that stayed absent)

```
fs.main     used 86.3 %, free 5.48 GB of 39.96 GB      <- already above the 85 % warning level
fs.scratch  used 15.81 %, free 1.68 GB of 2.00 GB
memory available 53.2 %, load15 3.38
show_on true, page_ok true, lab_running true, agent_resting true, lab_mem 0.19 GB
parts: images 0.92 GB, build cache 1.63 GB, checkouts 0.18 GB, results 0.15 GB, runs 0.01 GB, films 0, scratch 0.19 GB
cost of this round, with every 15-minute probe: 0.73 s of processor
```

The game's cgroup lookup through `docker inspect` and `/proc/<pid>/cgroup` worked on the real rootless daemon (it read
`lab_mem`). Its processor share needs two rounds, so this single reading does not show it.

### Definition of Done, item by item

| Item | State | Check, and how it was seen to fail |
|---|---|---|
| measured by script, every part named | **proven** | `test_a_reading_has_every_field`, `test_no_model_is_called`; mutations "a field dropped", "a model client imported". The real reading above has every part |
| written intervals | **proven** | `test_costly_probes_run_every_fifteen_minutes_only` (runs 0 and 15 of 16); mutation "costly every minute" |
| at most 1 % of one core, measured over an hour | **not proven** | It needs the timer installed for an hour. That is a later step after review, and installing was not allowed here. Estimate: one full round 0.73 s, so an hour of 4 full rounds and 56 cheap ones is about 0.1 to 0.2 % of one core. The method is in `infra/monitor/README.md` ("What it costs") |
| own user, nothing of the other project | **proven** in tests; the unit itself not installed | `test_nothing_outside_the_project_is_walked` (a link to the other project's folder is not walked) and `test_the_unit_runs_as_the_user_with_low_priority` (no `User=`); mutations "a linked folder is walked", "the unit names another user" |
| one configuration file with the starting values | **proven** | `test_levels_come_from_the_configuration_file`; mutation "a hard-coded warning level" |
| alarm text, since, action, clearing recorded | **proven** | `test_an_alarm_opens_rises_and_clears`; mutation "the clearing is not recorded" |
| refuse builds and films at critical | **half proven** | `allows-build` refuses while held and allows again below warning: `Hold.*`; mutation "a build that ignores the marker". **Not built:** the call in `show start` (AP-41 changes that file) and the film writer's check of the marker (AP-22 writes the film writer). Both wait for those merges |
| clean-up keeps the published film, the record run, a link and a file outside | **proven** | `test_the_clean_up_keeps_what_it_must`; mutations "no published list check", "no link and root check" |
| clean-up recorded | **proven** | `test_the_clean_up_is_recorded_without_paths` (kind, count, bytes, no path); mutation "the clean-up log not written" |
| not enough, or not ours: raise, do not act | **proven** | `test_not_enough_goes_to_a_person_and_deletes_nothing_else`, `test_load_and_memory_of_the_other_project_go_to_a_person`, `test_the_games_own_load_is_not_sent_to_a_person`; mutations "not enough is not sent to a person", "a build that cleans on load", "the other project's load taken as ours" |
| page restart once, second failure to a person | **proven** for the monitor | `test_the_show_is_restarted_once_then_a_person_is_asked`, `test_a_show_stopped_on_purpose_is_no_alarm`; mutation "restarting twice". Condition 6's "a restart under hold builds nothing" is not proven (below) |
| admin session shows alarms first | **proven** | `Brief.*`, including the hook command read from `settings.json` and run with `sh`; mutations "an empty brief with open alarms", condition 7's two |
| page line (AP-25, AP-32) | **not proven** | The monitor writes `alarms-public.json` (one plain line per alarm, no figure; covered by the push and private tests). Serving it (`/alarms` in `serve.py`) and showing it on the page wait for AP-22's change to `serve.py` and AP-25/AP-32. No browser check was done |
| one request per condition | **proven** | `test_one_request_per_condition`, `test_filing_twice_leaves_one_file`; mutations "a request text per run", "filing without the open check" |
| nothing private anywhere | **proven** | `test_no_private_value_reaches_any_output`: a known value of each kind (host name, address, port, login, home path, unit name, container name, error text, token) goes into the probes' error texts, the unit and container names and a scratch folder's and a film's file name. None of them reaches the logs, the clean-up log, the readings, the page file, the outbox, the filed and written requests, the brief, stdout, or a message's body and headers. `check_private.Scan` with those values as its list finds nothing. Mutations "the probe's error text in the log", "... in the alarm" |
| ntfy, one message per change, push off without a topic | **proven** with the local stand-in; never sent to ntfy.sh | `test_one_message_per_change_of_state`, `test_without_a_topic_push_is_off_and_the_rest_runs`, `test_a_topic_others_could_change_is_not_used`; mutations "sending on every run", "the brief says push on without a topic", "a missing topic breaks the run", "a topic file others can write" |
| failed push retried and counted | **proven** | `test_a_failed_push_is_tried_three_times_and_counted` (500: three tries, `push_failed` 3, `push_dropped` 1, the page file still written), `test_an_unreachable_service_does_not_stop_the_run`; mutations "retried without end", "an exception ends the run" |
| capped history and logs | **proven** | `test_the_history_stays_under_its_cap` (13 hourly files of about 2.5 MB each, three days of minute readings and a 1.5 MB log end under 20 MB; the oldest month goes; readings older than 48 h become 24 hourly averages of 60 readings each), `test_logs_rotate`; mutations "no cap", "no thinning", "no rotation" |
| timer that survives a restart | **not proven** | The units are written and checked statically (`OnCalendar=minutely`, `Persistent=true`, `WantedBy=timers.target`). Install steps are in `infra/monitor/README.md`. Linger was `yes` in the plan's evidence. `list-timers` after install is still to do |
| described | **done** | `docs/monitoring.md`, in plain words without addresses; `check_private.py files` passes |

### The decider's conditions

| # | State | Evidence |
|---|---|---|
| 1 levels for each filesystem | proven | `test_a_small_filesystem_has_no_absolute_level` (1.9 GB at 15 %: no alarm, no hold), `test_the_scratch_filesystem_does_not_hold_builds`; mutation "the 3 GB level on every filesystem" |
| 2 published list fails closed | proven | `test_without_the_published_list_no_film_is_deleted`, `test_an_unreadable_published_list_keeps_every_film`; the alarm says "films were not cleaned". The list's path and form (`services/runner/results/films/published.json`, a JSON list of names) are provisional until AP-22 |
| 3 only where it helps, only safe roots | proven | `test_a_scratch_root_others_can_write_is_skipped`, `test_nothing_on_another_filesystem_is_deleted`. Deletion is `shutil.rmtree` (it follows no link on Linux) or `os.unlink` after `lstat`. Mutations for each |
| 4 order and daemon | proven | `test_regenerable_things_go_first_and_it_stops_when_enough` (info, image prune, builder prune `--filter until=24h`, then scratch, then films); `test_no_prune_on_a_daemon_that_is_not_the_users_rootless_one` (not rootless; socket not the user's). Every container command sets `DOCKER_HOST` to the user's own socket. Image prune is never `-a`; there is no `system prune` and no volume prune. **Authority for pruning the build cache: ruling 2 of `runs/AP-40/03-plan-decision.md`** |
| 5 outbox to `admin/requests/` by one command | proven | `test_filing_twice_leaves_one_file`; mutation "filing without the open check" |
| 6 no build during a restart at critical; marker rewritten each run | marker: proven; restart without a build: **not proven** | `test_the_marker_comes_back_after_the_results_are_put_away`; mutation "the marker written only once". The show must start from its existing image under hold. That needs `show start` to call `allows-build`, which is AP-41's file and waits for it |
| 7 the session hook never gets in the way | proven | `[ ! -f "$f" ] || python3 "$f" brief || true`, timeout 10 s; `brief` catches everything and prints no path. Tested: silent with no state, silent with a broken `monitor.py` (exit 0). Mutations "the stale line without state", "the hook passes a failure on" |
| 8 a neutral client | proven | The stand-in receives exactly `Host, Title, User-Agent, Content-Type, Content-Length`, with `User-Agent: agent-percent-monitor`. The topic appears in no output, log or brief. Mutation "a client header beyond title and body" |
| 9 propagation | done | The `server` kind is in the template. `STATUS.md`, `infra/README.md`, `admin/README.md` and `docs/monitoring.md` say where alarms show and how the outbox is filed. **The hold marker file `services/runner/results/disk-hold` is the interface for AP-22's film writer and AP-24's deploy.** The state-folder marker `hold` is the same signal; `allows-build` checks both |

### Compliance notes

1. The monitor's own log holds fixed words only. A failed probe is logged by name, never by its error. It is part of
   the private-value test.
2. `file-requests` runs `check_private.Scan` on each text before writing it. "Seen again" lines are a fixed form with a
   date.
3. The scratch root is `/tmp/claude-{uid}`, the folder the agents' tool keeps for this user (on the server: mode 700,
   owned by the user). `/tmp` itself is never walked. A root that is not the user's, or that others can write to, is
   skipped whole. Candidates are two levels below it (the session folders).
4. The page line has only level-and-kind words and no figure.

## Decisions and open points

- **Still to do after AP-22, AP-41 and AP-25 merge:**
  1. `services/runner/show start`: call `infra/monitor/monitor.py allows-build` before `docker build`. Under hold,
     start from the existing image, or refuse in plain words when there is none (condition 6).
  2. AP-22's film writer: record no film while `services/runner/results/disk-hold` exists. Confirm the published
     list's path and form, and adjust `[show] films` and `published` in `thresholds.toml`.
  3. `services/web/live/serve.py` `/alarms` and the line on the page, from `alarms-public.json` in the state folder,
     with the browser check. Until AP-25's state file exists, it goes in as planned.
  4. AP-24's deploy: call `allows-build` before building or pulling.
- **Still to do, separate from those tickets:** install the timer (steps in `infra/monitor/README.md`), then measure
  the cost over an hour and show `list-timers`. The real disk is at 86.3 %, so the first round after install opens a
  disk warning (the pace check may follow).
- `[parts] checkouts = ["~/work/agent-percent*"]` names where the checkouts are kept on this server. It is not
  private, but it moves with AP-23 and AP-41.
- The game's share of memory and load is judged from its cgroup. The real lookup was seen to work once, read-only.

## Workflow observations

- The coordinator merged the board branch into this branch while a test run was in progress. The tests and the
  mutation run were then repeated on the merged tree (`676ef53`), with the same results.
- One mutation turned out to be equivalent, and that was visible only because the harness reports "not caught". A
  committed mutation harness (`seen_to_fail.py`) lets review and test repeat "seen to fail" in about a minute instead
  of re-deriving it.
- Token counts are not available to this agent.

## Round after AP-22 and AP-41 merged (2026-12-16)

`origin/main` was merged into the branch (conflicts only in `.github/workflows/ci.yml` and `infra/README.md`, both
resolved by keeping both sides; `board.py validate` passes).

| Item | State | Evidence |
|---|---|---|
| 2a. The published list's path and form | **changed**: there is none | AP-22 stores a film as a folder (`films/<name>/` with `complete` written last) and keeps at most one shown film and one being rendered, tidying the rest itself. A `published.json` does not exist. The monitor therefore deletes **no film at all**: its clean-up step for films, the `published` setting and the "films were not cleaned" alarm text are gone. The clean-up order is now images, build cache, scratch folders. This is safer than the ticket's wording (never delete published content); the ticket text "films that are not published" is now moot and is for the pm to reword. Test `CleanUp.test_no_film_is_ever_deleted_by_the_monitor` (a complete film, an old `.part` folder and a link survive a 99 % disk); two tests of the list were removed. Mutation "the monitor deletes films" is caught (`seen_to_fail.py`: 41 mutations, 0 not caught) |
| 1. `show start` and `allows-build` | **proven** with the stand-in docker | `Start.test_a_build_is_made_when_the_monitor_allows_it`, `test_under_hold_the_show_starts_from_the_image_it_has_and_builds_none`, `test_under_hold_without_an_image_the_show_refuses_in_plain_words_and_leaves_nothing`. Seen to fail: ignoring the hold (2 tests fail), a build after the hold branch (1 fails), starting without checking for an image (1 fails). A checkout without `infra/monitor/monitor.py` holds nothing; any non-zero answer of the monitor counts as hold (the safe side). Not run on the real server: no image was built, no container started |
| 2b. Film writer under hold | **proven** with the stand-in engine | `film.Projector.held()` looks for `disk-hold` in the results folder (the lab sees it at `/results/disk-hold`): no render starts, the best waits, a held turn is not counted as a render start, a render under way is cut and retried later. Tests `Resting.test_no_film_is_rendered_while_the_monitor_holds_writes_and_it_is_made_after`, `test_a_render_under_way_is_cut_when_the_hold_comes`, `test_the_lab_and_the_monitor_name_the_same_marker_in_the_same_place` (reads `thresholds.toml`). Seen to fail: check removed, the cut removed, marker renamed (each fails the named tests) |
| 3. `/alarms` and the page line | **left out** | The route is small, but `serve.py` is documented and tested as serving "nothing else" (`test_no_other_file`), so a new public route is a change to the page's surface, and the page line in `index.html` cannot be checked without a browser and a running show, which this round may not start. It goes with AP-25 and AP-32 and a browser check |
| 4. AP-24's deploy | not mine | AP-24 calls `allows-build` before building or pulling |

Still waiting: install of the timer and the hour's measurement (`infra/monitor/README.md`), the browser check of the
page line, a real `show start` under a real hold (the tester, when the server is free), items 3 and 4.
