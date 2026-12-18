---
ticket: AP-61
stage: review
role: reviewer
result: merge
commit: 6de1568ffd1c0775a10c483981940888da96bc9e
model: sonnet
tokens_in:
tokens_out: total 29445
started: 2026-12-18
ended: 2026-12-18
---

## Summary

The change files the maintainer's report as Bug AP-61, comments on AP-60, reranks and updates STATUS.md. No code. Merge, no blocking findings; one note.

## Definition-of-Done items (the review brief)

| Item | Proof |
|---|---|
| Bug has version, steps, expected, actual | `board/backlog/005-AP-61.md` Problem has all four, with dates, branch names and a command. Version names `main` at c6ce2f2 (see note). |
| Each DoD item checkable, covers the report, no design chosen | 7 items: reproduce on unmerged branches; 15-minute bound measured push to page; done-but-unmerged shows in review, closed PR or deleted branch falls back; only column from outside main (title-change check); unreadable source falls back and says it lags; export agrees with page; §5, read-only and AP-28 hold. Each names a check and, mostly, "seen to fail". The three ways are listed as options, none chosen. |
| Rank follows `docs/workflow.md` "Choosing the next ticket" and priorities | Obvious bug goes first. AP-61 is 005, behind AP-57, AP-46, AP-54 (in work) and AP-55 (blocked bug), before AP-58. Consistent with the record. |
| STATUS.md agrees | "Next" has AP-61 before AP-58 and its pre-plan stages as light work; `last_updated` is 2026-12-18. Order matches the board. |
| Board validates | `python3 tools/board.py validate`: "board is valid: 61 tickets", rc=0. Next free key AP-62. |

## Evidence

- Read the diff, ticket, AP-60 comment, session record and `01-pm.md`; the AP-60 comment leaves its DoD unchanged and the quoted item is present at line 35.
- Ran validate: passes. Listed `board/backlog`: ranks 001 to 038 contiguous, no duplicates; EPIC-07 exists.
- Checked the rename side effect (AP-46, AP-54, AP-55 rank shifts, no text change): matches the stat, 0-line renames.
- Tried to find a DoD item that fixes the design: none; item 7 only warns that a loosened gate needs an admin request, which fits RULES.md §4.
- Looked for private data: none in the diff.

## Findings

- **Note** `board/backlog/005-AP-61.md` Problem, "Version": c6ce2f2 is the commit that adds the session record on this branch, not a commit on `main` (`git merge-base --is-ancestor c6ce2f2 base` is false before merge). The DoD item "seen to fail on main at c6ce2f2" will have to be read as "main as of then". Not blocking: it is the same content as main for board and web code.
- **Note** the DoD item 4 and the export item rely on the plan; the ticket's "ui: yes" with a light-or-heavy build is left to the plan, as the record says.
