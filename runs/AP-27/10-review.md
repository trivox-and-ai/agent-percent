---
ticket: AP-27
stage: review
role: reviewer
result: merge
commit: cc3635afd2b421bcd1dba9b13ddcb24aa336acc4
model: sonnet
tokens_in:
tokens_out: total 30605
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Merge. Every Definition-of-Done item is proven. The code (`services/`, `board/`) is unchanged between 2953601 and cc3635a (empty diff), so the first review's runs and the tester's browser run both apply. I re-ran the suite and opened the screenshots.

## Definition of Done

| Item | Proof | Proven |
|---|---|---|
| Three screens | `data-screen` live, lab, cv sections and a nav in `index.html`; tester cases 28, 30; screenshots | yes |
| `/` shows the live search as today | tester case 29, `live-base-1366.png` vs `live-build-1366.png`; `live-1366.png` seen: picture, numbers, map, story. Nav added, description wraps to 3 lines (note) | yes |
| Own address, each screen links to the other two | `PAGES` in `serve.py`; curl on `/`, `/lab`, `/cv` all 200 (case 2); nav of three links on every screen (case 30) | yes |
| Switching does not restart picture or lose story | real Chrome, case 23: 1 `/picture` request over live, Lab, CV, back/forward history steps; cases 24, 25: story items identical and a new one added; case 26: map redrawn | yes |
| Lab and CV say plainly they are being built | headings "The Agentic Lab is being built", "The CV is being built"; `phone-lab.png`, `phone-cv.png` seen | yes |
| CV carries no personal fact beyond README links | CV holds only GitHub and LinkedIn links, equal to `README.md` line 42 (checked); tests fail under email, phone, img, mailto breaks (cases 10-16) | yes |
| Only named paths, only known host, check seen to fail | `Server` tests (suite 110 OK, run by me, 40 s); cases 3-4: 23 other paths 404, bad hosts 403; `check.py` PASS on good server and FAIL on a broken copy (cases 7-8) | yes |
| Laptop and phone, a screenshot of each in `runs/AP-27/` | `live-1366`, `cv-1366`, `rest-lab`, `phone-live`, `phone-lab`, `phone-cv` present and opened: readable, no sideways scroll (case 33) | yes |

## Evidence

- `git diff 2953601 HEAD -- services board .claude docs`: empty, so no run is stale.
- `nice python3 -m unittest services.runner.test_show`: Ran 110 tests, OK.
- Opened `live-1366.png`, `phone-live.png`, `phone-lab.png`, `phone-cv.png`: layout fine, nav marks the current screen, no personal fact, nothing private on the screens.
- Read the page diff: the picture `src` is set only in `startLive()` behind the `started` guard; `draw()` waits while hidden; the allow-list is an exact-match dict after the host check.
- Tester's break cases show the checks fail when the guarded property is removed.
- Not tried by me: a browser run (told not to start one); I rely on the tester's run, valid because the code is unchanged.

## Findings

- Note: `//lab` and `//cv` answer with the page (the handler folds the double slash; `//` already did for `/`). No new content exposed.
- Note: the nav inside the header makes the live description wrap to three lines at 1366 px; content is the same.
- Note: a hidden live screen keeps polling every 400 ms, by decision 8b.

No blocking finding.
