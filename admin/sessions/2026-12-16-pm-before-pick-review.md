---
ticket: none (admin session 2026-12-16-pm-before-pick)
stage: review
role: reviewer
result: change
commit: 0f00ca44fa6551cdc188132a7fca903fa7abe64b
model: sonnet
tokens_out: total 24603
started:
ended:
---

## Summary

The four files agree on the rule and nothing is loosened, but the session record cites the wrong step of the finish
skill (7, the skill adds step 8). One blocking wording finding, two notes.

## What was done

Read `git diff base...HEAD` (5 files: pm.md, RULES.md, finish SKILL.md, workflow.md, the session record) and grepped
`docs/`, `.claude/`, `STATUS.md`, `board/README.md`, `CLAUDE.md` for how the next ticket is chosen.

## Evidence

- The maintainer's words ("PM agent should consider using (re-)prioritization mechanism" when picking up a new ticket)
  are quoted in the session record. RULES.md §3, workflow.md "Choosing the next ticket", pm.md description and finish
  step 8 all say: before every new ticket is picked, the pm re-prioritises and names it. Consistent.
- Loosening: the change adds a step; no guard, rule or gate is removed; the pm can only rerank, comment, cancel as
  before. Not loosening.
- Contradictions grep: no other file says how the next ticket is chosen except `docs/workflow.md:48` (foreman
  "chooses the next ticket"; compatible), `CLAUDE.md:33` (foreman "picks the next ticket"; compatible, not updated),
  and `STATUS.md:38` (AP-29, open, unrelated).

## Decisions and open points

## Workflow observations

## Findings

1. BLOCKING, `admin/sessions/2026-12-16-pm-before-pick.md` ("Changed" line): says `.claude/skills/finish/SKILL.md`
   step 7, but the change adds step 8 (`SKILL.md:91`). Step 7 is "Report". The record of a binding change points to the
   wrong place. Seen by reading the diff and the file.
2. Note, `.claude/skills/finish/SKILL.md:91` and `docs/workflow.md:66-70`: the pick is only wired into the finish skill
   (after a merge). The foreman's own path, and a line that starts with no merge before it, has no step; workflow.md
   states the rule but the foreman role row (`workflow.md:48`) and `services/foreman/` do not mention it. Also the
   session text "a ticket already in progress is not part of a pick" sits next to workflow.md's "in-review before
   in-progress" ordering, which the pm does not apply to the in-progress column; harmless but unstated in workflow.md.
3. Note, `docs/workflow.md:66`: the pm needs a record path and a clone, which `pm.md` names for feedback runs
   ("clone of the ticket's branch with main merged in", `stage: product-review`); step 8 asks for a clone of `main`
   and gives no record path or stage. A pm run before a pick may have nowhere to write its record.
