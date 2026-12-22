---
ticket: AP-60
stage: review
role: reviewer
result: merge
commit: bba62e76669dcc4fceaf61e1b2779eb286fdaecf
model: sonnet
tokens_out: total 28088
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Retro follow-up of AP-60: three wording additions (proposals 1, 2, 4 of `retro.md`) in `.claude/skills/finish/SKILL.md` and `.claude/agents/pm.md`, with proposal 1 corrected after the failed test `17`. All tighten; none loosens a gate. No blocking finding.

## What was done

Read `git diff base...HEAD -- . ':!runs'` (2 files, 10 insertions, 2 deletions), `retro.md`, and the test record `17`. No plan-decision exists for this follow-up; the original AP-60 revisit lines were answered in `12`.

## Evidence

Definition of Done items (the follow-up's aim is the retro's accepted proposals 1, 2, 4):
- Proposal 1 (run tests naming changed files): present in `finish` step 1. The fault in `17` (full path misses `test_board_lag.py`) is fixed: the step now says base name and what exit 1 means. Proven: `git grep -l -F -e "$(basename services/web/live/index.html)" -- '*test_*.py'` lists `infra/prod-server/test_board_lag.py` (plus test_deploy, test_show, test_devstate).
- Proposal 2 (pm sends revisit check to the decider): present in `pm.md`; names stage, trigger and forbids giving it to the builder. Proven by reading.
- Proposal 4 (`base`, not `main`): present in `finish` line 18; step 2 creates `base` and removes `origin` (lines 72 ff.), so the claim is true.
- Proposal 3 is a request to the maintainer, correctly not applied.

What I tried:
- Ran the grep on the changed files themselves: `pm.md` finds `test_board.py` and `test_devstate.py`; `SKILL.md` finds `test_devstate.py`. Exit code 0 both.
- `python3 -B -m unittest` on `tools/tests/test_board.py` (42 tests OK) and `tools/tests/test_devstate.py` (74 tests OK), one at a time, with `AGENT_PERCENT_DEV_STATE` in a scratch folder. `python3 tools/board.py validate`: valid, 70 tickets.
- CI on the commit: run 51087009535 (`gh run list --commit bba62e7`), workflow CI, conclusion success.
- Changed files outside the aim: none. The `runs/AP-60/15`, `16`, `17` records are stage records. No private data in the diff.

## Findings

- Note: `.claude/skills/finish/SKILL.md` line 49 to 51, the added sentence runs the step-1 line long (over 120 characters) and joins an unrelated sentence ("A failure is the build's to fix ... A `rank` on `main` ..."); wording only.
- Note: `17` also raised that the step does not say what a loop under `set -eu` does with exit 1; the text now says exit 1 is not a failure, which covers it.

## Decisions and open points

None left to the reviewer from the build record beyond the above.

## Workflow observations

The first round (`17`) caught that proposal 1 had not been run against the incident it was written for; the correction came in one commit.
