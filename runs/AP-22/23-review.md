---
ticket: AP-22
stage: review
role: reviewer
result: merge
commit: 66f66954fbd6f3fc32ca4cea34c97c24a0700543
model: claude-sonnet-5-5
tokens_out: total 26842
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Merge. All three Definition-of-Done items are proven on the shared server by the test of ea832e2 (`19-test.md`). The code that run exercised is unchanged: since ea832e2 only a merge of main brought a web README line and process files. No blocking finding.

## What was done

Read the ticket (`board/done/011-AP-22.md`), `git diff base...HEAD -- . ':!runs'` (13 files, all needed), `19-test.md`, `18-review.md`, and the diff ea832e2..HEAD for `services/`. Did not start the show, a lab container or a browser.

## Definition of Done

1. At most 25% of one core over ten minutes from `show start`, no film stored, picture moving. `19-test.md` row 1: 2.5% with one render counted; earlier runs 20.5% (build), 5.8%. Code unchanged since (`git diff ea832e2 HEAD -- services` is one README line in services/web). Accepted.
2. Nothing rendered, replayed or written at rest; one film per new best, five-minute bound, kept across restarts; picture within 2 s on every arrival. `19-test.md` rows 2 and 4 to 12: arrivals 0.06 to 0.24 s, one render per new best, 300 s bound, damaged store handled.
3. Measured on the server, method written, seen to fail first. Method in `19-test.md` and `12-build.md`; failing reading in `19-test.md` rows 3 and 13 to 26; old-tree failures in `12-build.md`.

## Evidence

- `python3 services/runner/test_show.py` at 66f6695: Ran 100 tests, OK.
- `python3 tools/board.py validate`: board is valid, 42 tickets.
- Guard `services/runner/guard start` with the variables an agent could set: none, port 8099 only, port 8099 with the public lab name: all refused (exit 2).
- `tools/check_private.py commits base..HEAD`: no findings, but it warned the private list is empty, so names were not checked. Grepped the services files for home paths and addresses: none.
- Not tried: a live run, a real browser, the public funnel.

## Findings

- note, `runs/AP-22/19-test.md` row 29: the guard dropping GIT_ variables was proven by reading, not by a command; the session hook forbade it. Not a Definition-of-Done item.
- note, `STATUS.md` "Next": says AP-22 is merged before the merge happens; true once this lands.
