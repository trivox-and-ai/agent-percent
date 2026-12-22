"""AP-64: every check of the worker pool seen to fail. Copies the checkout two folders above this file (without .git) into
a scratch folder, runs the named tests on the unchanged copy, then puts each broken version there (every replaced text
must occur exactly once, unless the case says all), runs its own test and restores the file. The test must fail by an
assertion of its own: a test that only crashes is not caught. One row per case: a broken version shared by several cases
is run against each case's own test. The checkout itself is never changed; nothing here reaches a worker, GitHub or
any other machine, and nothing is a container or a browser. The CI row runs tools/check_ci_tests.py in a copy that is
made a Git repository of the tracked files.

    python3 -B runs/AP-64/seen_to_fail.py [part of a name | 1/2 | 2/2]     (two parts can run side by side)

Exit 1 when a broken version is not caught, 2 when the unchanged copy fails.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TESTS = "infra/worker/test_pool.py"
POOL = "infra/worker/pool.py"
CI = "CI"

# Texts of pool.py that several broken versions replace.
BATCH = '["ssh", "-i", worker.key_path, "-o", "BatchMode=yes", "-o",'
HOST = 'HOST = re.compile(r"[A-Za-z0-9:][A-Za-z0-9.:-]{0,252}")'
KEYCHECK = 'if not isinstance(value["key"], str) or not KEY.fullmatch(value["key"]):'
PLAIN_REGISTRY = "data = read_regular(folder / entry, READ_MOST)"
INFO = "value = json_of(text_of(out))"
RAW = "value = json.JSONDecoder().raw_decode((text_of(out) or \"\").lstrip())[0]"
SHAPE = "    if not isinstance(value, dict):\n        return None\n    worker, state = "
ENABLED = 'enabled=state["enabled"],'
DISK = 'info.free - disk - job["disk"] > DISK_MARGIN_BYTES'
FIRST = "name = sorted(fitting)[0][2]"
START = "    return (f\"cd && {touches}systemd-run --user --unit={job['id']} --collect \""
EXITREAD = '        value = exit_of_file(folder / "EXIT")'
TAIL = '        tail = read_tail(folder / "log.txt", TAIL_BYTES)\n        if value == 0:'
LOST = '                if mine and now - entry["last_seen"] >= self.t["lost"] and entry["silent"] >= LOST_ROUNDS:'
CANCEL = 'f"systemctl --user stop {job_id}; rm -rf jobs/{job_id}"'
KEEP = '        for part in ("inputs", "last", "server"):'
COUNTED_RM = "        self.remote(worker, f\"rm -rf jobs/{job['id']}\")\n        self.end(job, state, verdict)"
CLEAR = '            "-o", "ClearAllForwardings=yes"]'
SECRET = "holds_secret(path, patterns.CREDENTIALS)"
SLOT = ("            if job[\"heavy\"] and not heavy_held:\n                self.say(f\"{job['id']}: waiting for the heavy "
        "slot\")\n                continue\n")
NOWORKER = ("                self.say(f\"no worker answers: {job['id']} runs on the server\")\n"
            "                self.start_on_server(job)")
RECORD = "            value = json_of(text_of(read_regular(self.state / name, RECORD_MOST)))"
EVENTS = '        text = text_of(read_regular(self.state / "events.jsonl", EVENTS_MOST))'
LOCK = ("        try:\n            fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, "
        "0o600)\n        except OSError:\n            fd = None\n")
PID = '        held = json_of(text_of(read_regular(base / "server.json", 4096)))'
EXITFILE = "    text = text_of(read_regular(path, 64))\n    if text is None or not re.fullmatch"
GUARD = '    text = text_of(read_regular(path, 1 << 20))\n    if text is None:\n        raise Refused("tools/check_private.py'
R, B, A, LI, PL, J, E, RS, RC, C, K, T, O, S, N, NA, LM, F, D = (
    "Registry.", "Batch.", "Asking.", "Listing.", "Placing.", "Job.", "Exit.", "Results.", "Record.", "Cancel.",
    "Keeping.", "Tidy.", "OneConnection.", "Secrets.", "NoWorker.", "NoAddress.", "Limits.", "Files.", "Documents.")

# (name, [(old, new[, "all"])], test, file); file is pool.py unless named.
CASES = [
    # item 1, the registry
    ("1 only the first registry file read", [("entries = sorted(os.listdir(folder))", "entries = sorted(os.listdir(folder))[:1]")],
     R + "test_two_valid_files_are_both_usable"),
    ("1 a fixed name for *.json", [('if entry.endswith(".json"))', 'if entry == "one.json")')],
     R + "test_a_second_file_and_nothing_else_makes_a_second_worker_usable"),
    ("1 AGENT_PERCENT_WORKERS ignored", [('os.environ.get("AGENT_PERCENT_WORKERS") or home', "home")],
     R + "test_the_override_folder_is_read"),
    ("1 another default path", [('home / ".config" / "agent-percent" / "workers"', 'home / ".config" / "agent-percent-workers"')],
     R + "test_without_the_override_the_guides_folder_under_home_is_read"),
    ("1 the field check removed for host", [('    if "host" not in value:\n        return "host missing"\n', "")],
     R + "test_host_missing_is_skipped"),
    ("1 the field check removed for user", [('    if "user" not in value:\n        return "user missing"\n', "")],
     R + "test_user_missing_is_skipped"),
    ("1 the field check removed for key", [('    if "key" not in value:\n        return "key missing"\n', "")],
     R + "test_key_missing_is_skipped"),
    ("1 the type check removed", [('    if not isinstance(value["host"], str):\n        return "host is not text"\n', "")],
     R + "test_host_a_number_is_skipped"),
    ("1 the pattern on host lets a dash lead", [(HOST, HOST.replace("[A-Za-z0-9:]", "[A-Za-z0-9:-]", 1))],
     R + "test_host_beginning_with_a_dash_is_skipped"),
    ("1 the pattern on host widened to any text (space)", [(HOST, 'HOST = re.compile(r"[^\\n]{1,253}")')],
     R + "test_host_with_a_space_is_skipped"),
    ("1 the pattern on host widened to any text (@)", [(HOST, 'HOST = re.compile(r"[^\\n]{1,253}")')],
     R + "test_host_with_an_at_sign_is_skipped"),
    ("1 the pattern on user removed", [('if not isinstance(value["user"], str) or not USER.fullmatch(value["user"]):',
                                        'if not isinstance(value["user"], str):')], R + "test_user_not_a_user_name_is_skipped"),
    ("1 the key check removed (empty)", [(KEYCHECK, 'if not isinstance(value["key"], str):')], R + "test_key_empty_is_skipped"),
    ("1 the key check removed (a space)", [(KEYCHECK, 'if not isinstance(value["key"], str):')],
     R + "test_key_with_a_space_is_skipped"),
    ("1 the decode error not caught", [("        text = text_of(data)\n", '        text = data.decode("utf-8")\n')],
     R + "test_not_utf8_is_skipped"),
    ("1 not JSON not caught", [("        value = json_of(text)\n", "        value = json.loads(text)\n")],
     R + "test_not_json_is_skipped"),
    ("1 the shape check removed", [('        if not isinstance(value, dict):\n            say(f"registry: {entry} skipped: not one',
                                    '        if value is None:\n            say(f"registry: {entry} skipped: not one')],
     R + "test_a_json_list_is_skipped"),
    ("1 opened without the regular-file check (folder)", [(PLAIN_REGISTRY, "data = (folder / entry).read_bytes()")],
     R + "test_a_folder_named_json_is_skipped"),
    ("1 opened without the regular-file check (pipe)", [(PLAIN_REGISTRY, "data = (folder / entry).read_bytes()")],
     R + "test_a_pipe_named_json_is_skipped_at_once"),
    ("1 opened without the regular-file check (link)", [(PLAIN_REGISTRY, "data = (folder / entry).read_bytes()")],
     R + "test_a_link_to_nowhere_is_skipped"),
    ("1 the size cap removed", [(PLAIN_REGISTRY, "data = read_regular(folder / entry, 1 << 30)")],
     R + "test_a_file_larger_than_64_kib_is_skipped"),
    ("1 the name check removed", [("if not named or named[1] in RESERVED:", "if False:")],
     R + "test_a_file_name_not_lowercase_is_skipped"),
    ("1 the reserved name let through", [("if not named or named[1] in RESERVED:", "if not named:")],
     R + "test_the_reserved_name_server_is_skipped"),
    ("1 the line prints the value read", [('say(f"registry: {entry} skipped: {problem}")',
                                           'say(f"registry: {entry} skipped: {problem} {text}")')],
     R + "test_a_skip_is_one_line_naming_the_file_and_none_of_its_content"),
    ("1 the cap of 32 removed", [("        if number >= REGISTRY_MOST:", "        if False:")],
     R + "test_forty_files_32_are_read_and_8_skipped_with_a_line"),
    # item 2
    ("2 BatchMode dropped from the one argv builder", [(BATCH, '["ssh", "-i", worker.key_path, "-o",')],
     B + "test_every_ssh_call_has_the_key_batchmode_the_user_and_a_connect_timeout"),
    ("2 rsync -e built without BatchMode",
     [('" ".join(shlex.quote(word) for word in ssh_options(worker, self.t))',
       '" ".join(shlex.quote(word) for word in ssh_options(worker, self.t) if word != "BatchMode=yes").replace("-o -o", "-o")')],
     B + "test_every_rsync_call_has_them_too"),
    ("2 BatchMode dropped (a refused key)", [(BATCH, '["ssh", "-i", worker.key_path, "-o",')],
     B + "test_a_refused_key_ends_at_once"),
    ("2 stdin inherited", [("subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=", "subprocess.Popen(argv, stdout=")],
     B + "test_stdin_of_every_call_is_closed"),
    ("2 ConnectTimeout=30", [("f\"ConnectTimeout={t['connect']}\"", '"ConnectTimeout=30"')],
     B + "test_the_connect_timeout_is_at_most_10_seconds"),
    # item 3
    ("3 only the first line read", [(INFO, 'value = json_of((text_of(out) or "").split("\\n")[0])')],
     A + "test_an_answer_over_many_lines_in_two_writes_is_read_whole"),
    ("3 raw_decode takes the first object", [(INFO, RAW)], A + "test_two_json_objects_one_after_the_other_are_not_one"),
    ("3 raw_decode takes the object before a word", [(INFO, RAW)], A + "test_one_object_and_a_trailing_word_is_not_one"),
    ("3 a prefix parse (truncated)", [(INFO, RAW)], A + "test_a_truncated_answer_is_not_one"),
    ("3 a prefix parse (empty)", [(INFO, RAW)], A + "test_an_empty_answer_is_not_one"),
    ("3 the shape check removed (a list)", [(SHAPE, "    worker, state = ")], A + "test_a_list_is_not_one"),
    ("3 the decode error not caught", [(INFO, 'value = json_of(out.decode("utf-8"))')], A + "test_an_answer_not_utf8_is_not_one"),
    ("3 the cap removed", [("                if len(buffers[key.fd]) > most:", "                if False:")],
     A + "test_an_answer_of_65_kib_is_not_one"),
    ("3 enabled not read", [(ENABLED, "enabled=True,")], A + "test_enabled_false_gets_no_job"),
    ("3 the boolean type check removed",
     [('    if not isinstance(state.get("enabled"), bool) or not isinstance(state.get("maintainer_at_desk"), bool):',
       '    if not isinstance(state.get("maintainer_at_desk"), bool):')], A + "test_enabled_the_string_false_is_not_one"),
    ("3 no timeout on the call", [('run_bounded(ssh_argv(worker, self.t, "ap-worker-info"), self.t["answer"])',
                                   'run_bounded(ssh_argv(worker, self.t, "ap-worker-info"), None)')],
     A + "test_one_silent_worker_ends_within_the_answer_time"),
    ("3 kill of the process instead of killpg", [("        os.killpg(proc.pid, signal.SIGKILL)\n", "        proc.kill()\n")],
     A + "test_a_silent_worker_whose_child_holds_the_pipe_leaves_no_process"),
    ("3 asking one worker after another",
     [("        for thread in threads:\n            thread.start()\n        for thread in threads:\n            thread.join()",
       "        for thread in threads:\n            thread.start()\n            thread.join()")],
     A + "test_three_silent_workers_at_the_real_answer_time_end_within_one"),
    ("3 answers kept from the round before",
     [("        answers = self.ask_all()\n        now = time.time()\n        self.mark(answers, now)",
       '        kept = self.state / "kept"\n        answers = self.ask_all() if not kept.exists() else {w.name: '
       'SimpleNamespace(reason="", detail="", info=SimpleNamespace(cpus=6, memory_max=16 << 30, enabled=True, '
       "at_desk=False, size=200 << 30, free=150 << 30, mem_available=0, own=[])) for w in self.workers}\n"
       "        kept.touch()\n        now = time.time()\n        self.mark(answers, now)")],
     A + "test_every_round_asks_anew_and_uses_no_older_answer"),
    # item 4
    ("4 silent reported as not one JSON object",
     [('        if why == "time":\n            return SimpleNamespace(reason="no answer"',
       '        if why == "time":\n            return SimpleNamespace(reason="not one JSON object"')], LI + "test_silent_is_no_answer"),
    ("4 the shape check removed", [(SHAPE, "    worker, state = ")], LI + "test_garbage_is_not_one_json_object"),
    ("4 enabled not read", [(ENABLED, "enabled=True,")], LI + "test_disabled_is_enabled_false"),
    ("4 the disk check removed", [('        if info.free <= DISK_MARGIN_BYTES:\n            return "too little free disk"\n', "")],
     LI + "test_full_is_too_little_free_disk"),
    ("4 running jobs not counted", [("        cpus, memory, _ = self.reserved(name)\n        if not info.enabled:",
                                     "        cpus, memory = 0, 0\n        if not info.enabled:")], LI + "test_busy_is_too_few_free_cores"),
    ("4 the memory check removed", [('        if memory >= info.memory_max:\n            return "too little memory"\n', "")],
     LI + "test_busy_memory_is_too_little_memory"),
    ("4 the desk not printed", [("; at the desk: {'yes' if info.at_desk else 'no'}\")", "\")")],
     LI + "test_at_the_desk_is_yes_for_the_one_and_no_for_the_others"),
    # item 5
    ("5 the limit taken from a call of nproc",
     [("                cores = info.cpus  # limits.cpus, never nproc",
       '                cores = int(subprocess.run(["nproc"], capture_output=True, text=True).stdout)')],
     PL + "test_four_cores_beside_four_running_are_not_placed"),
    ("5 memory of running jobs not added", [('memory + job["memory"] <= info.memory_max', 'job["memory"] <= info.memory_max')],
     PL + "test_eight_gigabytes_beside_twelve_under_sixteen_are_not_placed"),
    ("5 the need not subtracted", [(DISK, "info.free - disk > DISK_MARGIN_BYTES")],
     PL + "test_free_15_gib_need_6_with_a_margin_of_10_is_not_placed"),
    ("5 >= for >", [(DISK, 'info.free - disk - job["disk"] >= DISK_MARGIN_BYTES')],
     PL + "test_free_minus_need_exactly_the_margin_is_not_placed"),
    ("5 the first usable taken (cores)", [(FIRST, "name = fitting[0][2]")], PL + "test_the_worker_with_more_free_cores_is_chosen"),
    ("5 the first usable taken (disk)", [(FIRST, "name = fitting[0][2]")],
     PL + "test_with_equal_cores_the_worker_with_more_free_disk_is_chosen"),
    ("5 a job above every worker waits for ever", [('            elif not any(job["cpus"] <= info.cpus',
                                                    '            elif False and not any(job["cpus"] <= info.cpus')],
     PL + "test_a_job_above_every_workers_limits_runs_on_the_server"),
    ("5 the job's limits not checked against the worker's",
     [("    if job[\"cpus\"] > info.cpus or job[\"memory\"] > info.memory_max:\n        raise Refused(f\"{job['id']} is above "
       "the worker's limits\")\n", "")],
     PL + "test_the_start_command_carries_the_jobs_own_limits_and_refuses_above_the_workers"),
    # item 6
    ("6 the run.sh check removed", [('        if not (folder / "run.sh").is_file() or (folder / "run.sh").is_symlink():\n'
                                     '            raise Refused("a job is a folder with a run.sh")\n', "")],
     J + "test_a_folder_without_run_sh_is_refused"),
    ("6 another target folder", [("self.rsync(worker, source, f\"jobs/{job['id']}/\", pull=False)",
                                  "self.rsync(worker, source, f\"work/{job['id']}/\", pull=False)")],
     J + "test_the_push_goes_to_jobs_id_with_rsync_a_and_the_ssh"),
    ("6 --collect dropped", [(START, START.replace(" --collect", ""))], J + "test_the_start_command_is_the_guides_element_by_element"),
    ("6 a relative working directory", [('--working-directory="$HOME/jobs/', '--working-directory="jobs/')],
     J + "test_the_start_command_is_the_guides_element_by_element"),
    ("6 RuntimeMaxSec dropped", [(" -p RuntimeMaxSec={job['runtime']} sh -c", " sh -c")],
     J + "test_the_start_command_is_the_guides_element_by_element"),
    ("6 the job run inside the SSH session",
     [(START, "    return (f\"cd jobs/{job['id']} && sh -c {shlex.quote(WRAPPER)} #\" + "
              "f\"cd && {touches}systemd-run --user --unit={job['id']} --collect \"")],
     J + "test_a_cut_connection_does_not_end_the_job"),
    # item 7
    ("7 a finished unit taken as done without EXIT",
     [('            if present and (active != "active" or value is not None):',
       '            if active != "active" or (present and value is not None):'),
      ('        if value is None:\n            remove_any(folder)\n            return self.killed(worker, job, "EXIT is not a number")',
       "        if value is None:\n            value = 0")],
     E + "test_a_unit_gone_without_exit_is_not_finished"),
    ("7 an inactive unit counted finished", [('            else:\n                self.killed(worker, job, "its unit ended without EXIT")',
                                              '            else:\n                self.end(job, "counted", "counted")')],
     E + "test_a_unit_killed_without_exit_runs_again_and_then_counts"),
    ("7 no cap on attempts", [('        if job["attempts"] >= ATTEMPTS:', "        if False:")],
     E + "test_killed_three_times_fails_with_no_fourth_start"),
    ("7 the content of EXIT not checked (empty)", [(EXITREAD, '        value = int((read_regular(folder / "EXIT", 64) or b"0").strip() or 0)')],
     E + "test_an_empty_exit_counts_as_killed"),
    ("7 the content of EXIT not checked (x)", [(EXITREAD, '        value = int((read_regular(folder / "EXIT", 64) or b"0").strip() or 0)')],
     E + "test_an_exit_of_x_counts_as_killed"),
    ("7 EXIT not read", [(EXITREAD, '        value = 0 if exit_of_file(folder / "EXIT") is not None else None')],
     E + "test_exit_3_is_reported_failed_with_exit_3"),
    ("7 the log not read", [(TAIL, "        tail = None\n        if value == 0:")],
     E + "test_no_space_at_the_end_of_the_log_is_failed_for_want_of_disk_on_that_worker"),
    ("7 the whole log searched", [('read_tail(folder / "log.txt", TAIL_BYTES)', 'read_tail(folder / "log.txt", 1 << 30)')],
     E + "test_the_words_in_the_middle_of_a_long_log_are_a_plain_failure"),
    # item 8
    ("8 the comparison removed", [("def same_sums(listed, here):\n    return listed == here", "def same_sums(listed, here):\n    return True")],
     RS + "test_a_byte_changed_after_the_list_is_pulled_again_then_fetch_failed"),
    ("8 only files present compared", [("def same_sums(listed, here):\n    return listed == here",
                                        "def same_sums(listed, here):\n    return all(listed.get(p) == d for p, d in here.items())")],
     RS + "test_a_listed_file_missing_on_the_server_is_not_counted"),
    ("8 the git check-ignore refusal removed", [("        if done.returncode == 1:", "        if False:")],
     RS + "test_a_state_folder_inside_a_git_work_tree_that_does_not_ignore_it_is_refused"),
    ("8 rm before the pull", [("        for attempt in (1, 2):\n",
                               "        self.remote(worker, f\"rm -rf jobs/{job['id']}\")\n        for attempt in (1, 2):\n")],
     RS + "test_the_worker_folder_is_removed_only_after_counting"),
    ("8 a planted git add results/", [(COUNTED_RM, '        subprocess.run(["git", "-C", str(self.state), "add", "results/"], '
                                                   "capture_output=True)\n" + COUNTED_RM)],
     RS + "test_the_pool_starts_no_git_but_check_ignore_and_no_gh"),
    # item 9
    ("9 the record kept in memory only", [("    def save(self):\n        text = ", "    def save(self):\n        return\n        text = ")],
     RC + "test_a_restart_finds_the_job_by_its_record"),
    ("9 no .prev", [('for name in ("pool.json", "pool.json.prev"):', 'for name in ("pool.json",):')],
     RC + "test_a_truncated_record_falls_back_to_the_one_before"),
    ("9 resumed from the original inputs", [('source = self.state / "jobs" / job["id"] / ("last" if job.get("has_last") else "inputs")',
                                             'source = self.state / "jobs" / job["id"] / "inputs"')],
     RC + "test_a_lost_workers_job_resumes_on_another_from_the_last_state"),
    ("9 a worker never declared lost", [(LOST, "                if False:")],
     RC + "test_a_lost_workers_job_resumes_on_another_from_the_last_state"),
    ("9 lost at the first silent round", [(LOST, "                if mine:")],
     RC + "test_silent_for_less_than_the_timeout_stays_with_its_worker"),
    ("9 the round count removed", [(LOST, '                if mine and now - entry["last_seen"] >= self.t["lost"]:')],
     RC + "test_a_clock_step_does_not_declare_a_worker_lost"),
    ("9 the future time kept", [('                entry["last_seen"] = min(entry["last_seen"], now)  # a clock that stepped back\n', "")],
     RC + "test_a_last_seen_in_the_future_is_taken_as_now"),
    ("9 lost by time since start", [('                entry.update(last_seen=now, silent=0, mark="")',
                                     '                entry.update(last_seen=now, silent=0, mark="")\n'
                                     '                if mine and now - min(job["started"] for job in mine) >= self.t["lost"]:\n'
                                     '                    self.requeue(mine, "lost by the time since its start")')],
     RC + "test_a_slow_job_on_an_answering_worker_is_not_lost"),
    ("9 no bound on a unit reported active", [('                if now - job["started"] > job["runtime"] + self.t["grace"]:',
                                               "                if False:")],
     RC + "test_a_unit_still_active_past_its_runtime_and_grace_counts_killed"),
    ("9 a disabled worker still polled", [("            if self.contact(worker.name, answers):\n                self.poll(",
                                           "            if answers[worker.name].info:\n                self.poll(")],
     RC + "test_enabled_false_mid_job_sends_only_ap_worker_info_and_the_job_runs_on_b"),
    ("9 a systemctl stop sent to a disabled worker",
     [('                self.requeue(mine, "its worker reports enabled false")',
       "                [self.remote(w, f\"systemctl --user stop {j['id']}\") for w in self.workers if w.name == name "
       "for j in mine]\n                self.requeue(mine, \"its worker reports enabled false\")")],
     RC + "test_enabled_false_mid_job_sends_no_stop"),
    # item 10
    ("10 the stop omitted", [(CANCEL, 'f"rm -rf jobs/{job_id}"')], C + "test_cancel_stops_the_unit_then_removes_the_folder"),
    ("10 the removal omitted", [(CANCEL, 'f"systemctl --user stop {job_id}"')],
     C + "test_cancel_stops_the_unit_then_removes_the_folder"),
    ("10 a cancelled job forgotten, its folder left",
     [('if job["worker"] == worker.name and job["state"] in ("running", "fetch-failed")}', 'if job["worker"] == worker.name}')],
     C + "test_cancel_while_the_worker_is_silent_is_done_at_its_next_answer"),
    # condition 3
    ("c3 inputs and last kept (counted)", [(KEEP, "        for part in ():")], K + "test_inputs_and_last_go_when_a_job_is_counted"),
    ("c3 inputs and last kept (failed)", [(KEEP, "        for part in ():")], K + "test_inputs_and_last_go_when_a_job_failed"),
    ("c3 inputs and last kept (cancelled)", [(KEEP, "        for part in ():")], K + "test_inputs_and_last_go_when_a_job_is_cancelled"),
    # item 11
    ("11 the removal after counting skipped", [(COUNTED_RM, "        self.end(job, state, verdict)")],
     T + "test_the_job_folder_is_gone_after_counting"),
    ("11 no orphan sweep", [('        self.sweep(worker, [name for name in folders if name not in {job["id"] for job in mine}])\n', "")],
     T + "test_an_unknown_folder_in_jobs_is_fetched_into_orphans_and_removed"),
    ("11 newest first", [("key=lambda e: e[1]):", "key=lambda e: -e[1]):")],
     T + "test_over_budget_the_least_recently_used_entries_go_first"),
    ("11 the budget ignored", [("        if total <= budget and not unknown:\n            return", "        if True:\n            return")],
     T + "test_over_budget_the_least_recently_used_entries_go_first"),
    ("11 podman's prune not called", [('        self.remote(worker, "podman image prune -f")\n', "")],
     T + "test_podman_prune_comes_before_entries_are_removed"),
    ("11 a planted touch .ap-pool-seen", [('lines = ["cd || exit 9"]', 'lines = ["cd || exit 9", "touch .ap-pool-seen"]')],
     T + "test_nothing_is_written_outside_jobs_and_cache"),
    # item 12
    ("12 a planted reachability probe", [("    def ask(self, worker):\n",
                                          "    def ask(self, worker):\n        try:\n            __import__(\"socket\")"
                                          ".create_connection((\"127.0.0.1\", 9), timeout=0.2).close()\n"
                                          "        except OSError:\n            pass\n")],
     O + "test_no_socket_and_only_ssh_rsync_sh_and_git_check_ignore"),
    ("12 a planted -L", [(CLEAR, '            "-o", "ClearAllForwardings=yes", "-L", "8080:localhost:80"]')],
     O + "test_no_forwarding_and_clear_all_forwardings_in_every_ssh_argv"),
    ("12 a planted daemon URL", [('"--no-devices", remote_spec(worker, source), f"{target}/"]',
                                  '"--no-devices", "rsync://127.0.0.1:9/" + source, f"{target}/"]')],
     O + "test_rsync_only_through_ssh"),
    ("12 a planted -E AP_SERVER=<the server's name>",
     [("systemd-run --user --unit=", "systemd-run --user -E AP_SERVER={__import__('socket').gethostname()} --unit=")],
     O + "test_no_variables_and_no_server_name_in_remote_commands"),
    # item 13
    ("13 the env-file name rule removed", [('            if name in ENV_NAMES or name.startswith(".env."):',
                                            '            if name.startswith(".env."):')], S + "test_a_file_named_env_is_refused"),
    ("13 the env-file suffix rule removed", [('            if name != ".env" and name.endswith(".env"):', "            if False:")],
     S + "test_a_file_ending_in_env_is_refused"),
    ("13 the credentials folder rule removed", [('            if name == "credentials":', "            if False:")],
     S + "test_a_path_through_a_credentials_folder_is_refused"),
    ("13 the key-name rule removed", [("            if name in KEY_NAMES:", "            if False:")],
     S + "test_a_file_named_like_a_private_key_is_refused"),
    ("13 the content scan for a private key removed", [(SECRET, "holds_secret(path, patterns.CREDENTIALS[1:])")],
     S + "test_a_private_key_block_is_refused"),
    ("13 the token patterns removed (GitHub)", [(SECRET, "holds_secret(path, patterns.CREDENTIALS[:1] + patterns.CREDENTIALS[2:])")],
     S + "test_a_github_token_is_refused"),
    ("13 the token patterns removed (model key)", [(SECRET, "holds_secret(path, patterns.CREDENTIALS[:1] + patterns.CREDENTIALS[2:])")],
     S + "test_a_model_api_key_is_refused"),
    ("13 .netrc cut from the name list", [('CREDENTIAL_NAMES = (".netrc", ".git-credentials", ".pgpass")',
                                           'CREDENTIAL_NAMES = (".git-credentials", ".pgpass")')], S + "test_a_netrc_is_refused"),
    ("13 .git-credentials cut from the name list", [('CREDENTIAL_NAMES = (".netrc", ".git-credentials", ".pgpass")',
                                                     'CREDENTIAL_NAMES = (".netrc", ".pgpass")')],
     S + "test_a_git_credentials_file_is_refused"),
    ("13 links followed", [("            if stat.S_ISLNK(mode):", "            if False:")], S + "test_a_link_is_refused"),
    ("13 pipes let through", [("            if stat.S_ISFIFO(mode) or stat.S_ISSOCK(mode) or stat.S_ISCHR(mode) or stat.S_ISBLK(mode):",
                               "            if False:")], S + "test_a_pipe_is_refused"),
    ("13 the private-configuration rule removed", [('    if within(real, home / ".config" / "agent-percent-private"):', "    if False:")],
     S + "test_a_folder_inside_the_servers_private_configuration_is_refused"),
    ("13 the ~/.ssh rule removed", [('    if within(real, home / ".ssh"):', "    if False:")], S + "test_a_folder_inside_ssh_is_refused"),
    ("13 an --env option accepted", [("        if args.env:", "        if False:")], S + "test_a_variable_for_the_job_is_refused"),
    ("13 a planted SendEnv=GITHUB_TOKEN", [(CLEAR, '            "-o", "ClearAllForwardings=yes", "-o", "SendEnv=GITHUB_TOKEN"]')],
     S + "test_a_token_in_the_pools_own_environment_never_reaches_the_worker"),
    # item 14 and condition 1
    ("14 the job failed when no worker answers (empty registry)", [(NOWORKER, '                self.end(job, "failed", "no worker answers")')],
     N + "test_an_empty_registry_runs_a_light_job_on_the_server"),
    ("14 the job failed when no worker answers (all silent)", [(NOWORKER, '                self.end(job, "failed", "no worker answers")')],
     N + "test_all_workers_silent_runs_it_on_the_server_too"),
    ("c1 the slot check only on the server path",
     [(SLOT, ""), (NOWORKER, SLOT.replace("\n            ", "\n                ").replace("            if", "                if", 1)
                   + NOWORKER)],
     N + "test_a_heavy_job_without_the_slot_is_placed_nowhere"),
    ("c1 run --heavy loops instead of ending with 75", [("            if args.heavy and not heavy_held:", "            if False:")],
     N + "test_run_heavy_without_the_slot_ends_at_once_with_75"),
    ("c1 a heavy job run on the server without the slot", [(SLOT, "")],
     N + "test_a_heavy_job_without_the_slot_does_not_run_on_the_server"),
    ("14 the pid alone (a reused pid)", [('            alive = start_of(pid) == held["start"]', "            alive = start_of(pid) is not None")],
     N + "test_a_restart_finds_a_server_job_by_its_pid_and_start_time"),
    # item 15 and condition 4
    ("15 the raw stderr printed", [('            return SimpleNamespace(reason="no answer", detail="", info=None)\n        info = worker_info(out)',
                                    '            print(err.decode(), end="")\n            return SimpleNamespace(reason="no answer", '
                                    'detail="", info=None)\n        info = worker_info(out)')],
     NA + "test_a_connect_timeout_message_shows_the_name_only"),
    ("15 rsync's message printed raw", [('            self.say(f"{worker.name}: rsync failed', '            print(f"{worker.name}: rsync failed')],
     NA + "test_rsyncs_message_naming_user_and_host_shows_the_name_only"),
    ("15 the redaction without the IPv6 pattern", [('        line = self.patterns.IP6.sub("<address>", line)\n', "")],
     NA + "test_a_host_key_message_naming_an_address_in_brackets_is_redacted"),
    ("15 the traceback printed", [("    except Exception:  # noqa: BLE001 - one fixed line", "    except ZeroDivisionError:  # noqa: BLE001 - one fixed line")],
     NA + "test_an_unexpected_error_is_one_fixed_line"),
    ("15 the host stored", [("        text = self.redact(json.dumps(self.record, indent=1, sort_keys=True))",
                             "        text = json.dumps(self.record, indent=1, sort_keys=True)"),
                            ('job.update(state="running", worker=worker.name, started=now', 'job.update(state="running", worker=worker.host, started=now')],
     NA + "test_the_record_and_events_hold_names_only"),
    ("c4 the log's last line not redacted", [("            self.say(f\"{job['id']}: the last line of its log:",
                                              "            print(f\"{job['id']}: the last line of its log:")],
     NA + "test_the_last_line_of_a_log_naming_the_host_is_redacted"),
    ("c4 a remote stderr not redacted", [('            self.say(f"{worker.name}: poll failed', '            print(f"{worker.name}: poll failed')],
     NA + "test_a_remote_stderr_naming_an_address_is_redacted"),
    ("c4 ap-worker-info's own name not redacted", [("        for own in info.own:\n            self.redact.add(own, worker.name)\n", "")],
     NA + "test_the_workers_own_name_is_never_shown"),
    ("c4 an orphan's name not redacted", [('                self.say(f"{worker.name}: jobs/{name} is not', '                print(f"{worker.name}: jobs/{name} is not')],
     NA + "test_an_orphan_folder_named_like_an_address_is_redacted"),
    # limits
    ("limit the flock removed", [("            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)", "            pass")],
     LM + "test_a_second_pool_command_gets_pool_busy"),
    ("c5 a raising override taken", [("        if value > TIMEOUTS[match[1]]:", "        if False:")],
     LM + "test_a_raising_timeout_override_is_refused_and_changes_nothing"),
    # item 17 and the shape of ap-worker-info
    ("17 a value of POOL.md changed", [("| `ATTEMPTS` | 3 |", "| `ATTEMPTS` | 4 |")], D + "test_pool_md_holds_the_constants_of_pool_py",
     "infra/worker/POOL.md"),
    ("17 the guide changed", [("# Using worker PCs\n", "# Using worker PCs, changed\n")], D + "test_the_guide_is_unchanged",
     "infra/worker/README.md"),
    ("17 infra/README.md without the pool", [("infra/worker/", "infra/", "all")],
     D + "test_infra_readme_architecture_and_status_name_the_pool", "infra/README.md"),
    ("17 docs/architecture.md without the pool", [("infra/worker/", "infra/", "all")],
     D + "test_infra_readme_architecture_and_status_name_the_pool", "docs/architecture.md"),
    ("17 STATUS.md without the pool", [("infra/worker/", "infra/", "all")],
     D + "test_infra_readme_architecture_and_status_name_the_pool", "STATUS.md"),
    ("3 limits.cpus read from another place", [('cpus = count(worker["limits"].get("cpus"))', 'cpus = count(worker.get("cpus"))')],
     D + "test_the_shape_of_install_worker_sh_is_what_the_pool_reads"),
    ("16 the CI step removed", [("      - name: The worker pool against a stand-in worker, each check seen to fail (AP-64)\n"
                                 "        run: python3 -B infra/worker/test_pool.py\n", "")], CI, ".github/workflows/ci.yml"),
]

# The read-file table: each file the pool reads, fed five ways, each case its own test (the registry's are above).
PLAIN = {"record": (RECORD, "            value = json_of(text_of((self.state / name).read_bytes()))"),
         "events": (EVENTS, '        text = text_of((self.state / "events.jsonl").read_bytes())'),
         "lock": (LOCK, "        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND)\n"),
         "pid": (PID, '        held = json_of(text_of((base / "server.json").read_bytes()))'),
         "exit": (EXITFILE, "    text = text_of(Path(path).read_bytes())\n    if text is None or not re.fullmatch"),
         "log": (TAIL, '        tail = (folder / "log.txt").read_bytes()[-TAIL_BYTES:]\n        if value == 0:'),
         "guard": (GUARD, '    text = path.read_text()\n    if text is None:\n        raise Refused("tools/check_private.py')}
BYTES = {"record": (RECORD, "            value = json_of(read_regular(self.state / name, RECORD_MOST).decode())"),
         "events": (EVENTS, '        text = read_regular(self.state / "events.jsonl", EVENTS_MOST).decode()'),
         "lock": ("        self.lock_fd = fd\n", '        int(os.read(fd, 64) or b"0")\n        self.lock_fd = fd\n'),
         "pid": (PID, '        held = json_of(read_regular(base / "server.json", 4096).decode())'),
         "exit": (EXITFILE, "    text = read_regular(path, 64).decode()\n    if text is None or not re.fullmatch"),
         "log": (TAIL, '        tail = read_tail(folder / "log.txt", TAIL_BYTES).decode().encode()\n        if value == 0:'),
         "guard": PLAIN["guard"]}
OTHER = {"record": ("            if record_sound(value):", "            if value is not None:"),
         "events": ('            if isinstance(value, dict) and isinstance(value.get("event"), str):', "            if value is not None:"),
         "lock": BYTES["lock"],
         "pid": ('        pid = held.get("pid") if isinstance(held, dict) else None', '        pid = held.get("pid")'),
         "exit": ('    if text is None or not re.fullmatch(r"[0-9]{1,3}", text.strip()) or int(text.strip()) > 255:',
                  '    if text is None or not re.fullmatch(r"[0-9]{1,3}", text.strip()):'),
         "log": (TAIL, '        tail = (read_regular(folder / "log.txt", 1 << 30) or b"")[:TAIL_BYTES]\n        if value == 0:'),
         "guard": ("    if not all(isinstance(space.get(name), re.Pattern) for name in names) or not (", "    if False and (")}
WHAT = {"bytes": ("the decode error not caught", BYTES), "shape": ("the shape not checked", OTHER),
        "folder": ("a plain open", PLAIN), "pipe": ("a plain open", PLAIN), "link": ("a plain open", PLAIN)}
WHAT_LOCK = {"bytes": "the lock's content read as a number", "shape": "the lock's content read as a number"}
WHAT_LOG = {"bytes": "the tail decoded strictly", "shape": "the first 4 KiB read instead of the last"}
for _file in ("record", "events", "lock", "pid", "exit", "log", "guard"):
    for _feeding in ("bytes", "shape", "folder", "pipe", "link"):
        _what, _table = WHAT[_feeding]
        _what = (WHAT_LOCK if _file == "lock" else WHAT_LOG if _file == "log" else {}).get(_feeding, _what)
        if _file == "guard" and _feeding == "bytes":
            _what = "a plain read_text"
        CASES.append((f"file {_file}, {_feeding}: {_what}", [_table[_file]], F + f"test_{_file}_{_feeding}"))


def run(where, tests):
    done = subprocess.run([sys.executable, "-B", TESTS, *tests], cwd=where, capture_output=True, text=True, timeout=3600,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    return done.returncode, done.stderr


def verdict(code, err, test):
    """(caught, what is printed): caught when the named test failed by an assertion."""
    failed = re.search(rf"^FAIL: {re.escape(test.split('.')[1])} .*$", err, re.M)
    if code == 0 or not failed:
        return False, err.strip().splitlines()[-1] if err.strip() else ""
    why = re.search(r"^AssertionError.*$", err[failed.start():], re.M)
    return why is not None, (why[0] if why else "")[:200]


def ci_case(where, path, text):
    """The CI row: the copy made a Git repository of the tracked files, then tools/check_ci_tests.py must fail."""
    tracked = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True, check=True).stdout
    names = [n for n in tracked.decode().split("\0") if n and (where / n).exists()]
    subprocess.run(["git", "init", "-q", str(where)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(where), "add", "--pathspec-from-file=-", "--pathspec-file-nul"],
                   input="\0".join(names).encode(), check=True, capture_output=True)
    path.write_text(text)
    done = subprocess.run([sys.executable, "-B", "tools/check_ci_tests.py"], cwd=where, capture_output=True, text=True)
    shutil.rmtree(where / ".git")
    caught = done.returncode == 1 and TESTS in done.stdout + done.stderr
    return caught, (done.stdout + done.stderr).strip().splitlines()[-1][:200] if (done.stdout + done.stderr).strip() else ""


def main():
    wanted = sys.argv[1] if len(sys.argv) > 1 else ""
    if re.fullmatch(r"[12]/2", wanted):
        cases = CASES[int(wanted[0]) - 1::2]
    else:
        cases = [case for case in CASES if wanted in case[0]]
    missed = 0
    with tempfile.TemporaryDirectory() as folder:
        where = Path(folder) / "copy"
        shutil.copytree(ROOT, where, ignore=shutil.ignore_patterns(".git", "__pycache__", "dist"))
        tests = sorted({case[2] for case in cases if case[2] != CI})
        code, err = run(where, tests) if tests else (0, "")
        print(f"unchanged copy: {len(tests)} tests, {'OK' if code == 0 else err[-3000:]}", flush=True)
        if code:
            return 2
        for name, edits, test, *named in cases:
            path = where / (named[0] if named else POOL)
            whole = path.read_text()
            text = whole
            for old, new, *how in edits:
                if how:
                    assert text.count(old) >= 1, (name, old)
                else:
                    assert text.count(old) == 1, (name, old, text.count(old))
                text = text.replace(old, new)
            if test == CI:
                caught, why = ci_case(where, path, text)
            else:
                path.write_text(text)
                caught, why = verdict(*run(where, [test]), test)
            path.write_text(whole)
            missed += not caught
            print(f"{'caught' if caught else 'NOT CAUGHT'} | {name} | {test.split('.')[-1]} | {why}", flush=True)
    print(f"{len(cases)} broken versions, {missed} not caught")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
