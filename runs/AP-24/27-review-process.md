---
ticket: AP-24
stage: review
role: reviewer
result: merge
commit: a5aace7110587dff9d41b000149ef0e0b065d99c
model: sonnet
tokens_out: total 33887
started: 2026-12-17
ended: 2026-12-17
---

## Summary

The process change for the AP-24 retro. Proposals 1, 3 and 4 are applied, 2 is held as a request. All of it tightens.
Two notes, none blocking.

## What was done

Compared `git diff base...HEAD` with the four proposal texts in `runs/AP-24/retro.md` (as they stood on `base` and now),
the finish skill, `reviewer.md`, RULES.md section 3 and 4, and the request template.

## Evidence

Definition of the change, item by item:
- Proposal 1 (plan check is one the tester can run): the SKILL.md sentence is word for word the retro's. Proven by diff.
- Proposal 2 (not applied): the retro Outcome says not applied, why, and names the request. The request exists and is
  linked from STATUS.md. Held back correctly: it would allow setting aside a tester `fail` before round 3, which
  loosens a gate (RULES.md section 4).
- Proposal 3 (every file read): the retro text is present, plus an added clause (see note 1).
- Proposal 4 (reviewer: a builder-only run is unproven and blocking): word for word the retro's; only wrapped over lines.
  Consistent with step 2 of the skill and RULES.md section 3 (no agent approves its own work).

Tried: grep for contradictions in the skill. The step 2 text on the third and sixth rounds still stands unchanged; the
test-show sentence ("tester may run one test show of its own") fits proposal 1. Nothing in docs/workflow.md or RULES.md
conflicts. Every applied change narrows what passes; none removes a check. STATUS.md `last_updated` is already
2026-12-17 and the open item is added. No private data in the diff.

## Findings

Blocking: none.

Notes:
1. `.claude/skills/finish/SKILL.md` line 22: the applied sentence ends "; for a guard's own policy file, missing means
   deny." This is not in proposal 3 as the retro quotes it, and the retro Outcome says plain "applied". Only the commit
   message 8fb10fb names it. It tightens and agrees with "allows what is known to be good, denies the rest", so it does
   not hold the ticket, but the retro Outcome of row 3 should say it was added.
2. `admin/requests/2026-12-17-unrunnable-check-to-the-decider.md`: the file leaves out the template's "Cost",
   "Cheapest alternative" and "Answer" sections (`docs/templates/human-request.md`; "If no" partly covers the second).
   It also states that compliance's first record "was lost before it was copied back"; I cannot check that claim.
   SKILL.md lines 19 to 23 are long single lines, which reads poorly but is not wrong.

Files changed that no item needs: none.
