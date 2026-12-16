---
ticket: AP-27
stage: review
role: reviewer
result: merge
commit: ef8b3ede8ff359be8d7f552a12871a0c5e883bf5
model: claude-sonnet-5-5
tokens_out: total 25708
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The process change is two files and seven added lines, and matches proposals 1 to 3 of `retro.md`. Nothing loosens a gate.
No blocking finding. Two notes.

## What was done

Judged against the three proposals in `runs/AP-27/retro.md`, not a Definition of Done.

| Proposal | Where | Result |
|---|---|---|
| 1 tester evidence files first | `.claude/skills/finish/SKILL.md`, step 2 | Present (worded a little differently, same meaning). The tester runs alone first, then compliance and review start on the commit with its files. This adds an order and removes no check. |
| 2 `$!` after `setsid` | `.claude/agents/tester.md`, step 3 | Present as proposed. |
| 3 one row per case | `.claude/skills/finish/SKILL.md`, first paragraph | Present. Stricter than before. |

## Evidence

- `git diff base...HEAD -- . ':!runs'`: only the two files above, 7 insertions, 4 deletions. No secret, private path or personal data.
- Ran `setsid bash -c 'echo $$ > pid; exec sleep 30'` in a temp directory: the command form is valid shell and `exec` keeps the number written to the file.
- Checked `services/runner/README.md` lines 14-24: a test show with its own `LAB_NAME=agent-percent-lab-<suffix>` and a port other than 8018 is allowed from any checkout, so the new wording matches what the guard allows.
- Gate check: no gate is removed. The change to step 2 makes the tester run before compliance and review for a given kind of item. It also replaces the old "stop the service and start it again" advice with a test show of its own, which is narrower (never the live show).

## Findings

- Note, `.claude/skills/finish/SKILL.md` step 2: the text of proposal 1 was reworded and it also replaced the AP-36 sentence ("stopping the service and starting it again") with the test-show sentence. That second edit is not a listed proposal. It follows the plan decision and the README, and it tightens, so it does not hold the ticket.
- Note, same step: the heading still says "at the same time" and the new sentence is an exception to it. It reads clearly, but a later edit could join them in one sentence.
