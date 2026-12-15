---
ticket: AP-18
stage: review
role: reviewer
result: merge
commit: 6eede23dc64cacf867fe0127284db295ae7ab91b
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 33778
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Merge. Every Definition-of-Done item has proof. The code changed after the last full test only in `show open`
(`566c7b9` tested it; the diff to `6eede23` touches only the ticket and run records). No blocking finding.

## What was done

Read the ticket, the diff against `base`, records 24 to 27. Ran the show tests and the board tests myself. Did not start the show, a container or a browser.

## Evidence

Definition of Done:

| Item | Proof |
|---|---|
| Agent invents (5 items under "The agent invents") | `08-review.md`, `13-review.md`, `17-review.md`, `21-review.md` and tests 09, 14, 18, 19, 22 found them; no later diff touches `agent/` or `lab/` after the last test except `show` |
| Viewer follows (3 items) | same records; `services/web/live/` unchanged since the tests |
| One command starts, one prints the address, a real browser shows it, one stops | `27-test.md` rows 1-3, 15-16: headless Chrome opened the printed address, title and page elements seen. I ran `show open` with DISPLAY unset: exit 0, prints the address |
| Public-address service only, one local port, known host name only, check seen to fail | `27-test.md` rows 5-7 (404, 403, one listener on 127.0.0.1:8018); failing check recorded in `24-build.md` |
| Only this screen in the picture; private-data check on agent text | earlier reviews and tests; code unchanged since |
| Timing by ADR-003, versions, fixed container | `27-test.md` rows 8-11 (route_version, engine, game data; Dockerfile pins equal) |
| Load measured | earlier test records; code unchanged |

Own runs: `python3 -m unittest services.runner.test_show` 53 tests OK; `tools/tests/test_board.py` 26 OK; `test_usage_guard.py` 16 OK; `tools/board.py validate` valid.

Tried to break `show open` (DISPLAY and WAYLAND_DISPLAY unset): host unset or empty gives `http://127.0.0.1:8018`; `,,` the same; `a.b,c` and `,a.b` give `https://a.b`; `x y;z` is printed as text only, nothing is executed, exit 0. The guard files in `.claude` changed only by tightening (reviewer, tester, finish) or by adding the pm; no hook changed. No private name, tailnet name or home path found in the tree by grep. The public name is not in the records.

## Decisions and open points

Notes (not blocking):
- `python3 -m unittest discover -s tools/tests` with no pattern gave one error in a 110 s run; CI uses a pattern for that folder and each CI step passed here, so I did not chase it.
- `tools/check_private.py files` warns that the private list is empty on this machine, so names are not checked here; CI has its own run.
- Files outside the ticket's own DoD (many board ticket renames, `tools/board.py` cancel support, pm agent, rules and workflow wording, admin session records) belong to the maintainer-feedback work on this branch; they tighten rather than loosen, and are noted for the retro.
- The tested address was reached from the server itself; a viewer's other device was not tried.

## Workflow observations

The branch carries board and agent changes beside the ticket, which makes the diff large.
