---
ticket: AP-68
stage: review
role: reviewer
result: merge
commit: 15cb145340331604257c0644b1d4263a6f25efbe
model: sonnet
tokens_out: total 36425
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Every Definition-of-Done item has a proof I repeated or read in the code. No blocking finding. CI run 50843359023 on this
commit: success. The live effect (timer active, `/board` answers `branches`) is not an item here; AP-63 owns it.

## What was done

Read the ticket, the diff of `deploy`, README, tests, and the build record. Ran the `Units` class and the old-script case.
I did not run `test_deploy.py` whole (a tester holds the machine) and did not run `seen_to_fail_deploy.py` whole.

## Evidence

Definition of Done:

1. Automatic path ends with units installed and timer on; test fails on 1d985de: `test_deploy.Units` U1 (23 tests, OK on
   the fix, 64 s). I put `testdata/deploy-1d985de` in place of `deploy` and ran U1, U2, U4: 5 failures, so they fail on the
   old code. I restored the script afterwards.
2. One case per cause: U3 (cause 1), U4 and U23 (cause 2), U5 (cause 3); the builder's `seen_to_fail_deploy.py AP-68`
   lists a broken version for each (build record; I read it, ran only the old-script case above).
3. Today's server state repaired: U2 starts from 1d985de checked out with the files present and the timer off; passes on
   the fix, fails on the old script (seen).
4. Failure told and recorded, retried: U6 to U10; `settle_units` ends the run with 1 (`ended`), writes one alarm and one
   `units-failed` record per commit, and the next poll tries again (read in the code).
5. Quiet run changes nothing and restarts nothing: U11, U12 (counted calls). Not whole-suite run by me.
6. Test touches no public unit: U25 (own prefix, stand-in `systemctl`).
7. README: new section "How a unit that a merge adds gets installed and enabled (AP-68)", limit L14, removal line.
   `test_readme_commands` passes (8 tests).

Step 3 attempts:
- Old script against the new tests: fails (above).
- Read `main`: `settle_units` runs after the lock and the checkout check, so a busy run does nothing; the `health`
  and `install` commands skip it. `install` writes `units.json` so a hand install is remembered.
- Lost `units.json`: only `board-status.timer` is switched on again; deploy and monitor timers never (U14, U16), so a
  timer a person turned off stays off.
- `python3 tools/check_private.py files` on the record: see the reply's output.

## Decisions and open points

The plan wanted `fetch-depth: 0` in CI; the build kept `ci.yml` and the checker unchanged and stored the old script and a
diff as test data. No rule or gate is loosened.

## Findings

Note: the diff carries board reranking (many `board/backlog` renames, AP-55/58/63/47/64/56/59/36 text edits, a new AP-67
ticket) and STATUS.md rewording that AP-68's items do not need. They come from the merged `main` and the pm's commit
`c4afa4f`; `board/README.md` and the `board/done/027-AP-61.md` line are the same. Not blocking.

Note: the two testdata files (about 1400 lines) add size; the reason is given in the build record and is sound.

Blocking findings: none.

## Workflow observations

The test class takes about a minute; the mutation script is much longer, so a reviewer cannot repeat it whole beside a
tester on two cores.
