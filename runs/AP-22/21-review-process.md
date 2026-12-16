---
ticket: AP-22
stage: review
role: reviewer
result: merge
commit: a12993fbb07fce8f80ba46e2323e91ec7c46806e
model:
tokens_out: total 25747
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Process change carrying out the AP-22 retro, proposals 1-4 as fix and 5 as a request. Reviewed against the retro, not a Definition of Done.
Wording of 1-4 matches the retro; nothing is loosened; the request is faithful and neutral. No blocking finding.

## What was done

Read `runs/AP-22/retro.md`, `git diff base...HEAD -- . ':!runs'`, `docs/templates/human-request.md`, `docs/workflow.md` line 82 and `RULES.md` section 3.

## Evidence

| Proposal | File | Result |
|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md` | Text word for word as written. Placed at the end of the paragraph's third sentence, not right after "needs a reason." (see note 1). Tightens. |
| 2 | `.claude/agents/pm.md` | Text word for word, after the named sentence. `docs/workflow.md` line 82 exists and says what is cited. Tightens. |
| 3 | `.claude/agents/tester.md` | Text word for word, after the named sentence, before "Do not soften...". Tightens. |
| 4 | `.claude/agents/reviewer.md` | Text word for word at the end of step 2. Tightens. |
| 5 | `admin/requests/2026-12-16-test-intent-stage.md` | Template fields all present, `status: open`, `kind: rule-loosening`, `blocks:` empty (no ticket blocked), Answer empty. Both options stated as in the retro, `docs/workflow.md` untouched (stage 5 still in the table). RULES quote "Nobody skips a stage silently" is exact. |

Tried: grep of `stage: test-intent` is not needed to judge the diff; checked that only 5 files changed outside `runs/` and that none is a rule, guard or hook (only agent and skill wording plus one request). No secrets, private paths or personal data in the diff. `runs/AP-22/` is untracked and not in the diff. Every changed file is needed by a proposal.

## Decisions and open points

Findings (no blocking):

- Note 1, `.claude/skills/finish/SKILL.md` lines 16-18: the retro named the place "after 'a list of what is bad is never complete and needs a reason.'", which ends the paragraph before. The text sits after the following two sentences, in the same paragraph. The sense is the same; no effect.
- Note 2, `admin/requests/2026-12-16-test-intent-stage.md`, Cost: "roughly 20 000 to 40 000 tokens" is not in the retro; it is the author's estimate, unmarked. Harmless.
- Note 3, same file, Cheapest alternative: "each run records that it was skipped and why" is an interim rule the retro did not propose. It is a tightening, but the request does more than restate proposal 5. Also "enforcing it is a tightening the supervisor could apply alone" differs from the retro, which says adding a required stage is the admin dialogue's. Neither misleads the decision.
- Note 4, `.claude/agents/pm.md` line 27 is over 120 characters; style only.

## Workflow observations

None.
