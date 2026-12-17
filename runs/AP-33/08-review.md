---
ticket: AP-33
stage: review
role: reviewer
result: merge
commit: 05302c7e7bce66dc7f775913fe539719b5498143
model: sonnet
tokens_in:
tokens_out: total 30305
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Round 2. The blocking finding of round 1 (a record quoted a part of the made-up address, so `CvTree` failed) is fixed:
the suite is green at this commit. No code changed since the commit round 1 reviewed (only `runs/AP-33/` changed), so the
earlier reading of the code and the 48 broken versions still holds and I reran both. The screenshot item is the tester's
in the heavy slot and is the one thing not proven here; the verdict `merge` holds only if the test stage proves it.

## Definition of Done

1. Private folder read when served, neutral placeholder when empty or missing, made-up content, seen to fail: tests in
   `services/runner/test_show.py`; `seen_to_fail.py` gave "48 of 48 broken versions fail". Proven.
2. No CV content or folder name in the repository or history: only made-up values; `CvTree` passes and was seen to fail
   (broken version in `seen_to_fail.py`); `check_private.py files` exits 0. Proven.
3. Moved to AP-54, no box: not judged.
4. No cookie, nothing from another site: tests and broken versions fail as expected. Proven.
5. Email drawn by the server, "not available" when missing: tests plus broken versions. Proven.
6. Page scan finds no email or phone as text, fails on a page that has one: broken versions fail. Proven.
7. Repository and history scan, made-up values refused: broken version fails; the variant with the extra list is covered
   by a unit test (the builder's shell hook refused the command); the tester is to run it. Proven by the unit test.
8. Alt text names what it shows, not the value: tested, broken version fails. Proven.
9. No command prints a contact value: broken versions fail; I also ran the checker on a good and on a bad made-up folder:
   it prints places and counts only. Proven.
10. `STATUS.md` names the private list as open: unchanged, still true.
11. Page never says images protect; record states text recognition can still read them: tested. Proven.
12. Laptop and phone, screenshot with made-up values in `runs/AP-33/`: not proven here. No screenshot exists; the
    screenshots are the tester's, in the heavy slot. Needs: a heavy-slot run on this commit at laptop width and 390 px
    with a made-up folder (build record, "What the screenshots must show").

## Evidence

- `python3 -m unittest services/runner/test_show.py`: 199 tests, OK (about 66 s).
- `python3 runs/AP-33/seen_to_fail.py`: 48 of 48 broken versions fail.
- `python3 tools/board.py validate`: valid. `python3 tools/check_private.py files`: exit 0.
- `git diff 676e470 HEAD -- . ':!runs'`: nothing, so the code is the one round 1 read.
- Broke it by hand with a made-up folder (no server, no browser): `cv.py check` on a good folder says good with counts;
  a headline holding a phone-form number is refused as "phone form at headline", exit 1, the value not printed; with the
  setting empty or relative, `answer()` returns the neutral "none" state with no email.
- Not tried: a browser, the live server, the `check_private.py commits` run with the extra list.

## Findings

1. Note. Item 12 is open until the tester's screenshots; if the test stage cannot prove it, the ticket should not close.
2. Note. `cv.py check` says "1 entries" for one entry (the builder's own note).

Changed files that no item needs: none found.
