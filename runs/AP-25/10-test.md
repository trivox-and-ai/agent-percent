---
ticket: AP-25
stage: test
role: tester
result: pass
commit: 29b0205e636abf6b18379f7f3b22ac7d5edaa658
model: sonnet
tokens_out: total 43471
started: 2026-12-18
ended: 2026-12-18
---

## Summary

All six Definition-of-Done items hold in a clone, with made-up state. The heavy slot was held by the caller, so the
headless browser and a page server on ports of their own were run. Nothing was run against the live show, port 8018,
its checkout, units or container, and nothing was installed. Items the follow-up AP-47 proves (the installed timer, the
installed monitor's real alarm, a real session's process shape, the CPU share over an hour) are not claimed
(condition 10 of `06-plan-decision.md`). Conditions 1 to 11 of that decision are build-time or document conditions; the
tester's own, 12, was followed: the page check and `within_minute.py` ran only against an instance on a port of its own
with a scratch results folder.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | `python3 -m unittest tools/tests/test_devstate.py` | pass | 67 tests OK |
| 2 | `python3 services/runner/test_show.py` | pass | 199 tests OK |
| 3 | `board.py validate`, `check_private.py files` | clean | board valid; scan ran (warns the private list is empty on this machine) |
| 4 | `page_check.py` in headless Chrome, own port (DoD 1, 6): working, resting, tokens, unknown, 120 s old, clock step, no file, viewer clock +/- 1 day, alarms, 50 alarms capped at 10, markup as text, 390 px overflow | all 13 pass; each broken page version fails | 13 pass, 9 broken versions failed as they must, unchanged page passes again, "0 wrong", overflow 0 px at 390 and 1440 |
| 5 | `within_minute.py`, own port (DoD 3): exporter every 20 s, three runs; every 120 s once | under 60 s at 20 s; over 60 s at 120 s | 20.6, 20.9, 20.8 s; 120.7 s fails as it must; resting lines came from the agent's own rest events; the browser never counted as a viewer; "0 wrong" |
| 6 | `devstate.py begin AP-25 "build;x" developer` | refused with fixed words, no marker | refused, exit 2, message does not repeat the input |
| 7 | `begin` run twice, then `export` (same command twice) | no error, same file | exit 0 each time; state `resting` since no session was open |
| 8 | Dev repository with a ticket title holding the host name, a home path, an address and an e-mail; export (DoD 5) | none of the four values in the file | 0 matches for each value; 8 agents listed |
| 9 | `/dev-state` on a port of my own: normal file | 200 with the file | 200, 1899 bytes |
| 10 | `/dev-state`: 70 KB file; symlink to a system file; missing; torn JSON | no content passed on | each answers `{"age": null, "state": null}` |
| 11 | `/dev-state`: POST; path traversal | refused | 501; 404 |
| 12 | Alarm file with a bad time stamp; torn JSON; a hostile alarm line with an address; a symlink (DoD 6, condition 3) | `monitor: damaged`, `refused` +1, only the fixed sentence | all four gave `damaged`, 1 and the fixed sentence "The resource monitor has not reported lately: alarms may be missing." |

Not run: a real development session in `/proc` (case 7 therefore shows `resting`, not `working`); the page showing
`working` was covered by cases 1 and 4. The CPU measurement (`cpu.py`, 10 minutes) was not repeated; the ticket does not
gate on it.

## Result

pass. 12 cases (several with many sub-cases), 0 failed. Every process I started was stopped by its number; the python
and browser processes still running on the machine belong to the live show or the lab and are not mine.
