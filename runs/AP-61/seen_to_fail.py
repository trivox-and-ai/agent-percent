"""AP-61: every check seen to fail. Copies the checkout two folders above this file (without .git) into a scratch folder,
applies each broken version there (every replaced text must occur exactly once), runs the named tests, prints the first
failure line, restores the file and runs the same tests again to show the pass. The checkout itself is never changed.

    python3 -B runs/AP-61/seen_to_fail.py [part of a case name, or a check such as "retro 3"]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FETCHER, BOARD, PAGE = "infra/prod-server/board-status", "tools/board.py", "services/web/live/board.py"
INDEX, DEPLOY, TIMER = "services/web/live/index.html", "infra/prod-server/deploy", "infra/prod-server/agent-percent-board-status.timer"
SHOW = "services/runner/test_show.py"
DEPLOY_TESTS = "infra/prod-server/test_deploy.py"
AT_PLAN = "dcadf89"  # the plan's commit: the Lab script as it was before this build (condition 6)

# (check, name, [(file, old, new)], (test file, test names))
CASES = [
    ("A", "the page passes no statuses file", [(PAGE, ',\n               "--statuses", str(statuses_file())]', "]")],
     (SHOW, "BoardStatus BoardStatusAgree")),
    ("B(i)", "the timer every 20 minutes", [(TIMER, "OnUnitActiveSec=5min", "OnUnitActiveSec=20min")],
     (DEPLOY_TESTS, "Install.test_the_board_status_timer_and_its_run_are_inside_the_bound")),
    ("B(i)", "the file kept 20 minutes", [(BOARD, "STATUS_STALE = 12 * 60", "STATUS_STALE = 20 * 60")],
     (DEPLOY_TESTS, "Install.test_the_board_status_timer_and_its_run_are_inside_the_bound")),
    ("B(ii)", "no run deadline, an interface that hangs",
     [(FETCHER, '        rest = self.ends - time.monotonic()\n        if rest <= 1:\n            raise Unreadable("deadline")\n'
               "        return min(most, rest)\n", "        return most\n")],
     (SHOW, "BoardStatusFallback.test_a_hanging_interface_ends_at_the_runs_deadline")),
    ("C", "done passed as done", [(FETCHER, '"done": "in-review"}', '"done": "done"}')],
     (SHOW, "BoardStatusRule.test_a_branch_that_says_done_shows_in_review")),
    ("C", "the grace 30 minutes", [(FETCHER, "GRACE = 90 * 60", "GRACE = 30 * 60")],
     (SHOW, "BoardStatusRule.test_a_merge_counts_for_90_minutes_until_it_is_live")),
    ("C", "the pull request's state ignored",
     [(FETCHER, "        if mine(open_pulls):\n", "        if mine(open_pulls) or mine(closed_pulls):\n")],
     (SHOW, "BoardStatusRule.test_a_pull_request_closed_without_a_merge_gives_mains_column")),
    ("C", "--prune removed", [(FETCHER, '"--filter=blob:none", "--prune", ', '"--filter=blob:none", ')],
     (SHOW, "BoardStatusRule.test_a_deleted_branch_gives_mains_column")),
    ("C", "the fork check removed", [(FETCHER, '"ours": isinstance(full, str) and full.lower() == self.repo', '"ours": True')],
     (SHOW, "BoardStatusRule.test_a_fork_or_a_head_of_no_repository_counts_for_nothing")),
    ("C", "a head of no repository counted as this one",
     [(FETCHER, '"ours": isinstance(full, str) and full.lower() == self.repo', '"ours": full is None or full.lower() == self.repo')],
     (SHOW, "BoardStatusRule.test_a_fork_or_a_head_of_no_repository_counts_for_nothing")),
    ("C", "a branch's moved file counts whatever its key",
     [(FETCHER, "if found and found[2] == key]", 'if found and "/009-" in found[0]]')],
     (SHOW, "BoardStatusRule.test_only_the_tickets_own_branch_counts")),
    ("C", "the 7-day limit removed",
     [(FETCHER, "        return self.now - UNASKED <= when <= self.now + FUTURE\n", "        return when <= self.now + FUTURE\n")],
     (SHOW, "BoardStatusRule.test_a_branch_without_a_pull_request_counts_for_seven_days")),
    ("C", "the future limit removed",
     [(FETCHER, "        return self.now - UNASKED <= when <= self.now + FUTURE\n", "        return self.now - UNASKED <= when\n")],
     (SHOW, "BoardStatusRule.test_a_branch_without_a_pull_request_counts_for_seven_days")),
    ("C", "an unsettled branch guessed as having no pull request",
     [(FETCHER, "            if self.calls >= 2 + HEAD_CALLS:\n                return False  # not settled in this run: nothing is guessed\n", "")],
     (SHOW, "BoardStatusRule.test_the_state_of_a_pull_request_is_never_guessed")),
    ("D", "the fetch without the blob filter",
     [(FETCHER, '"--depth=1", "--filter=blob:none", ', '"--depth=1", '),
      (FETCHER, '("remote.origin.partialclonefilter", "blob:none"),\n', "")],
     (SHOW, "BoardStatusPrivate.test_nothing_of_a_branch_or_a_pull_request_but_the_column_reaches_any_output")),
    ("D", "the branch names in the journal line", [(FETCHER, "        return found, len(branches)\n", '        return found, " ".join(branches)\n')],
     (SHOW, "BoardStatusPrivate.test_nothing_of_a_branch_or_a_pull_request_but_the_column_reaches_any_output")),
    ("D", "the pull request's title kept in the file, the scan before the rename removed",
     [(FETCHER, '"merged": seconds_of(pull.get("merged_at"))}', '"merged": seconds_of(pull.get("merged_at")), "title": pull.get("title")}'),
      (FETCHER, "                found[key] = column\n", "                found[key] = column\n                found[key + \"-title\"] = open_pulls[0].get(\"title\") if open_pulls else column\n"),
      (FETCHER, "        return not scan.problems\n", "        return True\n")],
     (SHOW, "BoardStatusPrivate.test_nothing_of_a_branch_or_a_pull_request_but_the_column_reaches_any_output")),
    ("D", "the state folder left open to others", [(FETCHER, "    state.chmod(0o700)\n", "    state.chmod(0o755)\n")],
     (SHOW, "BoardStatusPrivate.test_the_state_folder_and_the_file_are_private_and_the_output_is_fixed_words")),
    ("D", "an origin with a login in it accepted (compliance 1)",
     [(FETCHER, 'ORIGIN = re.compile(r"https://github', 'ORIGIN = re.compile(r"https://(?:[^@/]*@)?github')],
     (SHOW, "BoardStatusPrivate.test_an_origin_with_a_login_in_it_is_refused_and_never_printed")),
    ("E", "a failure keeps the last columns", [(FETCHER, "        except Unreadable as why:\n            record(state, False, {}, now)\n",
                                                "        except Unreadable as why:\n")],
     (SHOW, "BoardStatusFallback.test_a_failed_fetch_writes_ok_false_at_once")),
    ("E", "staleness ignored", [(BOARD, " or age > STATUS_STALE", "")],
     (SHOW, "BoardStatusFallback.test_every_unusable_file_gives_mains_columns")),
    ("E", "a file from the future used", [(BOARD, " or age < -STATUS_FUTURE", "")],
     (SHOW, "BoardStatusFallback.test_every_unusable_file_gives_mains_columns")),
    ("E", "an unknown value passed through", [(BOARD, " and value in STATUS_WORDS", "")],
     (SHOW, "BoardStatusFallback.test_every_unusable_file_gives_mains_columns")),
    ("E", "the size cap removed (the bounded read and the length check)",
     [(BOARD, "data = file.read(STATUS_CAP + 1)", "data = file.read()"),
      (BOARD, "        if len(data) > STATUS_CAP:\n            return None, None\n", "")],
     (SHOW, "BoardStatusFallback.test_every_unusable_file_gives_mains_columns")),
    ("E", "the interface asked again after a 403 or 429",
     [(FETCHER, "        wait = self.waiting()\n        if wait:\n            raise Unreadable(\"limit\")\n", "")],
     (SHOW, "BoardStatusFallback.test_a_refusal_of_the_interface_stops_asking_for_the_hour")),
    ("E", "the lag sentence removed", [(INDEX, '? " " + LAB_LAG : "";', '? "" : "";')],
     (SHOW, "LabPage.test_without_the_branches_columns_the_list_says_that_statuses_may_lag")),
    ("F", "the export without the overlay (only the page would have it)",
     [(BOARD, '"status": shown[key], "rank"', '"status": ticket.column, "rank"')],
     (SHOW, "BoardStatusAgree")),
    ("G", "push in the fetcher", [(FETCHER, "class Unreadable(Exception):\n", "# afterwards: git push\nclass Unreadable(Exception):\n")],
     (SHOW, "BoardStatusShape.test_the_fetcher_has_no_push_no_gh_no_login_and_no_token")),
    ("G", "an Authorization header sent",
     [(FETCHER, 'headers={"User-Agent": USER_AGENT, ', 'headers={"Authorization": "Bearer x", "User-Agent": USER_AGENT, ')],
     (SHOW, "BoardStatusShape")),
    ("G", "the units not in UNIT_FILES",
     [(DEPLOY, '    "board-status.service": "infra/prod-server/agent-percent-board-status.service",\n'
               '    "board-status.timer": "infra/prod-server/agent-percent-board-status.timer",\n', ""),
      (DEPLOY, 'TIMERS = ("deploy.timer", "monitor.timer", "board-status.timer")', 'TIMERS = ("deploy.timer", "monitor.timer")')],
     (DEPLOY_TESTS, "Install.test_every_unit_file_of_the_folders_is_installed_and_every_timer_enabled")),
    ("cond. 5", "the board state dropped from a test install's units",
     [(DEPLOY, '    if settings.board_state:  # every unit: the board status writes the folder and the page reads it\n'
               '        extra.append(f"Environment=AGENT_PERCENT_BOARD_STATE={settings.board_state}")\n', "")],
     (DEPLOY_TESTS, "Install.test_a_test_install_never_names_the_live_board_state_or_a_live_unit")),
    ("cond. 5", "live_paths true with the board state set",
     [(DEPLOY, " and not self.board_state\n", "\n")],
     (DEPLOY_TESTS, "Install.test_a_test_install_never_names_the_live_board_state_or_a_live_unit")),
    ("cond. 6", "the Lab script as it is at dcadf89 (\"in work\")", [(INDEX, None, AT_PLAN)],
     (SHOW, "LabPage.test_a_row_names_its_column_from_the_overlaid_answer")),
    # Retro proposal 3: every file the board tool and the fetcher read, in every kind; a run that waits is killed at the
    # test's bound (30 s) and fails.
    ("retro 3", "the statuses file read as before (a blocking open of any kind of file)",
     [(BOARD, "    data = read_regular(path, STATUS_CAP)  # a folder, a pipe or a link to nowhere counts as missing, never a wait\n",
       "    data = Path(path).read_bytes()[:STATUS_CAP + 1]\n")],
     (SHOW, "BoardStatusInputs.test_a_statuses_file_of_another_kind_counts_as_missing_and_is_never_waited_on")),
    ("retro 3", "the board tool's reader without its kind check and opened blocking",
     [(BOARD, "os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)", "os.open(path, os.O_RDONLY | os.O_CLOEXEC)"),
      (BOARD, "        if not stat.S_ISREG(os.fstat(descriptor).st_mode):\n            return None\n        chunks", "        chunks")],
     (SHOW, "BoardStatusInputs.test_a_statuses_file_of_another_kind_counts_as_missing_and_is_never_waited_on "
            "BoardStatusInputs.test_a_board_file_of_another_kind_is_refused_by_name_and_never_waited_on")),
    ("retro 3", "the board tool's reader follows a link",
     [(BOARD, "os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)", "os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)")],
     (SHOW, "BoardStatusInputs.test_a_statuses_file_of_another_kind_counts_as_missing_and_is_never_waited_on")),
    ("retro 3", "a ticket, epic or README read as before (read_text of any kind of file)",
     [(BOARD, "    data = read_regular(path)\n    if data is None:\n        raise Refused(f\"{Path(path).name}: not a readable file\")\n",
       "    data = Path(path).read_bytes()\n")],
     (SHOW, "BoardStatusInputs.test_a_board_file_of_another_kind_is_refused_by_name_and_never_waited_on")),
    ("retro 3", "wait.json read as before",
     [(FETCHER, 'read_regular(self.state / "wait.json", WAIT_CAP)', '(self.state / "wait.json").read_bytes()')],
     (SHOW, "BoardStatusInputs.test_a_state_file_of_another_kind_neither_stops_nor_hangs_the_fetcher")),
    ("retro 3", "the lock opened as before (blocking, any kind, through a link)",
     [(FETCHER, '    descriptor = open_lock(state / "lock")\n',
       '    descriptor = os.open(state / "lock", os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)\n')],
     (SHOW, "BoardStatusInputs.test_a_state_file_of_another_kind_neither_stops_nor_hangs_the_fetcher")),
    ("retro 3", "the lock made through a link",
     [(FETCHER, "os.O_WRONLY | os.O_CREAT | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC", "os.O_WRONLY | os.O_CREAT | os.O_NONBLOCK | os.O_CLOEXEC")],
     (SHOW, "BoardStatusInputs.test_a_state_file_of_another_kind_neither_stops_nor_hangs_the_fetcher")),
    ("retro 3", "columns.json that cannot be written crashes the run",
     [(FETCHER, '    try:\n        write_file(state / "columns.json", text + "\\n")\n    except OSError:\n        return "write"\n',
       '    write_file(state / "columns.json", text + "\\n")\n')],
     (SHOW, "BoardStatusInputs.test_a_state_file_of_another_kind_neither_stops_nor_hangs_the_fetcher")),
    ("retro 3", "a store of another kind kept",
     [(FETCHER, "        if os.path.lexists(self.store) and not is_folder(self.store):\n            self.store.unlink()\n", "")],
     (SHOW, "BoardStatusInputs.test_a_state_file_of_another_kind_neither_stops_nor_hangs_the_fetcher")),
    ("retro 3", "a folder that is no bare store kept",
     [(FETCHER, '        if is_folder(self.store) and not (is_regular(self.store / "HEAD") and is_folder(self.store / "objects")):\n'
                "            shutil.rmtree(self.store)\n", "")],
     (SHOW, "BoardStatusInputs.test_a_state_file_of_another_kind_neither_stops_nor_hangs_the_fetcher")),
    ("retro 3", "the scanner loaded as before",
     [(FETCHER, "    source = read_regular(path, SCAN_CAP)  # a folder, a pipe or a link in its place: no scan, so nothing passes\n",
       "    source = path.read_bytes()\n")],
     (SHOW, "BoardStatusInputs.test_a_scanner_of_another_kind_passes_nothing_and_is_never_waited_on")),
    ("retro 3", "the state folder taken through a link",
     [(FETCHER, "        folder = os.open(state, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)\n"
                "        try:\n            os.fchmod(folder, 0o700)\n        finally:\n            os.close(folder)\n",
       "        state.chmod(0o700)\n")],
     (SHOW, "BoardStatusInputs.test_a_state_folder_of_another_kind_is_refused_and_nothing_is_written_through_it")),
]


def run(where, test_file, names):
    done = subprocess.run([sys.executable, "-B", test_file, *names.split()], cwd=where, capture_output=True, text=True,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
                          timeout=900)
    out = done.stderr + done.stdout
    lines = out.splitlines()
    first = next((i for i, line in enumerate(lines) if re.match(r"(FAIL|ERROR): ", line)), None)
    why = ""
    if first is not None:
        why = next((line.strip() for line in lines[first + 1:] if re.match(r"\s*\w*(Error|Exception)\b", line)), "")
        case = re.sub(r" \(__main__\.[^)]*\)", "", lines[first].strip())  # the case once, not twice
        why = case + " | " + why
    last = [line for line in lines if line.strip()][-1] if lines else ""
    return why, last


def main():
    wanted = sys.argv[1] if len(sys.argv) > 1 else ""
    with tempfile.TemporaryDirectory() as folder:
        where = Path(folder) / "copy"
        shutil.copytree(ROOT, where, ignore=shutil.ignore_patterns(".git", "__pycache__", "dist"))
        for check, name, edits, (test_file, names) in CASES:
            if wanted not in name and wanted != check:
                continue
            kept = {}
            for rel, old, new in edits:
                path = where / rel
                kept.setdefault(rel, path.read_text())
                text = path.read_text()
                if old is None:  # the whole file as it was at a commit
                    text = subprocess.run(["git", "-C", str(ROOT), "show", f"{new}:{rel}"], capture_output=True,
                                          text=True, check=True).stdout
                else:
                    assert text.count(old) == 1, (name, rel, text.count(old))
                    text = text.replace(old, new)
                path.write_text(text)
            try:
                broken, last = run(where, test_file, names)
            finally:
                for rel, text in kept.items():
                    (where / rel).write_text(text)
            restored = run(where, test_file, names)[1]
            print(f"- {check}: {name}\n    broken: {broken[:400] or 'NOT SEEN TO FAIL: ' + last}\n    restored: {restored}",
                  flush=True)


if __name__ == "__main__":
    main()
