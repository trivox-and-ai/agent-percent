---
ticket: AP-45
stage: review
role: reviewer
result: merge
commit: d992598b24f28a7c8cbae8515f824154c93fb4c0
model: sonnet
tokens_out: total 33019
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Review of the pm's pick after AP-24 (documents and tickets only, no code). The pick follows "Choosing the next ticket",
the board validates (52 tickets), and STATUS.md agrees with the board. No blocking finding.

## What was done

Items checked (this change has no Definition of Done of its own; the items are the three the task names).

| Item | Proof |
|---|---|
| The pick follows `docs/workflow.md` "Choosing the next ticket" | AP-45 is an obvious bug and is rank 002, the top of the backlog (`board/backlog/`; in-review, in-progress and todo hold no ticket). Its `blocked_by: AP-24` is cleared because AP-24 is in `board/done/` (the board tool counts a done ticket as cleared). Rule order is kept: bug first, then product (AP-21; 3 finished against 15 of support, as AP-28's comment also says) before support. One heavy job: AP-21 waits for AP-28 B because both change `index.html`; AP-45 and AP-28 B run as light beside it, per `docs/decisions/2026-12-16-one-heavy-build-light-beside.md`. AP-46 follows AP-45 and AP-25 follows AP-21. A pm record exists, `runs/AP-45/07-pm.md`, as the workflow requires; AP-24 merged since the last pm run, so the run was needed. |
| Condition 9 of AP-45's plan decision is tripped, so the plan goes back to a decider | Condition 9 (`runs/AP-45/06-plan-decision.md` line 141) says: if AP-24 changed the scripts or tests, or reads the `outages` line by a pattern, bring the plan back. `infra/prod-server/deploy:1032` reads `downtime` output with `re.match(r"(\d+) seconds", line)`; `test_deploy.py:1249` asserts `seconds down in 1 outages`; `test_readme_commands.py` and the README changed. The pm's claim is true, and it did not resolve the point alone. |
| The board validates | `python3 tools/board.py validate` gives "board is valid: 52 tickets". `board/README.md` says next free key AP-53, which is right after AP-52. |
| STATUS.md agrees with the board | The order in "Next" (AP-45, AP-21, AP-25, AP-46, AP-52, then AP-47, AP-23) matches ranks 002, 003, 004, 007, then 036 for AP-52, and the pm record. `last_updated` is 2026-12-17. AP-52 is placed in the text after AP-46 though it is rank 036 on disk; the pm record and the ticket both say so openly. |
| AP-52 is a well-formed ticket | Story, P1, EPIC-02, five checkable items, a source and a reason; no personal data. |

## Evidence

- Read the ticket files and `git diff base...HEAD -- . ':!runs'`: STATUS.md, board/README.md, six ticket comments, new
  AP-52. No file outside `board/`, `STATUS.md` and `runs/AP-45/` changed (`git diff base HEAD --name-only` filtered).
- Ran `python3 tools/board.py validate`: valid, 52 tickets.
- Checked every `blocked_by` the pick relies on: AP-45 and AP-46 name AP-24 (done), AP-28 names AP-27 (done).
- Grepped `deploy` and `test_deploy.py` for the pattern the pm cites: both lines exist as described.
- Tried to find a stale surface: grep of AP-52 and AP-53 in STATUS.md and board/README.md; both consistent.
- Records 04 to 06 of AP-45 are earlier plan records; they are the plan, its compliance look and the decision, and the
  pick depends on them (condition 9). They are needed here.

## Decisions and open points

None blocking.

## Findings

- Note: `board/backlog/036-AP-52.md` sits at rank 036 while STATUS.md lists it fifth; the pm names this and leaves the
  rerank to the next pick. No action needed now.
- Note: AP-45's and AP-46's `blocked_by: AP-24` fields stay on the tickets though AP-24 is done. The board tool treats
  it as cleared, so this is only clutter.
- Note: the pm's reading that the CI job takes 9 of 12 minutes comes from the coordinator and was not run by me; the
  pm marks it as an observation and no item depends on it.

## Workflow observations

The pm's record is clear and its claims check against the repository.
