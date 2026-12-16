---
ticket: AP-28
stage: build
role: developer
result: part-A-done
commit:
model: sonnet
tokens_out: total 118000
started: 2026-12-16
ended: 2026-12-16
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
