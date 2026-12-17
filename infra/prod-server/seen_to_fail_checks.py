"""Seen to fail (RULES.md section 3) for the checks of AP-43 as AP-45 fixed them: each mutation puts one broken version
into a copy of the tree in a temporary folder, after asserting that each text it replaces occurs exactly once, and the
tests named with it must fail. One mutation per row of the ticket, per case of runs/AP-45/04-plan.md and per condition
of runs/AP-45/06-plan-decision.md and 10-plan-decision.md; a case without a mutation of its own is named at the end with
the reason.

Run: python3 infra/prod-server/seen_to_fail_checks.py [name ...]   (a few minutes; it changes nothing in the checkout).
Exit 1 when a mutation is not caught."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
P = "infra/prod-server/"
DT, RC, PC, SL, PN = P + "downtime", P + "results-check", P + "public-check", P + "show-log", P + "public-name"
TC, TR, TD = P + "test_checks.py", P + "test_readme_commands.py", P + "test_deploy.py"
MUTATION_SECONDS = 240
OLD_TIME = "/^([01][0-9]|2[0-3]):[0-5][0-9]:([0-5][0-9]|60)$/"
CALL = 'names=$("$here/public-name" 2>/dev/null) || names='
VALIDATE = """if [ -z "$names" ] || printf '%s\\n' "$names" | LC_ALL=C grep -qvE '^[A-Za-z0-9][A-Za-z0-9.-]*$'; then"""
STEPS = """        step = raw - previous
        if (step < -43200) step += 86400
        else if (step < 0) { step = 0; stepped++ }
        now += step
"""
CLAMP = """        t = raw + day
        if (t < now - 43200) { day += 86400; t += 86400 }
        if (t < now) { t = now; stepped++ }
        now = t
"""
SOURCED = """#!/bin/sh
names=$(sed -n 's/^AGENT_PERCENT_HOST=//p' "${SHOW_ENV:-$HOME/show.env}" | tail -n 1 | tr ',' '\\n' | tr -d ' \\t\\r"'"'")
return 0 2>/dev/null || exit 0
"""
OWN_COPY = """names=$(sed -n 's/^AGENT_PERCENT_HOST=//p' "${SHOW_ENV:-$HOME/show.env}" 2>/dev/null | tail -n 1 | tr ',' '\\n' | tr -d ' \\t"'"'"') || names="""
NAME_CHECK = '    return listed if listed and all(NAME.fullmatch(n) for n in listed) else []'
DROP = """        lower = tolower($0)
        for (i = 1; i <= count; i++) if (names[i] != "" && index(lower, tolower(names[i])) > 0) next"""
SWAPS = '        line = swap(line, me, "host")\n        line = swap(line, label, "host")\n'
POSITION = "        if (match(line, /^[A-Z][a-z][a-z] +[0-9]+ [0-9][0-9]:[0-9][0-9]:[0-9][0-9] /)) {"
NO_NAME = """if [ -z "$names" ] || printf '%s\\n' "$names" | LC_ALL=C grep -qvE '^[A-Za-z0-9][A-Za-z0-9.-]*$'; then
    echo "name not set" >&2
    exit 2
fi
me="""
READER = "    found = block_commands(lines) + fenced_commands(lines) + span_commands(lines)"
T = "test_checks."
R = "test_readme_commands."

# (name, [(file, old text, new text), ...], tests)
MUTATIONS = [
    # ----- row 1: a time that is not a time
    ("row 1a: the old time pattern", [(DT, OLD_TIME, "/^[0-9][0-9]:[0-9][0-9]:[0-9][0-9]$/")],
     T + "DowntimeTest.test_a_time_that_is_not_a_time_is_refused_without_quoting_it"),
    ("row 1b: hours checked, minutes not", [(DT, OLD_TIME, "/^([01][0-9]|2[0-3]):[0-9][0-9]:([0-5][0-9]|60)$/")],
     T + "DowntimeTest.test_a_time_that_is_not_a_time_is_refused_without_quoting_it"),
    ("row 1c: a leap second refused", [(DT, OLD_TIME, "/^([01][0-9]|2[0-3]):[0-5][0-9]:([0-5][0-9])$/")],
     T + "DowntimeTest.test_a_time_that_is_not_a_time_is_refused_without_quoting_it"),
    # ----- row 2: one outage
    ("row 2a: the normal line always plural", [(DT, 'plural(outages + 0, "outage")', 'outages + 0 " outages"')],
     T + "DowntimeTest.test_one_outage_is_not_plural_in_either_message"),
    ("row 2b: the still-down line always plural", [(DT, 'plural(outages, "outage") " so far', 'outages " outages so far')],
     T + "DowntimeTest.test_one_outage_is_not_plural_in_either_message"),
    # ----- row 3 and condition 3: the clock steps back
    ("row 3a, 3c: every step back is midnight", [(DT, "if (step < -43200) step += 86400", "if (step < 0) step += 86400")],
     T + "DowntimeTest.test_a_clock_that_steps_back_is_a_short_gap_not_a_day"),
    ("row 3b: the note removed", [(DT, '    if (stepped) print "clock stepped back "', '    if (0) print "clock stepped back "')],
     T + "DowntimeTest.test_a_clock_that_steps_back_is_a_short_gap_not_a_day"),
    ("10 cond. 3: a clamp, not differences", [(DT, STEPS, CLAMP)],
     T + "DowntimeTest.test_a_clock_that_steps_back_is_a_short_gap_not_a_day"),
    # ----- row 4 and condition 1: the best at the start
    ("row 4a, 06 cond. 1: best.json compared byte for byte",
     [(RC, '        if relative != PurePosixPath("best.json"):  # judged by best_check: the new show rewrites it', "        if True:")],
     T + "ResultsCheckTest.test_a_best_that_moved_on_in_the_new_folder_after_the_start_is_judged_too"),
    ("06 cond. 1 (a), the plan's design: the old best not looked for in the story",
     [(RC, "    if in_story(new, held, problems) is False:", "    if False:")],
     T + "ResultsCheckTest.test_the_best_at_the_start_must_stay_in_the_story_even_when_the_best_moved_on "
     + T + "ResultsCheckTest.test_a_best_attempt_that_is_in_no_event_fails"),
    ("06 cond. 1 (b), row 4c: the new folder needs no best.json",
     [(RC, '        problems.append("best.json is not in the new folder")\n', "")],
     T + "ResultsCheckTest.test_a_new_folder_with_no_best_fails"),
    ("06 cond. 1 (c), row 4d: a moved best not judged", [(RC, "    if in_story(new, current, problems) is False:", "    if False:")],
     T + "ResultsCheckTest.test_a_best_that_moved_on_in_the_new_folder_after_the_start_is_judged_too"),
    # ----- row 5 and condition 2: what cannot be read
    ("row 5a: an unreadable old file ends the run",
     [(RC, '    except (Unreadable, NotRegular):\n        problems.append(f"unreadable: {shown(relative)}")\n        return None\n    try:\n        new_fd',
       '    except (Unreadable, NotRegular):\n        raise OSError\n    try:\n        new_fd')],
     T + "ResultsCheckTest.test_an_unreadable_file_or_folder_is_a_plain_failure_and_prints_no_path"),
    ("row 5b: best.json read without its guard",
     [(RC, '    except Unreadable:\n        problems.append(f"unreadable: {name}")\n        return False\n    try:',
       "    except Unreadable:\n        raise\n    try:")],
     T + "ResultsCheckTest.test_an_unreadable_file_or_folder_is_a_plain_failure_and_prints_no_path"),
    ("10 cond. 2: an unreadable folder skipped, as rglob does",
     [(RC, '    except OSError:\n        problems.append(f"unreadable: {shown(relative)}")\n        return files', "    except OSError:\n        return files")],
     T + "ResultsCheckTest.test_an_unreadable_file_or_folder_is_a_plain_failure_and_prints_no_path"),
    ("row 5c, (ii): the path of an unreadable file printed",
     [(RC, '        problems.append(f"unreadable: {shown(relative)}")\n        return None\n    try:\n        new_fd',
       '        problems.append(f"unreadable: {old}/{relative}")\n        return None\n    try:\n        new_fd')],
     T + "ResultsCheckTest.test_an_unreadable_file_or_folder_is_a_plain_failure_and_prints_no_path"),
    # ----- row 6: what is skipped
    ("row 6a: skipped by name at any depth",
     [(RC, "    if len(name.parts) == 1 and (name.name in SKIPPED_TOP_FILES or (folder and name.name in SKIPPED_TOP_FOLDERS)):",
       "    if name.parts[0] in SKIPPED_TOP_FOLDERS or name.name in SKIPPED_TOP_FILES:")],
     T + "ResultsCheckTest.test_a_file_named_like_a_rewritten_one_is_compared_when_it_is_not_at_the_top"),
    ("row 6b: the folder at the top only, the names at any depth",
     [(RC, "    if len(name.parts) == 1 and (name.name in SKIPPED_TOP_FILES or (folder and name.name in SKIPPED_TOP_FOLDERS)):",
       "    if name.name in SKIPPED_TOP_FILES or (len(name.parts) == 1 and folder and name.name in SKIPPED_TOP_FOLDERS):")],
     T + "ResultsCheckTest.test_a_file_named_like_a_rewritten_one_is_compared_when_it_is_not_at_the_top"),
    ("row 6c: the top-level names compared",
     [(RC, 'SKIPPED_TOP_FILES = {"level.json", "live.jpg", "live.new", "watched", "beat.json"}', "SKIPPED_TOP_FILES = set()")],
     T + "ResultsCheckTest.test_what_a_running_show_rewrites_at_the_top_is_not_compared"),
    # ----- row 7: CRLF, one reading
    ("row 7a: the CR kept", [(PN, "n.translate(None, b\" \\t\\\"'\\r\")", "n.translate(None, b\" \\t\\\"'\")")],
     T + "PublicCheckTest.test_a_settings_file_with_crlf_gives_the_name_without_cr"),
    ("row 7b: show-log on its own copy of the old reading", [(SL, CALL, OWN_COPY)],
     T + "PublicCheckTest.test_a_settings_file_with_crlf_gives_the_name_without_cr "
     + T + "PublicCheckTest.test_both_scripts_ask_one_helper_and_hold_no_reading_of_their_own"),
    # ----- row 8 and condition 5: the names dropped
    ("row 8a: the name compared with case", [(SL, DROP, "        for (i = 1; i <= count; i++) if (names[i] != \"\" && index($0, names[i]) > 0) next")],
     T + "ShowLogTest.test_the_name_in_any_letter_case_is_dropped"),
    ("10 cond. 5: only the first name dropped",
     [(SL, 'count = split(ENVIRON["SHOW_LOG_NAMES"], names, "\\n")', 'count = split(ENVIRON["SHOW_LOG_NAMES"], names, "\\n") > 0')],
     T + "ShowLogTest.test_every_name_of_the_list_is_dropped"),
    ("10 cond. 5: the helper takes any name", [(PN, NAME_CHECK, "    return listed")],
     T + "PublicCheckTest.test_the_helper_prints_nothing_for_a_list_that_holds_anything_but_host_names"),
    ("10 cond. 5: no check of the names at all (helper and callers)",
     [(PN, NAME_CHECK, "    return listed"), (PC, VALIDATE, 'if [ -z "$names" ]; then'), (SL, VALIDATE, 'if [ -z "$names" ]; then')],
     T + "PublicCheckTest.test_every_name_of_the_list_must_be_a_host_name"),
    # ----- row 9 and conditions 6 and 12: the machine's name
    ("row 9a, (iii): both steps removed", [(SL, POSITION, "        if (0) {"), (SL, SWAPS, "")],
     T + "ShowLogTest.test_the_machines_name_is_replaced_on_every_line"),
    ("row 9b: the step by position removed", [(SL, POSITION, "        if (0) {")],
     T + "ShowLogTest.test_the_machines_name_is_replaced_on_every_line"),
    ("row 9c: the uname step removed", [(SL, SWAPS, "")],
     T + "ShowLogTest.test_the_machines_name_is_replaced_on_every_line"),
    ("row 9d: uname compared with case",
     [(SL, "        old = tolower(old); out = \"\"\n        while ((at = index(tolower(text), old)) > 0) {",
       "        out = \"\"\n        while ((at = index(text, old)) > 0) {")],
     T + "ShowLogTest.test_the_machines_name_is_replaced_on_every_line"),
    ("06 cond. 6, 10 cond. 12: the name used as a pattern, with no guard",
     [(SL, '        line = swap(line, me, "host")\n', '        gsub(me, "host", line)\n')],
     T + "ShowLogTest.test_an_empty_machine_name_changes_nothing_but_the_fourth_word "
     + T + "ShowLogTest.test_a_machine_name_is_matched_as_text_whatever_it_holds"),
    ("10 cond. 12: the journal passed through grep", [(SL, "clean() {\n    LC_ALL=C awk '", "clean() {\n    grep -v '^$' | LC_ALL=C awk '")],
     T + "ShowLogTest.test_odd_bytes_and_lines_not_in_the_short_format_leave_the_other_lines"),
    # ----- rows 10 and 11
    ("row 10: better not required", [(RC, 'event.get("better") and ', "")],
     T + "ResultsCheckTest.test_an_event_that_matches_but_is_not_a_better_attempt_does_not_count"),
    ("row 11a: every file may grow", [(RC, "        unchanged = same(old_fd, new_fd, jsonl)", "        unchanged = same(old_fd, new_fd, True)")],
     T + "ResultsCheckTest.test_a_grown_file_that_is_not_jsonl_is_changed"),
    ("row 11b: no file may grow", [(RC, '    jsonl = relative.suffix == ".jsonl"', '    jsonl = relative.suffix == ".jsonI"')],
     T + "ResultsCheckTest.test_a_grown_file_that_is_not_jsonl_is_changed"),
    # ----- row 12 and condition 7: the README's commands
    ("row 12a: the old reader, indented blocks only", [(TR, READER, "    found = block_commands(lines)")],
     R + "ReaderTest.test_a_command_in_prose_or_a_fenced_block_is_read_and_must_be_listed "
     + R + "ReadmeCommandsTest.test_every_command_of_the_readme_is_run_clean_or_listed_with_its_reason"),
    ("row 12b, 10 cond. 7: indented and fenced, no spans (deploy install passes unread)",
     [(TR, READER, "    found = block_commands(lines) + fenced_commands(lines)")],
     R + "ReaderTest.test_a_command_in_prose_or_a_fenced_block_is_read_and_must_be_listed "
     + R + "ReadmeCommandsTest.test_every_command_of_the_readme_is_run_clean_or_listed_with_its_reason"),
    ("row 12c: spans, no fenced blocks", [(TR, READER, "    found = block_commands(lines) + span_commands(lines)")],
     R + "ReaderTest.test_a_command_in_prose_or_a_fenced_block_is_read_and_must_be_listed"),
    ("row 12d: a prose entry with no reason",
     [(TR, '("sh -c", "fragment", "part of the hook\'s command, which the block below runs whole")', '("sh -c", "fragment", "")')],
     R + "ReaderTest.test_every_prose_entry_has_a_kind_and_a_reason"),
    ("06 cond. 7: a journalctl span let through, as a list of first words would",
     [(TR, '    return not re.search(r"\\s", text) and Path(text).name not in executables',
       '    return text.startswith("journalctl") or not re.search(r"\\s", text) and Path(text).name not in executables')],
     R + "ReaderTest.test_a_command_in_prose_or_a_fenced_block_is_read_and_must_be_listed"),
    ("10 cond. 7, 12: the README read whatever it is",
     [(TR, '        if not stat.S_ISREG(os.fstat(fd).st_mode):\n            raise Unreadable(f"{path.name} is not a regular file")\n', "")],
     R + "ReaderTest.test_a_readme_of_any_wrong_shape_fails_plainly_and_never_waits"),
    ("10 cond. 7: a README with no command passes",
     [(TR, '    if not found:\n        raise Unreadable("no command found in the README: the reader reads nothing")\n', "")],
     R + "ReaderTest.test_a_readme_of_any_wrong_shape_fails_plainly_and_never_waits"),
    # ----- conditions 4 and 14: the helper, and no name
    ("06 cond. 4, 10 cond. 4: a bare `.` of a helper in sh",
     [(PN, "#!/usr/bin/env python3\n", SOURCED), (PC, CALL, '. "$here/public-name"'), (SL, CALL, '. "$here/public-name"')],
     T + "PublicCheckTest.test_the_helper_in_any_wrong_shape_fails_closed "
     + T + "PublicCheckTest.test_a_settings_file_of_any_wrong_shape_means_no_name"),
    ("10 cond. 4: the helper's output not checked", [(PC, VALIDATE, 'if [ -z "$names" ]; then'), (SL, VALIDATE, 'if [ -z "$names" ]; then')],
     T + "PublicCheckTest.test_the_helper_in_any_wrong_shape_fails_closed"),
    ("10 cond. 14: show-log without a name shows the journal", [(SL, NO_NAME, "me=")],
     T + "ShowLogTest.test_without_a_name_it_shows_nothing"),
    # ----- condition 8: the line argument
    ("06 cond. 8: the argument not checked",
     [(SL, "[ $# -le 1 ] || usage\n", ""), (SL, "case \"$lines\" in '' | *[!0-9]*) usage ;; esac\n", "")],
     T + "ShowLogTest.test_the_line_argument_is_a_number_and_nothing_else"),
    # ----- condition 12: each file the code reads, in every shape
    ("10 cond. 12: downtime reads any readable path", [(DT, '[ $# -eq 1 ] && [ -f "$1" ] && [ -r "$1" ]', '[ $# -eq 1 ] && [ -r "$1" ]')],
     T + "DowntimeTest.test_a_log_of_any_wrong_shape_is_refused_without_its_path"),
    ("10 cond. 12: results-check follows and opens any entry",
     [(RC, "        elif stat.S_ISREG(mode):\n            files.append(name)", "        elif True:\n            files.append(name)"),
      (RC, "os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)", "os.O_RDONLY | os.O_CLOEXEC, dir_fd=fd)")],
     T + "ResultsCheckTest.test_an_entry_of_the_old_folder_that_is_not_a_regular_file_fails_and_is_never_opened"),
    ("10 cond. 12: results-check takes a twin of any shape",
     [(RC, "    if not stat.S_ISREG(os.fstat(file).st_mode):\n        os.close(file)\n        raise NotRegular\n", ""),
      (RC, "os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)", "os.O_RDONLY | os.O_CLOEXEC, dir_fd=fd)")],
     T + "ResultsCheckTest.test_a_twin_in_the_new_folder_that_is_not_a_regular_file_is_missing"),
    ("10 cond. 12: the helper reads the settings whatever they are",
     [(PN, "        if not stat.S_ISREG(os.fstat(fd).st_mode):\n            return None\n", ""),
      (PN, "os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC", "os.O_RDONLY | os.O_CLOEXEC")],
     T + "PublicCheckTest.test_a_settings_file_of_any_wrong_shape_means_no_name"),
    # ----- condition 11: AP-24's reader of downtime
    ("10 cond. 11 (a): the first line reworded", [(DT, '    print total + 0 " seconds down in "', '    print "down for " total + 0 " seconds in "')],
     "test_deploy.Health.test_the_deploy_reads_the_seconds_of_downtime_whatever_the_count_of_outages"),
    ("10 cond. 11 (b): row 2 left out", [(DT, 'plural(outages + 0, "outage")', 'outages + 0 " outages"')],
     "test_deploy.Health.test_the_probe_log_counts_the_stand_in_as_down"),
    # ----- condition 13: the helper in the deploy's world
    ("10 cond. 13: the helper not carried", [(TD, '    "infra/prod-server/public-name",\n', "")],
     "test_deploy.TheDeploy.test_a_deploy_that_passes_records_the_code_of_public_check"),
    # ----- the base: nothing private on any path
    ("(i): downtime quotes a refused line", [(DT, "{ bad = 1; next }", '{ bad = 1; print > "/dev/stderr"; next }')],
     T + "DowntimeTest.test_a_healthy_log_is_zero_and_a_log_that_is_not_one_is_refused_without_quoting_it"),
    ("(iv): curl's error text let through", [(PC, '"https://$host/" 2>/dev/null) || true', '"https://$host/") || true')],
     T + "PublicCheckTest.test_a_failing_curl_prints_000_and_never_the_name_in_its_error_text"),
    ("(v): the base without its check", [(TC, "    def tearDown(self):\n        self.assert_nothing_private()\n", "")],
     T + "TheBase.test_the_base_fails_a_test_that_leaks_and_a_test_that_runs_nothing"),
]

NOT_MUTATED = [
    ("row 8b: lower to upper case only",
     "the test feeds lower, upper and mixed case; row 8a (no case at all) is the mutation, and a half-way case fold "
     "fails the same mixed-case line"),
    ("06 cond. 6: the empty-name guard alone removed",
     "awk's index() never finds an empty string, so without the guard the replacement is still a no-op; the guard "
     "stays for an awk that differs, and the broken version that mangles lines (a pattern replace) is mutated above"),
]

COPY = ["infra", "services", "tools", "docs/templates", ".claude/settings.json", ".claude/hooks", "README.md"]


def ignore(folder, names):
    return [n for n in names if n in ("results", "__pycache__")]


def copy(tree):
    for part in COPY:
        source, target = REPO / part, tree / part
        if not source.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        (shutil.copytree(source, target, ignore=ignore, symlinks=True) if source.is_dir() else shutil.copy(source, target))


def run(tree, tests):
    try:  # a run past the limit has caught a lost bound
        done = subprocess.run([sys.executable, "-W", "ignore", "-m", "unittest", *tests.split()],
                              cwd=tree / "infra" / "prod-server", capture_output=True, text=True, timeout=MUTATION_SECONDS)
    except subprocess.TimeoutExpired:
        return True, f"ran past {MUTATION_SECONDS} s"
    lines = done.stderr.strip().splitlines() or ["(no output)"]
    failing = next((line for line in lines if line.startswith(("FAIL:", "ERROR:"))), "")
    return done.returncode != 0, f"{lines[-1]} {failing}".strip()


def main(argv):
    chosen = [m for m in MUTATIONS if not argv or any(a in m[0] for a in argv)]
    tests = " ".join(sorted({t for m in chosen for t in m[2].split()}))
    with tempfile.TemporaryDirectory() as folder:  # the copy, unchanged, passes every test named
        copy(Path(folder))
        failed, tail = run(Path(folder), tests)
        print(f"unchanged copy: {len(tests.split())} tests, {tail}", flush=True)
        if failed:
            return 2
    failed_to_fail = 0
    for name, replacements, tests in chosen:
        with tempfile.TemporaryDirectory() as folder:
            tree = Path(folder)
            copy(tree)
            for path, old, new in replacements:
                file = tree / path
                text = file.read_text()
                assert text.count(old) == 1, (name, path, old, text.count(old))
                file.write_text(text.replace(old, new))
            caught, tail = run(tree, tests)
            failed_to_fail += not caught
            print(f"{'FAILS' if caught else 'PASSES (not caught)'} | {name} | {tail}", flush=True)
    print(f"{len(chosen)} mutations, {failed_to_fail} not caught")
    for case, reason in NOT_MUTATED if not argv else []:
        print(f"no mutation of its own | {case} | {reason}")
    return 1 if failed_to_fail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
