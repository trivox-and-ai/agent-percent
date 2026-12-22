"""AP-69: every check seen to fail. Copies the checkout two folders above this file (without .git) into a scratch folder,
runs the named tests on the unchanged copy, then puts each broken version there (every replaced text must occur exactly
once), runs its test and restores the file. The test must fail by an assertion of its own: a test that only crashes is
not caught. The checkout itself is never changed, nothing here reaches GitHub, and nothing is a container or a browser.

    python3 -B runs/AP-69/seen_to_fail.py [part of a name | 1/2 | 2/2]     (about 5 minutes; two parts can run side by side)

Exit 1 when a broken version is not caught, 2 when the unchanged copy fails. The first three rows need the commit 2455557
in the clone.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT, TESTS = "infra/prod-server/board-status", "services/runner/test_show.py"
BEFORE = "2455557"
SIZE, MEMORY, RULE, INPUTS = "BoardStatusSize.", "BoardStatusMemory.", "BoardStatusRule.", "BoardStatusInputs."

LOOP = """                data = bytearray()
                while len(data) <= API_BYTES:
                    self.left(API_SECONDS)
                    piece = answer.read1(min(PIECE, API_BYTES + 1 - len(data)))  # read() would wait for all of it
                    if not piece:
                        break
                    data += piece
"""
LIMIT = '        if len(data) > API_BYTES:\n            raise Unreadable("large")\n'
SETTLED = "        if on_open or (opened[1] == -math.inf and (on_closed or closed[1] == -math.inf)):\n"
FIRST = ('        if entry and max([opened[1], closed[1]] + [p["updated"] for p in on_open + on_closed]) < entry[2] - FUTURE:\n'
         "            return entry[0], entry[1]\n")
HOLDS = '            if max([opened[1], closed[1]] + [p["updated"] for p in on_closed]) < since:\n'
ORDER = "key=lambda b: (b[1][2], -b[1][1], b[0])"
STATE = "            state = self.settle(branch, opened, closed, remembered.get(branch))\n"
BOUND = "                if self.calls >= 2 + HEAD_CALLS:\n                    continue  # not settled in this run: nothing is guessed\n"
READ = 'read_regular(self.state / "known.json", KNOWN_CAP)'
WRITE = '        with contextlib.suppress(OSError):\n            write_file(self.state / "known.json", text)\n'
NEITHER = "test_a_state_file_of_another_kind_neither_stops_nor_hangs_the_fetcher"
UNSOUND = MEMORY + "test_what_is_not_sound_in_the_memory_is_asked_again"
SMALL = MEMORY + "test_the_memory_is_small_private_and_loses_branches_that_are_gone"
WORD = SIZE + "test_too_large_has_a_word_of_its_own_and_no_or_a_broken_answer_stays_api"
PAGES = SIZE + "test_every_query_asks_for_the_same_page_the_newest_first"
TRICKLE = SIZE + "test_an_answer_that_trickles_ends_at_the_runs_deadline"
ENDS = MEMORY + "test_with_a_full_open_list_a_remembered_open_branch_that_was_closed_ends"

# (name, [(old, new)] or None for the whole script of BEFORE, test)
CASES = [
    ("1 the script of 2455557, open list", None, SIZE + "test_a_full_open_list_of_the_longest_descriptions_is_read"),
    ("1 the script of 2455557, closed list", None, SIZE + "test_a_full_closed_list_of_the_longest_descriptions_is_read"),
    ("1 the script of 2455557, list of one branch", None,
     SIZE + "test_a_full_list_of_one_branch_of_the_longest_descriptions_is_read"),
    ("1 PULL_BYTES at 512 KiB", [("PULL_BYTES = 1024 * 1024", "PULL_BYTES = 512 * 1024")],
     SIZE + "test_a_full_closed_list_with_every_character_escaped_twice_is_read"),
    ("1 the open query left at 100", [('f"state=open&{LATEST}"', '"state=open&sort=updated&direction=desc&per_page=100"')], PAGES),
    ("1 the closed query left at 100",
     [('f"state=closed&{LATEST}"', '"state=closed&sort=updated&direction=desc&per_page=100"')], PAGES),
    ("1 the query of one branch left at 100",
     [("&state=all&{LATEST}", "&state=all&sort=updated&direction=desc&per_page=100")], PAGES),
    ("2 the limit's comparison removed", [(LIMIT, "")],
     SIZE + "test_an_answer_at_the_limit_is_read_and_one_byte_more_is_refused"),
    ("2 reading without a cap",
     [("while len(data) <= API_BYTES:", "while True:"), ("read1(min(PIECE, API_BYTES + 1 - len(data)))", "read1(PIECE)")],
     SIZE + "test_an_answer_without_end_is_dropped_just_above_the_limit"),
    ("2 one single read of the whole answer", [(LOOP, "                data = answer.read(API_BYTES + 1)\n")], TRICKLE),
    ("2 read(65536) in the loop", [("answer.read1(", "answer.read(")], TRICKLE),
    ("3 a branch missing from the page taken as having no pull request", 
     [(STATE, STATE + '            state = state or ("none", None)\n')],
     MEMORY + "test_a_branch_whose_closed_pull_request_is_outside_the_page_shows_mains_column"),
    ("3 the order by name", [(ORDER, "key=lambda b: b[0]")], MEMORY + "test_a_new_branch_is_asked_about_before_old_ones"),
    ("3 the order without the newest head", [(ORDER, "key=lambda b: (b[1][2], b[0])")],
     RULE + "test_the_state_of_a_pull_request_is_never_guessed"),
    ("3 the order without the references", [(ORDER, "key=lambda b: (-b[1][1], b[0])")],
     MEMORY + "test_a_new_branch_with_an_older_head_commit_is_still_asked_about_first"),
    ("3 ls-remote with --heads", [('"ls-remote", "origin"', '"ls-remote", "--heads", "origin"')],
     MEMORY + "test_a_new_branch_with_an_older_head_commit_is_still_asked_about_first"),
    ("3 the references counted as branches", [(' for commit, ref in refs if ref.startswith("refs/heads/")}', " for commit, ref in refs}")],
     MEMORY + "test_references_of_pull_requests_are_no_branches"),
    ("3 the memory never written", [(WRITE, "")], MEMORY + "test_two_new_branches_are_settled_in_two_runs_and_stay"),
    ("3 the memory never read", [("remembered = self.memory()", "remembered = {}")],
     MEMORY + "test_old_branches_are_asked_about_once"),
    ("3 the memory looked at before the open list", [(SETTLED, FIRST + SETTLED)],
     MEMORY + "test_a_remembered_closed_branch_that_is_reopened_counts_whatever_the_clocks_say"),
    ("3 the memory looked at before the closed list",
     [(SETTLED, '        if on_open:\n            return "open", None\n' + FIRST + SETTLED)],
     MEMORY + "test_a_remembered_branch_whose_pull_request_is_on_the_closed_page_is_judged_by_the_page"),
    ("3 the reach not compared", [(HOLDS, '            if max([0] + [p["updated"] for p in on_closed]) < since:\n')],
     MEMORY + "test_a_memory_older_than_the_page_reaches_is_asked_again"),
    ("3 an entry of no usable time passed over",
     [("reach = math.inf if None in times else min(times)", "reach = min(time for time in times if time is not None)")],
     MEMORY + "test_a_full_page_with_an_entry_of_no_usable_time_reaches_nothing"),
    ("3 a full open list taken as whole", [("if on_open or (opened[1] == -math.inf and (", "if on_open or (True and (")],
     MEMORY + "test_with_a_full_open_list_a_branch_missing_from_it_is_asked_about"),
    ("3 an update after T ignored", [(HOLDS, "            if max(opened[1], closed[1]) < since:\n")], ENDS),
    ("3 no margin for clocks that differ", [("since = entry[2] - FUTURE", "since = entry[2]")], ENDS),
    ("3 the verdict kept instead of the merge time",
     [("                return entry[0], entry[1]\n", "                return entry[0], entry[1] and self.now\n")],
     MEMORY + "test_a_remembered_merge_ends_after_90_minutes"),
    ("3 a remembered branch without a pull request never ends",
     [("            return self.now - UNASKED <= when <= self.now + FUTURE\n", "            return when <= self.now + FUTURE\n")],
     MEMORY + "test_a_remembered_branch_without_a_pull_request_ends_after_seven_days"),
    ("3 the reference taken as the answer", [(STATE, STATE + '            state = ("closed", None) if pulled else state\n')],
     MEMORY + "test_a_forks_pull_request_with_the_same_commit_does_not_hide_a_branch"),
    ("3 only kept entries counted", [("if len(pulls) >= PAGE:", "if len(list(filter(None, map(self.keep, pulls)))) >= PAGE:")],
     MEMORY + "test_an_entry_that_is_dropped_still_fills_the_page"),
    ("4 the word api for both", [('raise Unreadable("large")', 'raise Unreadable("api")')], WORD),
    ("4 a cut-off chunk not caught", [("(OSError, ValueError, http.client.HTTPException)", "(OSError, ValueError)")], WORD),
    ("5 the limit on questions removed", [(BOUND, "")], MEMORY + "test_no_run_asks_more_than_three_times"),
    ("file: a plain open",
     [(READ, '(self.state / "known.json").read_bytes() if (self.state / "known.json").exists() else None')], INPUTS + NEITHER),
    ("file: a failed write not let go", [(WRITE, '        write_file(self.state / "known.json", text)\n')], INPUTS + NEITHER),
    ("file: the size not checked", [("if data is None or len(data) > KNOWN_CAP:", "if data is None:")], UNSOUND),
    ("file: endless nesting not caught", [("except (ValueError, RecursionError):", "except ValueError:")], UNSOUND),
    ("file: the version not checked", [(' or known.get("version") != 1', "")], UNSOUND),
    ("file: another shape", [("if not isinstance(known, dict) or ", "if ")], UNSOUND),
    ("file: branches of another shape", [(' or not isinstance(known.get("branches"), dict):', ":")], UNSOUND),
    ("file: an entry's type not checked", [("isinstance(entry, list) and len(entry) == 3", "len(entry) == 3")], UNSOUND),
    ("file: an entry's length not checked", [("isinstance(entry, list) and len(entry) == 3", "isinstance(entry, list)")], UNSOUND),
    ("file: the state's word not checked", [(' and entry[0] in ("open", "closed", "none")', "")], UNSOUND),
    ("file: the merge time not checked", [("(entry[1] is None or is_time(entry[1], self.now + FUTURE)) and ", "")], UNSOUND),
    ("file: a time's type not checked", [("isinstance(value, (int, float)) and ", "")], UNSOUND),
    ("file: true taken as a time", [(" and not isinstance(value, bool)", "")], UNSOUND),
    ("file: a time below zero", [("and 0 <= value <= latest", "and value <= latest")], UNSOUND),
    ("file: the check for the future removed", [("is_time(entry[2], self.now)", "is_time(entry[2], math.inf)")], UNSOUND),
    ("file: every branch kept", [("[:KNOWN_MAX]", "")], SMALL),
    ("file: the oldest branches kept", [("key=lambda b: -branches[b[0]][1]", "key=lambda b: branches[b[0]][1]")], SMALL),
    ("file: more kept than can be read again", [("KNOWN_CAP = 256 * 1024", "KNOWN_CAP = 64 * 1024")], SMALL),
    ("file: branches that are gone stay",
     [("            remembered = self.memory()\n", "            remembered = known = self.memory()\n"),
      ("key=lambda b: -branches[b[0]][1]", "key=lambda b: -branches.get(b[0], (0, 0))[1]")], SMALL),
]


def run(where, tests):
    done = subprocess.run([sys.executable, "-B", TESTS, *tests], cwd=where, capture_output=True, text=True, timeout=900,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    return done.returncode, done.stderr


def verdict(code, err, test):
    """(caught, what is printed): caught when the named test failed by an assertion."""
    failed = re.search(rf"^FAIL: {re.escape(test.split('.')[1])} .*$", err, re.M)
    if code == 0 or not failed:
        return False, err.strip().splitlines()[-1] if err.strip() else ""
    case = re.search(r"\) ([\[(].*)$", failed[0])
    why = re.search(r"^AssertionError.*$", err[failed.start():], re.M)
    return why is not None, " ".join(filter(None, (case and case[1], why and why[0])))[:220]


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
        path = where / SCRIPT
        whole = path.read_text()
        tests = sorted({case[2] for case in cases})
        code, err = run(where, tests)
        print(f"unchanged copy: {len(tests)} tests, {'OK' if code == 0 else err[-2000:]}", flush=True)
        if code or not tests:
            return 2
        for name, edits, test in cases:
            if edits is None:
                text = subprocess.run(["git", "-C", str(ROOT), "show", f"{BEFORE}:{SCRIPT}"], capture_output=True,
                                      text=True, check=True).stdout
            else:
                text = whole
                for old, new in edits:
                    assert text.count(old) == 1, (name, old, text.count(old))
                    text = text.replace(old, new)
            path.write_text(text)
            caught, why = verdict(*run(where, [test]), test)
            path.write_text(whole)
            missed += not caught
            print(f"{'caught' if caught else 'NOT CAUGHT'} | {name} | {test.split('.')[1]} | {why}", flush=True)
    print(f"{len(cases)} broken versions, {missed} not caught")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
