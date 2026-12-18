"""Seen to fail (RULES.md section 3; condition 8 of runs/AP-25/03-plan-decision.md and the conditions of 06): every broken
version of the plan's tables is put into a copy of the checkout, after asserting that each text it replaces occurs
exactly once there, and the tests named with it must fail. Last, the unchanged copy must pass every named test.

Light: unit tests only, in temporary folders; no browser, no page server, no service. The page's broken versions that
need a browser are in page_check.py.

Run: python3 runs/AP-25/evidence/mutations.py [name ...]   (from the checkout; prints fixed words, test names and the
assertion lines of the failures; output that the private-data scan would refuse is withheld, never printed)
Exit 1 when a broken version is not caught or the unchanged copy fails."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKOUT = HERE.parents[2]
sys.path.insert(0, str(CHECKOUT / "tools"))
import check_private  # noqa: E402

D, T, S, I = "tools/devstate.py", "tools/tests/test_devstate.py", "services/web/live/serve.py", \
    "services/web/live/index.html"
TIMER = "infra/prod-server/agent-percent-devstate.timer"
M = "tools.tests.test_devstate."

# (name, the plan's row it breaks, [(file, old, new), ...], [tests that must fail])
BREAKS = [
    # DoD 1
    ("1a the tokens rule after the working rule", "DoD 1 (a)",
     [(D, '    if tokens == "over":\n', '    if tokens == "over" and not working:\n')],
     ["Item1OneLine.test_tokens_win_over_working"]),
    ("1c an unreadable /proc gives resting", "DoD 1 (c)",
     [(D, "        entries = os.listdir(proc)\n    except OSError:\n        return None\n",
       "        entries = os.listdir(proc)\n    except OSError:\n        return False\n")],
     ["Item1OneLine.test_unknown_never_guessed"]),
    ("1d the process check counts a session that ended", "DoD 3 (b)",
     [(D, "            continue  # it ended meanwhile, or it is a zombie\n",
       "            return True  # it ended meanwhile, or it is a zombie\n")],
     ["Item1OneLine.test_a_session_that_ended_is_no_session"]),
    ("1e a -p or --print process counts as a session", "plan, sources: session alive",
     [(D, '        if b"-p" in arguments or b"--print" in arguments:\n', "        if False:\n")],
     ["Item1OneLine.test_a_print_session_or_one_elsewhere_or_of_another_user_is_no_session"]),
    ("1f an unreadable working folder of a session gives resting", "condition 3 of 03",
     [(D, "            cwd = os.readlink(os.path.join(folder, \"cwd\"))\n        except (FileNotFoundError, "
          "ProcessLookupError):\n            continue  # it ended meanwhile, or it is a zombie\n        except OSError:\n"
          "            return None\n",
       "            cwd = os.readlink(os.path.join(folder, \"cwd\"))\n        except (FileNotFoundError, "
       "ProcessLookupError):\n            continue  # it ended meanwhile, or it is a zombie\n        except OSError:\n"
       "            return False\n")],
     ["Item1OneLine.test_an_unreadable_working_folder_of_a_session_is_unknown"]),
    ("1g a missing development repository is not unknown", "condition 3 of 03",
     [(D, '    unknown = repo is None or not (repo / ".git").exists()\n', "    unknown = False\n")],
     ["Item1OneLine.test_unknown_never_guessed",
      "Item1OneLine.test_a_missing_repository_is_unknown_also_with_no_stage_marked"]),
    ("1h a damaged usage memory counts as fine", "plan, the fourth state",
     [(D, '    except (TypeError, ValueError, KeyError, AttributeError):\n        return "unknown", None\n',
       '    except (TypeError, ValueError, KeyError, AttributeError):\n        return "fine", None\n')],
     ["Item1OneLine.test_a_damaged_usage_memory_is_unknown"]),
    # DoD 2
    ("2a the whole-file scan removed", "DoD 2 (a), DoD 5 (e)",
     [(D, "    if len(data) > FILE_MOST or not check.whole(data.decode()):\n", "    if len(data) > FILE_MOST:\n")],
     ["Item2RecordsAndScan.test_the_private_data_scan_runs_on_every_text_field_and_the_whole_file",
      "Item2RecordsAndScan.test_the_whole_file_is_scanned_again_and_a_finding_makes_it_not_known"]),
    ("2b the record lookup returns nothing", "DoD 2 (b)",
     [(D, "                closed.add((key, stage))\n    return closed\n",
       "                closed.add((key, stage))\n    return set()\n")],
     ["Item2RecordsAndScan.test_a_marker_is_ended_by_a_record_of_its_stage"]),
    ("2c current() of the guard is called", "DoD 2 (c)",
     [(D, "        stopped = guard.over(json.loads(data), now)\n",
       "        stopped = guard.over(guard.current(folder), now)\n")],
     ["Item2RecordsAndScan.test_the_guard_judges_the_usage_and_is_never_asked_for_it"]),
    ("2d the stage taken from the file name", "condition 1 of 03",
     [(D, '            records.append((key, stage[1].decode("ascii", "replace"), when))\n',
       '            records.append((key, re.sub(r"^[0-9]+-", "", _.rsplit("/", 1)[1][:-3]), when))\n')],
     ["Item2RecordsAndScan.test_the_stage_comes_from_the_frontmatter_never_from_the_file_name",
      "Item2RecordsAndScan.test_a_record_named_retro_ends_a_retro_and_10_pm_ends_a_product_review"]),
    ("2e one stage of the run records left out of the enum", "condition 1 of 03",
     [(D, '          "decision", "build",', '          "build",')],
     ["Item2RecordsAndScan.test_every_stage_of_the_run_records_is_accepted"]),
    ("2f a record older than the marker ends it", "condition 1 of 03",
     [(D, ' f"--since=@{oldest - 1}",', ""),
      (D, 'when >= int(marker["since"])', "when >= 0")],
     ["Item2RecordsAndScan.test_a_record_older_than_the_marker_does_not_end_it"]),
    ("2g only the current branch is read", "condition 1 of 03",
     [(D, '    log = git(repo, "log", "--all", ', '    log = git(repo, "log", ')],
     ["Item2RecordsAndScan.test_a_record_on_another_local_branch_ends_it"]),
    ("2h the records read from the show's own checkout", "condition 3 of 03",
     [(D, "            done = ended(repo, open_markers, counts)\n",
       "            done = ended(CHECKOUT, open_markers, counts)\n")],
     ["Item2RecordsAndScan.test_the_state_is_read_from_the_development_repository_not_from_a_checkout_of_main"]),
    # DoD 4
    ("4a the listing skips one agent file", "DoD 4 (a)",
     [(D, "    for path in paths[:AGENTS_MOST]:\n", "    for path in paths[1:AGENTS_MOST]:\n")],
     ["Item4Agents.test_every_agent_is_listed", "Item4Agents.test_the_listed_agent_files_are_the_real_ones"]),
    ("4b a field dropped from a working entry", "DoD 4 (b)",
     [(D, '            "expected": expected})\n', "            })\n")],
     ["Item4Agents.test_a_working_entry_has_every_field"]),
    ("4c one row of the mapping removed", "DoD 4 (c), condition 2 of 03",
     [(D, '    "Deploy": "deploy",\n', "")],
     ["Item4Agents.test_the_workflow_table_and_the_mapping_agree"]),
    ("4d no cap on the agent files", "L4 agents",
     [(D, "AGENTS_MOST = 50\n", "AGENTS_MOST = 5000\n")],
     ["Item4Agents.test_at_most_50_agent_files_and_the_rest_counted"]),
    ("4e no cut of a long role", "L4 role",
     [(D, "        if len(line) > TEXT_MOST:\n", "        if False:\n")],
     ["Item4Agents.test_a_long_role_is_cut"]),
    # DoD 5 and L3
    ("5a the board title copied without the filter", "DoD 5 (a), L3 board title",
     [(D, '            titles[marker["key"]] = check.text(title) if title else ""\n',
       '            titles[marker["key"]] = title or ""\n')],
     ["Item5NothingPrivate.test_in_the_board_title"]),
    ("5b an agent's description copied without the filter", "L3 agent description",
     [(D, '"role": check.text(role) if role else HIDDEN', '"role": role or HIDDEN')],
     ["Item5NothingPrivate.test_in_an_agent_description"]),
    ("5c the story's text copied", "DoD 5 (b), L3 story",
     [(D, '                return OPERATIONAL.get(event.get("why") if event.get("why") in OPERATIONAL else "fault")\n',
       '                return ("resting", str(event.get("text")))\n')],
     ["Item5NothingPrivate.test_in_the_story"]),
    ("5d the usage memory copied into the line", "L3 usage.json",
     [(D, '        main, line = "tokens", LINES["tokens"].format(hhmm(reset))\n',
       '        main, line = "tokens", LINES["tokens"].format(hhmm(reset)) + (cache / "usage.json").read_text()\n')],
     ["Item5NothingPrivate.test_in_the_usage_memory"]),
    ("5e an alarm line copied raw", "DoD 5 (c), L3 alarms-public.json",
     [(D, "        if line not in allowed:\n            counts[\"refused\"] += 1\n        elif",
       "        if False:\n            counts[\"refused\"] += 1\n        elif")],
     ["Item5NothingPrivate.test_in_the_alarm_file"]),
    ("5f an extra key of the alarm file copied", "L3 alarms-public.json",
     [(D, '    return "fresh", lines\n',
       '    return "fresh", lines + [str(v) for k, v in public.items() if k not in ("at", "lines")]\n')],
     ["Item5NothingPrivate.test_in_the_alarm_file"]),
    ("5g the monitor folder's path copied into monitor", "DoD 5 (d), L3 monitor folder",
     [(D, '    except FileNotFoundError:\n        return "absent", []\n',
       '    except FileNotFoundError:\n        return str(folder), []\n')],
     ["Item5NothingPrivate.test_the_monitor_folder_path_is_never_written"]),
    ("5h the session's working folder copied", "L3 claude process",
     [(D, "            return True\n    return False\n", "            return cwd\n    return False\n"),
      (D, '                                                        hhmm(first["since"]))\n',
       '                                                        hhmm(first["since"])) + str(alive)\n')],
     ["Item5NothingPrivate.test_in_a_session_process"]),
    ("5i branch names copied", "L3 branch and record names",
     [(D, '                                                        hhmm(first["since"]))\n',
       '                                                        hhmm(first["since"])) + git(repo, "for-each-ref", '
       '"--format=%(refname:short) %(subject)").decode()\n')],
     ["Item5NothingPrivate.test_in_a_branch_name_and_a_record_name"]),
    ("5j viewer chat read and copied", "L3 chat.jsonl",
     [(D, '        with open(results / "story.jsonl", "rb") as story:\n',
       '        with open(results / "chat.jsonl", "rb") as story:\n'),
      (D, '                return OPERATIONAL.get(event.get("why") if event.get("why") in OPERATIONAL else "fault")\n',
       '                return ("resting", str(event.get("text")))\n')],
     ["Item5NothingPrivate.test_viewer_chat_beside_the_results_is_not_read"]),
    ("5k begin repeats the refused value", "condition 7 of 03",
     [(D, '                print("refused: the key, stage or role is not one the workflow knows; nothing was marked",\n',
       '                print("refused: " + " ".join(arguments),\n'),
      (D, '                print("refused: the key or stage is not one the workflow knows; nothing was changed", '
          'file=sys.stderr)\n',
       '                print("refused: " + " ".join(arguments), file=sys.stderr)\n')],
     ["Item5NothingPrivate.test_begin_refuses_a_bad_value_and_never_repeats_it"]),
    ("5l the exception's text printed", "condition 7 of 03, L3 exceptions",
     [(D, '        print(f"the export failed ({type(error).__name__})", file=sys.stderr)\n',
       '        print(f"the export failed ({error})", file=sys.stderr)\n')],
     ["Item5NothingPrivate.test_a_failing_export_prints_fixed_words_only"]),
    ("5m the failing message holds the value", "condition 8 of 06",
     [(T, '    return f"{kind} in {place} reached the file"\n', '    return f"{kind} in {place} reached the file: {value}"\n')],
     ["Item5NothingPrivate.test_the_failing_message_never_holds_the_value"]),
    ("5n the published file not ignored by Git", "condition 7 of 03",
     [(".gitignore", "services/runner/results*/\n", "services/runner/results-old*/\n")],
     ["Item5NothingPrivate.test_the_file_and_the_markers_stay_out_of_git"]),
    ("5o the markers' folder inside the checkout", "condition 7 of 03",
     [(D, '    return Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / "agent-percent-dev"\n',
       '    return CHECKOUT / "agent-percent-dev"\n')],
     ["Item5NothingPrivate.test_the_file_and_the_markers_stay_out_of_git"]),
    # DoD 6 and L1
    ("6a the alarm lines ignored", "DoD 6 (a)",
     [(D, '    return "fresh", lines\n', '    return "fresh", []\n')],
     ["Item6Alarms.test_one_line_per_alarm_and_the_state_line_stays", "Item6Alarms.test_the_lines_of_the_real_monitor"]),
    ("6b the alarms replace the state line", "DoD 6 (b), condition 5 of 03",
     [(D, "    watch, lines = alarms(monitor, now, allowed_lines(counts), counts)\n",
       "    watch, lines = alarms(monitor, now, allowed_lines(counts), counts)\n    line = lines[0] if lines else line\n")],
     ["Item6Alarms.test_one_line_per_alarm_and_the_state_line_stays"]),
    ("6c two alarms collapse into one", "DoD 6 (c)",
     [(D, "                lines.append(line)\n", "                lines[:] = [line]\n")],
     ["Item6Alarms.test_one_line_per_alarm_and_the_state_line_stays"]),
    ("6d a missing file says the monitor sentence", "DoD 6 (d), condition 5 of 03",
     [(D, '    except FileNotFoundError:\n        return "absent", []\n',
       '    except FileNotFoundError:\n        return "damaged", [MONITOR_SILENT]\n')],
     ["Item6Alarms.test_no_file_no_line_and_no_change"]),
    ("6e the freshness limit set to 3000 s", "DoD 6 (e), L2 monitor stops",
     [(D, "FRESH = 300 ", "FRESH = 3000 ")],
     ["Item6Alarms.test_fresh_and_stale_on_both_sides_of_the_limit"]),
    ("6f a time in the future believed", "plan, alarm table row 3",
     [(D, " or at - now > AHEAD:", ":")],
     ["Item6Alarms.test_fresh_and_stale_on_both_sides_of_the_limit"]),
    ("L1a no cap of 10 lines", "L1 more lines than alarms",
     [(D, "            if len(lines) == ALARMS_MOST:\n", "            if False:\n")],
     ["Item6Alarms.test_at_most_10_lines_no_repeats_and_only_the_monitors_sentences"]),
    ("L1b no removal of repeats", "L1 the same sentence repeated",
     [(D, "        elif line not in lines:\n", "        elif True:\n")],
     ["Item6Alarms.test_at_most_10_lines_no_repeats_and_only_the_monitors_sentences"]),
    ("L1c the allow-set replaced by the plain-character rule", "L1 long, control, unknown lines",
     [(D, "        if line not in allowed:\n", "        if not PLAIN.fullmatch(line) or len(line) > 300:\n")],
     ["Item6Alarms.test_at_most_10_lines_no_repeats_and_only_the_monitors_sentences"]),
    ("L1d an error of the parser reaches the caller", "L1 another shape, nesting, torn",
     [(D, "    except (ValueError, RecursionError):\n", "    except RecursionError:\n")],
     ["Item6Alarms.test_every_damaged_shape_says_the_monitor_sentence"]),
    ("L1e no size cap on the alarm file", "L1 larger than 64 KB",
     [(D, "ALARM_FILE_MOST = 64 * 1024 ", "ALARM_FILE_MOST = 64 * 1024 * 1024 ")],
     ["Item6Alarms.test_every_damaged_shape_says_the_monitor_sentence"]),
    ("L1f a damaged file gives an empty list", "condition 3 of 06 (a)",
     [(D, '        return "damaged", [MONITOR_SILENT]\n', '        return "damaged", []\n')],
     ["Item6Alarms.test_every_damaged_shape_says_the_monitor_sentence",
      "Item6Alarms.test_the_previous_file_is_never_read_back"]),
    ("L1g the previous file's lines copied", "condition 3 of 06 (b)",
     [(D, "    watch, lines = alarms(monitor, now, allowed_lines(counts), counts)\n",
       "    watch, lines = alarms(monitor, now, allowed_lines(counts), counts)\n    if watch == \"damaged\":\n"
       "        try:\n            lines = json.loads((results / NAME).read_text())[\"alarms\"]\n"
       "        except Exception:\n            pass\n")],
     ["Item6Alarms.test_the_previous_file_is_never_read_back"]),
    ("L1h a link followed", "L1 a symbolic link",
     [(D, "    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)\n",
       "    descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)\n")],
     ["Item6Alarms.test_a_link_or_a_folder_in_place_of_the_file_is_damaged"]),
    ("C4 the monitor imported from the development repository", "condition 4 of 06",
     [(D, '        monitor = load("devstate_monitor", MONITOR)\n',
       '        monitor = load("devstate_monitor", Path(os.environ.get("AGENT_PERCENT_DEV_REPO") or ".") / "infra" / '
       '"monitor" / "monitor.py")\n')],
     ["Item6Alarms.test_the_sentences_come_from_this_checkouts_monitor_never_from_the_development_repository"]),
    ("C5a a top-level print in the monitor", "condition 5 of 06",
     [("infra/monitor/monitor.py", "HERE = Path(__file__).resolve().parent\n",
       "HERE = Path(__file__).resolve().parent\nprint('imported')\n")],
     ["Item6Alarms.test_importing_the_monitor_is_inert"]),
    ("C5b a top-level open in the monitor", "condition 5 of 06",
     [("infra/monitor/monitor.py", "HERE = Path(__file__).resolve().parent\n",
       "HERE = Path(__file__).resolve().parent\nopen(__file__).close()\n")],
     ["Item6Alarms.test_importing_the_monitor_is_inert"]),
    ("C5c a monitor that cannot be imported is not counted", "plan, alarms: import fails",
     [(D, '        counts["refused"] += 1\n        return set()\n', "        return set()\n")],
     ["Item6Alarms.test_a_monitor_that_cannot_be_imported_gives_no_lines_and_is_counted"]),
    # L2
    ("L2a a slow process scan", "L2 a slow export",
     [(D, "        if not entry.isdigit():\n            continue\n        folder = os.path.join(proc, entry)\n",
       "        time.sleep(0.002)\n        if not entry.isdigit():\n            continue\n"
       "        folder = os.path.join(proc, entry)\n")],
     ["Limits.test_an_export_takes_under_5_s_with_5000_processes"]),
    ("L2b no lock", "L2 two exports at once",
     [(D, "            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)\n", "            pass\n")],
     ["Limits.test_two_exports_at_once_one_writes_and_the_other_ends"]),
    ("L2c a lock by a file's existence", "condition 7 of 06",
     [(D, "            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)\n",
       "            if (folder / \"export.held\").exists():\n                raise BlockingIOError\n"
       "            (folder / \"export.held\").touch()\n"),
      (D, '        return publish(state(results=results, check=check, **given), results, check, given.get("now"))\n',
       '        try:\n            return publish(state(results=results, check=check, **given), results, check, '
       'given.get("now"))\n        finally:\n            (folder / "export.held").unlink()\n')],
     ["Limits.test_an_export_killed_while_it_holds_the_lock_does_not_stop_the_next"]),
    ("L2d no expiry of markers", "L2 a marker left by a dead stage agent",
     [(D, '        if now - marker["since"] > MARKER_HOURS * 3600:\n', "        if False:\n")],
     ["Limits.test_a_marker_older_than_6_hours_is_dropped_and_counted"]),
    ("L2e no cap on markers", "L2 many markers",
     [(D, "MARKERS_MOST = 50 ", "MARKERS_MOST = 100000 ")],
     ["Limits.test_at_most_50_markers_and_the_rest_counted_quickly"]),
    ("L2f a marker read without validation", "L2 a bad marker",
     [(D, '        if not (isinstance(marker, dict) and set(marker) == {"key", "stage", "role", "since"}\n'
          '                and isinstance(marker["key"], str) and KEY.fullmatch(marker["key"])\n'
          '                and marker["stage"] in STAGES and marker["role"] in ROLES\n',
       '        if not (isinstance(marker, dict) and "since" in marker\n')],
     ["Limits.test_a_bad_marker_is_skipped_and_counted"]),
    ("L2g no size cap on a marker", "L2 a huge marker",
     [(D, "MARKER_MOST = 2048 ", "MARKER_MOST = 2048000 ")],
     ["Limits.test_a_bad_marker_is_skipped_and_counted"]),
    ("C6a AccuracySec removed from the timer", "condition 6 of 06",
     [(TIMER, "AccuracySec=1s\n", "")],
     ["Limits.test_the_timer_fires_every_30_s_or_less_with_an_accuracy_of_5_s_or_less"]),
    ("C6b the timer at 120 s", "DoD 3 (a), static part",
     [(TIMER, "OnUnitActiveSec=20s\n", "OnUnitActiveSec=120s\n")],
     ["Limits.test_the_timer_fires_every_30_s_or_less_with_an_accuracy_of_5_s_or_less"]),
    # L4
    ("L4a no size check before the write", "L4 the whole file",
     [(D, "    if len(data) > FILE_MOST or not check.whole(data.decode()):\n",
       "    if not check.whole(data.decode()):\n")],
     ["Limits.test_a_file_over_64_kb_is_not_published"]),
    ("L4b temporary files never removed", "L4 leftovers",
     [(D, "    for leftover in sorted(results.glob(TEMPORARY + \"*\"))[:LEFTOVERS_MOST]:\n",
       "    for leftover in []:\n")],
     ["Limits.test_leftovers_of_crashed_exports_go_five_at_a_time"]),
    ("L4c no cap on commits", "L4 run records read",
     [(D, "COMMITS_MOST = 500 ", "COMMITS_MOST = 50000 ")],
     ["Limits.test_at_most_500_commits_are_examined"]),
    # the route
    ("R1 the route reads a file of any size", "L4 the whole file (route)",
     [(S, "DEV_STATE_MOST = 64 * 1024 ", "DEV_STATE_MOST = 64 * 1024 * 1024 ")],
     ["Route.test_missing_large_linked_or_not_json_gives_nothing"]),
    ("R2 the route follows a link", "L1 a symbolic link (route)",
     [(S, "        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)\n",
       "        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)\n")],
     ["Route.test_missing_large_linked_or_not_json_gives_nothing"]),
    ("R3 the route wakes the lab", "plan, how the page shows it",
     [(S, '            self.answer(json.dumps(dev_state(self.results / "dev-state.json")).encode(), '
          '"application/json")\n',
       '            if self.presence:\n                self.presence.story()\n'
       '            self.answer(json.dumps(dev_state(self.results / "dev-state.json")).encode(), '
       '"application/json")\n')],
     ["Route.test_the_route_answers_and_does_not_wake_the_lab"]),
    ("R4 the age taken as an absolute value", "L2 a clock step (route)",
     [(S, '    return {"age": round((time.time() if now is None else now) - status.st_mtime, 1), "state": found}\n',
       '    return {"age": abs(round((time.time() if now is None else now) - status.st_mtime, 1)), "state": found}\n')],
     ["Route.test_the_answer_and_its_age"]),
    # the page, as served (the browser's broken versions are in page_check.py)
    ("P1 the page polls every 60 s", "L2 within a minute (page)",
     [(I, "const DEV_POLL = 10000;\n", "const DEV_POLL = 60000;\n")],
     ["Page.test_it_polls_every_10_s_and_calls_90_s_stale_by_the_servers_age"]),
    ("P2 the Lab never starts the block", "DoD 1 (page)",
     [(I, '  if (name === "lab") startDev();\n', "")],
     ["Page.test_one_block_inside_the_lab_and_one_entry_from_show"]),
    ("P3 an alarm line set as markup", "L1 a line with markup",
     [(I, "    item.textContent = text;\n    return item;\n  }));\n}\nasync function devRead()",
       "    item.innerHTML = text;\n    return item;\n  }));\n}\nasync function devRead()")],
     ["Page.test_text_only_and_at_most_ten_alarm_lines"]),
    ("P4 no draw cap", "L1 the page asked to draw many lines",
     [(I, ".slice(0, DEV_ALARMS)", "")],
     ["Page.test_text_only_and_at_most_ten_alarm_lines"]),
    ("P5 the block asks for the story", "plan, never wakes the lab",
     [(I, '    const got = await fetch("/dev-state");\n', '    const got = await fetch("/dev-state"); fetch("/story");\n')],
     ["Page.test_it_never_asks_for_the_story_or_the_picture"]),
    # condition 11
    ("C11a the workflow lets a failing mark stop the stage", "condition 11 of 06",
     [("docs/workflow.md", "is noted in the record and the stage goes on, and no gate", "stops the stage, and the gate")],
     ["Documents.test_the_skill_and_the_workflow_say_a_failing_mark_does_not_stop_the_stage"]),
    ("C11b the skill lets a failing mark stop the stage", "condition 11 of 06",
     [(".claude/skills/finish/SKILL.md", "is noted in the record and the\n   stage goes on.", "stops the stage.")],
     ["Documents.test_the_skill_and_the_workflow_say_a_failing_mark_does_not_stop_the_stage"]),
]


def copy_checkout(target):
    names = subprocess.run(["git", "-C", str(CHECKOUT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                           capture_output=True, check=True).stdout.split(b"\0")
    for name in filter(None, names):
        source = CHECKOUT / os.fsdecode(name)
        if source.is_file() and not source.is_symlink():
            (target / os.fsdecode(name)).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target / os.fsdecode(name))
    subprocess.run(["git", "init", "-q", str(target)], check=True)  # so that check-ignore reads its .gitignore


def run(tree, tests):
    # No bytecode cache: two broken versions of the same size written within one second would share a stale .pyc.
    done = subprocess.run([sys.executable, "-B", "-m", "unittest", *[M + test for test in tests]], cwd=tree,
                          capture_output=True, text=True, timeout=600, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    return done.returncode, done.stderr


def shown(output):
    """The failing tests and their assertion lines; withheld whole when the private-data scan finds anything."""
    lines = [line for line in output.splitlines()
             if line.startswith(("FAIL:", "ERROR:")) or "Error:" in line or line.startswith(("Ran ", "FAILED", "OK"))]
    text = "\n".join(line[:240] for line in lines[:12])
    scan = check_private.Scan()
    scan.text("output", text)
    return "(withheld: the private-data scan found something in it)" if scan.problems else text


def main(names):
    chosen = [b for b in BREAKS if not names or b[0].split()[0] in names]
    missed = 0
    with tempfile.TemporaryDirectory() as folder:
        tree = Path(folder) / "tree"
        copy_checkout(tree)
        for name, row, edits, tests in chosen:
            originals = {}
            for path, old, new in edits:
                file = tree / path
                text = originals.setdefault(path, file.read_text()) if path not in originals else file.read_text()
                assert text.count(old) == 1, f"{name}: the text to replace occurs {text.count(old)} times in {path}"
                file.write_text(text.replace(old, new))
            try:
                code, output = run(tree, tests)
            finally:
                for path, text in originals.items():
                    (tree / path).write_text(text)
            caught = code != 0
            missed += not caught
            print(f"=== {name} [{row}]: {'failed, as it must' if caught else 'NOT CAUGHT'}")
            print(shown(output))
        every = sorted({test for *_, tests in chosen for test in tests})
        code, output = run(tree, every)
        print(f"=== unchanged copy, the {len(every)} tests named above: {'pass' if code == 0 else 'FAIL'}")
        print(shown(output))
    print(f"{len(chosen)} broken versions, {missed} not caught")
    return 1 if missed or code else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
