"""Seen to fail (RULES.md section 3): each mutation breaks the monitor in one known way, in a copy in a temporary
folder, and the tests named with it must fail. Run: python3 infra/monitor/seen_to_fail.py (about a minute; it
changes nothing in the checkout). Exit 1 when a mutation is not caught."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
M = "infra/monitor/monitor.py"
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
    ("no thinning", M, [('if reading.get("t", 0) >= limit:', "if True:")],
     "History.test_the_history_stays_under_its_cap"),
    ("no rotation", M, [('if path.exists() and path.stat().st_size > self.config["history"]["log_mb"] * 10 ** 6:', "if False:")],
     "History.test_logs_rotate"),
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
