---
ticket: AP-61
stage: test
role: tester
result: pass
commit: 5547bc3c3254b63d7e9d4c39c2633bad22d9e39b
model: sonnet
tokens_out: total 78699
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Pass on every item a command can prove before the merge: 35 cases run, none failed on the ticket's behaviour. Two things
are notes (a named pipe given as the statuses file hangs the export; the devstate test that is red on `main`, AP-62).
Not run, because they need the deployed service: B(iii) (condition 11) and the live look at "in progress". Condition 12
stands: until request A is answered, "in progress" shows on the live page only for a branch pushed before its move to in review.

CI run 50266417454 on this commit: success.

## What was done

Worked in a clone of the commit (detached) and in scratch copies of it. Own cases were written before the runs: a test
file that subclasses the build's fixture (local `file://` origin, a loopback fake of the pull-request interface, the real
`serve.py` page code and `tools/board.py` run as a subprocess), plus broken versions of the fetcher and the deploy applied
by hand in a copy. Nothing touched the live show, its units, timers or state folders; no call to the real GitHub
interface and no fetch of the real remote; no browser, container or show (heavy slot not held; `node` ran inside the
page check of the suite only).

## Evidence

Full suites, one at a time, as CI runs them (exit and counts quoted from the runs):

| # | Run | Expected | Happened |
|---|---|---|---|
| 1 | `tools/board.py --self-test` | OK | 42 tests OK |
| 2 | `tools/board.py validate` | valid | 62 tickets valid |
| 3 | `infra/prod-server/test_deploy.py` | OK | 113 tests OK |
| 4 | `tools/check_private.py --self-test` | OK | 31 tests OK |
| 5 | `tools/check_private.py files` | no finding | no finding (warning only: the private list is empty here) |
| 6 | `services/runner/test_show.py` (all checks A to G, the Lab script under `node`) | OK | 225 tests OK |
| 7 | `unittest discover -s tools/tests` (CI runs only `test_usage_guard.py`) | OK | 1 failure: `test_devstate...test_every_stage_of_the_run_records_is_accepted`, `['close'] != []`; this is the red devstate test AP-62 files for `main`, unrelated to this diff. Note, not a failure of AP-61 |

Own cases (DoD item in brackets):

| # | Case | Expected | Happened |
|---|---|---|---|
| 8 | [1] Check A at `main` (archive of `base`) with this commit's `test_show.py` | fails: both tickets still backlog | FAIL `('backlog','backlog') != ('in-progress','in-review')`; passes on the commit (case 6) |
| 9 | [1] Two unmerged pushed branches (in progress, in review), fetcher, then `/board` through the page code | shows both | both shown, `statuses.source` = `branches` |
| 10 | [2] Timing: branch pushed, fetcher run, `/board` answer, bound from the deploy test (310 s timer + 120 s run deadline + 20 s cache <= 900 s) | inside 900 s | deploy test passes (case 3); fixture runs of the fetcher took 1 to 2 s |
| 11 | [3] Branch says done, no merge on `main` | in review | in review |
| 12 | [3] PR closed without merge | back to `main`'s column | backlog |
| 13 | [3] Branch deleted (two tickets, one then both) | back to `main`'s column | backlog / in progress as left, then backlog |
| 14 | [3] Merge 31 min ago, not live; 91 min ago, not live; merged and live | in review; `main`'s column; done | as expected (suite) |
| 15 | [3] Branch with no PR: head commit 6 days, 8 days, 10 min ahead | counts; not; not | as expected (suite) |
| 16 | [3] Fork head and null head repo | counts for nothing | backlog, backlog |
| 17 | [3] Full page of closed PRs, two unsettled branches | at most 3 requests; unsettled counts as nothing | 3 requests; second branch not counted |
| 18 | [3] Two branches of one ticket (in progress and in review), a branch name with `;`, `$(id)` and a non-ASCII branch | no crash, `ok: true`, one of the two columns | passes |
| 19 | [3] Same ticket, fetch run twice, then branch deleted | same columns twice; backlog after delete | same; backlog |
| 20 | [3] Another key's branch (`agent/pm-...`, `agent/AP-2-b` moving AP-12) | does not move the other ticket | not moved |
| 21 | [3] Branch's column behind `main` (in review on `main`, branch in progress; cancelled on `main`) | `main` stands | in review; cancelled |
| 22 | [4] Title changed on an unmerged branch, commit message, PR title and PR body all marked `EVIL` | no `EVIL` in export, `/board`, columns file or fetcher output; column still shown | none present; AP-30 in review |
| 23 | [5] Statuses file removed after a good run | `main`'s columns, `source: main`, the page's lag sentence | backlog, `source: main`; the sentence constant is checked in `LabPage` (case 6) |
| 24 | [5] Hostile columns files given to `board.py export --statuses`: empty, binary, `[]`, `null`, 70 KB, value `done`, key `AP-3x`, 7-digit key, key with newline, `ok:false`, `ok:1`, version 2, 13 minutes old, 10 minutes ahead, `at` text and number, columns as a list, value `<script>`, value as list, a directory, a missing path | each gives `source: main` and `main`'s column | all 20 give `main` (subtests) |
| 25 | [5] Origin missing | `ok: false` file, fixed words, `main`'s columns | `{"ok": false, "columns": {}}`, output `unreadable (fetch)`, backlog |
| 26 | [5] 429 with a long `Retry-After`, then a second run | `ok: false`; no new request until allowed | no new request; page backlog |
| 27 | [6] Export with the file vs `/board` columns; export without `--statuses` | same columns; `main`'s without | equal; `source: main`, AP-30 backlog |
| 28 | [7] Request shape on the fake: method, headers, body | GET only, no `Authorization`, no body, User-Agent fixed | GET, none, 0, `agent-percent-board-status` |
| 29 | Private store: `git cat-file --batch-all-objects --batch-check` in the fetcher's own store | no blob | 1 commit, 10 trees, 0 blob |
| 30 | State folder and file modes | no group or other bits | 700 and 600 |
| 31 | Broken: grace 30 min | check C fails | FAIL `test_a_merge_counts_for_90_minutes_until_it_is_live` |
| 32 | Broken: 7-day limit removed; future limit removed | check C fails | FAIL at 8 days (691200 s); FAIL at -600 s |
| 33 | Broken: `done` passed as `done` | check C fails | FAIL `'backlog' != 'in-review'` |
| 34 | Broken: fetch without the blob filter (flag only; flag and the store's `partialclonefilter` setting) | check D fails | flag alone: OK (the store setting still filters, so no blob arrives); both removed: FAIL, "Items in the first set but not the second" (blob) |
| 35 | Broken: deploy `render` drops `AGENT_PERCENT_BOARD_STATE` from `extra` (condition 5) | the Install case fails | FAIL `test_a_test_install_never_names_the_live_board_state_or_a_live_unit` |

Conditions of `06-plan-decision.md` that name the tester: 10 (cases 8, 29, 31 to 35 above, own run; condition 5 in case 35),
11 (not run, see below), 12 (stated in the Summary and below). Conditions 1 to 9 are covered by cases 3, 6 and 14 to 17.

## Decisions and open points

- **Not run, needs the deploy (after the merge):** B(iii) / condition 11: read loopback `/board`, run the Lab script under
  `node` over the answer, record the time from a pushed move to in review to the row saying "in review"; and the live
  check that the deploy installed and enabled `board-status.timer`. Both go in the deploy-stage record. Not run here
  because the units exist only after the deploy.
- **Condition 12:** until request A (`admin/requests/2026-12-18-push-at-in-progress.md`) is answered, "in progress" shows on
  the live page only for a branch pushed before it moves to in review. The maintainer's report is not recorded as fully answered.
- **Note (not a failure):** `board.py export --statuses <named pipe with no writer>` blocks. The path is the fetcher's own
  state folder (mode 700, the project's user), the page's run has a timeout, and CI's export gives no `--statuses`; an agent
  would write it only to harm itself. A one-line `S_ISREG` check would close it.
- **Note:** case 34, a single removal of `--filter=blob:none` is not seen by any test, since the store's own filter setting
  keeps blobs out; the pair is.
- Case 7 is the AP-62 red test, present on `main`.

## Workflow observations

- The deploy suite takes about 8.5 minutes and `check_private --self-test` about 2; with the reviewer's suite running beside
  it, the whole pass took about 25 minutes of wall time.
