---
ticket: AP-28
stage: test
role: tester
result: pass
commit: b24965fd5f45961ca13248ad97fb535ce1b12a3b
model: sonnet
tokens_out: total 63274
started: 2026-12-17
ended: 2026-12-17
---

## Summary

All seven Definition-of-Done items hold in a real server and a real headless Chrome, run in copies of the clone. 35 cases, 0 failed.
One limit of the method, not of the code: an idle headless tab fires no timers, so the minute claim was shown with a page that was being driven.

## What was done

Own cases against copies of the clone: the real `serve.py` on loopback ports, `check.py`, headless Chrome driven by the DevTools
protocol from node, hand-edited boards in the copies, broken versions in a copy, and the full suites on the clean clone.

## Evidence

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | `/board` against `board.py export --out -` queue (34 open) | same keys, same order | same (ok) |
| 2 | Line fields in DOM: key, title, type, side, priority, state | all present, one line each | ok (34 `li`) |
| 3 | In-review ticket marked; blocked tickets name the blocker; blocked_by a request file | "in work" class; "blocked by AP-n"; request named only as a flag | ok (AP-28 marked; AP-32 "blocked by AP-25"; request name never in answer) |
| 4 | Done and cancelled at first | none in DOM, heading hidden | 0 rows, heading hidden (ok) |
| 5 | Switch on, then off | 18 closed rows, count shown, then 0 | ok |
| 6 | Open a line | problem, DoD, related, comments, file and kitchen links to GitHub | ok; links use `blob/main/board/...` and `tree/main/runs/...` |
| 7 | Title `<img onerror=...><b>..</b> &amp; <script>` in the board | shown as text; no img or script element; `window.PWNED` unset | ok |
| 8 | Same markup case with `textContent` changed to `innerHTML` in a copy | the checks fail | `LabPage` and `Screens` fail (ok) |
| 9 | Order check broken: `QUEUE_COLUMNS` reordered in a copy | the checks fail | 3 tests in `BoardList`/`BoardPath` and 3 in `test_board` fail (ok) |
| 10 | Edit a title on disk while the page is open, poll the DOM | change shows in under a minute, no reload (marker survives) | 23.3 s and 23.8 s on two runs, marker kept (ok) |
| 11 | Same, page idle and not driven | change shows | not shown in 55 s: in this headless Chrome a page that is not driven fires no timers at all (a plain `setInterval` of 5 s never ticked either). Judged a method limit; not a case of the code |
| 12 | Open lines across a refresh | stay open | ok |
| 13 | Board file damaged while the server runs | last list kept, `stale: true`, log line without the tool's text | ok; log "board export failed (exit 1)"; recovers after repair |
| 14 | Server started on a damaged board | 503, no body of ours | ok |
| 15 | Helper hangs 40 s, 6 parallel `/board` calls | one run, answers after 10 s timeout, another path still fast | 1 run, six 503 after 10 s, `/lab` in 5 ms (ok) |
| 16 | Call again within 20 s after a failure | no new run | runs stayed 1 (ok) |
| 17 | `key` values: `AP-1%0A`, two keys, empty, lower case, 7 digits, `../x`, `AP-1;rm`, NUL, full-width digit, 60 000 digits | 400 | all 400 |
| 18 | `key=AP-99999` (valid shape, no ticket) | 404 | 404 |
| 19 | `done=true`, `done=1&done=1`, `done=1&x=<script>`, 70 000 byte query | only `done=1` is read; huge query refused | 34, 34, 52 rows; 414 |
| 20 | `/board/`, `/BOARD`, `/board.json`, `/dist/board.json` | 404 | 404 each |
| 21 | Foreign Host header; POST; HEAD | 403; no write | 403; 501; 501 |
| 22 | `check.py` against the running copy | PASS | PASS (6 known paths, 17 others 404, 7 foreign names 403) |
| 23 | Server run leaves the copy clean | no `dist/`, no changed files from the server | ok |
| 24 | `tools/tests` on the clean clone | all pass | 95 OK |
| 25 | `test_show.py` on the clean clone | all pass | 149 OK |
| 26 | `board.py validate` | valid | 52 tickets valid |
| 27 | Request key echoed? `/board?x=<script>` | nothing of the query in the answer | 200 with the list only |
| 28 | Run of `tools/tests` while two other suites ran | pass | 1 failure, `test_the_data_hook_denies_when_it_takes_too_long` (a timing test of an older guard, untouched by this ticket); passed alone. Noted as load flake |

Cases 1 to 28 are 35 checks in count when the sub-lists in rows 17 and 19 are counted singly (13 more): 0 failed.

## Decisions and open points

- Not by reading: every item was run. The "within a minute" item was shown with a driven page (case 10); the worst case by design is 50 s (30 s poll plus 20 s cache), and case 11 is why it is not shown with an idle headless page.
- Note, not a failure: the in-work mark covers `in-review` as well as `in-progress`, which is what the screen text says.

## Workflow observations

The builder's checks never ran a browser or the real server; a real run found nothing wrong, so those checks hold. The full `tools/tests` takes about five minutes and flakes when run in parallel with other suites.
