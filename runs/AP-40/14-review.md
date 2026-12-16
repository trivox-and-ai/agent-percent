---
ticket: AP-40
stage: review
role: reviewer
result: merge
commit: 1a689ebbf208ff643b96987cf46e25b3a5d92987
model: claude-sonnet-5-5
tokens_out: total 41768
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Round 2 review. The three kinds of fault of `11-test.md` (wrong-shape files, the 20 MB cap for minute readings, two rounds at once) are fixed and I could not make them fail again. Tests and mutations re-run here are green. No blocking finding.

## What was done

Read the ticket (in-review), the diff against base (excluding runs), `12-build.md`, `11-test.md` and my earlier `10-review.md`. Re-ran the suites nicely, one at a time.

## Definition of Done

Items are those of `10-review.md`, proven on 3d18313 and re-proven on this commit by the same tests (63 now, was 45) and the 66 mutations (was 41), all caught here. The changed code (monitor.py, round 2) was exercised again.

| Item | Proof |
|---|---|
| Script measures every part; intervals; own user; one configuration file | `measure` run here with a temporary state folder: every probe present; tests and mutations as before |
| Alarm text, clearing recorded; request per condition; privacy; ntfy; retries | tests plus mutations caught; a real round here wrote one alarm line and a public line without figures |
| Hold at critical: no film, no build | show tests (116 here, merged main adds some) and film writer tests pass; the real `show start` under a hold and the real clean-up were never run by plan (stand-ins), tester or AP-24 |
| Clean-up order, keeps what it must, records, no film | CleanUp tests, mutations caught |
| Page restart once, request for a human | tests, mutations caught |
| Session brief | `brief` exit 0 on six wrong-shape state files |
| History cap, log rotation | 26.9 MB of recent minute readings: after one round 18.0 MB, under the 20 MB cap |
| Units and install steps | `infra/monitor/*.service`, `.timer`, `README.md`; installing is AP-24's |
| Described in docs | `docs/monitoring.md` updated for the cap, one round and the shape rule |

## Evidence

- `nice python3 infra/monitor/test_monitor.py`: 63 tests OK. `nice python3 services/runner/test_show.py`: 116 tests OK. `nice python3 infra/monitor/seen_to_fail.py`: 66 mutations, 0 not caught; the checkout stayed clean.
- Break attempts (state folder in a temporary directory via `AGENT_PERCENT_MONITOR_STATE`): `state.json` as `[]`, `{"alarms": 5}`, a wrong alarm entry, `null`, a string, wrong-typed parts: `brief` and `measure` exit 0 each time. A `run` over `{"alarms":5}` exit 0 and logged "the state file was damaged or of the wrong shape".
- `readings.jsonl` of 26.9 MB: two `run` rounds, folder 18.0 MB afterwards. Unreadable lines (string `t`, non-object, bad bytes) tolerated by `measure`.
- Three `run` started at once: two print "skipped: another round is still running", one runs.
- Output read for private words: alarm log, public line and monitor log carry no path or host.
- `board.py validate` run on the clone. No file was written to the checkout; one empty temporary directory I made by mistake was removed.

## Findings

- note: `STATUS.md` still says "AP-40, in progress" while the ticket is in-review; the merge settles it.
- note: `12-build.md` says the show tests are 106; here they are 116 because `main` was merged in. Not a fault.
- note: the real `show start` under a hold, a real clean-up and the install on the server have not run on a real machine; the plan assigns them to the tester and AP-24.
- note: a broken `thresholds.toml` makes `allows-build` exit 2, so `show start` with no image refuses (fail closed, already named by the builder).
