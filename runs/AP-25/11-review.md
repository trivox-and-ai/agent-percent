---
ticket: AP-25
stage: review
role: reviewer
result: merge
commit: 6c2c438832512bfce463ff376ec3bf3f705ba007
model: sonnet
tokens_in:
tokens_out: total 39616
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Verdict: merge. The earlier review (`09-review.md`, change) held two items because only the builder had run the
browser. I held the heavy slot this time and repeated both browser runs myself on ports of my own, with made-up state.
The diff from the tested commit `29b0205` to this commit touches only board, STATUS and admin files (merge of main), so
the tester's run and mine cover the code. CI on this commit: success. Nothing was run against the live show, port 8018,
its checkout, units or container.

## Definition of Done

| Item | Proof | Status |
|---|---|---|
| 1. One line: working (ticket, stage), resting for a human, waiting for tokens | `page_check.py` repeated in headless Chrome: 13 cases pass, each of 9 broken page versions fails, unchanged page passes, "0 wrong"; 67 unit tests and 199 `test_show.py` tests OK | proven |
| 2. State from run records and usage guard, file holds nothing private, test shows the scan runs | `test_devstate.py` 67 OK (whole-file scan test); builder's mutation run (76 broken, 0 not caught) repeated by the earlier review | proven |
| 3. Nobody connected: both systems rest within a minute | `within_minute.py` repeated twice: 21.2, 30.9, 21.7 s then 21.0 s at a 20 s exporter; 121.2 s at 120 s fails as it must; rest lines from the agent's own events; browser not counted as a viewer | proven (the 30.9 s run is under 2x the others, one timer phase) |
| 4. File lists every agent; each at work has line, ticket, stage, since, next steps, expected | tests 4a to 4e (earlier review, repeated), 67 OK now | proven |
| 5. No host, outside path, address, account, chat; known value of each kind seen to fail | tests and mutations 5a to 5n; the tester's case 8 repeated by design in the unit tests | proven |
| 6. One plain line per open alarm | page cases "one line per alarm", "50 alarms: 10 drawn", "markup as text" pass and their broken versions fail; file level tests pass | proven |

## Evidence

- `python3 -m unittest tools/tests/test_devstate.py`: 67 OK. `python3 services/runner/test_show.py`: 199 OK.
  `board.py validate`: valid, 61 tickets.
- `page_check.py` (own port, own Chrome profile): 13 pass, 9 broken versions fail, overflow 0 px at 390 and 1440, the
  `min-width: 0` removal fails with 19 px overflow, "0 wrong".
- `within_minute.py`: as in the table; "0 wrong". A first attempt was cut off by my own 400 s timeout and left no
  output; it was run again to a file.
- `devstate.py begin AP-25 'x;$(id)' developer`: refused, exit 2, fixed words, input not repeated, clone left clean.
- `serve.py` `dev_state()` read: opens with `O_NOFOLLOW`, regular file only, capped at 64 KB, GET only, never touches
  presence. The tester's cases 9 to 11 (symlink, 70 KB, torn JSON, POST, traversal) are covered by the same code and
  were not changed since.
- Changed files outside `runs/` and each needed: `devstate.py` and its test (DoD 1-6), `serve.py` and `index.html`
  (page), the two infra units (20 s export, DoD 3), `test_show.py` (script-block count), `docs/workflow.md`,
  `finish/SKILL.md`, `tools/README.md`, `docs/monitoring.md`, `services/web/README.md`, `STATUS.md` (documents the
  marking and state file), the board file move. No file without a reason.
- Private data: no host name, home path or address found in the diff or the evidence outputs I read.
- Not proven here, filed as AP-47: the installed timer, the installed monitor's real alarm, a real session's process
  shape, the CPU share over an hour.

## Findings

No blocking findings.

- Note: `check_private.py` warns that the maintainer's private list is absent on this machine, so names and streets are
  not checked here (same as the earlier review).
- Note: `begin`/`end` marking depends on whoever starts a stage calling it; until AP-3 or AP-8 writes the marks, an
  unmarked stage shows as "no stage is running". The workflow text says so.
