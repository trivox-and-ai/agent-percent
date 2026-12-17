---
ticket: AP-21
stage: review
role: reviewer
result: merge
commit: 0121558bcd1b8508aa8184a376495b8767038948
model: sonnet
tokens_out: total 29999
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Review of the process change from the AP-21 retro (proposals 1 to 5). Every change matches the retro's words, or the
difference is named below. None loosens a rule; all tighten. No blocking finding.

## Items

| # | Change | Proof |
|---|---|---|
| 1 | RULES.md section 6, heavy-slot bullet | Text identical to the retro. Placed at the end of section 6, after "Read a run record's summary...", not after "The speedrun inner loop" as the retro said: a placement difference only, the bullet stands alone and nothing refers to its position. Consistent with the decision file's heavy list (browser, container, show) and `tester.md` lines 18 to 20. |
| 2 | finish SKILL step 2 | Wording as in the retro. Reads with the following sentences (test show only when the slot is free; tester runs alone first when it commits files). No conflict with `docs/workflow.md` lines 82-83. `reviewer.md` does not mention the slot; the always-on rule covers it. |
| 3 | AP-31 item and comment | Item and dated comment as in the retro. `python3 tools/board.py validate`: board is valid, 53 tickets. |
| 4 | pm.md item 2 | Sentence as in the retro, appended to item 2. Reads clearly. |
| 5 | exit-2 paths of both scripts | Run directly (below). Usage lines name the page server and the empty folder. |

## Evidence

- `seen_to_fail_browser.py 9 59999 /nonexistent`: stderr "no page server on 127.0.0.1:59999", rc=2.
- `page_layout_browser.mjs 9 59999 <non-empty folder>`: "the screenshot folder ... is not empty", rc=2 (checked before the server).
- Same with no folder and with an empty folder, port 59999: "no page server", rc=2.
- Folder that does not exist: rc=2 through the existing `main().catch` handler (scandir ENOENT message, not a friendly one).
- No browser, page server, container or show was started; the happy path (a 200 from `/` goes on to the cases) was not run because it needs the heavy slot. The code path is a plain fetch/urlopen of `/` and unchanged after it; note only.
- Files changed: 6, all needed by a retro proposal (`pm.md`, `RULES.md`, finish SKILL, AP-31, the two scripts). No secrets or private paths.

## Findings

- note: `services/runner/page_layout_browser.mjs` line 68: a missing screenshot folder gives a raw ENOENT text with exit 2, not a clear message. Harmless.
- note: RULES placement differs from the retro (end of section 6). Reads fine.
- note: the happy path of the two scripts was not repeated here (heavy slot).
