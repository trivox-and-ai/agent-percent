---
ticket: none (admin session 2026-12-16-pm-before-pick)
stage: review
role: reviewer
result: merge
commit: 6edbcae68c45680c92340400f1dc76f2471c0bb6
model: claude-sonnet-5-5
tokens_out: total 22100
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Merge. Each of the three notes of review 2 got its change, the places now agree, and no gate is loosened. Two notes.

## Definition of done (the three notes)

1. Skip clause in the always-on rule and the skill: `RULES.md` section 3 now says "unless nothing changed since its last record (`docs/workflow.md`)"; `finish/SKILL.md` step 8 says the pm is not run again when nothing changed. Seen in the diff.
2. Foreman: `services/foreman/README.md` now says it picks after the pm has re-prioritised and named the ticket. Seen in the diff.
3. A reference for "nothing changed": `docs/workflow.md:68-70` now reads "no merge to `main` since the commit of its last `NN-pm.md` record", which is checkable.

## Evidence

- Read `git diff base...HEAD` (4 files, 7 insertions, 4 deletions) and grepped `.claude/agents/pm.md` and `docs/workflow.md` for the pick wording.
- Loosening: the skip only narrows a step added by this session; no guard, rule or gate is removed. The condition now has a reference, which is tighter than before.
- All four changed files are needed by the notes.

## Findings

1. Note, `.claude/agents/pm.md:3`: the description still says "before every new ticket is picked" with no skip clause. It describes when to start the agent, and the rule and skill now carry the skip, so it is harmless.
2. Note, `admin/sessions/2026-12-16-pm-before-pick.md`: its "Decided" text still says "no merge" without the reference, and its "Changed" list omits the foreman README. The record is history; the workflow file is the authority.

## Blocking findings

None.
