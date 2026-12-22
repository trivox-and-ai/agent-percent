---
ticket: AP-63
stage: build
role: developer
result: done
commit: d40f885eb845459693bb6744af8d3663a6482791
model: opus
tokens_out: total 177629
started: 2026-12-22
ended: 2026-12-22
---

## Summary

`infra/prod-server/board-lag` is built as the plan and the decision's ten conditions say: a read-only check that times
one pushed move to the live board's rendered row, with the page given to `node` through an inherited pipe (condition 3).
All 41 tests of `test_board_lag.py` pass, and 34 of 34 broken versions were caught. The live measurement is not made
here; it is the measuring tester's at `finish` step 1 (condition 1).

## What was done

- `infra/prod-server/board-lag` (new, Python standard library and `node`):
  - the timer's `is-active` and `is-enabled`, each mapped to a closed word;
  - `/version`, `/` and `/board` on loopback with `Host: 127.0.0.1`. Both reads of a poll share one 10 s deadline, and
    each read is a `read1` with the time that is left, capped at 1 MiB;
  - the render through `LAB_NODE`, taken by `ast` from `services/runner/test_show.py`, which is opened without
    following a link, never waited on, and capped at 1 MiB. The page goes to `node` through a pipe that a thread of its
    own writes, so nothing is written to disk. `node` runs in a session of its own and is stopped as a group at 30 s.
    Its error output goes nowhere;
  - the row found by a full match of the key, its state cell mapped to `in progress`, `in review`, `other` or `no row`
    (`no page` for a stand-in or a broken answer), and a pass only with `source branches`;
  - the time: the wall clock is read once, and from then on only `time.monotonic()` counts (`passed()`);
  - `--limit`, `--poll`, `--request` and `--render` can only be lowered, and a higher value is refused with exit 2
    (condition 5);
  - any other exception ends with `cannot measure: error`, exit 2, and no traceback (condition 4).
- `infra/prod-server/test_board_lag.py` (new), 41 tests in 6 classes:
  - `Timer` (4) and `RealBoard` (3): item 1. `RealBoard` runs the clone's own `index.html` and the real `board_answer`
    with a scratch state folder;
  - `Timing` (15): item 2, the refusals of condition 5, and `--look`;
  - `Output` (3): item 3 and condition 4. Every line of every case must fit the closed set of lines, and the marker
    must never appear;
  - `Inputs` (7): the cap, an answer without end, a trickle, the stand-ins, a hung `node`, a page above a pipe's buffer
    with a `node` that never reads it (condition 3), and `node` missing;
  - `Harness` (9): bad bytes, no `LAB_NODE`, a `LAB_NODE` that is not a string, a folder, a named pipe, a link to
    nowhere, a link to a good file, and a file over 1 MiB, each `cannot render` within 2 s; and a good copy that renders.
- `runs/AP-63/seen_to_fail.py` (new): 34 broken versions as exact texts, each asserted to occur once, applied in a copy
  of the checkout. It runs as `1/2` and `2/2`.
- `.github/workflows/ci.yml`: one step, `python3 -B infra/prod-server/test_board_lag.py`.
- `infra/prod-server/README.md`: a part "Measuring the lag (AP-63)" in the board status section, with the limits that
  condition 9 names. L13 names the check.
- `STATUS.md`: the build, in AP-61's line.

Not changed: `board-status`, the units, `deploy`, `tools/board.py`, `services/`. Every changed path is under `NOTHING`
in `deploy` (line 107), so the merge restarts nothing.

## Evidence

Condition 8, each run from the worktree at the commit above. The test file and `seen_to_fail.py` ran as two parts side
by side (two cores):

    python3 -B infra/prod-server/test_board_lag.py Timer RealBoard Output Harness   -> Ran 19 tests in 21.463s, OK (exit 0)
    python3 -B infra/prod-server/test_board_lag.py Timing Inputs                    -> Ran 22 tests in 55.006s, OK (exit 0)
    python3 -B runs/AP-63/seen_to_fail.py 1/2   -> unchanged copy: 17 tests, OK; 17 broken versions, 0 not caught (exit 0)
    python3 -B runs/AP-63/seen_to_fail.py 2/2   -> unchanged copy: 17 tests, OK; 17 broken versions, 0 not caught (exit 0)
    python3 tools/check_ci_tests.py             -> every test file is run or listed: 14 run, 1 listed (exit 0)
    python3 -B infra/prod-server/test_readme_commands.py -> Ran 8 tests, OK
    python3 tools/check_private.py files        -> exit 0 (with its warning that the server's private list is empty here)
    python3 tools/board.py validate             -> exit 0

The broken versions, each with the assertion that caught it (`seen_to_fail.py` prints all of them):

| Item | Broken version | Test | Caught by |
|---|---|---|---|
| 1 | the timer check removed | `test_an_inactive_timer_fails_before_the_page_is_read` | exit 0 != 1 |
| 1 | only `is-active` asked | `test_an_active_but_disabled_timer_fails` | exit 0 != 1 |
| 1 | the user manager's text echoed | `test_an_odd_answer_of_the_user_manager_is_printed_as_other` | the marker in the output |
| 1 | the source not checked | `test_a_row_in_review_from_main_does_not_count` | exit 0 != 1 |
| 1 | the `Host` header left out | `test_a_fresh_columns_file_naming_the_ticket_shows_it` | exit 1 != 0 (403) |
| 2 | the comparison inverted | `test_a_row_shown_at_one_second_passes_and_says_when` | exit 1 != 0 |
| 2 | the end at the limit removed | `test_a_row_shown_only_after_the_limit_fails_at_the_limit` | exit 0 != 1 |
| 2 | the time taken from the check's start | `test_the_time_counts_from_the_push_not_from_the_start` | exit 0 != 1 |
| 2 | the JSON's `status` read instead of the rendered cell | `test_the_rendered_cell_counts_not_the_jsons_status` | exit 0 != 1 |
| 2 | any row in work counted | `test_a_row_in_progress_is_not_in_review` | exit 0 != 1 |
| 2 | the cell matched by equality only | `test_a_row_in_review_and_blocked_counts` | exit 1 != 0 |
| 2 | the key matched by prefix | `test_a_row_of_a_longer_key_with_the_same_start_does_not_count` | exit 0 != 1 |
| 2 | the future check removed | `test_a_push_more_than_five_minutes_ahead_is_refused_and_four_is_measured` | exit 0 != 2 |
| 2 | the time taken from `time.time()` on each poll | `test_a_step_of_the_wall_clock_does_not_move_the_end` | did not end within 15 s |
| 2 | a push past the limit still read | `test_a_push_already_past_the_limit_fails_without_a_read` | 1 request != 0 |
| 5 | the caps on `--limit`, `--poll`, `--request`, `--render` removed (4 versions) | one refusal test each | not refused (the `--limit 901` run did not end within 25 s) |
| 3 | the state cell printed as found | `test_a_state_cell_with_a_title_in_it_is_a_closed_word` | the marker in the output |
| 3 | `node`'s error output let through | `test_a_node_that_fails_after_reading_the_page_says_nothing_of_it` | the marker (the page's text) in the output |
| 3 | no catch for any other error | `test_an_error_of_any_other_kind_is_a_fixed_phrase` | a traceback with the marker |
| input | the cap removed | `test_an_answer_at_the_cap_is_read_and_one_byte_more_is_not` | exit 0 != 1 at 1 MiB + 1 |
| input | a plain `read()` | `test_an_answer_without_end_is_dropped_just_above_the_cap` | 67,108,864 bytes sent, not below 16 MiB |
| input | `read(65536)` in the loop | `test_an_answer_that_trickles_ends_at_the_polls_deadline` | did not end within 25 s |
| input | the first error taken as the end | `test_a_stand_in_or_a_broken_answer_is_not_shown_and_the_next_poll_comes` | exit 2 != 1 |
| input | no timeout on `node` | `test_a_node_that_hangs_ends_at_the_render_timeout` | did not end within 15 s |
| input | the page written before `node`'s input (condition 3) | `test_a_page_larger_than_a_pipe_is_rendered_and_a_node_that_never_reads_it_ends` | did not end within 15 s |
| input | `node` missing falls back to the JSON | `test_node_missing_is_cannot_render` | exit 0 != 2 |
| file | a plain open | `test_a_named_pipe_with_no_writer` | did not end within 10 s |
| file | the link followed | `test_a_link_to_a_good_harness` | exit 0 != 2 |
| file | the shape not checked | `test_lab_node_that_is_not_a_string` | `cannot measure: error`, not `cannot render` |
| file | bad bytes replaced | `test_bytes_that_do_not_decode` | exit 0 != 2 |
| file | the size not checked | `test_a_file_over_1_mib` | exit 0 != 2 |

Cases with no broken version of their own: a folder, no `LAB_NODE` and a link to nowhere. Each ends in `cannot render`
by more than one path: the `os.read` of a folder fails, an empty or wrong file has no `LAB_NODE`, and a link to nowhere
fails with or without `O_NOFOLLOW`. So removing any one guard does not change the result. The `S_ISREG` check is
defence only. A named pipe opened without waiting reads as empty, and a folder fails at the read, so no single test can
see that check fail.

Condition 6, item 1's deploy, read on loopback, read-only, before the build (`curl -s -m 10 -H 'Host: 127.0.0.1'`):

- `/version`: `head` 0264ed50997e2ffc2991b5c082c16bc61d8fb833, `started` f7b460b03c6b37bd08baec555e0917631dd09cd6.
- `/deploys`, the first record whose `result` is `deployed` and whose `after` holds f7b460b: `started`
  2026-12-22T12:20:05Z, `after` f7b460b03c6b37bd08baec555e0917631dd09cd6, `result` deployed. The next one is
  2026-12-22T12:25:05Z, `after` 0264ed50997e2ffc2991b5c082c16bc61d8fb833, `result` deployed.
- `git merge-base --is-ancestor f7b460b 0264ed50997e2ffc2991b5c082c16bc61d8fb833` gives exit 0.
- `/board`, read once to see that the page answers from the branches: `statuses` `{"source": "branches", "age": 204}`.
  The read was by `curl` and printed only that field. `board-lag` itself was never run against the live page.

`node` v22.23.3 is the one the tests used.

## Decisions and open points

- **Ruled by me, within the plan.** I read `http.client` before I wrote the reads. On an HTTP/1.0 answer, which is
  what `serve.py` sends, `getresponse()` lets go of the socket, so a read cannot be given the time that is left. The
  class `Kept` keeps the socket until the answer is read. The first runs of the tests showed this: every poll said
  `no page` until `Kept` was added.
- **Ruled by me.** A timer that cannot be asked prints `unreadable` and ends with 1, not 2. The plan has anything but
  `active, enabled` end with 1.
- **Ruled by me.** One deadline of 10 s covers both reads of a poll. The render has its own 30 s. So a run ends by
  the limit, plus one poll's reads, plus one render.
- **Left to the coordinator (condition 6).** The statement that nobody ran `deploy` by hand for f7b460b. The public
  record does not say who started a deploy.
- **Left to the measuring tester (condition 1).** The live run. The commands are as condition 1 gives them, from the
  tester's clone: `python3 -B <clone>/infra/prod-server/board-lag AP-63 in-review <committer time of the pushed
  commit>`, detached by `setsid` with the pid and exit files, and then `board-lag --look AP-63 in-review` once. The
  first poll line to wait for before the push is `+<s> s: ...`. Until the push, AP-63's row says `in progress` or
  `other`, so the run keeps polling.
- **For the reviewer (condition 2).** The instrument is `board-lag`, `LAB_NODE` in `test_show.py` and the Lab script
  in `index.html`. This build changes only the first one.
- **What would make me revisit:** none came true during the build. The run of `board-lag` against the test servers
  never gave `cannot render` with the clone's own `index.html` and `test_show.py`.

## Workflow observations

- `check_ci_tests.py` counts only tracked test files, so a new test file fails it until it is staged. The failure
  names every file of the job, not only the new one, which makes the cause hard to see.
- The prompt asked the build to quote item 1's deploy. The plan has the coordinator give it, so I read it myself on
  loopback. These reads should be written as the builder's in the decision.
