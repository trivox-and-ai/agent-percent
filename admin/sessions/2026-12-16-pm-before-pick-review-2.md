---
ticket: none (admin session 2026-12-16-pm-before-pick)
stage: review
role: reviewer
result: merge
commit: 0b3b562bb218db5fc35190aba7fb0cf7b9e2fe60
model: claude-sonnet-5-5
tokens_out: total 25610
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Merge. The files agree with the maintainer's words, the earlier blocking finding (wrong step number) is fixed, and the
change loosens no gate. Three notes.

## What was done

Read `git diff base...HEAD` and grepped `docs/`, `.claude/`, `STATUS.md`, `board/README.md`, `CLAUDE.md`, `services/`
for how the next ticket is chosen.

## Evidence

- Words: "When picking up new ticket PM agent should consider using (re-)prioritization mechanism". RULES.md section 3,
  workflow.md "Choosing the next ticket", pm.md description and finish step 8 all say the pm re-prioritises before each
  pick and names the ticket. The session record now names step 8, which matches `SKILL.md:91`.
- Loosening: "consider using" asks for a step, not a gate. The change adds a step; no guard, rule or gate is removed or
  weakened. The skip when nothing changed is a fair reading: the rank is then what the pm itself set, and "consider" does
  not demand a repeat run on an identical board. It is also a narrowing of "every pick" only in the cost sense, and it
  answers the compliance note on token cost. Not a loosening.
- Contradiction grep: `CLAUDE.md:33` and `services/foreman/README.md:5` say the foreman "picks the next ticket"
  (compatible, the foreman takes what the pm names). `STATUS.md:38` (AP-29) is a separate open item. Nothing else
  describes the choice.

## Findings

1. Note, `.claude/rules/RULES.md:34` and `.claude/skills/finish/SKILL.md:91`: both say "before every new ticket" with no
   skip clause; only `docs/workflow.md:68-70` and the session record carry "not run again when nothing changed". An agent
   reading only the always-on rule will run the pm every time (safe, costs tokens). Add the clause in the next edit.
2. Note, `.claude/skills/finish/SKILL.md:91`: the pick is wired only into the finish skill. A foreman start with no
   preceding merge has no step; `services/foreman/README.md` is not updated. Wire it when the foreman is built.
3. Note, `docs/workflow.md:68`: "nothing changed" is not defined against a reference (since which run, read from where),
   so it is a judgement. A pointer to the last `NN-pm.md` record's commit would make it checkable.

## Blocking findings

None.
