---
ticket: AP-28
stage: build
role: developer
result: done
commit:
model: sonnet
tokens_out: total 269657
started: 2026-12-16
ended: 2026-12-17
---

## Summary

Part A of the decision's condition 2 is built and light: the board tool's `Board.queue()`, the new export fields,
`export --out -`, `side` on the seven epics checked by `validate`, and `services/web/live/board.py` with its
`board_answer(query, now)`. `serve.py`, `index.html` and `check.py` are untouched (AP-24 changes them). Tests: board
tool 38 (33 before), show 127 (116 before, 11 new in class `BoardList`), `board.py validate` valid (49 tickets),
`check_private.py files` ran (its private list is missing on this machine, so names are not checked).

## What was done

- `tools/board.py`: `QUEUE_COLUMNS`, `Board.queue()`, `export_data()` (no git, no write), export fields `queue`, and per
  ticket `side`, `open_blockers`, `file`, `kitchen`; `export --out -` prints and writes nothing; `problems()` refuses an
  epic without a known `side` (EPIC-01 and 06 support; 02 to 05 and 07 product).
- `services/web/live/board.py`: runs the tool with `sys.executable` and a fixed list, no shell, 10 s timeout, stderr
  and output dropped on failure (log: "board export failed (exit n)"); cache 20 s, one run at a time, a failed refresh
  keeps the last list with `stale: true`, none gives 503; `key` is one value, `fullmatch` of `AP-[0-9]{1,6}`, else 400;
  `done` counts only as `1`; a request blocker becomes one flag, its name never leaves; a link field is kept only if it
  fully matches the file and kitchen shapes. Nothing of the request is echoed.
- Tests: `tools/tests/test_board.py` (queue by hand-written list, the workflow sentence against `QUEUE_COLUMNS`, export
  fields, side validation, stdout export with `Board.git` patched to raise and the file list equal before and after);
  `services/runner/test_show.py` class `BoardList` calls `board_answer` directly.
- Finding for part B: `agent.py` puts `tools/` first on `sys.path`, so `import board` inside the show's tests loads
  `tools/board.py`. The test loads the page module by its path (`importlib`); `serve.py` should import it the same way
  or by a name that cannot clash.

## Broken versions seen to fail (scripted, each text occurs once; the script restores the file)

Script: `broken.py` in the build's scratch folder; each row is an exact-text change. First failing test line, then the
full suites pass after the restore (last lines: `Ran 38 tests ... OK`, `Ran 127 tests ... OK`).

| Broken version | First failing test |
|---|---|
| backlog before todo in `QUEUE_COLUMNS` | `FAIL: test_queue_is_in_review_in_progress_todo_backlog_each_by_rank` and `test_the_queue_follows_the_sentence_in_the_workflow` |
| in-review and in-progress swapped | same two, plus `test_export_to_stdout_reads_only_and_runs_no_git` |
| side not validated | `FAIL: test_an_epic_needs_a_known_side` |
| `open_blockers` from the raw `blocked_by` | `FAIL: test_export_adds_side_blockers_file_and_kitchen` |
| `--out -` also writes `dist/board.json` | `FAIL: test_export_to_stdout_reads_only_and_runs_no_git` |
| export runs git | `FAIL: test_export_to_stdout_reads_only_and_runs_no_git` |
| server sorts by priority | `FAIL: test_the_order_is_the_one_written_by_hand` |
| `$` instead of `fullmatch` | `FAIL: test_a_key_is_one_full_match (query='key=AP-1%0A')` |
| last `key` taken | `FAIL: test_a_key_is_one_full_match (query='key=AP-1&key=AP-2')` |
| cache of 60 s | `FAIL: test_a_change_to_the_board_shows_after_the_cache_and_not_before` (the first try did not fail: the test used `CACHE` itself; changed to 19 s and 21 s literals, then seen to fail) |
| done always included | `FAIL: test_done_and_cancelled_come_only_on_request_and_after_the_open_ones` |
| tool's stderr passed to the log | `FAIL: test_the_tools_own_words_stay_out_of_the_log` |
| request name sent to the page | `FAIL: test_a_request_is_a_flag_and_its_name_never_leaves` |
| list dropped on a failed refresh | `ERROR: test_a_failed_read_keeps_the_last_list_as_stale_and_none_is_503` |
| link from an unchecked `file` | `FAIL: test_a_link_is_made_only_from_a_file_and_a_kitchen_of_the_right_shape` |
| tool run through a shell | `FAIL`/`ERROR` in `BoardList` (6 failures, 2 errors) |

## What the plan left out (condition 13) and what part B leaves

- The comparison on the real board only proves the order is passed through unchanged; the independent proof is the
  hand-written list on the fixture. The "in work" mark shows nothing on `main` today (tickets move to `in-progress` only
  on their own branch). A deploy that changes the page reloads it, so "without a reload" holds for board changes only.
  The page never says nothing is in work.
- Not run here: the private-value scan over the real `/board` answer (no `serve.py` ran; `check_private.py files` ran).
- Part B, after AP-24 merges: merge `main` in, record which lines of `serve.py` and `index.html` moved since `895f81a`;
  import the module without the name clash above and add the one `/board` branch (after the host check, no
  `presence.story()`, using AP-24's `CHECKOUT`; also set `board_page.ROOT` from it); the Lab list in `<div id="board">`
  with scoped CSS and `startLab()`; the stand-in's 404 case; the fake-DOM renderer cases (markup titles, the
  `javascript:` comment, 404 then 200 keeps the list); static checks scoped to the Lab script; `check.py` paths; the
  `Screens` heading check; server cases in class `Server` (400 queries, loopback answer, host check, `/board/` 404);
  the private-value scan; STATUS.md and `docs/architecture.md` open question 6.


## Part B (2026-12-17, after AP-24 merged; `main` is merged into the branch)

Light throughout (condition 1): no `serve.py` or `show` ran as a program, no container, no browser. The only server is
the in-process loopback one of the existing tests (class `BoardPath` makes it as class `Server` does). `node` runs the
renderer cases and fails, not skips, when it is missing.

### Which lines moved since 895f81a (AP-24)

`git diff 895f81a main` on `services/web/live/`:

- `serve.py`: AP-24 added the `select` import, `CHECKOUT = HERE.parents[2]`,
  `COMMIT`, `head()`, `STARTED`, `page_port()` (port reading), the `/version` and `/deploys` branches in `do_GET`, the
  `X-Agent-Percent` header in `answer()`, `passed_socket()`, `server()` (socket handed over by the service manager),
  `serve_until_stopped()`, and `main()` calls it. The path table `PAGES`, the host check and `Presence` did not move.
- `index.html`: `updated()` (the `/version` poll that reloads only when the server's own commit changes), the
  `news.updating` branch in `listen()`. `show()`, the nav, the sections and the style block did not move.
- New `updating.py` (the stand-in): `/`, `/lab`, `/cv`, `/story`, `/level` answered, every other path a fixed 404, so
  `/board` gives 404 while an update runs (condition 7). `check.py` and `test_show.py` classes `Server` and `Screens`
  did not change.

### What was built

- `serve.py` (+14 lines): the page module is loaded by its path under the name `board_page` (not `board`, which is
  `tools/board.py`), `board_page.ROOT = CHECKOUT` (AP-24's constant, no second one), and one branch after the host
  check: `/board` answers `board_page.board_answer(query, time.monotonic())`, 200 as JSON through `answer()`, any other
  status through `send_error` (no body of ours). It does not call `presence.story()`.
- `index.html` (+154, -4), only in the Lab section, the style block's tail, one script block and one line of `show()`:
  `<div id="board">` inside `section[data-screen="lab"]` (the "being built" text and the empty `lab-backlog` are gone;
  `lab-agents` stays for AP-25); CSS only under `#board` with classes `b-*` (the page's `.key`, `.label` and others are
  not reused); a `<script>` block of its own before the main one (the main block runs `show()` at load, so
  `startLab` must exist first) with one entry, `startLab()`, called by `if (name === "lab") startLab();`. A line is a
  `<details>`: rank, key, title, type, side (or "no epic"), priority, state (`in work`, `blocked by AP-n`, `blocked
  by a request`, `done`, `cancelled`); opening it reads `/board?key=` once and shows problem, Definition of Done with
  `[x]`/`[ ]`, related and comments as plain pre-wrapped text, and the two GitHub links built only from a `file` and a
  `kitchen` that fully match their shapes. Lines are made by a table `LAB_KINDS` (`ticket` today; AP-38 adds
  `release`). The list is rendered as received, no `.sort(`. Read at once, then every 30 s while the Lab is shown and
  the tab is visible, at once on return; the server's 20 s cache makes at most 50 s. A non-200, a non-JSON answer
  (the stand-in's 404 or its page), `"updating": true` or a missing `items` keeps the list and says "The board could not be
  read just now. The list shown is N s old." A stale answer from the server is drawn and says the same with its age.
  Nothing reloads. Open lines stay open across a refresh. The switch "Show done and cancelled" is unchecked in the markup.
- `check.py`: `/board` in the known paths, `/board/`, `/BOARD`, `/board.json`, `/dist/board.json` in the other paths
  (docstring and messages say six known paths).
- `test_show.py` (+369 lines): the module is `serve.board_page` (one object, no second load); `Screens` reads the main
  script as the block that holds `startLive` and the Lab's as the one that holds `startLab` (the `Page` node check the
  same); new `Screens` cases: the list is one element inside the lab screen, CSS only under `#board`, one entry from
  `show()`, no reload, no `.sort(`, poll at most 30 s, no HTML sink anywhere in the page, the switch off, the repository link
  is the README's profile link plus `/agent-percent`. New class `BoardFixture` (shared by `BoardList` and the new
  `BoardPath`), `BoardPath` (8 server cases, below) and `LabPage` (7 node cases with a hand-made DOM and a scripted
  fetch, none of which starts a browser). The tests find the list by `data-screen="lab"` and `#board` only.
- `STATUS.md`, `docs/architecture.md` (open question 6 answered for the board, `last_updated` bumped) and
  `services/web/README.md` name the screen.

### Tests

`services/runner/test_show.py` 149 (127 after part A); `tools/tests/test_board.py` 38; `board.py validate` valid (51
tickets); `check_private.py files` ran without findings (the private list is missing on this machine, so names are not
checked). `infra/prod-server/test_deploy.py` was run because `serve.py` changed: 92 tests, OK.

### Broken versions seen to fail (condition 11)

`runs/AP-28/seen_to_fail_part_b.py` applies each one as an exact-text change that must occur once, runs the classes
named, prints the first failing line, restores the file and runs again. Run from any folder. All 24 failed, and all 24
passed after the restore (`OK` each time):

| Broken version | First failing test |
|---|---|
| `/board` branch before the host check | `BoardPath.test_a_bad_key_is_400_...` (the branch answers anything) |
| branch calls `presence.story()` | `BoardPath.test_reading_the_board_does_not_wake_the_lab` |
| `/board/` answered too | `BoardPath.test_only_the_one_address_answers_...` (path `/board/`) |
| every error answered 200 | `BoardPath.test_a_bad_key_is_400_and_nothing_of_it_is_echoed` |
| root is the page's folder | `BoardPath.test_the_server_uses_the_module_of_its_own_name_and_the_checkout_it_runs_from` |
| module name `board` (clashes with the tool) | same test |
| `check.py` without `/board` | `BoardPath.test_the_outside_check_knows_the_new_path_and_the_look_alikes` |
| `check.py` without the look-alikes | same test |
| `innerHTML` in the element maker | `LabPage.test_a_title_with_markup_is_text_...` |
| link from an unchecked `file` | `LabPage.test_a_link_is_made_only_from_a_file_and_a_kitchen_of_the_right_shape` |
| list cleared on an error | `LabPage.test_a_failed_or_stale_answer_keeps_the_list_and_never_clears_or_reloads` |
| done tickets always asked for | `LabPage.test_a_title_with_markup_...` (the first request is not `/board`) |
| switch `checked` in the markup | `Screens.test_the_closed_tickets_switch_is_off_in_the_markup_...` |
| the page sorts the list | `LabPage.test_the_list_is_shown_as_received_...` |
| every ticket not done marked in work | same test |
| poll every 60 s | `LabPage.test_it_reads_again_by_itself_only_while_shown_...` |
| polls once, no loop | `LabPage.test_a_failed_or_stale_answer_keeps_the_list_...` (no second read) |
| reads while the tab is hidden | `LabPage.test_it_reads_again_by_itself_only_while_shown_...` |
| `location.reload` in the Lab block | `Screens.test_the_lab_script_never_reloads_never_sorts_...` |
| `.sort(` in the Lab block | same test |
| `insertAdjacentHTML` in the main block | `Screens.test_no_html_sink_anywhere_in_the_page` |
| `show()` does not call `startLab` | `Screens.test_the_lab_has_one_entry_called_from_show_...` |
| a list rule not under `#board` | `Screens.test_the_lists_css_is_scoped_under_board_...` |
| the scan is given an empty text | `BoardPath.test_the_scan_sees_a_private_value_in_a_served_text` |

Part A's rows (the order, the key, the cache, the log) still apply and were not repeated. The 404 then 200 case (condition
7) is the "list cleared" row: the test feeds a 404, a non-JSON answer, an updating answer, a 503, a refused
connection and an answer without items, each followed by a good one.

### Private-value scan on the real board (compliance note 3)

`BoardPath.test_the_servers_answers_over_the_real_board_hold_nothing_private` asks the loopback server (root: the real
checkout) for `/board`, `/board?done=1`, `/board?key=AP-1`, `?key=AP-28` and `?key=AP-24` and passes every body through
`tools/check_private.py`'s `Scan.text`: no problem found. The scan was seen to find a leak: the case beside it puts an
address and a home path (assembled in pieces) into a fixture comment, and the scan finds them; with an empty text it does
not (row above). Sizes on the real board: `/board` 10 077 bytes, with `done=1` 15 475, one ticket's texts about 4 000. The
scan covers the words of the answers, not the look of the page: no screenshot was taken (no browser).

### What the plan left out, and what this build cannot see (condition 13)

- On `main` today the "in work" mark shows nothing although AP-24 was built: a ticket moves to `in-progress` only on
  its own branch. The page never says that nothing is in work. The comparison of the order on the real board only
  proves that the order is passed on unchanged; the independent proof is the hand-written list of part A.
- A deploy that changes the page's code reloads the page (AP-24's `updated()`); "without a reload" holds for changes to
  the board only. Whether AP-24's deploy updates the checkout after a merge of documents alone was read from its design,
  not run, so "within a minute" is proven for the server's cache and the page's poll, not for the whole path.
- Not seen: how the list looks, at 1366 or 390 wide, and a real browser setting a title as text. The fake DOM follows the
  standard methods the script uses (`textContent`, `createElement`, `append`, `replaceChildren`); only the tester's
  optional browser run, or the layout rework's, can see the rest. The CSS never ran in a browser.
- Compatibility with the layout rework (condition 3): everything of the list is in `#board` and one script block with
  `startLab()`; the nav, the header and the other sections were not touched.
