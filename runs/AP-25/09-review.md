---
ticket: AP-25
stage: review
role: reviewer
result: change
commit: 29b0205e636abf6b18379f7f3b22ac7d5edaa658
model: sonnet
tokens_in:
tokens_out: total 32836
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Verdict: change. The code, the state file, the privacy scan and the documents are proven by runs I repeated. The two
items that rest on a browser (DoD 1 on the page, DoD 3 within a minute) were run only by the builder; I did not hold the
heavy slot and could not repeat them. By the rule for a run only the builder made, they are unproven, which is blocking.
The diff since the build commit `20be0c4` touches only the ticket's place and one line of the build record.

## Definition of Done

| Item | Proof | Status |
|---|---|---|
| 1. One line on the page: working (ticket, stage), resting for a human, waiting for tokens | `test_devstate.py` (state rules, repeated: 67 OK); `test_show.py` (199 OK, page structure); `page_check.py` with headless Chrome and the two screenshots are the builder's only | state file proven; page rendering unproven by me |
| 2. State from run records and usage guard, file holds nothing private, test shows the scan runs on it | `mutations.py` repeated: 2a (whole-file scan removed) fails the named test; 76 broken versions, 0 not caught, unchanged copy passes 65 tests | proven |
| 3. Nobody connected: both systems show the resting message within a minute | static part (timer 20 s, AccuracySec, poll 10 s) is tested and seen to fail (C6a, C6b, P1, repeated). The measured 21.0, 20.7, 21.0 s and the failing 121.3 s run in `within_minute.py` need a headless browser and a page server | end-to-end unproven by me |
| 4. File lists every agent; each at work has line, ticket, stage, since, next steps, expected | tests 4a to 4e fail when broken (repeated) | proven |
| 5. No host, outside path, address, account, chat; a known value of each kind put in and seen to fail | 5a to 5n fail when broken (repeated) | proven |
| 6. One plain line per open alarm | 6a to 6f and L1a to L1h fail when broken (repeated) | proven at file level; page drawing is in the browser check |

## Evidence

- `python3 -m unittest tools/tests/test_devstate.py`: 67 tests OK (17 s).
- `python3 services/runner/test_show.py`: 199 tests OK.
- `python3 tools/board.py validate`: board is valid, 60 tickets.
- `python3 tools/check_private.py files`: no hit; it warns that the maintainer's private list is absent here, so names and
  streets are not checked on this machine (note below).
- `runs/AP-25/evidence/mutations.py`: end of output `76 broken versions, 0 not caught`, unchanged copy 65 tests pass.
- Leak grep over `tools/devstate.py`, the build record and the outputs for home paths, 10.x addresses and email
  addresses: none found.
- Not run: `page_check.py`, `within_minute.py`, `cpu.py` (browser, page server; no heavy slot).
- Changed files: every one is used by an item (state tool and tests, units, page, server, documents). The change to
  `services/runner/test_show.py` only moves the script-block count from 3 to 4. `STATUS.md`, `docs/*`,
  `.claude/skills/finish/SKILL.md` are the propagation the plan's conditions 11 and 13 ask for. None unneeded.

## Findings

1. Blocking. `runs/AP-25/evidence/within_minute.py`, `page_check.py`: DoD 1 (page) and DoD 3 (within a minute) are shown
   only by the builder's browser runs. I could not repeat them. What lets a checker run them: a review or test run with the
   heavy slot held, executing `python3 runs/AP-25/evidence/page_check.py` and `python3 runs/AP-25/evidence/within_minute.py`
   on this commit. The tester stage, which holds the slot, can supply this; the merge should wait for it.
2. Note. `tools/check_private.py files` ran without the maintainer's private list on this machine, so its "clean" proves
   only the pattern part for the files here.
