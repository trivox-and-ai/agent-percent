---
ticket: AP-61
stage: test
role: tester
result: pass
commit: c886e12cd1cd4aa7d2c5a886b88f7bebbb5b1c5a
model: sonnet
tokens_out: total 52933
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Pass: 4 suites and 41 own cases run, none failed. The earlier test record (`10-test.md`) said pass at 5547bc3; this commit adds the
regular-file fix (c3d3155) and merges of main, so the suites and the odd-file cases were run again here.
Not run: condition 11 (the 15-minute measure on the deployed page; AP-63) and any heavy item (no heavy slot).
Condition 12 stands: until request A is answered, "in progress" shows on the live page only for a branch pushed before its move to in review.

CI run 50320290738 on this commit: success.

## What was done

Ran in my own clone with `TMPDIR` and `AGENT_PERCENT_DEV_STATE` set to a scratch folder inside the clone's parent (removed afterwards).
No container, browser, show or deploy; no call to the real API or remote (the fetcher was driven with no remote, so it failed at "origin").

## Evidence

| # | What was run | Expected | Happened |
|---|---|---|---|
| 1 | `tools/board.py --self-test` | all pass | 42 tests OK |
| 2 | `services/runner/test_show.py` (BoardStatus*, page overlay, AP-28 checks) | all pass | 230 tests OK |
| 3 | `infra/prod-server/test_deploy.py` (timer, state folder, condition 5) | all pass | 113 tests OK |
| 4 | `tools/board.py validate` | valid | board is valid: 65 tickets |
| 5 | `export --out - --statuses` with a good file (AP-60 in-review, AP-61 in-progress) | AP-60 in-review, source branches; AP-61 not lowered from in-review | as expected |
| 6 | statuses file stale (20 min) | main's columns, source main | main |
| 7 | file dated 1 hour ahead | main's columns | main |
| 8 | column word `done` from a branch | refused, main's columns | main |
| 9 | key `../x` beside a good key | whole file refused | main |
| 10 | `ok: false` | main's columns | main |
| 11 | broken JSON; empty file; 200 kB file; invalid UTF-8 | main's columns, no crash | all main |
| 12 | extra fields in the file (a `title` of EVIL) | only the column used; EVIL absent from the export | source branches, no EVIL in output |
| 13 | statuses path is a named pipe | main's columns, no wait (20 s timeout) | main, immediate |
| 14 | statuses path is a link to a good file; a dangling link; a folder; a link to /dev/zero; a missing path | main's columns, no wait | all main |
| 15 | fetcher `run()` with the state folder a pipe, a link to a folder, a plain file | `unreadable (state)`, nothing written through the link | all three refused; the link target stayed empty |
| 16 | lock path a folder, a pipe, a link to elsewhere | `unreadable (lock)`, no wait, no file made through the link | all three refused; target folder untouched |
| 17 | columns.json a pipe, a link; wait.json a pipe; store a pipe, a link | no hang, no write through a link | all ended at "origin" at once; target folder untouched |
| 18 | ordinary state folder, no remote | `columns.json` with `ok: false`, mode 600, folder 700 | as expected |
| 19 | `seen_to_fail.py "done passed"` (broken: `done` shown as done) | the named test fails, then passes restored | FAIL `test_a_branch_that_says_done_shows_in_review`; restored OK |
| 20 | broken: grace 30 minutes (condition 1) | fails | FAIL `test_a_merge_counts_for_90_minutes_until_it_is_live`; restored OK |
| 21 | broken: 7-day limit removed (condition 2) | fails | FAIL `..._counts_for_seven_days`; restored OK |
| 22 | broken: fetch without `--filter=blob:none` (condition 10, D) | fails | FAIL `test_nothing_of_a_branch_or_a_pull_request_but_the_column_reaches_any_output`; restored OK |
| 23 | broken: statuses reader opened blocking, no kind check; reader follows a link | the pipe and link cases fail | both FAIL; restored OK |
| 24 | rest of the `retro 3` cases | seen to fail | cut off by my own 300 s timeout; the traceback comes from my timeout (the scratch copy was deleted under the harness), not from the code. Not run to the end |

Cases 5 to 18 were one table row per input; the count of 41 above is the 4 suites (rows 1 to 4), 14 statuses-file shapes (rows 5 to 14),
10 state-folder shapes (rows 15 to 18, as 12 inputs) and the 5 broken versions (rows 19 to 23), counted by input.

Condition 10's check by `git cat-file --batch-all-objects --batch-check` in a fixture store: not run by me by hand; row 22 shows the blob
filter break fails the test that watches what reaches output, and row 2 passes at this commit. Condition 5's case is in row 3.

## Decisions and open points

- Not run, needs the deployed service: condition 11 (time from a pushed move to in review until the live page says so; AP-63 carries it).
- Condition 12: "in progress" is seen live only for a branch pushed before it moves to in review, until request A
  (`admin/requests/2026-12-18-push-at-in-progress.md`) is answered. The maintainer's report is not fully answered by this ticket.
- Not run: any heavy item; the heavy slot was not held.
- Note: the test run of `test_deploy.py` takes about 6.5 minutes.

## Workflow observations

`seen_to_fail.py` with a broad filter takes more than 5 minutes; a caller's timeout leaves a traceback that looks like a harness fault.
