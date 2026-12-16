---
ticket: AP-41
stage: compliance
role: compliance
result: clear
commit: eb169fd270bdcef445455745d5cd7b83c630179d
model: 
tokens_out: total 22773
started: 
ended: 
---

## Summary

Clear. Five rule, skill and agent files changed (16 lines added, 9 removed); nothing private is added, and no licence or money is touched.
No change loosens a rule, guard or gate: the CV exception shrinks (phone removed) and the other edits add conditions.

## What was done

Read `git diff base...HEAD` in full. Ran `python3 tools/check_private.py commits base..HEAD`: exit 0, but it warns that the private list is missing or empty on this clone, so names, streets and the like were NOT checked by the tool. I read every added line for personal data by eye instead: none.

| File | Change | Direction |
|---|---|---|
| `.claude/rules/RULES.md` | CV exception drops the phone, points to the new decision | tightens |
| `CLAUDE.md` | same: email only, no phone, new decision file | tightens |
| `.claude/skills/finish/SKILL.md` | plan must name a pre-merge check per DoD item; deploy-only items go to a follow-up ticket; branch starts from `main`, no merging of other unmerged branches into a ticket branch | tightens |
| `.claude/agents/reviewer.md` | a written procedure counts as proven only when run in order against stubs | tightens |
| `.claude/agents/pm.md` | `board.py` called by path of the agent's own clone, with the reason | wording fix, no gate affected |

## Evidence

- The decision file `docs/decisions/2026-12-15-cv-no-phone-no-images.md` exists in the tree and says: no phone number, email stays an image, LinkedIn and GitHub links allowed. It supersedes in part `2026-12-15-cv-contact-details.md`. The RULES and CLAUDE.md wording matches it.
- Added text contains no secret, address, phone number or name; the `<your clone>` placeholder is generic.
- The pm.md change tells agents to write to their own clone, not the shared tree: no new place where data goes.

## Decisions and open points

Notes, not blocks (what the diff leaves out was there before and is not made worse):
1. `STATUS.md` line 37 and `services/web/README.md` line 5 still describe the earlier decision (email and phone as images). Rule 7 asks that a decision be propagated. These now disagree with RULES.md and could lead a builder of the CV screen (AP-33, AP-27) to draw a phone number. Fix them in this pull request or in a small follow-up before the CV screen is built; the CV screen tickets already cite both decisions.
2. `CLAUDE.md` wording "email address as an image, never the phone number" is a little loose on LinkedIn and GitHub links; the decision allows them, and the paragraph's first sentence already does. No change needed.
3. The private-list file is missing on this clone, so the tool's name scan did not run. The maintainer should run `tools/check_private.py install` here; it is not a cause for a block, since the diff adds no names by my reading.

## Workflow observations

The scan tool warns but exits 0 when the private list is empty; a compliance run can look clear with half the check off. Worth a retro line.
