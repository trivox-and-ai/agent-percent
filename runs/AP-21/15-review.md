---
ticket: AP-21
stage: review
role: reviewer
result: merge
commit: e212920e5da1175bcc1d566535d5d01fa326d654
model: sonnet
tokens_out: total 41334
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Items 1, 2, 4 and 5 (the ones left on this ticket after the split to AP-50) are proven by runs I repeated. No blocking finding.

## What was done

Read the ticket, the diff against `base`, and `runs/AP-21/13-build.md`. Ran the checks again in the clone, with my own page server and headless Chrome on loopback ports, then stopped both.

## Evidence

Definition of Done:

1. Nav centred, three links visible, current marked, screenshots at both widths: proven. `node services/runner/page_layout_browser.mjs` run by me: `0 failed` (nav centre 195/195 at 390, links inside, nav above content, current marked on `/`, `/lab`, `/cv`). I viewed `live-1440.png` and `live-390.png`; six screenshots are in `runs/AP-21/`.
2. Statement naming CV, media content, new formats, visible without scrolling at both widths, picture within the first screen at 1440: proven. Statement bottom 626 of 660 at 390, 266 of 780 at 1440; the stage starts at 280 px at 1440 (seen in the screenshot; the browser run includes the stage rows).
3. Nothing private or new: proven. `test_show.py` 162 tests OK; `seen_to_fail_page.py` 16 of 16 broken versions fail; `check_private.py files` exits 0 with its warning that the private list is missing (names and streets unchecked, as the builder said). The diff adds no phone, email, cookie, storage, external script or image under `services/`.
4. Maintainer's feedback listed with date, each done or moved: proven by the 2026-12-17 comment in the ticket (nav, statement with three parts, landing-screen reading, people's checks moved to AP-50 under condition 1 of `06-plan-decision.md`).

Step 3, what I tried:
- `seen_to_fail_browser.py` against a copy of the page served on my own port: 8 of 8 breaks fail where expected, unchanged page `0 failed`. My first attempt without a server on that port gave "NOT CAUGHT" for 3 breaks and 2 failures on the unchanged page; that was my setup, and it passed once the copy was served.
- `board.py validate`: valid, 53 tickets.
- Looked at the 390 px screenshot: text wraps, nothing off the edge on the live screen.

Process cleanup: my servers and Chrome were stopped; ports 8071, 8072 and 9271 are free.

## Decisions and open points

Notes (not blocking):
- Items 1, 2, 4 and 5 in `board/in-review/001-AP-21.md` are unticked; ticking belongs to the test or merge stage.
- The Lab list is wider than a 390 px window (builder's own finding, also on the earlier base). The builder asks the `pm` for a ticket; none is visible in the diff.
- Changed files not needed by an AP-21 item: `STATUS.md`, `board/README.md`, `board/backlog/004-AP-25.md`, `007-AP-46.md`, `036-AP-52.md`, `037-AP-53.md`. They are the `pm`'s board bookkeeping from commit 8098534 and are harmless.
- The browser scripts are heavy and not in CI; they measure one engine (Chrome) at two sizes.

## Workflow observations

The browser scripts need their own page server on the given port, and the usage line does not say so. I got false "NOT CAUGHT" results until I started one.
