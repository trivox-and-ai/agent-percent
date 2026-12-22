"""AP-63: every check of infra/prod-server/test_board_lag.py seen to fail. Copies the checkout two folders above this
file (without .git) into a scratch folder, runs the named tests on the unchanged copy, then puts each broken version of
board-lag there (every replaced text must occur exactly once), runs its test and restores the file. The test must fail
by an assertion of its own: a test that only crashes is not caught. The checkout itself is never changed; nothing here
reaches GitHub or the live page, and nothing is a container or a browser.

    python3 -B runs/AP-63/seen_to_fail.py [part of a name | 1/2 | 2/2]     (two parts can run side by side)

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
SCRIPT, TESTS = "infra/prod-server/board-lag", "infra/prod-server/test_board_lag.py"

SHOWN = 'word == words and source == "branches" and elapsed <= limit'
CELL = "return state_word(rows.get(key)), source, age"
PASSED = "return offset + time.monotonic() - began"
START = "        if passed() > limit:\n            break\n"
LOOP = """        data = bytearray()
        while len(data) <= CAP:
            left = deadline - time.monotonic()
            if left <= 0:
                return None
            connection.sock.settimeout(left)
            piece = answer.read1(CAP + 1 - len(data))  # read() would wait for all of it
            if not piece:
                break
            data += piece
"""
OPEN = "os.open(HARNESS, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)"
SHAPE = ("            if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):\n"
         "                return node.value.value\n            raise CannotRender()\n")
CATCH = ("    except Exception:  # anything else: a fixed phrase, never a traceback (it would name paths of the machine)\n"
         '        say("cannot measure: error")\n        return 2\n')
NO_NODE = "        if node is None:\n            raise CannotRender()\n"
FALLBACK = ('    if node is None:\n        return {i.get("key"): {"in-progress": "in progress", "in-review": "in review"}'
            '.get(i.get("status"), "") for i in board["items"]}\n')
STEPS = "    steps = json.dumps("
POLL_LINE = '        say(f"+{elapsed:.0f} s: " + line(word, source, age))\n'
T, R, O, I, H = "Timer.", "RealBoard.", "Output.", "Inputs.", "Harness."
G = "Timing."

# (name, [(old, new)], test)
CASES = [
    ("1 the timer check removed", [('    if (active, enabled) != ("active", "enabled"):\n        return 1\n', "")],
     T + "test_an_inactive_timer_fails_before_the_page_is_read"),
    ("1 only is-active asked", [('(active, enabled) != ("active", "enabled")', 'active != "active"')],
     T + "test_an_active_but_disabled_timer_fails"),
    ("1 the user manager's text echoed", [('words.append(word if word in known else "other")', "words.append(word)")],
     T + "test_an_odd_answer_of_the_user_manager_is_printed_as_other"),
    ("1 the source not checked", [(SHOWN, "word == words and elapsed <= limit")],
     T + "test_a_row_in_review_from_main_does_not_count"),
    ("1 the Host header left out", [('        connection.putheader("Host", "127.0.0.1")\n', "")],
     R + "test_a_fresh_columns_file_naming_the_ticket_shows_it"),
    ("2 the comparison inverted", [(SHOWN, 'word == words and source == "branches" and elapsed > limit')],
     G + "test_a_row_shown_at_one_second_passes_and_says_when"),
    ("2 the end at the limit removed",
     [(START, ""), ("        rest = limit - passed()\n", '        rest = setting["poll"]\n'), (SHOWN, 'word == words and source == "branches"')],
     G + "test_a_row_shown_only_after_the_limit_fails_at_the_limit"),
    ("2 the time taken from the check's start", [(PASSED, "return time.monotonic() - began")],
     G + "test_the_time_counts_from_the_push_not_from_the_start"),
    ("2 the JSON's status read instead of the rendered cell",
     [(CELL, 'return next((COLUMNS.get(i.get("status"), "other") for i in answer["items"] if i.get("key") == key), '
             '"no row"), source, age')],
     G + "test_the_rendered_cell_counts_not_the_jsons_status"),
    ("2 any row in work counted", [(SHOWN, 'word in COLUMNS.values() and source == "branches" and elapsed <= limit')],
     G + "test_a_row_in_progress_is_not_in_review"),
    ("2 the cell matched by equality only", [('if cell == shown or cell.startswith(shown + " · "):', "if cell == shown:")],
     G + "test_a_row_in_review_and_blocked_counts"),
    ("2 the key matched by prefix", [("rows.get(key)", "next((v for k, v in rows.items() if k.startswith(key)), None)")],
     G + "test_a_row_of_a_longer_key_with_the_same_start_does_not_count"),
    ("2 the future check removed",
     [('        if offset < -FUTURE:\n            say("cannot measure: pushed-at in the future")\n            return 2\n', "")],
     G + "test_a_push_more_than_five_minutes_ahead_is_refused_and_four_is_measured"),
    ("2 the time taken from time.time() on each poll", [(PASSED, "return time.time() - pushed")],
     G + "test_a_step_of_the_wall_clock_does_not_move_the_end"),
    ("2 a push past the limit still read", [(START, "")], G + "test_a_push_already_past_the_limit_fails_without_a_read"),
    ("5 the cap on --limit removed", [('number(options["--limit"], LIMIT, "limit")', 'number(options["--limit"], 10 ** 6, "limit")')],
     G + "test_a_limit_above_900_is_refused"),
    ("5 the cap on --poll removed", [('number(options["--poll"], POLL, "poll")', 'number(options["--poll"], 10 ** 6, "poll")')],
     G + "test_a_poll_above_30_s_is_refused"),
    ("5 the cap on --request removed",
     [('number(options["--request"], REQUEST, "request")', 'number(options["--request"], 10 ** 6, "request")')],
     G + "test_a_request_timeout_above_10_s_is_refused"),
    ("5 the cap on --render removed",
     [('number(options["--render"], RENDER, "render")', 'number(options["--render"], 10 ** 6, "render")')],
     G + "test_a_render_timeout_above_30_s_is_refused"),
    ("3 the state cell printed as found", [(CELL, "return str(rows.get(key)), source, age")],
     O + "test_a_state_cell_with_a_title_in_it_is_a_closed_word"),
    ("3 node's error output let through", [("stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,", "stdout=subprocess.PIPE, stderr=None,")],
     O + "test_a_node_that_fails_after_reading_the_page_says_nothing_of_it"),
    ("3 no catch for any other error", [(CATCH, "")], O + "test_an_error_of_any_other_kind_is_a_fixed_phrase"),
    ("input: the cap removed",
     [("        while len(data) <= CAP:\n            left", "        while True:\n            left"),
      ("answer.read1(CAP + 1 - len(data))", "answer.read1(65536)"),
      ("        if len(data) > CAP:\n            return None\n        return bytes(data)", "        return bytes(data)")],
     I + "test_an_answer_at_the_cap_is_read_and_one_byte_more_is_not"),
    ("input: a plain read()", [(LOOP, "        data = bytearray(answer.read())\n")],
     I + "test_an_answer_without_end_is_dropped_just_above_the_cap"),
    ("input: read(65536) in the loop", [("answer.read1(", "answer.read(")],
     I + "test_an_answer_that_trickles_ends_at_the_polls_deadline"),
    ("input: the first error taken as the end", [(POLL_LINE, POLL_LINE + '        if word == "no page":\n            return 2\n')],
     I + "test_a_stand_in_or_a_broken_answer_is_not_shown_and_the_next_poll_comes"),
    ("input: no timeout on node", [("process.communicate(data, timeout=seconds)", "process.communicate(data)")],
     I + "test_a_node_that_hangs_ends_at_the_render_timeout"),
    ("input: the page written before node's input", [("threading.Thread(target=feed, daemon=True).start()", "feed()")],
     I + "test_a_page_larger_than_a_pipe_is_rendered_and_a_node_that_never_reads_it_ends"),
    ("input: node missing falls back to the JSON", [(NO_NODE, ""), (STEPS, FALLBACK + STEPS)],
     I + "test_node_missing_is_cannot_render"),
    ("file: a plain open", [(OPEN, "os.open(HARNESS, os.O_RDONLY)")], H + "test_a_named_pipe_with_no_writer"),
    ("file: the link followed", [(OPEN, "os.open(HARNESS, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)")],
     H + "test_a_link_to_a_good_harness"),
    ("file: the shape not checked", [(SHAPE, "            return node.value.value\n")],
     H + "test_lab_node_that_is_not_a_string"),
    ("file: bad bytes replaced", [('.decode("utf-8")', '.decode("utf-8", "replace")')], H + "test_bytes_that_do_not_decode"),
    ("file: the size not checked", [("    if len(data) > CAP:\n        raise CannotRender()\n    try:\n        tree", "    try:\n        tree")],
     H + "test_a_file_over_1_mib"),
]


def run(where, tests):
    env = {key: value for key, value in os.environ.items() if key != "BOARD_LAG"}
    done = subprocess.run([sys.executable, "-B", TESTS, *tests], cwd=where, capture_output=True, text=True, timeout=900,
                          env={**env, "PYTHONDONTWRITEBYTECODE": "1"})
    return done.returncode, done.stderr


def verdict(code, err, test):
    """(caught, what is printed): caught when the named test failed by an assertion."""
    failed = re.search(rf"^FAIL: {re.escape(test.split('.')[1])} .*$", err, re.M)
    if code == 0 or not failed:
        return False, err.strip().splitlines()[-1] if err.strip() else ""
    why = re.search(r"^AssertionError.*$", err[failed.start():], re.M)
    return why is not None, (why[0] if why else "")[:200]


def main():
    wanted = sys.argv[1] if len(sys.argv) > 1 else ""
    if re.fullmatch(r"[12]/2", wanted):
        cases = CASES[int(wanted[0]) - 1::2]
    else:
        cases = [case for case in CASES if wanted in case[0]]
    missed = 0
    with tempfile.TemporaryDirectory() as folder:
        where = Path(folder) / "copy"
        shutil.copytree(ROOT, where, symlinks=True, ignore=shutil.ignore_patterns(".git", "__pycache__", "dist"))
        path = where / SCRIPT
        whole = path.read_text()
        tests = sorted({case[2] for case in cases})
        code, err = run(where, tests)
        print(f"unchanged copy: {len(tests)} tests, {'OK' if code == 0 else err[-2000:]}", flush=True)
        if code or not tests:
            return 2
        for name, edits, test in cases:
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
