"""Seen to fail (RULES.md section 3) for the deploy of AP-24: each mutation breaks one thing in a copy of the tree in a
temporary folder, and the tests named with it must fail. One mutation per row of the Definition of Done's checks, per
condition of runs/AP-24/07-plan-decision.md and per case of the limits table (README.md, "The limits"); a case that has
no mutation of its own is named at the end with the reason.

Run: python3 infra/prod-server/seen_to_fail_deploy.py [--part <i>/<n>] [name ...]   (many minutes: run it detached; it
changes nothing in the checkout). `--part 1/2` and `--part 2/2` together run every mutation once and may run side by side,
each with a TMPDIR of its own. Exit 1 when a mutation is not caught."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
D = "infra/prod-server/deploy"
U = "services/web/live/updating.py"
SHOW = "services/runner/show"
T = "test_deploy."
MUTATION_SECONDS = 900  # the test of 1300 polls takes up to four minutes beside another build (AP-68)


S = "TheSnapshot."
N = "Units."
DV = "Devstate."
LIVE = "infra/prod-server/test_deploy_live.py"
OLD = REPO / "infra" / "prod-server" / "testdata" / "deploy-1d985de"  # AP-68: the whole script from before the fix
SETTLE = "        settle_units(settings, state)\n        recovered ="

MUTATIONS = [
    # ----- the deploy: one command, main only, only what changed
    ("DoD: no ancestor check", D, [('    if subprocess.run(["git", "-C", str(CHECKOUT), "merge-base"',
                                    '    if False and subprocess.run(["git", "-C", str(CHECKOUT), "merge-base"')],
     "TheDeploy.test_a_commit_or_tag_of_a_side_branch_is_refused_and_changes_nothing"),
    ("DoD: always restarting the show", D, [('    return ("show" if show else "page" if page else "nothing"), lab, units',
                                             '    return "show", lab, units')],
     "TheDeploy.test_only_what_changed_is_restarted"),
    ("AP-68 retro: a worker script restarts the show", D, [('"infra/monitor/", "infra/worker/",', '"infra/monitor/",')],
     "TheDeploy.test_only_what_changed_is_restarted"),
    ("L2: an unlisted path restarts nothing", D, [("        else:\n            show = True\n    return (",
                                                   "        else:\n            pass\n    return (")],
     "TheDeploy.test_only_what_changed_is_restarted"),
    ("cond. 3: a page change while the page runs inside the show", D,
     [('    if group == "page" and not systemctl("is-active", "--quiet", f"{settings.unit(\'page\')}.service"):',
       '    if False:')],
     "TheDeploy.test_a_page_change_restarts_the_show_while_the_page_has_no_unit_of_its_own"),
    ("cond. 1, F5: the cutover leaves the old page on the port", D,
     [("        systemctl(\"stop\", page)\n        retire_old_page(settings)\n", "        systemctl(\"stop\", page)\n")],
     "TheDeploy.test_the_cutover_stops_the_page_the_show_started_itself_and_nothing_else"),
    ("cond. 1: the cutover signals any process named in the pid file", D,
     [('        if b"live/serve.py" not in Path(f"/proc/{number}/cmdline").read_bytes():\n            return\n', "")],
     "TheDeploy.test_the_cutover_stops_the_page_the_show_started_itself_and_nothing_else"),
    ("L2: a rename counts on one side", D, [('"diff", "--no-renames", ', '"diff", ')],
     "TheDeploy.test_a_rename_counts_on_both_sides"),
    ("L2: a change too long to read is cut and read", D, [('    if len(data) > DIFF_CAP:\n        return "show", True, True\n', '')],
     "TheDeploy.test_a_change_too_long_to_read_restarts_everything"),
    ("04 cond. 7: no daemon-reload", D, [('        systemctl("daemon-reload")\n    git("checkout"', '        pass\n    git("checkout"')],
     "TheDeploy.test_a_changed_unit_file_is_reloaded_before_any_restart"),
    # ----- no credential
    ("DoD: an address with a name accepted", D, [('if not url or "@" in url:', "if not url:")],
     "Credentials.test_an_address_with_a_name_is_refused"),
    ("DoD: the prompt not switched off", D, [('"GIT_TERMINAL_PROMPT": "0",\n                  "GIT_ASKPASS": "/bin/false", "SSH_ASKPASS": "/bin/false", ', "\n                  ")],
     "Credentials.test_reading_runs_without_a_prompt_or_a_credential_helper"),
    ("DoD: the credential helper not emptied", D, [('(["-c", "credential.helper=", "-c", "core.askPass=/bin/false"] if network else [])',
                                                    "([] if network else [])")],
     "Credentials.test_reading_runs_without_a_prompt_or_a_credential_helper"),
    # ----- by itself, L1
    ("DoD: auto without the comparison", D, [('        if newest == head() or newest in state.commits("failed"):',
                                              '        if newest in state.commits("failed"):')],
     "Records.test_polls_with_nothing_new_write_no_record_and_a_hold_writes_one"),
    ("DoD, L9: the failed list not read by auto", D, [('        if newest == head() or newest in state.commits("failed"):',
                                                       "        if newest == head():")],
     "ByItself.test_auto_deploys_a_new_head_and_ignores_the_same_and_a_failed_one"),
    ("DoD: the timer at 15 minutes", "infra/prod-server/agent-percent-deploy.timer", [("OnCalendar=*:0/5", "OnCalendar=*:0/15")],
     "ByItself.test_the_timer_looks_every_five_minutes_and_catches_up"),
    ("L1: ls-remote without its limit", D, [("seconds=LS_REMOTE_SECONDS, network=True)", "seconds=600, network=True)")],
     "ByItself.test_a_repository_that_does_not_answer_ends_the_run"),
    ("L1: an answer that is not one commit of main taken", D, [(r'    if len(lines) != 1 or not re.fullmatch(r"[0-9a-f]{40}\trefs/heads/main", lines[0]):',
                                                                "    if not lines:")],
     "ByItself.test_an_answer_that_is_not_one_commit_of_main_is_refused"),
    ("L1: a held lock ignored", D, [("        if not state.lock():\n", "        if not (state.lock() or True):\n")],
     "ByItself.test_a_held_lock_ends_the_run_at_once"),
    ("cond. 6: fetch without its limit", D, [('"+refs/heads/main:refs/remotes/origin/main", network=True)',
                                             '"+refs/heads/main:refs/remotes/origin/main", network=True, seconds=600)')],
     "ByItself.test_a_fetch_that_hangs_ends_the_run_as_unreachable"),
    ("cond. 6: the lock's descriptor inherited", D, [("        self.lock_fd = fd\n        return True",
                                                      "        os.set_inheritable(fd, True)\n        self.lock_fd = fd\n        return True"),
                                                     ("stdin=subprocess.DEVNULL)", "stdin=subprocess.DEVNULL, close_fds=False)")],
     "ByItself.test_a_killed_deploy_leaves_no_lock_behind_even_with_a_child_alive"),
    ("cond. 6: the unit's limit below the sum", "infra/prod-server/agent-percent-deploy.service",
     [("TimeoutStartSec=4200", "TimeoutStartSec=900")], "ByItself.test_the_units_time_limit_covers_every_bound_of_the_deploy"),
    ("cond. 6: git archive without its limit", D, [("stderr=subprocess.DEVNULL, env=git_env(), timeout=GIT_SECONDS)",
                                                    "stderr=subprocess.DEVNULL, env=git_env())")],
     "ByItself.test_every_child_has_a_time_limit"),
    ("04 cond. 2: the page started by setsid from the deploy", D, [('        return ["page"], systemctl("restart", page)',
                                                                     '        subprocess.Popen(["setsid", "true"])\n'
                                                                     '        return ["page"], systemctl("restart", page)')],
     "ByItself.test_every_child_has_a_time_limit"),
    ("DoD: a push in the operational space", D, [("OK, FAILED, REFUSED", "# then: git push origin HEAD\nOK, FAILED, REFUSED")],
     "NoPush.test_nothing_in_the_operational_space_pushes"),
    # ----- names, L8
    ("DoD: the lab's name written in", D, [('"--tag", settings.lab,', '"--tag", "agent-percent-lab",')],
     "Names.test_a_test_deploy_names_only_its_own_lab"),
    ("DoD, L8: the mark and the names apart", D, [('    if mark == "test" and any(public):\n', "    if False:\n")],
     "Names.test_the_mark_and_the_names_go_together"),
    ("L8: an odd spelling of the lab", D, [('    if not (settings.lab == PUBLIC_LAB or re.fullmatch(', "    if False and (settings.lab == PUBLIC_LAB or re.fullmatch("),
                                           ('        if code != 0 and mark == "test":', "        if False:")],
     "Names.test_the_mark_and_the_names_go_together"),
    ("L8: an odd spelling of the port", D, [('    if not (text.isascii() and text.isdigit() and not text.startswith("0") and int(text) <= 65535):',
                                             "    if False:"),
                                            ('        if code != 0 and mark == "test":', "        if False:")],
     "Names.test_the_mark_and_the_names_go_together"),
    # ----- hold, L7, L11
    ("DoD, L7: only the answer 1 holds", D, [('    if code != 0:\n        return "the disk is nearly full', '    if code == 1:\n        return "the disk is nearly full')],
     "Hold.test_a_monitor_that_fails_is_a_hold"),
    ("L7: a missing monitor does not hold", D, [('        return "the resource monitor is not in this checkout, so no image is built"', "        return None")],
     "Hold.test_a_missing_monitor_is_a_hold"),
    ("DoD: the hold checked after the build", D, [("    if lab:\n        reason = held(settings)", "    if False:\n        reason = held(settings)"),
                                                  ("            if not build(settings, target, build_folder):",
                                                   "            if not build(settings, target, build_folder) or held(settings):")],
     "Hold.test_a_hold_of_the_monitor_means_no_build_and_no_pull"),
    ("DoD, L10: a record for every held poll", D, [('            if state.read("held.json", {}).get("target") != target:', "            if True:")],
     "Hold.test_a_hold_of_the_monitor_means_no_build_and_no_pull"),
    ("the headroom rule removed", D, [("    if free < critical_free_gb() * 10 ** 9 + HEADROOM * size:", "    if False:")],
     "Hold.test_too_little_room_for_the_build_is_a_hold"),
    ("04 cond. 6, L11: a prune without the label", D, [('"--force", "--filter", "label=agent-percent.project=1", seconds=120)', '"--force", seconds=120)')],
     "Hold.test_a_pass_prunes_only_the_projects_dangling_images_and_the_build_never_pulls"),
    ("L11: a prune of all images", D, [('docker("image", "prune", "--force",', 'docker("image", "prune", "--force", "-a",')],
     "Hold.test_a_pass_prunes_only_the_projects_dangling_images_and_the_build_never_pulls"),
    ("DoD, L7: --pull on the build", D, [('"--pull=false", ', '"--pull", ')],
     "Hold.test_a_pass_prunes_only_the_projects_dangling_images_and_the_build_never_pulls"),
    ("L7: a rollback that builds", D, [('        docker("tag", f"{settings.lab}:previous", settings.lab)\n    switch(',
                                        '        build(settings, good, private_folder(state.folder / "build"))\n    switch(')],
     "Rollback.test_a_rollback_builds_nothing_and_takes_the_previous_image"),
    # ----- install
    ("DoD: @CHECKOUT@ left in a unit", D, [('text.replace("@CHECKOUT@", str(CHECKOUT)).replace(', 'text.replace(')],
     "Install.test_install_writes_the_settings_and_the_units_and_enables_the_timers_once"),
    ("DoD: the timers not enabled", D, [('        if not systemctl("enable", "--now", f"{wanted.unit(name)}.{kind}"):', "        if not True:")],
     "Install.test_install_writes_the_settings_and_the_units_and_enables_the_timers_once"),
    ("DoD: a second install doubles the units", D, [("        if target.is_file() and read_bytes(target) == new.encode():\n            continue\n        write(target, new)",
                                                     '        write(target, (target.read_text() if target.is_file() else "") + new)')],
     "Install.test_install_writes_the_settings_and_the_units_and_enables_the_timers_once"),
    ("04 cond. 8: every line of the show's settings copied", D, [("        if sep and key.strip() in SETTINGS_KEYS:", "        if sep:"),
                                                                 ('    text = "".join(f"{k}={values[k]}\\n" for k in SETTINGS_KEYS if k in values)',
                                                                  '    text = "".join(f"{k}={v}\\n" for k, v in values.items())')],
     "Install.test_install_writes_the_settings_and_the_units_and_enables_the_timers_once"),
    ("cond. 12: a changed value not written again", D, [("    if old != text.encode():", "    if old is None:")],
     "Install.test_a_changed_value_of_the_shows_settings_is_written_again"),
    ("cond. 16 (compliance 2): a refusal that prints the value", D,
     [('raise Refused("AGENT_PERCENT_PORT must be a plain port number such as 8028")',
       'raise Refused(f"AGENT_PERCENT_PORT must be a plain port number, not {text}")')],
     "Install.test_a_refused_install_prints_no_value"),
    ("cond. 16 (compliance 2): the settings file open to others first", D,
     [("os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)\n        os.fchmod(fd, 0o600)",
       "os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_CLOEXEC | os.O_NOFOLLOW, 0o644)\n        os.fchmod(fd, 0o644)")],
     "Install.test_the_settings_file_has_its_mode_before_any_value_is_written"),
    ("04 cond. 8: the unit reads the show's settings", "infra/prod-server/agent-percent-deploy.service",
     [("EnvironmentFile=%h/deploy.env", "EnvironmentFile=%h/show.env")], "Install.test_the_deploys_unit_reads_only_its_own_settings"),
    # ----- the viewer, the stand-in (cond. 7, L12)
    ("DoD: the stand-in answers 5xx", U, [('    if path in ("/", "/lab", "/cv"):\n        return 200,', '    if path in ("/", "/lab", "/cv"):\n        return 503,')],
     "Viewer.test_the_stand_in_answers_never_with_a_server_error"),
    ("DoD: index.html without the updating branch", "services/web/live/index.html", [("    if (news.updating) {", "    if (false) {")],
     "Viewer.test_the_page_shows_the_update_and_reloads_only_on_its_own_commit"),
    ("04 cond. 3: a reload on head", "services/web/live/index.html", [("const now = (await answer.json()).started;", "const now = (await answer.json()).head;")],
     "Viewer.test_the_page_shows_the_update_and_reloads_only_on_its_own_commit"),
    ("04 cond. 4: a failed update told as being updated", U,
     [('    True: ("The update failed", "The update of the show failed and was not undone. The show returns when a fix arrives."),',
       '    True: ("The show is being updated", "A new version of the show is being started. This page comes back by itself."),')],
     "Viewer.test_a_failed_update_is_told_as_a_failure"),
    ("cond. 7, L12: a slow client kept", U, [("            if left <= 0 or len(data) > HEAD_BYTES:", "            if len(data) > HEAD_BYTES:"),
                                             ("            self.request.settimeout(left)", "            self.request.settimeout(HEAD_SECONDS)")],
     "Viewer.test_a_slow_client_is_let_go"),
    ("cond. 7, L12: an oversized request line read", U, [('            if b"\\n" not in data and len(data) > LINE_BYTES:\n                return None', "            pass"),
                                                         ("        if len(line) > LINE_BYTES:\n            return None", "        if False:\n            return None")],
     "Viewer.test_an_oversized_request_line_is_refused"),
    ("cond. 7, L12: a path with .. echoed", U, [('    return 404, [("Content-Type", "text/plain")], b"Not found"',
                                                 '    return 404, [("Content-Type", "text/plain")], b"Not found: " + path.encode()')],
     "Viewer.test_every_other_path_is_a_fixed_404_that_echoes_nothing"),
    ("04 cond. 9: /deploys takes a path", "services/web/live/serve.py",
     [('        elif address.path == "/deploys":', '        elif address.path.startswith("/deploys"):'),
      ('            path = self.results / "deploys.json"\n', '            path = self.results / (address.path[9:] or "deploys.json")\n')],
     "Viewer.test_the_served_files_take_no_path_or_parameter"),
    # ----- the idea, L3
    ("DoD: no wait for the idea", D, [('    if not (idea_open() and agent_alive()):\n        return "none"', '    return "none"')],
     "Idea.test_an_idea_that_ends_within_the_limit_is_waited_for"),
    ("DoD, L3: the dead agent waited for", D, [("    if not (idea_open() and agent_alive()):", "    if not idea_open():"),
                                               ("    while idea_open() and agent_alive():", "    while idea_open():")],
     "Idea.test_an_open_idea_of_a_dead_agent_is_not_waited_for"),
    ("DoD: away() without the update", "services/runner/agent/agent.py",
     [('    if (RESULTS / "updating").exists():\n        raise Stop("Cut off by an update.", "update")\n', "")],
     "Idea.test_the_agent_names_the_update_as_the_reason"),
    ("L3: the whole notes file read", D, [("            notes.seek(max(0, size - IDEAS_TAIL))", "            notes.seek(0)")],
     "Idea.test_a_huge_or_broken_notes_file_is_read_by_its_tail_only"),
    ("L3: a broken last line read as an open idea", D, [("    except ValueError:\n        return False\n    return isinstance(last, dict)",
                                                         "    except ValueError:\n        return True\n    return isinstance(last, dict)")],
     "Idea.test_a_huge_or_broken_notes_file_is_read_by_its_tail_only"),
    ("L3: the wait on the wall clock", D, [("    deadline = time.monotonic() + IDEA_LIMIT\n    while idea_open() and agent_alive():\n        if time.monotonic() >= deadline:",
                                            "    deadline = time.time() + IDEA_LIMIT\n    while idea_open() and agent_alive():\n        if time.time() >= deadline:")],
     "Idea.test_the_wait_is_on_the_monotonic_clock"),
    # ----- health, L4, cond. 8
    ("DoD, cond. 8: part a always passes", D, [('    return "pass" if status == 200 and whole and headers.get("x-agent-percent") == "page" else "fail"',
                                                '    return "pass"')],
     "Health.test_a_the_stand_in_or_another_page_is_not_the_page"),
    ("DoD: part b always passes", D, [('    return "pass" if status == 200 and whole else "fail"', '    return "pass"')],
     "Health.test_b_the_story_must_be_json_and_the_picture_a_whole_jpeg_under_the_cap"),
    ("DoD: the story not read as JSON", D, [('    if not (isinstance(story, dict) and isinstance(story.get("events"), list)):\n        return "fail"',
                                              '    if False:\n        return "fail"')],
     "Health.test_b_the_story_must_be_json_and_the_picture_a_whole_jpeg_under_the_cap"),
    ("L4: a closed answer taken for a picture", D, [("                    whole = until is None", "                    whole = True")],
     "Health.test_b_the_story_must_be_json_and_the_picture_a_whole_jpeg_under_the_cap"),
    ("L4: an answer over its cap", D, [("                if len(data) > cap + 65536:\n                    break", "                pass"),
                                       ("whole and len(body) <= cap", "whole")],
     "Health.test_b_the_story_must_be_json_and_the_picture_a_whole_jpeg_under_the_cap"),
    ("L4: a slow answer read without a deadline", D, [("                if left <= 0:\n                    break\n                sock.settimeout(left)",
                                                       "                sock.settimeout(seconds)")],
     "Health.test_b_a_slow_answer_is_cut_by_the_probes_own_limit"),
    ("DoD: part c always passes", D, [('    return "pass" if running is True and ident == present[0] and present[1].get("agent-percent.lab-tree") == tree else "fail"',
                                       '    return "pass"')],
     "Health.test_c_the_lab_runs_the_image_of_the_deployed_tree"),
    ("DoD: part c without the image's id", D, [("running is True and ident == present[0] and ", "running is True and ")],
     "Health.test_c_the_lab_runs_the_image_of_the_deployed_tree"),
    ("L4: docker without its limit", D, [("PROBE_DOCKER if seconds is None else seconds", "600 if seconds is None else seconds")],
     "Health.test_c_a_daemon_that_hangs_is_cut_by_its_own_limit"),
    ("DoD: part d always passes", D, [('    if not isinstance(version, dict) or version.get("head") != commit:\n        return "fail"\n',
                                       "    return 'pass'\n")],
     "Health.test_d_the_show_reports_the_deployed_commit"),
    ("DoD: part d without started", D, [('    return "pass" if not started_too or version.get("started") == commit else "fail"', '    return "pass"')],
     "Health.test_d_the_show_reports_the_deployed_commit"),
    ("04 cond. 3: started compared for a change of documents", D, [('parts = health(settings, target, group, group != "nothing")',
                                                                    "parts = health(settings, target, group, True)")],
     "Rollback.test_a_document_change_moves_head_but_not_started"),
    ("L4: a unit stuck starting waited for without bound", D, [("        deadline = time.monotonic() + RESTART_SECONDS", "        deadline = time.monotonic() + 600")],
     "Health.test_a_unit_stuck_in_activating_is_waited_for_only_within_its_bound"),
    ("cond. 8: the stand-in logged as 200", D, [("                    status = 503", "                    status = 200")],
     "Health.test_the_probe_log_counts_the_stand_in_as_down"),
    # ----- rollback, L9, cond. 5, 10, 12
    ("DoD: rollback to the commit before", D, [("    good = last_good(state, target)", '    good = git("rev-parse", f"{target}~1").strip()')],
     "Rollback.test_a_broken_commit_rolls_back_to_the_last_good_one_and_is_not_retried"),
    ("DoD: the failed commit retried", D, [("            state.add(\"failed\", target, keep=target)\n            outcome = rollback(",
                                            "            outcome = rollback(")],
     "Rollback.test_a_broken_commit_rolls_back_to_the_last_good_one_and_is_not_retried"),
    ("04 cond. 4: a third try after a failed rollback", D, [('    stand_in_failed(settings, before, target)\n    fields["result"], fields["after"] = "rollback-failed", good',
                                                             '    switch(settings, target, group, False)\n    fields["result"], fields["after"] = "rollback-failed", good')],
     "Rollback.test_a_rollback_that_fails_too_leaves_the_failure_said_and_tries_nothing_more"),
    ("cond. 10: no health of the running commit", D, [('    if not state.commits("good") and before:', "    if False:")],
     "Rollback.test_the_first_deploy_takes_a_healthy_running_commit_as_the_last_good_one"),
    ("cond. 10: a failing running commit taken as good", D, [("        if passed(first):\n            state.add(\"good\", before)",
                                                              "        if True:\n            state.add(\"good\", before)")],
     "Rollback.test_the_first_deploy_without_a_healthy_running_commit_has_no_rollback"),
    ("cond. 12: the settings not named", D, [('    both_a = parts.get("a") == "fail" and again.get("a") == "fail"', "    both_a = False")],
     "Rollback.test_a_page_failing_on_both_commits_names_the_settings"),
    ("04 cond. 5: no recovery", D, [("        recovered = recover(settings, state)", "        recovered = None")],
     "Rollback.test_a_half_finished_deploy_is_finished_with_an_alarm"),
    ("04 cond. 5: the age test of 04 beside the lock", D, [("        if not state.lock():\n",
                                                           '        if not state.lock() and not (RESULTS / "updating").exists():\n')],
     "Rollback.test_a_live_deploy_that_runs_long_is_not_taken_for_a_dead_one"),
    ("L9: the lists not capped", D, [("        while len(found) > LIST_CAP:", "        while False:")],
     "Rollback.test_the_lists_are_capped_and_a_gone_commit_is_skipped"),
    ("L9: main's failed head dropped", D, [("            drop = next((c for c in found if c != keep), None)", "            drop = found[0]")],
     "Rollback.test_the_lists_are_capped_and_a_gone_commit_is_skipped"),
    ("L9: a gone commit taken", D, [('        if commit != besides and run(["git", "-C", str(CHECKOUT), "cat-file", "-e", f"{commit}^{{commit}}"], 20,\n'
                                     "                                     env=git_env(), check=False)[0] == 0:",
                                     "        if commit != besides:")],
     "Rollback.test_the_lists_are_capped_and_a_gone_commit_is_skipped"),
    # ----- the record, L6, L10, compliance 1
    # ----- round 2: every file the deploy reads survives any bytes (14-test.md, row 43)
    ("round 2: a commit list read as UTF-8 text", D,
     [('        words = data.decode("ascii", "replace").split()', '        words = data.decode().split()')], "Damaged.test_damaged_commit_lists_neither_stop_the_deploy_nor_bring_a_failed_commit_back"),
    ("round 2: a damaged commit list repaired without an alarm", D,
     [('                alarm(self, "warning", "state-damaged")\n', "")], "Damaged.test_damaged_commit_lists_neither_stop_the_deploy_nor_bring_a_failed_commit_back"),
    ("round 2: the damage alarm cleared by the deploy that found it", D,
     [('json.dumps(kept[-1:] if state.damaged else [])', '"[]"')], "Damaged.test_damaged_commit_lists_neither_stop_the_deploy_nor_bring_a_failed_commit_back"),
    ("round 2: a state JSON file of the wrong shape taken as it is", D,
     [("        return value if isinstance(value, type(default)) else default", "        return value")], "Damaged.test_damaged_or_misshapen_json_files_of_the_state_are_taken_as_empty"),
    ("round 2: a deeply nested state JSON file", D,
     [("        except (TypeError, ValueError, RecursionError):\n            return default\n        return value if",
       "        except (TypeError, ValueError):\n            return default\n        return value if")], "Damaged.test_damaged_or_misshapen_json_files_of_the_state_are_taken_as_empty"),
    ("round 2: an installed unit file read as text", D,
     [("        if target.is_file() and read_bytes(target) == new.encode():",
       "        if target.is_file() and target.read_text() == new:")], "Damaged.test_a_damaged_installed_unit_or_settings_file_is_written_again"),
    ("round 2: an installed unit file read as text when deciding to install", D,
     [("        if text and (not target.is_file() or read_bytes(target) != render(text, settings).encode()):",
       "        if text and (not target.is_file() or target.read_text() != render(text, settings)):")], "Damaged.test_a_damaged_installed_unit_or_settings_file_is_written_again"),
    ("round 2: the deploy's settings file read as text", D,
     [("    old = read_bytes(settings.deploy_env) if settings.deploy_env.is_file() and not settings.deploy_env.is_symlink() \\\n        else None\n    if old != text.encode():",
       "    old = settings.deploy_env.read_text() if settings.deploy_env.is_file() else None\n    if old != text:")], "Damaged.test_a_damaged_installed_unit_or_settings_file_is_written_again"),
    ("round 2: the agent's pid file read as text (the code before round 2)", D,
     [('        number = (read_bytes(RESULTS / "agent.pid", 20) or b"").strip()\n        return number.isdigit() and b"agent/agent.py" in Path(f"/proc/{int(number)}/cmdline").read_bytes()\n    except (OSError, ValueError):',
       '        number = (RESULTS / "agent.pid").read_text()[:20].strip()\n        return number.isdigit() and b"agent/agent.py" in Path(f"/proc/{number}/cmdline").read_bytes()\n    except OSError:')],
     "Damaged.test_damaged_files_of_the_show_are_read_as_nothing"),
    ("round 2, L12: the head's cap checked only before its last piece", U,
     [("        if min(ends) > HEAD_BYTES:", "        if False:")], "Viewer.test_a_head_over_its_cap_is_refused_however_it_arrives"),
    # ----- round 3: a file of another shape (a folder, a pipe, a link to nowhere) is read as missing and set aside
    # when written, never a crash, a wait or a write through a link (17-test.md, row 17)
    ("round 3: a pipe opened waiting for a writer", D,
     [("        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)", "        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)")],
     "Shapes.test_a_state_file_of_another_shape_neither_stops_nor_hangs_the_deploy "
     "Shapes.test_files_of_the_show_of_another_shape_are_read_as_nothing_and_never_waited_on"),
    ("round 3: nothing set aside", D,
     [("    aside = path.with_name(path.name + \".damaged\")\n    remove_tree(aside)\n    try:\n        path.rename(aside)\n"
       "    except OSError:\n        remove_tree(path)\n    return True", "    return False")],
     "Shapes.test_a_state_file_of_another_shape_neither_stops_nor_hangs_the_deploy "
     "Shapes.test_an_installed_unit_or_settings_file_of_another_shape_is_set_aside_and_written_again"),
    ("round 3: a folder emptied, not set aside", D,
     [("        path.rename(aside)\n", "        remove_tree(path)\n")],
     "Shapes.test_a_state_file_of_another_shape_neither_stops_nor_hangs_the_deploy"),
    ("round 3: a state file set aside without an alarm", D,
     [('            self.damaged = True\n            alarm(self, "warning", "state-damaged")\n        return path',
       "            self.damaged = True\n        return path")],
     "Shapes.test_a_state_file_of_another_shape_neither_stops_nor_hangs_the_deploy"),
    ("round 3: the lock opened as it stands", D,
     [('        fd = os.open(self.mend("lock"), os.O_RDWR | os.O_CREAT | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)',
       '        fd = os.open(self.folder / "lock", os.O_RDWR | os.O_CREAT | os.O_CLOEXEC, 0o600)')],
     "Shapes.test_a_state_file_of_another_shape_neither_stops_nor_hangs_the_deploy"),
    ("round 3: the record log appended as it stands", D,
     [('    log = state.mend("deploys.jsonl")', '    log = state.folder / "deploys.jsonl"'),
      ("    with open(os.open(log, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600), \"a\") as out:",
       '    with open(log, "a") as out:')],
     "Shapes.test_a_state_file_of_another_shape_neither_stops_nor_hangs_the_deploy"),
    ("round 3: the probe's log opened as it stands", D,
     [('Probe(settings, state.mend("probe.log"))', 'Probe(settings, state.folder / "probe.log")')],
     "Shapes.test_a_state_file_of_another_shape_neither_stops_nor_hangs_the_deploy"),
    ("round 3: a write over what stands in the way", D,
     [("    set_aside(new)\n    set_aside(path)\n    new.write_text(text)", "    set_aside(new)\n    new.write_text(text)")],
     "Shapes.test_an_installed_unit_or_settings_file_of_another_shape_is_set_aside_and_written_again"),
    ("round 3: the deploy's settings written over what stands in the way", D,
     [("        set_aside(settings.deploy_env)\n        set_aside(settings.deploy_env.with_name", "        set_aside(settings.deploy_env.with_name")],
     "Shapes.test_an_installed_unit_or_settings_file_of_another_shape_is_set_aside_and_written_again"),
    ("round 3: the show's settings read waiting on a pipe", D,
     [("    data = read_bytes(path)\n    if data is None:\n        raise Refused", "    data = path.read_bytes()\n    if data is None:\n        raise Refused")],
     "Shapes.test_an_installed_unit_or_settings_file_of_another_shape_is_set_aside_and_written_again"),
    ("round 3: the thresholds read as they stand", D,
     [('tomllib.loads(read_bytes(CHECKOUT / "infra" / "monitor" / "thresholds.toml").decode())',
       'tomllib.loads((CHECKOUT / "infra" / "monitor" / "thresholds.toml").read_text())')],
     "Shapes.test_files_of_the_show_of_another_shape_are_read_as_nothing_and_never_waited_on"),
    ("round 3: a marker that is a link to nowhere taken as no marker", D,
     [('        return {} if os.path.lexists(RESULTS / "updating") else None', '        return {} if (RESULTS / "updating").exists() else None')],
     "Shapes.test_files_of_the_show_of_another_shape_are_read_as_nothing_and_never_waited_on"),
    ("round 3: the marker removed as it stands", D,
     [('def remove_marker():\n    set_aside(RESULTS / "updating")\n', "def remove_marker():\n")],
     "Shapes.test_files_of_the_show_of_another_shape_are_read_as_nothing_and_never_waited_on"),
    ("round 3: the stand-in waits on a pipe for its marker", U,
     [("        fd = os.open(MARKER, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)", "        fd = os.open(MARKER, os.O_RDONLY | os.O_CLOEXEC)")],
     "Shapes.test_files_of_the_show_of_another_shape_are_read_as_nothing_and_never_waited_on"),
    ("L6: a stub's error text on the console", D, [('    code, _ = run(["systemctl", "--user", *args], SYSTEMCTL_SECONDS if seconds is None else seconds, check=False)\n    return code == 0',
                                                   '    done = subprocess.run(["systemctl", "--user", *args], capture_output=True, text=True, timeout=60)\n'
                                                   "    say(done.stderr.strip())\n    return done.returncode == 0")],
     "Records.test_no_private_value_reaches_any_output"),
    ("L6: the merge subject copied whole", D, [("    found = TICKET.search(subject)\n    return found[0] if found else None", "    return subject"),
                                               ('        "ticket": fields.get("ticket") if TICKET.fullmatch(str(fields.get("ticket"))) else None,',
                                                '        "ticket": fields.get("ticket"),')],
     "Records.test_no_private_value_reaches_any_output"),
    ("L6: a refusal that prints the home path", D, [("git -C {home_relative(CHECKOUT)} status", "git -C {CHECKOUT} status")],
     "Records.test_a_refusal_names_the_home_folder_as_tilde"),
    ("L6: public-check given the name", D, [('tool("public-check", env=', 'tool("public-check", settings.host, env=')],
     "ByItself.test_every_child_has_a_time_limit"),
    ("L10: a record for every poll", D, [('        if newest == head() or newest in state.commits("failed"):\n            return OK',
                                          '        if newest == head() or newest in state.commits("failed"):\n'
                                          '            record(state, {"result": "deployed"})\n            return OK')],
     "Records.test_polls_with_nothing_new_write_no_record_and_a_hold_writes_one"),
    ("L10: the record log not rotated", D, [("    if log.exists() and log.stat().st_size + len(line) > RECORDS_BYTES:", "    if False:")],
     "Records.test_the_record_log_rotates_and_the_page_shows_the_last_fifty"),
    ("L10: more than fifty on the page", D, [("[-(SHOWN_RECORDS - 1):]", "[-(SHOWN_RECORDS * 10):]")],
     "Records.test_the_record_log_rotates_and_the_page_shows_the_last_fifty"),
    ("cond. 16 (compliance 1): the snapshot kept after a crash", D, [("        remove_tree(folder)\n\n\ndef last_good", "        pass\n\n\ndef last_good")],
     "Records.test_the_snapshot_is_private_and_gone_on_every_way_out"),
    ("cond. 16 (compliance 1): a leftover not removed", D, [('        remove_tree(state.folder / "snapshot")\n        remove_tree(state.folder / "build")\n', "")],
     "Records.test_the_snapshot_is_private_and_gone_on_every_way_out"),
    ("cond. 16 (compliance 1): the snapshot open to others", D, [("    path.mkdir(mode=0o700)\n    path.chmod(0o700)", "    path.mkdir()")],
     "Records.test_the_snapshot_is_private_and_gone_on_every_way_out"),
    # ----- the page's unit: cond. 3 and 5
    ("cond. 3: the page taken out of show start, no fallback", SHOW,
     [('    if unit=$(page_unit); then\n        systemctl --user restart "$unit.service"\n        return\n    fi',
       '    unit=${AGENT_PERCENT_PAGE_UNIT}\n    systemctl --user restart "$unit.service"\n    return')],
     "Cutover.test_without_the_page_unit_the_show_starts_the_page_itself"),
    ("DoD (no gap): the page binds a port of its own", "services/web/live/serve.py",
     [("    passed = passed_socket()\n    if passed is None:", "    passed = None\n    if passed is None:")],
     "Cutover.test_the_page_answers_on_the_port_it_is_handed_with_the_queued_request"),
    ("DoD (no gap): the stand-in binds a port of its own", U,
     [("    passed = passed_socket()\n    if passed is not None:\n        return Server((ADDRESS, number), passed)\n", "")],
     "Cutover.test_the_stand_in_answers_on_the_port_it_is_handed_with_the_queued_request"),
    ("DoD (no gap): the page dies at once when stopped", "services/web/live/serve.py",
     [("    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=made.shutdown, daemon=True).start())\n", "")],
     "Cutover.test_the_page_finishes_a_request_under_way_when_stopped_and_the_next_takes_the_queue"),
    ("DoD (no gap): the stand-in dies at once when stopped", U,
     [("    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=stand_in.shutdown, daemon=True).start())\n", "")],
     "Cutover.test_the_stand_in_finishes_a_request_under_way_when_stopped_and_the_next_takes_the_queue"),
    ("DoD (no gap): the stand-in without the page's socket", "infra/prod-server/agent-percent-updating.service",
     [("Sockets=agent-percent-page.socket\n", "")],
     "Cutover.test_the_page_and_the_stand_in_share_one_held_port Install.test_install_writes_the_settings_and_the_units_and_enables_the_timers_once"),
    ("DoD (no gap): the port left out of the socket unit", D, [('.replace("@PORT@", settings.port_text)', "")],
     "Install.test_install_writes_the_settings_and_the_units_and_enables_the_timers_once"),
    ("DoD (no gap): the show's stop closes the port during a deploy", SHOW,
     [('        if [ -f "$results/updating" ]; then  # the deploy', '        if false; then  # the deploy')],
     "Cutover.test_while_the_deploy_updates_the_show_its_stop_keeps_the_port"),
    ("cond. 5: the remedy does not reach a hung page", SHOW, [('        systemctl --user restart "$unit.service"', '        systemctl --user start "$unit.service"')],
     "Cutover.test_with_the_page_unit_the_show_restarts_it_and_its_stop_stops_it"),
    ("cond. 5: the show's stop leaves the page's unit", SHOW, [('            systemctl --user --no-block stop "$unit.socket" "$unit.service" || true', "            true")],
     "Cutover.test_with_the_page_unit_the_show_restarts_it_and_its_stop_stops_it"),
    # ----- AP-53: the snapshot accounts for every entry (checks A to K and conditions 1, 2, 7 of runs/AP-53/03-plan-decision.md)
    ("AP-53 A: a file that cannot be opened is left out without a word", D,
     [("    except OSError as error:\n        return error.errno in GONE\n    try:\n        with os.fdopen",
       "    except OSError as error:\n        return True\n    try:\n        with os.fdopen")],
     S + "test_an_unreadable_results_file_is_named_and_the_check_is_not_ok"),
    ("AP-53 B: a snapshot that copied everything is never ok", D,
     [('("ok" if not fields.get("not_copied") else "not-run") if code == 0', '"not-run" if code == 0')],
     S + "test_a_deploy_that_copied_everything_records_ok_and_an_empty_list"),
    ("AP-53 C: the skip list of the deploy lacks watched", D,
     [('"live.new", "watched", "beat.json"}  # the same', '"live.new", "beat.json"}  # the same')],
     S + "test_the_snapshot_skips_what_results_check_skips_by_behaviour " + S + "test_the_snapshot_copies_exactly_the_expected_set"),
    ("AP-53 D, cond. 1: in skipped whatever its type", D,
     [("(folder and name.name in SKIPPED_TOP_FOLDERS)", "name.name in SKIPPED_TOP_FOLDERS")],
     S + "test_the_snapshot_skips_what_results_check_skips_by_behaviour " + S + "test_the_snapshot_copies_exactly_the_expected_set"),
    ("AP-53 E: a folder that cannot be listed is dropped", D,
     [("            if error.errno not in GONE:\n                missed.append(relative)\n            continue",
       "            continue")],
     S + "test_an_unreadable_folder_is_named_as_the_folder"),
    ("AP-53 F: a link followed by the listing", D,
     [("mode = entry.stat(follow_symlinks=False).st_mode", "mode = entry.stat().st_mode")],
     S + "test_a_link_a_pipe_and_a_dangling_link_are_named_and_never_opened"),
    ("AP-53 F, cond. 2: the open waits for a pipe", D,
     [("fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)",
       "fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)")],
     S + "test_a_link_a_pipe_and_a_dangling_link_are_named_and_never_opened"),
    ("AP-53 F, cond. 2: the open follows a link", D,
     [("fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)",
       "fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)")],
     S + "test_a_link_a_pipe_and_a_dangling_link_are_named_and_never_opened"),
    ("AP-53 G: a partial copy stays in the snapshot", D,
     [("        target.unlink(missing_ok=True)\n        return error.errno in GONE\n", "        return error.errno in GONE\n")],
     S + "test_a_failed_copy_is_named_and_leaves_no_partial_file"),
    ("AP-53 H: a vanished entry is named", D,
     [("        target.unlink(missing_ok=True)\n        return error.errno in GONE\n", "        target.unlink(missing_ok=True)\n        return False\n")],
     S + "test_an_entry_that_vanishes_during_the_copy_is_not_a_loss"),
    ("AP-53 I: the name is absolute", D,
     [("    text = os.fsencode(str(relative))", "    text = os.fsencode(str(RESULTS / relative))")],
     S + "test_the_names_are_escaped_cut_capped_and_relative"),
    ("AP-53 I: the name is not cut", D, [(")[:NAME_CUT]\n", ")\n")], S + "test_the_names_are_escaped_cut_capped_and_relative"),
    ("AP-53 I: every name listed", D, [("missed[:NAMES_SHOWN]", "missed")], S + "test_the_names_are_escaped_cut_capped_and_relative"),
    ("AP-53 J: a loss found is not-run when something was left out", D,
     [('else "failed" if code == 1 else "not-run"', 'else "failed" if code == 1 and not fields.get("not_copied") else "not-run"')],
     S + "test_a_failed_comparison_wins_and_a_check_that_did_not_run_is_not_run"),
    ("AP-53 K: another key for the count", D, [('"not_copied_count": len(missed)', '"not_copied_total": len(missed)')],
     S + "test_the_checks_of_a_record_have_these_keys_and_a_deploy_without_a_snapshot_has_none"),
    ("AP-53 cond. 2: a large file linked without an open", D,
     [("    path, target = RESULTS / name, folder / name\n",
       "    path, target = RESULTS / name, folder / name\n    if path.lstat().st_size > SNAPSHOT_COPY:\n"
       "        target.parent.mkdir(parents=True, exist_ok=True)\n        os.link(path, target)\n        return True\n")],
     S + "test_a_large_unreadable_file_is_named_and_not_linked"),
    ("AP-53 cond. 7: a rollback drops the names", D,
     [("    missed = missed if isinstance(missed, list) else None", '    missed = missed if isinstance(missed, list) and fields.get("results_check") else None')],
     S + "test_a_rollback_keeps_what_the_snapshot_left_out_and_no_verdict"),
    # ----- AP-68: the units a merge adds (the cases of runs/AP-68/01-plan.md; a whole old script instead of a replacement)
    ("AP-68 U1: 1d985de's script after the merge", D, OLD, N + "test_u1_a_merge_that_adds_a_timer_ends_with_it_on"),
    ("AP-68 U2: 1d985de's script as the fix", D, OLD,
     N + "test_u2_the_server_of_today_is_repaired_by_the_run_after_the_fix_arrives"),
    ("AP-68 U3: cause 1 put back, no file installed", D,
     [("        with contextlib.suppress(OSError):  # a file that could not be written is found again below\n"
       "            install_units(settings, commit)\n", "")],
     N + "test_u3_cause_1_units_the_old_list_lacked_are_installed_by_the_next_run"),
    ("AP-68 U4, U23: cause 2 put back, nothing new ends the run before the units are looked at", D,
     [(SETTLE, "        recovered ="),
      ("            return OK\n        target_text = newest\n",
       "            return OK\n        target_text = newest\n    settle_units(settings, state)\n")],
     N + "test_u4_cause_2_a_run_with_nothing_new_repairs_a_missing_unit"),
    ("AP-68 U5: cause 3 put back, no timer switched on", D, [("        for timer in due:\n", "        for timer in ():\n")],
     N + "test_u5_cause_3_a_timer_that_was_never_switched_on_is_switched_on"),
    ("AP-68 U6: the result of enable ignored", D,
     [('                wrong.append(f"{timer} is not switched on")\n', "                on.append(timer)\n")],
     N + "test_u6_a_timer_that_cannot_be_enabled"),
    ("AP-68 U10: a failure told at every poll", D,
     [('        if not any(a.get("kind") == "units-failed" and a.get("commit") == commit for a in alarms):\n',
       "        if True:\n")],
     N + "test_u6_a_timer_that_cannot_be_enabled"),
    ("AP-68 U7: the result of the reload ignored", D,
     [('            wrong.append("the manager did not reload")\n', "            pass\n")],
     N + "test_u7_a_reload_that_fails"),
    ("AP-68 U8: a file that could not be written counted as success", D,
     [('            wrong.append("a unit file is missing or different")\n', "            pass\n")],
     N + "test_u8_a_unit_folder_that_cannot_be_written"),
    ("AP-68 U9: the error in the switch not caught", D,
     [("    except OSError:  # some files may be written already", "    except ZeroDivisionError:  # some files may be written already")],
     N + "test_u9_a_unit_that_cannot_be_written_during_a_deploy_of_the_show"),
    ("AP-68 cond. 3: no reload after a caught error", D,
     [('        say("a unit could not be written; the deploy goes on", True)\n        touched = True\n',
       '        say("a unit could not be written; the deploy goes on", True)\n        touched = False\n')],
     N + "test_u9_what_was_written_before_the_failure_is_reloaded_before_the_restart"),
    ("AP-68 cond. 2: a hold hides a failed repair", D,
     [("        return ended(state, deploy(", "        return (lambda _, code: code)(state, deploy(")],
     N + "test_condition_2_a_failed_repair_wins_over_every_other_end_of_the_run"),
    ("AP-68 cond. 2: an unreachable repository hides a failed repair", D,
     [("        return ended(state, UNREACHABLE)", "        return UNREACHABLE")],
     N + "test_condition_2_a_failed_repair_wins_over_every_other_end_of_the_run"),
    ("AP-68 cond. 2: a refusal hides a failed repair", D,
     [("        return ended(state, REFUSED)", "        return REFUSED")],
     N + "test_condition_2_a_failed_repair_wins_over_every_other_end_of_the_run"),
    ("AP-68 U22: the units looked at only when nothing is new", D,
     [(SETTLE, "        recovered ="),
      ("            return OK\n        target_text = newest\n",
       "            settle_units(settings, state)\n            return OK\n        target_text = newest\n")],
     N + "test_condition_2_a_failed_repair_wins_over_every_other_end_of_the_run"),
    ("AP-68 U11: no quiet return", D,
     [('        if not due and not note.get("open") and not install_units_needed(settings, commit):\n', "        if False:\n")],
     N + "test_u11_quiet_runs_call_nothing_and_change_no_file"),
    ("AP-68 U12: a repair restarts the show", D,
     [('            wrong.append("the manager did not reload")\n',
       '            wrong.append("the manager did not reload")\n        restart(settings, "show")\n')],
     N + "test_u12_a_repair_restarts_nothing"),
    ("AP-68 U13: the same commit by hand goes through the health check", D,
     [(SETTLE, '        if command == "auto":\n            settle_units(settings, state)\n        recovered ='),
      ("    if target == before:  # its", "    if target == before and not install_units_needed(settings, target):  # its")],
     N + "test_u13_a_repair_while_the_page_is_unwell_rolls_nothing_back"),
    ("AP-68 U14, U15: `on` ignored", D, [("if timer not in on and timer not in BY_HAND\n", "if timer not in BY_HAND\n")],
     N + "test_u14_a_timer_turned_off_by_a_person_stays_off"),
    ("AP-68 U16: BY_HAND empty", D, [('BY_HAND = ("deploy.timer", "monitor.timer")', "BY_HAND = ()")],
     N + "test_u16_a_monitor_turned_off_is_not_switched_on_by_a_lost_note"),
    ("AP-68 U19: `on` not cut to TIMERS", D, [("    on = [timer for timer in TIMERS if timer in on]\n", "")],
     N + "test_u19_a_timer_removed_by_a_merge_and_added_again_is_switched_on_again"),
    ("AP-68 U20: `open` written only at the end", D,
     [('        state.write("units.json", json.dumps({"on": on, "open": True}))\n', "")],
     N + "test_u20_a_run_killed_at_the_reload_is_finished_by_the_next"),
    ("AP-68 U21: the type of `on` not checked", D,
     [('    on = note.get("on") if isinstance(note.get("on"), list) else []\n', '    on = note.get("on", [])\n')],
     N + "test_u21_a_note_of_the_wrong_shape_is_read_as_missing"),
    ("AP-68 U21: units.json read plainly", D,
     [('    note = state.read("units.json", {})\n    on =',
       '    note = json.loads((state.folder / "units.json").read_text()) if (state.folder / "units.json").exists() else {}\n'
       "    on =")],
     "Shapes.test_a_state_file_of_another_shape_neither_stops_nor_hangs_the_deploy"),
    ("AP-68 U21: units.json of any type of JSON", D,
     [("        return value if isinstance(value, type(default)) else default", "        return value")],
     "Damaged.test_damaged_or_misshapen_json_files_of_the_state_are_taken_as_empty"),
    ("AP-68 U24: the units of a failed commit installed", D,
     [('    if commit is None or commit in state.commits("failed"):\n        return\n', "    if commit is None:\n        return\n")],
     N + "test_u24_the_units_of_a_failed_commit_are_not_installed"),
    ("AP-68 U25: the public prefix in a test", D,
     [('systemctl("enable", "--now", f"{settings.unit(name)}.{kind}", seconds', 'systemctl("enable", "--now", f"{PUBLIC_UNITS}-{name}.{kind}", seconds')],
     N + "test_u25_a_test_names_only_its_own_units_and_writes_only_in_its_folder"),
    ("AP-68 U26: the caught error printed", D,
     [("    except OSError:  # some files may be written already", "    except OSError as error:  # some files may be written already"),
      ('        say("a unit could not be written; the deploy goes on", True)\n', "        say(str(error), True)\n")],
     N + "test_u9_a_unit_that_cannot_be_written_during_a_deploy_of_the_show"),
    ("AP-68 U27: a timer that a restart of the server does not start", "infra/prod-server/agent-percent-board-status.timer",
     [("WantedBy=timers.target\n", "")], N + "test_u27_every_timer_is_started_again_after_a_restart_of_the_server"),
    ("AP-68: an install by hand not noted", D,
     [('    state.write("units.json", json.dumps({"on": list(TIMERS), "open": bool(note.get("open"))}))\n', "")],
     N + "test_an_install_by_hand_switches_every_timer_on_and_notes_it"),
    # ----- AP-77: the development-state exporter installed by the deploy
    ("AP-77 item 1: the lists without the two units", D,
     [('    "devstate.service": "infra/prod-server/agent-percent-devstate.service",\n'
       '    "devstate.timer": "infra/prod-server/agent-percent-devstate.timer",\n', ""),
      ('"board-status.timer", "devstate.timer")', '"board-status.timer")'),
      ("NOT_YET_INSTALLED = {}  #", 'NOT_YET_INSTALLED = {"infra/prod-server/agent-percent-devstate.service": "AP-77",\n'
       '                     "infra/prod-server/agent-percent-devstate.timer": "AP-77"}  #')],
     DV + "test_the_lists_install_the_exporter_and_switch_its_timer_on_automatically "
     + DV + "test_a_merge_that_adds_the_exporter_is_installed_by_the_next_poll_and_restarts_nothing"),
    ("AP-77 item 1: the exporter's timer in BY_HAND", D,
     [('BY_HAND = ("deploy.timer", "monitor.timer")', 'BY_HAND = ("deploy.timer", "monitor.timer", "devstate.timer")')],
     DV + "test_the_lists_install_the_exporter_and_switch_its_timer_on_automatically "
     + DV + "test_a_merge_that_adds_the_exporter_is_installed_by_the_next_poll_and_restarts_nothing"),
    ("AP-77 item 1: one exporter unit left in NOT_YET_INSTALLED", D,
     [("NOT_YET_INSTALLED = {}  #", 'NOT_YET_INSTALLED = {"infra/prod-server/agent-percent-devstate.timer": "AP-77"}  #')],
     "Install.test_every_unit_file_of_the_folders_is_installed_and_every_timer_enabled "
     + DV + "test_the_lists_install_the_exporter_and_switch_its_timer_on_automatically"),
    ("AP-77 item 1: a timer switched on at every poll", D,
     [("        due = [timer for timer in TIMERS if timer not in on and timer not in BY_HAND",
       "        due = [timer for timer in TIMERS if timer not in BY_HAND")],
     DV + "test_a_timer_a_person_turned_off_stays_off_also_when_a_merge_changes_it"),
    ("AP-77 item 2: the change holds one comment line in the exporter's timer", "infra/prod-server/test_deploy.py",
     [('"runs/AP-77/07-build.md"]', '"runs/AP-77/07-build.md", DEV_TIMER]')],
     DV + "test_this_changes_own_paths_restart_nothing_and_a_changed_exporter_unit_restarts_the_show"),
    ("AP-77 item 3: no markers folder of its own for the test copy", D,
     [('    if "tools/devstate.py export" in text:  # the exporter\'s own unit only: its markers and lock, never the live ones (AP-77)\n'
       "        extra.append(f\"Environment=AGENT_PERCENT_DEV_STATE={settings.state / 'dev'}\")\n", "")],
     DV + "test_a_test_render_gives_the_exporter_its_own_markers_folder_and_a_live_render_does_not"),
    ("AP-77 item 3: a markers folder in a live render too", D,
     [("    if settings.live_paths():\n        return text\n",
       '    if settings.live_paths():\n        return text.replace("[Service]\\n", "[Service]\\nEnvironment=AGENT_PERCENT_DEV_STATE=/x\\n", 1)\n')],
     DV + "test_a_test_render_gives_the_exporter_its_own_markers_folder_and_a_live_render_does_not"),
    ("AP-77 item 3: the test names without the exporter's", D,
     [('NAMED = "|".join(sorted({role.split(".")[0] for role in UNIT_FILES}, key=len, reverse=True))',
       'NAMED = "show|page|updating|deploy|monitor|board-status"')],
     DV + "test_a_test_copy_names_only_test_units_for_every_unit_the_deploy_installs"),
    ("AP-77 item 3: the live clean-up without devstate.service in ROLES", LIVE,
     [('"oneshot.service", "devstate.service", "devstate.timer")', '"oneshot.service", "devstate.timer")')],
     DV + "test_the_live_suites_clean_up_disables_stops_and_removes_both_exporter_units"),
    ("AP-77 item 3: the live clean-up without devstate.timer in ROLES", LIVE,
     [('"oneshot.service", "devstate.service", "devstate.timer")', '"oneshot.service", "devstate.service")')],
     DV + "test_the_live_suites_clean_up_disables_stops_and_removes_both_exporter_units"),
    ("AP-77 item 3: the live clean-up does not disable devstate.timer", LIVE,
     [('("deploy.timer", "monitor.timer", "devstate.timer")', '("deploy.timer", "monitor.timer")')],
     DV + "test_the_live_suites_clean_up_disables_stops_and_removes_both_exporter_units"),
    ("AP-77 item 3: the live clean-up does not stop devstate.service", LIVE,
     [('"fixture.service",\n                     "devstate.service"):', '"fixture.service"):')],
     DV + "test_the_live_suites_clean_up_disables_stops_and_removes_both_exporter_units"),
    # ----- AP-77 item 5 (runs/AP-77/04-decision.md, condition 3): the page and the exporter share the test folder
    ("AP-77 item 5: the page unit has no test markers line", D,
     [('    if "services/web/live/serve.py" in text:  # the page\'s own unit: /dev-state reads the test exporter\'s folder (AP-77)\n'
       "        extra.append(f\"Environment=AGENT_PERCENT_DEV_STATE={settings.state / 'dev'}\")\n", "")],
     DV + "test_a_test_render_gives_the_page_and_the_exporter_the_same_markers_folder_and_a_live_page_none"),
    ("AP-77 item 5: the page unit has a markers line in a live render", D,
     [("    if settings.live_paths():\n        return text\n",
       '    if settings.live_paths():\n        return (text.replace("[Service]\\n", "[Service]\\nEnvironment=AGENT_PERCENT_DEV_STATE=/x\\n", 1)\n'
       '                if "services/web/live/serve.py" in text else text)\n')],
     DV + "test_a_test_render_gives_the_page_and_the_exporter_the_same_markers_folder_and_a_live_page_none"),
    ("AP-77 item 2: a change to the page added to this change's own paths", "infra/prod-server/test_deploy.py",
     [('"runs/AP-77/07-build.md"]', '"runs/AP-77/07-build.md", "services/web/live/serve.py"]')],
     DV + "test_this_changes_own_paths_restart_nothing_and_a_changed_exporter_unit_restarts_the_show"),
    ("AP-77 item 5: step 3b stops the test exporter's timer", LIVE,
     [("            time.sleep(1)\n        shown =", '            time.sleep(1)\n        systemctl("stop", f"{P}-devstate.timer")\n        shown =')],
     DV + "test_the_live_suites_step_3b_keeps_the_test_exporter_on_and_finds_its_file_beside_its_markers"),
    ("AP-77 item 5: step 3b looks for the file in the test results", LIVE,
     [('(self.state / "dev" / "dev-state.json").is_file()', '(self.results / "dev-state.json").is_file()')],
     DV + "test_the_live_suites_step_3b_keeps_the_test_exporter_on_and_finds_its_file_beside_its_markers"),
    ("AP-77 item 5: the exporter's files under the test results not looked for", LIVE,
     [('not [name for name in os.listdir(self.results) if "dev-state" in name]', "True")],
     DV + "test_the_live_suites_step_3b_keeps_the_test_exporter_on_and_finds_its_file_beside_its_markers"),
    ("AP-77 item 5: the show deploy's results check not required ok", LIVE,
     [('check("the show deploy\'s results check is ok", record.get("checks", {}).get("results_check") == "ok",',
       'check("the show deploy\'s results check is ok", record.get("checks", {}).get("results_check") != "failed",')],
     DV + "test_the_live_suites_show_and_page_deploys_require_results_check_ok_with_the_exporter_on"),
    ("AP-77 item 5: the page deploy's results check not required ok", LIVE,
     [('check("the page deploy\'s results check is ok", record.get("checks", {}).get("results_check") == "ok",',
       'check("the page deploy\'s results check is ok", True,')],
     DV + "test_the_live_suites_show_and_page_deploys_require_results_check_ok_with_the_exporter_on"),
    ("AP-77 item 5: the exporter's timer not looked at in step 6", LIVE,
     [('        self.exporter_on("6")\n', "")],
     DV + "test_the_live_suites_show_and_page_deploys_require_results_check_ok_with_the_exporter_on"),
    # ----- L5: the monitor's cost
    ("L5: a round that burns 1.5 s", "infra/monitor/monitor.py",
     [("    def measure(self, state, now, costly):\n",
       "    def measure(self, state, now, costly):\n        _began = time.process_time()\n"
       "        while time.process_time() - _began < 1.5:\n            pass\n")],
     "Monitor.test_an_hour_with_a_full_history_stays_under_one_percent_of_a_core "
     "Monitor.test_a_costly_round_with_many_checkouts_and_scratch_entries_stays_in_its_budget"),
]

# Cases of the limits table and the conditions without a mutation of their own, and why.
NOT_MUTATED = [
    ("round 2: a deeply nested marker (the deploy's and the stand-in's reading)",
     "both read at most 4 KB of it, which the decoder takes without running out of stack (the test feeds 100 000 "
     "brackets and 4 KB arrive), so dropping their RecursionError catch changes nothing a test can see; the catch stays "
     "as a defence. The state's JSON files are read up to 1 MB, where it does fire: mutation 'a deeply nested state "
     "JSON file'"),
    ("L1: a merge during a running deploy is taken by the first poll after it",
     "the same code as a held lock and auto's comparison: their mutations (L1: a held lock ignored; DoD: auto without the "
     "comparison) break it, and ByItself.test_a_merge_during_a_deploy_is_taken_by_the_first_poll_after_it runs it"),
    ("L7: the show's own marker results/disk-hold",
     "the deploy reads it only through `monitor.py allows-build`, whose reading of the marker is AP-40's mutation "
     "'a build that ignores the marker' in infra/monitor/seen_to_fail.py; Hold.test_the_marker_of_the_show_alone_is_a_hold runs it"),
    ("L7: a hold written after the check and before the build",
     "a race with the monitor that a test cannot order; the build is bounded by 600 s and the headroom rule, and the "
     "monitor alarms a critical disk itself (README, L7)"),
    ("cond. 1, cond. 2 (04), cond. 9: the real manager",
     "proven by test_deploy_live.py on the real user manager with test names, its failing half shown there (the plan-02 "
     "stand-in inside ExecStop, a process started from a oneshot unit); its output is in runs/AP-24/11-build.md"),
    ("cond. 5 (monitor's side): with the marker the monitor restarts nothing",
     "AP-40's file: its mutation is in infra/monitor/seen_to_fail.py (AP-24 cond. 5: the deploy's marker not read)"),
    ("round 3: the regular-file check of open_regular and of the stand-in's marker",
     "a folder already fails to read and a pipe opened without blocking reads as empty, so without the check the tests "
     "see the same; the check stays for a device (a link to /dev/zero would be read without end), which a test cannot "
     "offer safely"),
    ("AP-68 U1: every unit file of the folder counted as known (retired by AP-77)",
     "that broken version put the development state's units into the lists, which AP-77 does on purpose; the lists are "
     "now held by AP-77 item 1's own versions (the lists without the two units, the timer in BY_HAND, one unit left "
     "in NOT_YET_INSTALLED)"),
    ("AP-77 item 3: the live suite's test exporter ran by its timer with result success",
     "only the real user manager runs the unit: test_deploy_live.py step 3b reads Result, ExecMainStatus and NRestarts "
     "of its test copy (heavy step H1, the coordinator's); a broken copy there would need a second heavy run"),
    ("AP-77 item 5: results_check ok on the real manager with the test exporter writing",
     "only the live suite (heavy step H1) runs the deploys with the exporter's timer on; the offline mutation 'AP-77 item 5: "
     "the show deploy's results check not required ok' and its page twin show the suite's check failing on another word, "
     "and AP-82's own seen-to-fail script shows results-check passing over an export; a live broken run would need a "
     "second heavy turn (runs/AP-77/04-decision.md)"),
]

# No bytecode: a cache of the unchanged file could stand in for the broken one (AP-68).
PYTHON, ENV = [sys.executable, "-B", "-W", "ignore"], {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
COPY = ["infra", "services", "tools", "docs/templates", ".claude/settings.json", "README.md"]


def ignore(folder, names):
    return [n for n in names if n in ("results", "__pycache__")]


def copy(tree):
    for part in COPY:
        source, target = REPO / part, tree / part
        target.parent.mkdir(parents=True, exist_ok=True)
        (shutil.copytree(source, target, ignore=ignore) if source.is_dir() else shutil.copy(source, target))


def pick(argv):
    """The mutations an argument list asks for, and the words that name the part; None when the part makes no sense."""
    part, names = "", argv
    index, count = 1, 1
    if argv[:1] == ["--part"]:
        index, _, count = (argv[1] if len(argv) > 1 else "").partition("/")
        if not (index.isascii() and index.isdigit() and count.isascii() and count.isdigit()):
            return None
        index, count, names = int(index), int(count), argv[2:]
        part = f"part {index}/{count}: "
    if not 1 <= index <= count:
        return None
    chosen = [m for m in MUTATIONS if not names or any(a in m[0] for a in names)][index - 1::count]
    return (chosen, part) if chosen else None


def main(argv):
    picked = pick(argv)
    if picked is None:
        print("nothing to run: a part is <i>/<n> with i from 1 to n, and a name must match a mutation")
        return 2
    chosen, part = picked
    tests = sorted({t for m in chosen for t in m[3].split()})
    with tempfile.TemporaryDirectory() as folder:  # the copy, unchanged, passes every test named: a failure below is the mutation's
        copy(Path(folder))
        done = subprocess.run([*PYTHON, "-m", "unittest", *[T + t for t in tests]], env=ENV,
                              cwd=Path(folder) / "infra" / "prod-server", capture_output=True, text=True)
        print(f"unchanged copy: {len(tests)} tests, {done.stderr.strip().splitlines()[-1]}", flush=True)
        if done.returncode != 0:
            print(done.stderr[-3000:])
            return 2
    failed_to_fail = 0
    for name, path, replacements, tests in chosen:
        with tempfile.TemporaryDirectory() as folder:
            tree = Path(folder)
            copy(tree)
            file = tree / path
            text = file.read_text()
            if isinstance(replacements, Path):
                text, replacements = replacements.read_text(), []
            for old, new in replacements:
                assert text.count(old) == 1, (name, old, text.count(old))
                text = text.replace(old, new)
            file.write_text(text)
            try:  # a test that runs past the limit has caught a lost bound: CI's job limit ends it the same way
                done = subprocess.run([*PYTHON, "-m", "unittest", *[T + t for t in tests.split()]], env=ENV,
                                      cwd=tree / "infra" / "prod-server", capture_output=True, text=True, timeout=MUTATION_SECONDS)
                tail = (done.stderr.strip().splitlines() or ["(no output)"])[-1]
                caught = done.returncode != 0
            except subprocess.TimeoutExpired:
                tail, caught = f"ran past {MUTATION_SECONDS} s (the test alone takes under 300 s)", True
            failed_to_fail += not caught
            print(f"{'FAILS' if caught else 'PASSES (not caught)'} | {name} | {tests} | {tail}", flush=True)
    print(f"{part}{len(chosen)} mutations, {failed_to_fail} not caught")
    for case, reason in NOT_MUTATED if not argv else []:
        print(f"no mutation of its own | {case} | {reason}")
    return 1 if failed_to_fail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
