---
ticket: AP-40
stage: plan
role: pm
result: done
commit:
model: claude-opus-5-5
tokens_out: counted in 05-pm.md (the same agent)
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The plan of `01-plan.md`, rewritten against the Definition of Done as reworded on 2026-12-16 (`05-pm.md`). The ticket
now holds 19 items, and each can be proven on the branch before the merge: 18 by the committed tests and mutations of
`04-build.md`, and the hold item also by a real `show start` under a real hold in a test show, run by the tester. What
only the installed monitor or a page can prove has moved to AP-24, AP-25 and AP-32. No code changes are planned.

## What was done

The plan is written by the `pm` at the coordinating session's request, because the plan has to match the new text
before compliance and the decider look again (`docs/workflow.md`, "feedback"). It adds no design: the design is the one
in `01-plan.md` under the nine conditions and rulings of `03-plan-decision.md`, as built in `04-build.md`, with the one
change the build round of 2026-12-16 made (the monitor deletes no film). Where this plan and `01-plan.md` differ, this
plan stands.

### What changed against `01-plan.md`

| `01-plan.md` said | Now | Why |
|---|---|---|
| the clean-up deletes films that are not in a published list | it deletes no film; the order is dangling images, build cache older than 24 h, scratch folders older than a day | AP-22 keeps no published list and tidies its own films (round of 2026-12-16 in `04-build.md`); the reworded item |
| `serve.py` serves `/alarms` and the page shows a line | no route and no page change; the monitor writes `alarms-public.json` in its state folder, and AP-25 reads it into its state file, which AP-32 shows | the page line moved to AP-25 and AP-32; a new public route widens the page's surface and needs a browser check |
| cost over an hour, and the timer listed after the install | AP-24's, whose deploy installs it after this merge | only the installed monitor can prove them (`finish` skill) |
| AP-24's deploy asks `allows-build` | AP-24's item | the deploy does not exist yet |

### How each item is proven

All tests run with `nice -n 19`: `python3 infra/monitor/test_monitor.py`, `python3 infra/monitor/seen_to_fail.py`,
`python3 services/runner/test_show.py`. "Seen to fail" is the committed mutation harness `seen_to_fail.py` (41
mutations, 0 not caught at `f0579fa`, `04-build.md`) and, for the show and the film writer, the breakages named in the
round of 2026-12-16. Review and test repeat both on the commit they judge.

| # | Item | Proven by | Seen to fail by | Figures it rests on |
|---|---|---|---|---|
| 1 | measured by a script, every part named | `Measuring.test_a_reading_has_every_field`, `test_no_model_is_called`; the real read-only reading of `04-build.md` has every part | mutations "a field dropped", "a model client imported" | measured 2026-12-15: main 86.3 % used, 5.48 GB free of 39.96 GB; scratch 15.81 % of 2.00 GB; memory 53.2 % available; load15 3.38; images 0.92 GB, build cache 1.63 GB |
| 2 | written intervals | `test_costly_probes_run_every_fifteen_minutes_only` (costly probes on runs 0 and 15 of 16); `thresholds.toml` `[parts] interval_minutes = 15`, the timer `OnCalendar=minutely` | mutation "costly every minute" | none measured; the intervals are the configuration |
| 3 | own user, nothing of the other project | `test_nothing_outside_the_project_is_walked`, `test_the_unit_runs_as_the_user_with_low_priority` | mutations "a linked folder is walked", "the unit names another user" | none |
| 4 | one configuration file, starting values | `test_levels_come_from_the_configuration_file`; `thresholds.toml` holds 85/92 %, 3 GB, 6 h / 24 h, 10 % for five readings, load 8, 25 % for ten minutes, two page checks | mutation "a hard-coded warning level" | the ticket's starting values; `test_a_small_filesystem_has_no_absolute_level` covers condition 1 (the 3 GB level only on the main disk) |
| 5 | alarm text, since, action, clearing recorded | `test_an_alarm_opens_rises_and_clears`, `test_the_pace_of_the_last_hours_warns_early`, `test_memory_warns_after_five_low_readings`, `test_the_resting_game_warns_above_a_quarter_core` | mutation "the clearing is not recorded" | none |
| 6 | at critical no film and no image built or pulled, resumed below warning | monitor: `Hold.test_at_critical_builds_are_refused_until_below_warning`, `test_the_marker_comes_back_after_the_results_are_put_away`, `test_the_command_line_refuses_too`. Show: `Start.test_a_build_is_made_when_the_monitor_allows_it`, `test_under_hold_the_show_starts_from_the_image_it_has_and_builds_none`, `test_under_hold_without_an_image_the_show_refuses_in_plain_words_and_leaves_nothing`. Film writer: `Resting.test_no_film_is_rendered_while_the_monitor_holds_writes_and_it_is_made_after`, `test_a_render_under_way_is_cut_when_the_hold_comes`, `test_the_lab_and_the_monitor_name_the_same_marker_in_the_same_place`. **And the tester's real run below.** The pull half: `show start` pulls nothing (it only builds), and the deploy, the only part that will pull, carries it as an AP-24 item | mutation "a build that ignores the marker"; the show with the hold ignored (2 tests fail), a build after the hold branch (1 fails), no image check (1 fails); the film writer without the check, without the cut, with the marker renamed | none |
| 7 | clean-up keeps what it must, in order, no film | `CleanUp.test_the_clean_up_keeps_what_it_must` (a complete film, a `.part` film, a link to a file outside and the outside file kept), `test_no_film_is_ever_deleted_by_the_monitor` (at 99 %, two rounds), `test_regenerable_things_go_first_and_it_stops_when_enough`, `test_a_scratch_root_others_can_write_is_skipped`, `test_nothing_on_another_filesystem_is_deleted`, `test_no_prune_on_a_daemon_that_is_not_the_users_rootless_one` | mutations "the monitor deletes films", "no link and root check", and one each for condition 3 and 4 | `cleanup_margin_gb = 1`, `build_cache_age = "24h"`, `scratch_age_hours = 24` from the configuration; the clean-up was never run for real and is not run in the test either (below) |
| 8 | clean-up recorded | `test_the_clean_up_is_recorded_without_paths` (kind, count, bytes; no path) | mutation "the clean-up log not written" | none |
| 9 | not enough, or not ours: raise, do not act | `test_not_enough_goes_to_a_person_and_deletes_nothing_else`, `test_load_and_memory_of_the_other_project_go_to_a_person`, `test_the_games_own_load_is_not_sent_to_a_person` | mutations "not enough is not sent to a person", "a build that cleans on load", "the other project's load taken as ours" | none |
| 10 | page restart once, second failure to a person | `Page.test_the_show_is_restarted_once_then_a_person_is_asked`, `test_a_show_stopped_on_purpose_is_no_alarm`; the restart's start under hold is item 6 | mutation "restarting twice" | `restart_grace_minutes = 3`, `second_failure_hours = 1` from the configuration. The live service is never restarted by a check |
| 11 | admin session shows alarms first | `Brief.*`, including the hook command read from `.claude/settings.json` and run with `sh` | mutations "an empty brief with open alarms", "the stale line without state", "the hook passes a failure on" | timeout 10 s in the hook |
| 12 | one request per condition, from the template | `Requests.test_one_request_per_condition`, `test_filing_twice_leaves_one_file`, `test_the_request_follows_the_template`, `test_the_template_knows_the_server_kind`; the outbox reading of "writes one request in `admin/requests/`" stands by `03-plan-decision.md` | mutations "a request text per run", "filing without the open check" | none |
| 13 | nothing private in an alarm, the public alarm lines or a request | `Private.test_no_private_value_reaches_any_output` (host name, address, port, login, home path, unit and container name, error text, token; into logs, clean-up log, readings, `alarms-public.json`, outbox, filed and written requests, brief, stdout, message body and headers; `check_private.Scan` finds none); `test_a_message_takes_only_its_fields` | mutations "the probe's error text in the log", "... in the alarm" | none |
| 14 | ntfy: one message per change, push off without a topic | `Push.test_one_message_per_change_of_state`, `test_without_a_topic_push_is_off_and_the_rest_runs`, `test_a_topic_others_could_change_is_not_used`, with the local stand-in; nothing is sent to ntfy.sh | mutations "sending on every run", "the brief says push on without a topic", "a missing topic breaks the run", "a topic file others can write", "a client header beyond title and body" | none |
| 15 | failed push retried and counted | `test_a_failed_push_is_tried_three_times_and_counted`, `test_an_unreachable_service_does_not_stop_the_run` | mutations "retried without end", "an exception ends the run" | `tries = 3` |
| 16 | history under 20 MB, thinned to hourly | `History.test_the_history_stays_under_its_cap` | mutations "no cap", "no thinning" | `cap_mb = 20`, `minute_hours = 48` |
| 17 | logs rotate under the cap | `test_logs_rotate` | mutation "no rotation" | `log_mb = 1`, two old copies |
| 18 | units and install steps written in `infra/` | `infra/monitor/agent-percent-monitor.service` and `.timer` (`OnCalendar=minutely`, `Persistent=true`, `WantedBy=timers.target`, no `User=`), checked by `test_the_unit_runs_as_the_user_with_low_priority`; the steps in `infra/monitor/README.md` | mutation "the unit names another user" | none; installing and the hour's cost are AP-24's |
| 19 | described in `docs/` | `docs/monitoring.md`; `python3 tools/check_private.py files` passes | n/a (a document); the reviewer reads that it says no film is deleted and that the page line is AP-25's | none |

The only figures measured on the server are those of item 1 (read-only, 2026-12-15) and the cost of one full round,
0.73 s of processor (`04-build.md`). No item's pass rests on an estimate: the estimate of 0.1 to 0.2 % of one core is
not used here; it belongs to AP-24, which measures it over an hour.

### The tester's real run: `show start` under a real hold, in a test show

Item 6 is proven by stand-ins above; the tester also runs it once for real, so that the hold is seen to work with the
real container daemon and the real show script. Rules: from a clone of the branch at the commit under test, not the
show's checkout; `LAB_NAME=agent-percent-lab-t40` and `AGENT_PERCENT_PORT` set to a free port other than 8018 (the
guard of AP-41 refuses a test show without both); `AGENT_PERCENT_MONITOR_STATE` set to an empty folder in the
tester's scratch; `nice -n 10`; no model and no `show think`. The live service `agent-percent-show`, port 8018, the
container `agent-percent-lab` and `~/show` are never touched.

1. **A real hold.** The marker is written by the monitor's own code, `Monitor(load_config(), state_folder())
   .write_hold({"hold": <now>})`, which writes `hold` in the scratch state folder and `services/runner/results/disk-hold`
   in the test clone. `monitor.py allows-build` then answers 1 with its plain sentence. Not used: a `monitor.py run`
   with the critical level lowered in an uncommitted copy of `thresholds.toml`, because at critical it would also prune
   the user's real images and build cache and could restart the live show; the clean-up is proven by tests only.
2. **Under hold, no image of the test name.** `docker image ls -q | wc -l` before. `services/runner/show start` exits
   non-zero with "the show is not started: the disk is nearly full ..."; no container `agent-percent-lab-t40` exists,
   and the image count is unchanged.
3. **Under hold, with an image.** `docker tag agent-percent-lab agent-percent-lab-t40` (a second name, no disk used);
   its image id written down. `show start` says "the disk is nearly full: the show starts from the image it has",
   the test container runs, the page answers on the test port, and the image id under the test name is unchanged (no
   build). While the hold stands, the test results' `films/` gets no new complete film; the tester records whether the
   lab asked for a render in that time, since a new best may not come within the run and the film writer's tests carry
   that half.
4. **The hold lifted.** `write_hold({})` removes both markers; `allows-build` answers 0.
5. **Clean.** `show stop` from the test clone, `docker rmi agent-percent-lab-t40` (removes the second name only), the
   test results and the scratch state folder removed; `docker image ls` shows the live image as before.

Disk at the time of the run is written into the test record; the run writes nothing large (step 3 adds a name, not an
image).

## Evidence

- The reworded Definition of Done: `board/in-progress/001-AP-40.md` (19 items), the reasons in `runs/AP-40/05-pm.md`.
- The tests, mutations and the real read-only reading: `runs/AP-40/04-build.md`, both rounds, at `f0579fa`.
- `python3 tools/board.py validate`: board is valid.

## Decisions and open points

- No code or document is changed for this plan. `docs/monitoring.md` already says that the monitor deletes no film
  (line 56) and that the page shows the alarm line once AP-25 and AP-32 carry the state (lines 65 to 66); it names no
  `/alarms` route.
- The plan is written by the `pm`, not the developer, at the coordinator's request; the decider judges it as any plan.
- Items moved, word for word where they left: the cost over an hour and the timer surviving a restart to AP-24; the
  alarm line split to AP-25 (the page) and AP-32 (the Agentic Lab); the deploy's build and pull to AP-24.
- The branch is at `0bdc3fb` since main, with AP-42's cutover, was merged into it; the tests are repeated there by
  review and test. Since that cutover `~/show` runs the public show; the tester's run uses the branch's own clone and
  never touches `~/show`.

## Workflow observations

- The first plan was approved with three items that only a deploy or a page could prove; the `finish` skill now says
  to move such items before the build. A plan that lists, for each item, "proven before the merge: yes or no" would
  have caught it at the plan.
- Token counts are not available to this agent.
