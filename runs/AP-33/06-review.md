---
ticket: AP-33
stage: review
role: reviewer
result: change
commit: 676e4701f416086db3220f626566f066179413ff
model: sonnet
tokens_in:
tokens_out: total 35512
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Verdict: change. The committed tree fails its own test suite, which the build record says passes (199 of 199). One more
item, the screenshot at laptop and phone width, has no proof yet.

## Definition of Done

1. Reads the private folder when served, placeholder when empty, tested and seen to fail: tests exist; I ran
   `runs/AP-33/seen_to_fail.py` and got "48 of 48 broken versions fail". The full suite is red at this commit (finding 1), so
   this is not yet proven on the committed tree.
2. No CV content or folder name in the repository or history: only made-up values; `CvTree` is the check, and it fails at
   this commit (finding 1). The run record states how it was checked.
3. Moved to AP-54 (no box; not judged here).
4. No cookie and nothing from another site: tests and broken versions 4a/4b fail as expected. Proven by the builder's script that I reran.
5. Email as a server-drawn image, "not available" when missing: tests plus broken versions 5a/5b fail as expected.
6. Page scan finds no email or phone as text and fails on a page with one: broken versions 6-i and 6-ii fail as expected.
7. Scan of the repository and history; made-up values refused: broken version 7 fails as expected. The variant with the extra list was not run by the builder (hook refusal); the unit test covers it.
8. Alt text: tested (broken 6-ii, 8).
9. No command prints a contact value: broken versions 9-i and 9-ii fail as expected.
10. STATUS.md names the private list as open: unchanged, still true.
11. Page never says the images protect: broken version 11 fails; the record says text recognition can still read them.
12. Readable on laptop and phone, screenshot in `runs/AP-33/`: UNPROVEN. No screenshot is in `runs/AP-33/`. The record leaves it to the tester in the heavy slot. I had no browser.

## Evidence

- `python3 -m unittest services/runner/test_show.py` (twice, in a clean clone): 199 tests, 1 failure,
  `CvTree.test_no_file_of_the_services_or_of_this_tickets_records_holds_a_made_up_contact_value`.
- `seen_to_fail.py`: all 48 broken versions fail, so those checks do bite.
- `python3 tools/board.py validate`: board is valid, 55 tickets.
- Not tried: the page in a browser, the live server.

## Findings

1. Blocking. `runs/AP-33/04-build.md:193` contains the local part of the made-up address (the value is withheld here by the coordinator, so that this record does not trip the same check), which `CvTree` (`services/runner/test_show.py:2591`) forbids in this ticket's records.
   Seen: the suite fails on it at HEAD. The record's claim of 199 passing is wrong for the commit, and items 1 and 2 rest on that test.
   Fix: reword the line so the piece is not in the record, rerun the suite.
2. Blocking. DoD item 12 has no screenshot and no run at 390 px and laptop width (the CSS `min-width` check, row 12 of the build record, is also unrun). A heavy-slot run on this commit, with the made-up folder in the record's section "What the screenshots must show", would prove it.
3. Note. `cv.py check` says "1 entries" for one entry (the builder's own note).

Changed files that no item needs: none found.
