---
ticket: AP-24
stage: review
role: reviewer
result: change
commit: bdde87c7a49e1adae5b9914195c3759afb6fd171
model: sonnet
tokens_out: total 42983
tokens_in:
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Round 2 fixes the damaged-bytes fault (row 43 of `14-test.md`) and the 8 KB head cap, and the stubbed tests pass.
One item is unproven on this commit. The live run of `deploy install` on the real user manager was made on 83d883e,
before round 2 rewrote the install's reading of the unit files and the settings file (`install_units`, `install`,
`install_units_needed`). No check has run that install on the real manager since.

## What was done

Read the ticket, the diff `base...HEAD`, the diff `f811f37..HEAD`, `11-build.md` (round 2) and `14-test.md`.
Ran the stubbed tests of the changed code.

## Definition of Done

| Item | Proof |
|---|---|
| One command, newest `main`, refuses non-main, restarts only what changed | `deploy`; test rows 1-9 of `14-test.md` (f811f37, code since changed only in readers) |
| No credential on the server | `14-test.md` rows 30-31 |
| Runs by itself within ten minutes | five-minute timer; `ByItself.*` tests |
| Push from the server waits for the login | no push code; infra README names the request |
| AP-43 checks / hints in the record of a test deploy | build record table |
| Only the lab named by the settings | `14-test.md` rows 10, 34-35 (zero calls naming the public lab) |
| Disk hold: no build, no pull; prune after success | `14-test.md` rows 11-15 |
| `deploy install`, idempotent, on the real user manager, seen to fail | UNPROVEN on this commit. Stubbed `Install.*` pass (I ran them). The live run was on 83d883e; round 2 changed the code it exercised. Needs `test_deploy_live.py` run again on bdde87c, with test names |
| "Being updated" page, returns by itself | `updating.py`, live runs (0 failed samples); round 2 changed `updating.py` only in the head cap and the marker catch, covered by `Viewer.*` (run by me, pass) |
| Idea never lost silently | `14-test.md` rows 25-27 |
| Health check, four parts, each seen to fail | `14-test.md` rows 16-19 |
| Rollback by itself, alarm shown | `14-test.md` rows 16-23; round 2 adds the `state-damaged` alarm |
| One public record, no private values | `14-test.md` row 24 |
| Docs say how stage 12 runs | `14-test.md` row 46 |

## Evidence

- `python3 -m unittest test_deploy.Damaged test_deploy.Viewer test_deploy.Install` in `infra/prod-server`: 18 tests, OK.
  These cover the new readers (commit lists, state JSON, installed units, settings file, pid files) and the head cap.
- Read the round 2 diff of `deploy`: every reader named in the build record's table is changed as described. A bytes
  decode with `"replace"`, a rewrite of the list and a `state-damaged` alarm; the alarm is kept through the deploy that found it.
- Did not re-run the full suite (about 6 minutes), `seen_to_fail_deploy.py` (115 mutations) or the live suite. The live
  suite and the install on the real manager act on the live user manager, which a reviewer may not do beside the live show;
  `14-test.md` row 49 was left for the same reason.

## Findings

1. Blocking. `infra/prod-server/deploy` (`install_units`, `install_units_needed`, `install`), item "deploy install ...
   proven with test names on the real user manager". The code the live run exercised changed after it (83d883e to 7e1d38c,
   read as bytes instead of text), and no live run followed. The run needed: `test_deploy_live.py` on bdde87c, test names
   only, on this machine, by an agent allowed to touch the user manager. `11-build.md` (Round 2, "Row 49") restates the
   old runs and does not claim a new one.
2. Note. `11-build.md` leaves `commit:` empty, as in round 1; acceptable for a build record.
