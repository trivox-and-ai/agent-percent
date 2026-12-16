---
ticket: AP-27
stage: review
role: reviewer
result: merge
commit: 29536018a49bf63fcb4ebd3d34bbf96c089bcf1d
model: sonnet
tokens_in:
tokens_out: total 29267
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Merge, on the condition that the tester's browser run (below) passes before the merge itself. The server, the check and
the page's static structure are proven by tests I ran. Items that need a browser (return to the live screen without a
restart, laptop and phone, screenshots) are not proven here and are the tester's stage by design; no screenshot is in
`runs/AP-27/` yet.

## Definition of Done

| Item | Proof |
|---|---|
| Three screens | `index.html` has `data-screen` live, lab, cv sections and a nav; `Screens` tests pass (ran). |
| `/` shows the live search as today | Diff of the live part: only the `<img>` src moved into `startLive()`, header text gets `data-only`. Served bytes equal `index.html` (test). Browser look: tester. |
| Own address, each links to the other two | `PAGES` dict in `serve.py`; test for `/`, `/lab`, `/cv`; one nav with exactly those hrefs (test). |
| Switching does not restart picture or story | By reading: `startLive()` guarded by `started`, screens only toggle `hidden`, `draw()` skips while hidden. Static test pins it. Not run in a browser: tester. |
| Lab and CV say "being built" | Headings tested. |
| CV placeholder, no personal fact | Only the two links; they equal the README line 42 (checked). Test scans for `@`, `tel:`, `mailto:`, digit runs, `<img>`. |
| Only named paths, only known host, check seen to fail | `Server` tests: 11 other paths 404, three pages 403 under unknown host; `check.py` extended to 5 known and 13 other paths. Build record shows the breaks seen failing. |
| Laptop and phone, screenshot of each in `runs/AP-27/` | Not present. Tester's. |

## Evidence

- `nice python3 services/runner/test_show.py`: Ran 110 tests, OK.
- `python3 tools/board.py validate`: board is valid, 44 tickets.
- Read the full diff outside `runs/`: six files, all needed (ticket move, the AP-26 comment from decision condition 8b,
  `serve.py`, `check.py`, `index.html`, tests). No secret, private path or personal data; the two links are the README's.
- Looked for ways round the path allow-list: exact-match dict on the parsed path, host check first; prefix, case,
  trailing slash, `/index.html`, `/serve.py` and encoded traversal are in the test lists and answer 404.
- No browser, show or container started.

## Findings

- Note: `runs/AP-27/` has no screenshots; the DoD item needs the tester's browser run (also condition 3, 5, 6, 7 of
  `04-plan-decision.md`). Do not merge before that record exists.
- Note: a visitor who opened the live screen keeps polling at 400 ms on the Lab and CV; recorded on AP-26 as decided.
