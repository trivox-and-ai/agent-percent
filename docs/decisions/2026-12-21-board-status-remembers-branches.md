---
title: The board status job reads 30 pull requests at a time and remembers each branch's
status: decided
owner: the decider
last_updated: 2026-12-21
---

# The board status job reads 30 pull requests at a time and remembers each branch's

**Decided by:** the decider on AP-69's plan (`runs/AP-69/04-plan-decision.md`, rulings 1 to 5 and conditions 1 to 6). Built
in AP-69. It adds to `2026-12-18-board-columns-from-pushed-branches.md`, which stays decided: the rule for a shown column,
90 minutes, 7 days and at most 36 calls an hour do not change.

**The problem:** the job asked for 100 closed pull requests in one answer and refused an answer above 1,000,000 bytes. The
repository grew past that, so every run failed. A smaller page alone would bring another fault: the branches of merged
tickets stay on the public repository, and those whose pull request is no longer on the page would take the run's one
question every time, while a new branch stayed in the backlog.

## Decided

1. **Page and limit.** Each list is asked for 30 entries, the latest updated first. An answer may have 1 MiB for each of
   them, 31,457,280 bytes: a description of 65,536 characters is at most 786,432 bytes in JSON, and the title and what GitHub
   repeats for each pull request are about 17,000 more. The number 65,536 is the one that GitHub's own refusal names, taken
   from others' reports and not measured. A larger answer is refused with the word `large`. The answer is read piece by
   piece, so that a slow one ends with the run's deadline.
2. **The memory.** The job keeps `known.json` in its state folder: for each branch `open`, `closed` or `none`, the merge
   time, and when this was last known to be true. Branch names are public already; the file is in no checkout, not in Git and
   not on the page. At most the 1,000 newest branches, at most 256 KB.
3. **The one rule for it.** What was known at a time still holds when nothing of the branch on either list was updated
   since, and each full list reaches back beyond that time. Opening, closing, merging and reopening all update a pull request,
   so it would be on a list. The time is taken 5 minutes early for clocks that differ; one from the future is dropped.
   The lists themselves always come first, and the 90 minutes and 7 days are worked out anew in every run.
4. **The one question a run** goes first to a branch whose head commit no pull request has (`refs/pull/<n>/head`, which
   `git ls-remote` gives with no call), then to the newest head commit, then by name. The references set the order only,
   never an answer: a fork's pull request can have the same commit. A branch not settled counts as nothing, as before.

## What it does not hold

- **The first run or a lost memory** takes one run for each old branch, new branches first. Meanwhile an old branch shows
  `main`'s column, which is its right one.
- **A third new branch pushed at once**, with no pull request yet, can pass the 15 minutes from a push to the page.
- **Outsiders who keep both lists turning over** faster than a run make the memory worthless while they do: the same first
  branch can then take the question every time, and the others show `main`'s column. It never costs more than 36 calls an
  hour and never gives a wrong column.

**Revisit when:** GitHub's list is seen not to change `updated_at` on an opening, closing, merge or reopening (rule 3 falls
with it); `unreadable (large)` or `(limit)` shows on the live job; or three or more ticket branches are pushed at once as a
habit.
