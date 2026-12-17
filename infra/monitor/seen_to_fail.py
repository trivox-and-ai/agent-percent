"""Seen to fail (RULES.md section 3): each mutation breaks the monitor in one known way, in a copy in a temporary
folder, and the tests named with it must fail. Run: python3 infra/monitor/seen_to_fail.py (several minutes, longer than
a tool call's 120 s foreground limit: run it in the background; it changes nothing in the checkout). Exit 1 when a mutation is not caught."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
M = "infra/monitor/monitor.py"
S = "infra/monitor/agent-percent-monitor.service"
MUTATIONS = [
    ("a field dropped from the reading", M, [('reading["load15"] = load\n', 'pass\n')],
     "Measuring.test_a_reading_has_every_field"),
    ("a model client imported", M, [("import argparse\n", "import argparse\n# import anthropic\n")],
     "Measuring.test_no_model_is_called"),
    ("the costly probes every minute", M, [('costly = now - state.get("costly", 0) >= self.config["parts"]["interval_minutes"] * 60 - 30',
                                            "costly = True")], "Measuring.test_costly_probes_run_every_fifteen_minutes_only"),
    ("a linked folder is walked", M, [("if stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid():", "if os.path.isdir(name):")],
     "Measuring.test_nothing_outside_the_project_is_walked"),
    ("the unit names another user", "infra/monitor/agent-percent-monitor.service", [("Type=oneshot\n", "Type=oneshot\nUser=root\n")],
     "Measuring.test_the_unit_runs_as_the_user_with_low_priority"),
    ("a hard-coded warning level", M, [('if disk["used_pct"] >= settings["warning_percent"]:', 'if disk["used_pct"] >= 85:')],
     "Levels.test_levels_come_from_the_configuration_file"),
    ("cond. 1: the 3 GB level on every filesystem", M, [('settings.get("critical_free_gb", 0)', 'settings.get("critical_free_gb", 3)')],
     "Levels.test_a_small_filesystem_has_no_absolute_level"),
    ("the clearing is not recorded", M, [('self.log("alarms.log", json.dumps({"alarm": key, "event": "cleared"',
                                          '(lambda *a: None)("alarms.log", json.dumps({"alarm": key, "event": "cleared"')],
     "Levels.test_an_alarm_opens_rises_and_clears"),
    ("a build that ignores the marker", M, [("if any(marker.exists() for marker in markers):", "if False:")],
     "Hold.test_at_critical_builds_are_refused_until_below_warning Hold.test_the_command_line_refuses_too"),
    ("cond. 6: the marker written only once", M, [('            state.setdefault("hold", now)\n',
                                                   '            if "hold" not in state:\n                state["hold"] = now\n                self.write_hold(state)\n'),
                                                  ("        self.write_hold(state)\n\n    def write_hold",
                                                   '        if "hold" not in state:\n            self.write_hold(state)\n\n    def write_hold')],
     "Hold.test_the_marker_comes_back_after_the_results_are_put_away"),
    ("no link and root check", M, [("return not stat.S_ISLNK(info.st_mode) and info.st_uid == os.getuid() and info.st_dev == dev and inside",
                                     "return info.st_uid == os.getuid() and info.st_dev == dev")],
     "CleanUp.test_the_clean_up_keeps_what_it_must"),
    ("the clean-up log not written", M, [('self.log("cleanup.log",', '(lambda *a: None)("cleanup.log",')],
     "CleanUp.test_the_clean_up_is_recorded_without_paths"),
    ("cond. 3: a root others can write is used", M, [(" and not info.st_mode & 0o022", "")],
     "CleanUp.test_a_scratch_root_others_can_write_is_skipped"),
    ("cond. 3: no filesystem check", M, [(" and info.st_dev == dev and inside", " and inside"),
                                         ("            if os.lstat(root).st_dev != dev:\n                continue", "")],
     "CleanUp.test_nothing_on_another_filesystem_is_deleted"),
    ("cond. 4: not checked for rootless", M, [('if code == 0 and "rootless" in options and root:', "if code == 0 and root:")],
     "CleanUp.test_no_prune_on_a_daemon_that_is_not_the_users_rootless_one"),
    ("cond. 4: the socket not checked", M, [("if self.probes.socket_owned():", "if True:")],
     "CleanUp.test_no_prune_on_a_daemon_that_is_not_the_users_rootless_one"),
    ("cond. 4: the build cache pruned without the age filter", M, [('"--filter", f"until={age}"]', '"--all"]')],
     "CleanUp.test_regenerable_things_go_first_and_it_stops_when_enough"),
    ("cond. 2 (AP-22): the monitor deletes films", M, [("(self.prune_images, self.prune_build_cache, self.clean_scratch)",
                                                         "(self.prune_images, self.prune_build_cache, self.clean_scratch, self.wipe_films)"),
                                                        ("    def tally(self, report",
                                                         "    def wipe_films(self, dev, report, enough, now):\n"
                                                         "        for entry in os.scandir(self.show_path('films')):\n"
                                                         "            if entry.is_dir(follow_symlinks=False):\n"
                                                         "                shutil.rmtree(entry.path)\n\n"
                                                         "    def tally(self, report")],
     "CleanUp.test_no_film_is_ever_deleted_by_the_monitor"),
    ("not enough is not sent to a person", M, [('finding["human"] = True  # not enough', 'finding["human"] = False  # not enough')],
     "CleanUp.test_not_enough_goes_to_a_person_and_deletes_nothing_else"),
    ("a build that cleans on load", M, [('        every = self.config["cleanup"]["every_minutes"] * 60\n',
                                         '        every = self.config["cleanup"]["every_minutes"] * 60\n'
                                         '        if (findings.get("load") or {}).get("level"):\n'
                                         '            for label, settings, path in self.filesystems():\n'
                                         '                self.clean(label, settings, path, now, None)\n')],
     "CleanUp.test_load_and_memory_of_the_other_project_go_to_a_person"),
    ("the other project's load taken as ours", M, [('"human": known and (cores / reading["load15"] < 0.5 if reading["load15"] else True)}',
                                                    '"human": False}')],
     "CleanUp.test_load_and_memory_of_the_other_project_go_to_a_person"),
    ("AP-24 cond. 5: the deploy's marker not read", M, [('if (self.show_path("results") / "updating").exists():', "if False:")],
     "Page.test_no_restart_while_the_deploy_updates_the_show"),
    ("restarting twice", M, [("        if not restarts:\n            restarted", "        if True:\n            restarted")],
     "Page.test_the_show_is_restarted_once_then_a_person_is_asked"),
    ("an empty brief with open alarms", M, [('        if not lines:\n            return ""\n', '        return ""\n')],
     "Brief.test_the_brief_lists_requests_first_then_alarms Brief.test_a_monitor_that_stopped_is_named"),
    ("cond. 7: the stale line without state", M, [('        if not path.is_file():\n            return ""',
                                                    '        if not path.is_file():\n            return "- the monitor has not run\\n"')],
     "Brief.test_no_state_means_silence"),
    ("cond. 7: the hook passes a failure on", ".claude/settings.json", [(' brief || true"', ' brief"')],
     "Brief.test_the_session_hook_never_gets_in_the_way"),
    ("a request text per run", M, [('existing = waiting if waiting.exists() else filed if filed.exists() else None', 'existing = None'),
                                   ('waiting, filed = self.folder / "outbox" / f"{name}.md"', 'waiting, filed = self.folder / "outbox" / f"{name}-{int(now)}.md"')],
     "Requests.test_one_request_per_condition"),
    ("cond. 5: filing without the open check", M, [("            if self.open_request(target, key):", "            if False:")],
     "Requests.test_filing_twice_leaves_one_file"),
    ("the template without the server kind", "docs/templates/human-request.md", [(" | server", "")],
     "Requests.test_the_template_knows_the_server_kind"),
    ("the probe's error text in the log", M, [('self.log("monitor.log", f"probe failed: {name}")',
                                               'self.log("monitor.log", f"probe failed: {name}: {sys.exc_info()[1]}")')],
     "Private.test_no_private_value_reaches_any_output"),
    ("the probe's error text in the alarm", M, [('        alarm["action"] = self.action(alarm)\n',
                                                 '        alarm["action"] = self.action(alarm) + " " + str(self.probes.fail)\n')],
     "Private.test_no_private_value_reaches_any_output"),
    ("cond. 8: a client header beyond title and body", M, [(", skip_accept_encoding=True)", ")")],
     "Private.test_no_private_value_reaches_any_output"),
    ("a message with an unchecked number", M, [("if isinstance(number, bool) or not isinstance(number, (int, float)) or not math.isfinite(number):",
                                                "if False:")],
     "Private.test_a_message_takes_only_its_fields"),
    ("sending on every run", M, [('            if event:\n                self.log("alarms.log"',
                                  '            if not event:\n                push(finding["kind"], level, alarm["value"], now)\n'
                                  '            if event:\n                self.log("alarms.log"')],
     "Push.test_one_message_per_change_of_state"),
    ("the brief says push on without a topic", M, [("push {'on' if self.topic() else 'off'}", "push on")],
     "Push.test_without_a_topic_push_is_off_and_the_rest_runs"),
    ("a missing topic breaks the run", M, [("            if self.topic():\n                title, body", "            if self.topic() or 1 / 0:\n                title, body")],
     "Push.test_without_a_topic_push_is_off_and_the_rest_runs"),
    ("a topic file others can write", M, [(" or info.st_mode & 0o022", "")],
     "Push.test_a_topic_others_could_change_is_not_used"),
    ("retried without end", M, [('if item["tries"] < self.config["push"]["tries"]:', "if True:")],
     "Push.test_a_failed_push_is_tried_three_times_and_counted"),
    ("an exception ends the run", M, [('            try:\n                sent = self.send(topic, item["title"], item["body"])\n            except Exception:\n                sent = False\n',
                                       '            sent = self.send(topic, item["title"], item["body"])\n')],
     "Push.test_an_unreachable_service_does_not_stop_the_run"),
    ("no cap", M, [("while total > limit and victims:", "while False:")],
     "History.test_the_history_stays_under_its_cap"),
    ("no thinning", M, [('if reading["t"] >= limit:', "if True:")],
     "History.test_the_history_stays_under_its_cap"),
    ("no rotation", M, [('if path.exists() and path.stat().st_size > self.config["history"]["log_mb"] * 10 ** 6:', "if False:")],
     "History.test_logs_rotate"),
    # Round 2: kind 1 (a file read back, valid but of the wrong shape) and kind 2 (a limit against abnormal input)
    ("kind 1: the state taken as it is", M, [("state, dropped = clean_state(raw)", "state, dropped = (raw, 0)")],
     "Robust.test_a_state_that_is_not_a_mapping_starts_from_empty Robust.test_every_part_of_the_state_of_the_wrong_shape_is_dropped_alone"),
    ("kind 1: an alarm entry not checked", M, [('        if not (isinstance(value, dict) and value.get("kind") in KINDS', '        if False and not (isinstance(value, dict) and value.get("kind") in KINDS')],
     "Robust.test_every_part_of_the_state_of_the_wrong_shape_is_dropped_alone Robust.test_a_bad_alarm_entry_is_skipped_and_a_good_one_kept"),
    ("kind 1: the pushes not checked", M, [('    keep("pushes", whole(lambda v: isinstance(v, list) and len(v) <= 50 and all(push(i) for i in v)), raw.get("pushes"))',
                                            '    keep("pushes", whole(lambda v: True), raw.get("pushes"))')],
     "Robust.test_every_part_of_the_state_of_the_wrong_shape_is_dropped_alone"),
    ("kind 1: a sample list not checked", M, [('    keep("lab_samples", whole(pairs(200)), raw.get("lab_samples"))', '    keep("lab_samples", whole(lambda v: True), raw.get("lab_samples"))')],
     "Robust.test_every_part_of_the_state_of_the_wrong_shape_is_dropped_alone"),
    ("kind 1: a damaged state not said in the log", M, [("        if dropped and report:", "        if False:")],
     "Robust.test_a_state_that_is_not_a_mapping_starts_from_empty"),
    ("kind 1: any size of state file read", M, [("            if path.stat().st_size > STATE_MAX_BYTES:", "            if False:")],
     "Robust.test_a_state_that_is_not_a_mapping_starts_from_empty"),
    ("kind 1: a reading without a good time kept", M, [('if not isinstance(reading, dict) or not moment(reading.get("t")):', "if False:")],
     "Robust.test_lines_of_the_readings_that_are_not_readings_are_dropped_at_thinning"),
    ("kind 1: a reading too deep to average kept", M, [("                except (RecursionError, ValueError, TypeError):\n                    dropped += 1\n                    continue",
                                                        "                except ZeroDivisionError:\n                    continue")],
     "Robust.test_lines_of_the_readings_that_are_not_readings_are_dropped_at_thinning"),
    ("kind 1: an hourly file that fails keeps the old readings", M, [("            except (OSError, ValueError, TypeError, RecursionError, OverflowError):\n                dropped += len(readings)",
                                                                    "            except ZeroDivisionError:\n                dropped += len(readings)")],
     "Robust.test_an_hourly_file_that_cannot_be_written_does_not_keep_the_old_readings"),
    ("kind 1: a history failure ends the round", M, [("        except Exception:  # the history is never worth a stopped round", "        except ZeroDivisionError:")],
     "Robust.test_a_readings_file_that_cannot_be_written_does_not_stop_the_round"),
    ("kind 1: an outbox failure ends the round", M, [('                except OSError:\n                    self.log("monitor.log", "a request text could not be written", now)',
                                                     '                except ZeroDivisionError:\n                    pass')],
     "Robust.test_an_outbox_that_is_a_file_does_not_stop_the_round"),
    ("kind 1: a folder in the outbox read as a text", M, [('sorted(p for p in (self.folder / "outbox").glob("*.md") if p.is_file()):\n            key = text.stem',
                                                           'sorted((self.folder / "outbox").glob("*.md")):\n            key = text.stem')],
     "Robust.test_odd_files_in_the_outbox_and_the_requests_do_not_stop_filing"),
    ("kind 1: a request text read as strict UTF-8", M, [('            content = text.read_text(errors="replace")', "            content = text.read_text()")],
     "Robust.test_odd_files_in_the_outbox_and_the_requests_do_not_stop_filing"),
    ("kind 1: a topic of bytes stops the round", M, [("        except (OSError, ValueError):\n            return None\n        return topic if", "        except OSError:\n            return None\n        return topic if")],
     "Robust.test_a_topic_file_of_bytes_means_push_off"),
    ("kind 1: the configuration taken as it is", M, [('                raise ValueError(f"the configuration has a missing or wrong value in {section}")', "                pass")],
     "Robust.test_a_configuration_of_the_wrong_shape_is_named_without_its_path"),
    ("kind 2: no trimming of minute readings", M, [("            self.trim_readings(total - limit + limit // 10)", "            pass")],
     "Limits.test_recent_minute_readings_beyond_the_cap_are_trimmed_oldest_first"),
    ("kind 2: the newest minute readings trimmed first", M, [("        with open(path, \"rb\") as file:\n            for line in file:\n                if gone", "        with open(path, \"rb\") as file:\n            for line in reversed(list(file)):\n                if gone")],
     "Limits.test_recent_minute_readings_beyond_the_cap_are_trimmed_oldest_first"),
    ("kind 2: a huge readings file read whole", M, [("            if size > 2 * room:", "            if False:")],
     "Limits.test_a_readings_file_far_beyond_the_cap_is_read_by_its_tail_only"),
    ("kind 2: leftovers not removed", M, [('        victims = sorted(self.folder.glob("*.tmp")) + sorted', "        victims = sorted")],
     "Limits.test_leftovers_and_a_huge_current_log_are_removed_last"),
    ("kind 2: a huge current log kept", M, [("        if self.used() > limit:\n            for log", "        if False:\n            for log")],
     "Limits.test_leftovers_and_a_huge_current_log_are_removed_last"),
    ("kind 2: a request text grows without end", M, [("            if reopened and existing.stat().st_size < REQUEST_MAX_BYTES:", "            if reopened:")],
     "Limits.test_a_request_text_stops_growing"),
    ("kind 2: no lock on the round", M, [("                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)", "                pass")],
     "Limits.test_a_round_started_during_a_round_skips_and_the_push_goes_once Limits.test_a_round_after_a_skipped_one_runs"),
    ("kind 2: a skipped round that is not said", M, [('                print("skipped: another round is still running", file=self.out)\n', "")],
     "Limits.test_a_round_after_a_skipped_one_runs"),
    ("kind 2: a prune longer than the unit", M, [("PRUNE_SECONDS = 120", "PRUNE_SECONDS = 600"), ("code, out = self.probes.docker(args, timeout=PRUNE_SECONDS)", "code, out = self.probes.docker(args, timeout=600)")],
     "Limits.test_every_command_of_a_round_ends_before_the_unit_does"),
    ("kind 2: a unit that ends before its commands", S, [("TimeoutStartSec=300", "TimeoutStartSec=200")],
     "Limits.test_every_command_of_a_round_ends_before_the_unit_does"),
    # AP-48: a file another program reads is whole under its final name or not there
    ("AP-48: alarms-public.json written in place", M, [('write_whole(self.folder / "alarms-public.json", json.dumps(public, indent=1))',
                                                       '(self.folder / "alarms-public.json").write_text(json.dumps(public, indent=1))')],
     "Whole.test_alarms_public_is_whole_when_the_write_is_stopped Whole.test_alarms_public_after_a_kill"),
    ("AP-48: state.json written in place", M, [('write_whole(self.folder / "state.json", json.dumps(state, indent=1))',
                                               '(self.folder / "state.json").write_text(json.dumps(state, indent=1))')],
     "Whole.test_state_json_is_whole_when_the_write_is_stopped Whole.test_state_json_after_a_kill"),
    ("AP-48: a request text written in place", M, [("write_whole(waiting, self.request_text(name, alarm, now))", "waiting.write_text(self.request_text(name, alarm, now))")],
     "Whole.test_a_request_text_is_whole_when_the_write_is_stopped Whole.test_a_request_text_after_a_kill_is_never_filed_half"),
    ("AP-48: the filed request written in place", M, [("write_whole(target / name, content)", "(target / name).write_text(content)")],
     "Whole.test_the_request_file_is_whole_when_the_write_is_stopped"),
    ("AP-48: the helper writes into the final name", M, [('    temporary = path.with_name(path.name + ".tmp")\n', '    temporary = path\n')],
     "Whole.test_alarms_public_is_whole_when_the_write_is_stopped Whole.test_alarms_public_after_a_kill Whole.test_state_json_is_whole_when_the_write_is_stopped Whole.test_state_json_after_a_kill Whole.test_a_request_text_is_whole_when_the_write_is_stopped Whole.test_a_request_text_after_a_kill_is_never_filed_half Whole.test_the_request_file_is_whole_when_the_write_is_stopped Whole.test_a_stopped_write_leaves_no_temporary_file_behind"),
    ("AP-48: the temporary name is one a *.md glob reads", M, [('    temporary = path.with_name(path.name + ".tmp")\n', '    temporary = path.with_name(path.stem + ".part" + path.suffix)\n')],
     "Whole.test_a_request_text_is_whole_when_the_write_is_stopped Whole.test_a_request_text_after_a_kill_is_never_filed_half Whole.test_the_request_file_is_whole_when_the_write_is_stopped"),
    ("AP-48: a failed write keeps its temporary file", M, [("        temporary.unlink(missing_ok=True)\n        raise", "        raise")],
     "Whole.test_a_stopped_write_leaves_no_temporary_file_behind"),
    ("AP-48: the helper writes by a method the stop does not intercept", M, [("        temporary.write_text(text)\n", "        temporary.write_bytes(text.encode())\n")],
     "Whole.test_alarms_public_is_whole_when_the_write_is_stopped Whole.test_alarms_public_after_a_kill Whole.test_state_json_is_whole_when_the_write_is_stopped Whole.test_state_json_after_a_kill Whole.test_a_request_text_is_whole_when_the_write_is_stopped Whole.test_a_request_text_after_a_kill_is_never_filed_half Whole.test_the_request_file_is_whole_when_the_write_is_stopped Whole.test_a_stopped_write_leaves_no_temporary_file_behind"),
    ("AP-48: an old leftover in the outbox stays", M, [('if time.time() - leftover.stat().st_mtime > LEFTOVER_SECONDS:', "if False:")],
     "Whole.test_an_old_leftover_in_the_outbox_is_deleted_and_a_new_one_is_not"),
    ("AP-48: a new leftover in the outbox is deleted too", M, [('if time.time() - leftover.stat().st_mtime > LEFTOVER_SECONDS:', "if True:")],
     "Whole.test_an_old_leftover_in_the_outbox_is_deleted_and_a_new_one_is_not"),
]

COPY = ["infra/monitor", "tools/check_private.py", "docs/templates/human-request.md", ".claude/settings.json"]
failed_to_fail = 0
for name, path, replacements, tests in MUTATIONS:
    with tempfile.TemporaryDirectory() as folder:
        tree = Path(folder)
        for part in COPY:
            source, target = REPO / part, tree / part
            target.parent.mkdir(parents=True, exist_ok=True)
            (shutil.copytree if source.is_dir() else shutil.copy)(source, target)
        file = tree / path
        text = file.read_text()
        for old, new in replacements:
            assert text.count(old) == 1, (name, old)
            text = text.replace(old, new)
        file.write_text(text)
        done = subprocess.run([sys.executable, "-m", "unittest", *[f"test_monitor.{t}" for t in tests.split()]],
                              cwd=tree / "infra" / "monitor", capture_output=True, text=True)
        tail = done.stderr.strip().splitlines()[-1]
        caught = done.returncode != 0
        failed_to_fail += not caught
        print(f"{'FAILS' if caught else 'PASSES (not caught)'} | {name} | {tests} | {tail}")
print(f"{len(MUTATIONS)} mutations, {failed_to_fail} not caught")
sys.exit(1 if failed_to_fail else 0)
