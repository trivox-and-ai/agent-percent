---
ticket: AP-61
stage: review
role: reviewer
result: merge
commit: 5547bc3c3254b63d7e9d4c39c2633bad22d9e39b
model: sonnet
tokens_in:
tokens_out: total 50812
started: 2026-12-18
ended: 2026-12-18
---

## Summary

The live board and the export now take a ticket's column from a closed-vocabulary file written by a fetcher that reads pushed `agent/AP-n-*` branches and public pull-request state; titles and all other text stay `main`'s. Every Definition-of-Done item has a check that I re-ran or read, and no finding blocks. CI run 50266417454 on this commit: success.

## What was done

Read the ticket, the diff `base...HEAD` (21 files), the build record, the decision file and the request file. Ran the new tests and probed the board tool with hand-made status files.

## Evidence

Definition of Done, item by item:

1. Reproduction: `BoardStatus.test_moves_on_unmerged_branches_show` (in `services/runner/test_show.py`) passes on this commit. The build record shows it failing at c6ce2f2 with `('backlog','backlog') != ('in-progress','in-review')`, and `runs/AP-61/seen_to_fail.py` re-applies each broken version. I did not re-run that script; the claim is the builder's, but the test is deterministic and passes here.
2. 15 minutes: bounded by timer (5 min), run deadline (120 s) and page cache (20 s), asserted in `test_the_board_status_timer_and_its_run_are_inside_the_bound`. The check is a calculation of the bounds, not a clock measurement from push to answer. That is a note, not a blocker, since the bounds are what limit the time.
3. Done-but-unmerged, closed PR, deleted branch: `BoardStatusRule` and `BoardStatus` cases (done gives in review, closed without merge gives `main`'s column, `--prune` and a deleted branch give `main`'s column). I ran `BoardStatus`, `BoardStatusRule`, `BoardStatusPrivate`, `BoardStatusFallback`, `BoardStatusAgree`, `BoardStatusShape`, `BoardStatusPath` and `LabPage`: 34 tests, OK.
4. Only the column comes from outside `main`: `BoardStatusPrivate` covers a changed title on a branch. `read_statuses` takes only two words and `AP-n` keys, and `export_data` changes only `status` and the queue.
5. Source unreadable: by hand, with a missing file, a file holding `"<script>"` as a value, and a file holding `"done"` as a value, `export` gave `statuses.source: main` and `main`'s columns every time. A well-formed file with one in-review key gave `source: branches` and AP-60 in review. A key not on `main` (AP-9999) in an otherwise whole file was ignored. The page shows the lag sentence (`BoardStatusFallback`, `LabPage` under `node`).
6. `dist/board.json`: `export --statuses` uses the same function as the page, so the two agree by construction (`BoardStatusAgree`). CI's export has no file and says `source: main`. The decision file names AP-4 as the ticket that changes that. This is the "plan names why and which ticket" branch of the item.
7. Pull request and CI path unchanged; the board stays read-only; AP-28's checks are in the same test file and pass. The one gate question (push at move to in progress) is filed as `admin/requests/2026-12-18-push-at-in-progress.md` and blocks nothing.

Other runs:
- `python3 tools/board.py validate`: the board is valid.
- The full `test_show` module takes more than 8 minutes under the load of other agents on this machine. My first full run was killed by my own 500 s timeout (one SIGTERM error in a git clone), so it is not a result. I ran the AP-61 classes instead (above). The CI run, success, covers the full file.
- `test_deploy.py` and `tools/tests`: I started them but they did not finish in my time budget under load. Not seen by me; CI success covers them.

What I tried to break:
- Hand-made status files (see item 5): wrong word, key outside `AP-n`, `done`, missing file, unknown key. None changed any text and none was accepted.
- Read `infra/prod-server/board-status`: strict origin parse, environment cleared, no `Authorization`, GET only, a fixed User-Agent, a 120 s deadline, a back-off after a 403 or 429, and a private-data scan before the rename. The git fetch is blob-less.
- Nothing ran against the real GitHub interface or the real remote, and no unit was installed.

## Decisions and open points

Findings (no blocking one):

- Note, `infra/prod-server/board-status` and the deploy: the fetcher has never run against the real GitHub interface or a real remote; only fakes on loopback and `file://` stood in. The build record says the live check is B(iii) in the deploy stage. The deploy record must show it.
- Note, `services/web/live/board.py` line 4 to 7: the module docstring has an over-long line after the edit. Wording only.
- Note, DoD item 2: the 15-minute check is an arithmetic bound on the timer, deadline and cache, not a measured run from a push to the page's answer.
- Note: until `admin/requests/2026-12-18-push-at-in-progress.md` is answered, "in progress" shows only for a branch pushed before its move to in review. The build record says so openly.

Changed files with no Definition-of-Done need: none found. `board/backlog/007-AP-60.md` and `015-AP-4.md`, `CHANGELOG.md`, `STATUS.md`, `docs/architecture.md` and the README lines are propagation under RULES §7.

## Workflow observations

The full `test_show` run is long enough (over 8 minutes under load) that a reviewer on a shared machine cannot repeat it inside a normal limit. Splitting the file or naming the AP-61 classes in the build record's "for the tester" part would help.
