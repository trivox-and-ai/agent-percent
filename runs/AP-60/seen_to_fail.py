"""AP-60: every light check seen to fail. Copies the checkout two folders above this file (without .git) into a scratch
folder, runs the named tests on the unchanged copy, then puts each broken version of the page there (every replaced text
must occur exactly once), runs its tests and restores the page. Each named test must fail by an assertion of its own: a
test that only crashes is not caught. The checkout itself is never changed, nothing here reaches GitHub, and nothing
here is a container, a browser or a page server (the browser checks are runs/AP-60/browser_run.py, heavy).

    python3 -B runs/AP-60/seen_to_fail.py [part of a name | 1/2 | 2/2]     (two parts can run side by side)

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
PAGE, TESTS = "services/web/live/index.html", "services/runner/test_show.py"
T, W = "LabTable.", "LabWork."

BAR = '  <div id="lab-views"><h3 id="lab-view">Backlog</h3></div>\n'
BOARD = '  <div id="board">\n'
WIDTHS = ('  section[data-screen="lab"] { max-width: 64rem; min-width: 0; }\n'
          '  section[data-screen="cv"] { max-width: 46rem; min-width: 0; }\n')
FRESH = ("  if (!found || age === null || age < -5) return null;\n"
         "  if (age + (labClock() - lab.dev.at) / 1000 >= LAB_DEV_STALE) return null;\n")
EXPIRY = "  if (age + (labClock() - lab.dev.at) / 1000 >= LAB_DEV_STALE) return null;\n"
AGENTS = ('  if (work && work.agents.length) state.append(labEl("span", "b-line", (work.agents.length > 1 ? "agents: " : '
          '"agent: ") + labFew(work.agents)));\n')
HOOK = "  labDev(answer);  // AP-60: the Lab's list reads the same answer\n"
UPDATING = "  if (answer && answer.updating) return;  // the update's stand-in answers so: keep what is shown\n"
WORKING = '  return found.state === "working" ? found : null;\n'
REST = ('<th scope="col" class="b-wide">Priority</th><th scope="col" class="b-wide">Side</th><th scope="col">Work</th>'
        '</tr></thead>\n        <tbody id="board-list">')  # the open tickets' table only: the text is then unique
ODD = W + "test_the_speedrun_agent_and_odd_entries_mark_nothing_and_throw_nothing"

# (condition or check, name, [(old, new)], [tests that must fail])
CASES = [
    ("A / c2", "the bar removed", [(BAR, "")], [T + "test_a_the_view_bar_names_the_backlog_and_comes_right_before_the_board"]),
    ("A / c2", "the bar made a nav",
     [('<div id="lab-views"><h3 id="lab-view">Backlog</h3></div>', '<nav id="lab-views"><h3 id="lab-view">Backlog</h3></nav>')],
     [T + "test_a_the_view_bar_names_the_backlog_and_comes_right_before_the_board",
      "Screens.test_every_screen_has_a_link_to_all_three"]),
    ("A / c2", "the bar put back inside #board", [(BAR + BOARD, BOARD + BAR)],
     [T + "test_a_the_view_bar_names_the_backlog_and_comes_right_before_the_board"]),
    ("c3", "the shared selector widened for both",
     [(WIDTHS, '  section[data-screen="lab"], section[data-screen="cv"] { max-width: 64rem; min-width: 0; }\n')],
     [T + "test_c3_the_lab_is_64rem_wide_and_the_cv_keeps_46rem"]),
    ("B", "the table laid out by its content", [("table-layout: fixed;", "table-layout: auto;")],
     [T + "test_b_the_board_is_two_tables_with_the_seven_columns_in_order"]),
    ("B", "the header names Title before Type",
     [('<th scope="col">Type</th><th scope="col">Title</th>' + REST, '<th scope="col">Title</th><th scope="col">Type</th>' + REST)],
     [T + "test_b_the_board_is_two_tables_with_the_seven_columns_in_order"]),
    ("B", "a cell omitted for blocked tickets",
     [('labEl("td", "b-wide", item.side || "no epic"), state);',
       '...(by(item) ? [] : [labEl("td", "b-wide", item.side || "no epic")]), state);'),
      ("function labTicket(item, rank, found) {\n",
       "const by = item => Array.isArray(item.blocked_by) && item.blocked_by.length;\nfunction labTicket(item, rank, found) {\n")],
     [W + "test_b_a_ticket_is_one_row_of_seven_cells_and_a_hidden_detail_row"]),
    ("C / c17", "the ticket read from the agent entry, not from its work items",
     [("job[LAB_DEV.ticket] !== item.key) continue;", "agent[LAB_DEV.ticket] !== item.key) continue;")],
     [W + "test_c17a_a_build_by_the_developer", W + "test_c17b_compliance_review_and_test_at_once"]),
    ("C / c17", "at_work ignored", [("agent[LAB_DEV.atWork] !== true || ", "")], [ODD]),
    ("C / c17, H(9) / c18", "tokens treated like working",
     [(WORKING, '  return found.state === "working" || found.state === "tokens" ? found : null;\n')],
     [W + "test_c17d_waiting_for_tokens_with_a_marker_open_marks_nothing_from_the_file",
      W + "test_h9_waiting_for_tokens_names_no_stage_and_no_agent"]),
    ("E / c9", "Story and Task swapped", [("--t-story: #5fcf6f; --t-task: #5aa9ff;", "--t-story: #5aa9ff; --t-task: #5fcf6f;")],
     [T + "test_e_the_type_colours_are_the_named_ones_and_meet_the_contrast"]),
    ("E", "Story set to #2e6b36 (2.93:1)", [("--t-story: #5fcf6f;", "--t-story: #2e6b36;")],
     [T + "test_e_the_type_colours_are_the_named_ones_and_meet_the_contrast"]),
    ("E", "the Story word set to --line", [("#board .b-story { color: var(--t-story); }", "#board .b-story { color: var(--line); }")],
     [T + "test_e_the_type_colours_are_the_named_ones_and_meet_the_contrast"]),
    ("F", "the type word dropped (mark only)",
     [('cell.append(mark, labEl("span", "b-word" + kind, typeof type === "string" ? type : ""));', "cell.append(mark);")],
     [W + "test_f_each_type_has_its_word_and_a_hidden_mark_of_its_own"]),
    ("G", "in work by the board's column only",
     [('const row = labEl("tr", work ? "b-row b-work" : "b-row")',
       'const row = labEl("tr", item.status === "in-progress" || item.status === "in-review" ? "b-row b-work" : "b-row")')],
     [W + "test_g_h1_a_row_in_work_by_the_board_or_by_the_file_and_an_ordinary_row"]),
    ("G", "the edge removed", [("  #board .b-row.b-work > td:first-child { box-shadow: inset 4px 0 0 var(--thought); }\n", "")],
     [T + "test_g_a_row_in_work_has_its_own_background_and_an_edge_mark"]),
    ("H / c18", "an invented agent when none is named",
     [(AGENTS, '  if (work) state.append(labEl("span", "b-line", "agent: " + (work.agents.length ? labFew(work.agents) : "developer")));\n')],
     [W + "test_h2_h3_without_a_fresh_file_the_status_is_shown_and_no_agent_invented"]),
    ("H", "the freshness test removed", [(FRESH, "  if (!found) return null;\n")],
     [W + "test_h2_h3_without_a_fresh_file_the_status_is_shown_and_no_agent_invented"]),
    ("H", "the name rule replaced by any string", [("LAB_ROLE.test(name)", "name.length")],
     [W + "test_h6_a_name_not_shaped_like_a_role_is_dropped_and_makes_no_element"]),
    ("H(7)", "any stage shown", [("&& Object.hasOwn(LAB_STAGES, job[LAB_DEV.stage]) ? job[LAB_DEV.stage]", "? job[LAB_DEV.stage]")],
     [W + "test_h7_a_stage_outside_the_list_is_not_known"]),
    ("H(8)", "the hook called before the updating return", [(UPDATING + "  devRender(answer);\n" + HOOK,
                                                             HOOK + UPDATING + "  devRender(answer);\n")],
     [W + "test_h8_an_updating_answer_leaves_the_last_state_shown"]),
    ("H(8)", "the hook removed", [(HOOK, "")], [W + "test_h8_an_updating_answer_leaves_the_last_state_shown"]),
    ("c18", "the cap removed", [('return words.slice(0, LAB_FEW).join(", ") +', 'return words.join(", ") +')],
     [W + "test_seven_agents_on_one_ticket_show_five_names_and_and_2_more"]),
    ("c18", "the Array.isArray guard removed", [(" || !Array.isArray(agent[LAB_DEV.work])) continue;", ") continue;")], [ODD]),
    ("c5", "no expiry", [(EXPIRY, "")],
     [W + "test_c5_a_fresh_answer_then_90_s_without_another_marks_nothing_at_the_next_poll",
      W + "test_c5_updating_answers_past_90_s_mark_nothing"]),
    ("c5", "an unconditional re-render",
     [("function labRedraw() { if (lab.last && labDerived(labDevState()) !== lab.drawn) labRender(lab.last); }",
       "function labRedraw() { if (lab.last) labRender(lab.last); }")],
     [W + "test_c5_the_same_answer_twice_makes_no_element_the_second_time"]),
    ("c6 / c16", "close removed from the stages", [('  "retro": "in review", "close": "in review",\n', '  "retro": "in review",\n')],
     [W + "test_c16_the_pages_stages_are_the_writers_and_each_has_one_of_the_two_words"]),
    ("c16", "decision mapped to a third word", [('"decision": "in progress",', '"decision": "in decision",')],
     [W + "test_c16_the_pages_stages_are_the_writers_and_each_has_one_of_the_two_words"]),
    ("c6", "the file applied to the closed table", [(" && !LAB_CLOSED.includes(item.status)) {", ") {")],
     [W + "test_the_closed_table_is_never_marked_from_the_file"]),
    ("I", "the file's re-render forgets the open tickets",
     [("  lab.dev = { answer, at: labClock() };\n  labRedraw();\n", "  lab.dev = { answer, at: labClock() };\n  lab.open.clear();\n  labRedraw();\n")],
     [W + "test_i_an_open_ticket_stays_open_when_the_file_rebuilds_the_rows"]),
    ("I", "innerHTML for the Work cell",
     [('state.append(labEl("span", "b-status", labState(item, work)));', "state.innerHTML = labState(item, work);")],
     ["Screens.test_no_html_sink_anywhere_in_the_page"]),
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
    return why is not None, " ".join(filter(None, (case and case[1], why and why[0])))[:200]


def main():
    wanted = sys.argv[1] if len(sys.argv) > 1 else ""
    if re.fullmatch(r"[12]/2", wanted):
        cases = CASES[int(wanted[0]) - 1::2]
    else:
        cases = [case for case in CASES if wanted in case[1]]
    missed = 0
    with tempfile.TemporaryDirectory() as folder:
        where = Path(folder) / "copy"
        shutil.copytree(ROOT, where, ignore=shutil.ignore_patterns(".git", "__pycache__", "dist", "results"))
        path = where / PAGE
        whole = path.read_text()
        tests = sorted({test for case in cases for test in case[3]})
        code, err = run(where, tests)
        print(f"unchanged copy: {len(tests)} tests, {'OK' if code == 0 else err[-2000:]}", flush=True)
        if code or not tests:
            return 2
        for row, name, edits, must_fail in cases:
            text = whole
            for old, new in edits:
                assert text.count(old) == 1, (name, old, text.count(old))
                text = text.replace(old, new)
            path.write_text(text)
            code, err = run(where, must_fail)
            path.write_text(whole)
            for test in must_fail:
                caught, why = verdict(code, err, test)
                missed += not caught
                print(f"{'caught' if caught else 'NOT CAUGHT'} | {row} | {name} | {test.split('.')[1]} | {why}", flush=True)
    print(f"{len(cases)} broken versions, {missed} not caught")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
