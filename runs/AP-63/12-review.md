---
ticket: AP-63
stage: review
role: reviewer
result: change
commit: 8d88352a46ca128b0ef5fac5fd574bb85990dcfa
model: sonnet
tokens_out: total 31155
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Retro follow-up: pm.md comment rule (proposal 2), tester.md own-steps rule (proposal 3), check_ci_tests.py untracked hint (proposal 4). Proposals 2, 3 and 4 hold. A fourth edit in `tester.md` step 3 is in no retro proposal and loosens the heavy-slot rule on a false citation. Verdict: change.

## What was done

Read the ticket, retro.md, the plan decision's revisit lines, the diff, and ran the checker and its test.

## Evidence

- CI on the checked commit: run 51068731303 (`gh run list --commit 8d88352...`), workflow CI, conclusion success.
- `python3 -B tools/check_ci_tests.py`: "every test file is run or listed: 14 run, 1 listed". `python3 -B tools/tests/test_check_ci_tests.py`: 51 tests OK.
- Revisit lines of `04-plan-decision.md`: none concerns this change (no outside-call answer, no instrument change, no other push seen).
- DoD per retro: proposal 2 (pm.md): text matches the proposal and `docs/workflow.md` roles table. Proposal 3 (tester.md): text matches. Proposal 4: new sentence and test match; the check stays strict (job still uncounted, other lines kept).
- Tried: tester.md step 3 new sentence "Unit-test files such as `services/runner/test_show.py` and `infra/prod-server/test_*.py` are light, not a show: run them (AP-69, case 11 of `13-test.md`)". Checked the citation: `runs/AP-69/13-test.md` case 11 says "show tests are on the heavy list ... not run: heavy slot not held". It says the opposite. `infra/prod-server/test_deploy_live.py` starts a test show with real docker and systemctl (lines 12, 42-59, 86), and `test_show.py` runs `sh show open`. The decision `2026-12-16-one-heavy-build-light-beside.md` lists "runs a show or a test show" and containers as heavy.

## Findings

1. **Blocking**: `.claude/agents/tester.md` step 3 (the added "Unit-test files ..." sentence). It was not in the retro's four proposals. It tells a tester to run `infra/prod-server/test_*.py` without the heavy slot, which includes `test_deploy_live.py` (docker, systemd test show). That loosens the one-heavy-job rule without a decision of the maintainer in `docs/decisions/`, and its evidence (AP-69 case 11) says the reverse. Remove it, or narrow it to named files that start no container or show, and decide it properly.
2. Note: the added sentences in pm.md and tester.md are long single lines; fine but hard to read.

Files changed that no item needs: none beyond the above; the tester.md sentence in finding 1 serves no retro proposal.

## Decisions and open points

None left to the reviewer.

## Workflow observations

The retro list and the commit diverged: one tester.md edit went in unlisted.
