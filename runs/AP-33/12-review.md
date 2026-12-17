---
ticket: AP-33
stage: review
role: reviewer
result: merge
commit: b7714952cf9b449f8ae4c918c8cf5681b25014ed
model: sonnet
tokens_out: total 26179
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Round 4, on the merge of `main` into the branch. The merged text of `infra/prod-server/README.md` keeps both sides; nothing under `services/` changed since 2282a81, so rounds 2 and 3 still hold. No blocking finding.

## What was done

- `git diff 2282a81 HEAD --stat -- services board STATUS.md`: only board moves of other tickets and AP-33's own file; no `services/` file.
- `git diff base...HEAD -- infra/prod-server/README.md`: only the four added lines on `AGENT_PERCENT_CV`; main's AP-24 text (not_copied, results-check) is in the file and is not part of the branch diff.
- Searched for conflict markers in infra, services, docs, board, STATUS.md: none.

## Definition-of-Done items

All ten checked items are proven as in `08-review.md` and `10-review.md` (with `09-test.md`); the item moved to AP-54 is a recorded decision (`03-plan-decision.md`). The code those runs exercised (`services/web/live/*`, `services/runner/test_show.py`) is byte-identical to that run, so no new run is needed. I re-ran `python3 -m unittest services.runner.test_show`: 199 tests, OK. `tools/board.py validate`: valid, 57 tickets.

## Evidence

- README merge: the setting is described once, with no value, no path of the private folder and no contact value; it sits after the `show.env` paragraph and does not disturb main's new table rows.
- Files changed by the branch that no item needs: none beyond the ticket's code, tests, page, web README, deploy README note and records.
- Not run by me: `infra/prod-server/test_deploy.py` (main's tests, a long run started in the background; not touched by this branch).

## Findings

Blocking: none.

Notes: none new.

## Decisions and open points

None.

## Workflow observations

None.
