---
title: May a heavy run at an earlier commit count for a later one when the files it uses are unchanged?
status: open
kind: rule-loosening
raised_by: the supervisor (`runs/AP-77/retro.md`, proposal 4)
blocks:
created: 2026-12-23
answered:
---

## What is needed

Say yes or no: may `.claude/skills/finish/SKILL.md` step 2, after "Tick the Definition-of-Done items that both records
show as proven, and no others.", add

> A heavy run recorded at an earlier commit of the branch counts for a later one when `git diff <earlier>..<later>`,
> outside `runs/` and `board/`, changes no file the run reads or runs. The test record quotes that diff, and the
> reviewer checks it.

Options:

1. **Yes, as written.** A heavy run (the live deploy suite, a test show, a browser run) carries over when the diff
   since its commit, outside `runs/` and `board/`, touches no file it uses; the tester quotes the diff and the reviewer
   checks it.
2. **Yes, narrower.** The same, but only when the diff outside `runs/` and `board/` touches documents alone (no code,
   unit, script or test file at all), so nobody has to judge which files a run uses.
3. **No.** Each check counts only for the code it saw. A later commit that a Definition-of-Done item rests on a heavy
   run for gets its own heavy run.

**Recommendation: option 2.** It removes the case that cost AP-77 a judgement call (two README lines after the heavy
run) without asking anyone to decide which code a run exercises, which is where a mistake would hide. Option 1 can
follow once option 2 has been used without a wrong carry-over.

Until this is answered, step 4's "each of the three counts only for the code it saw" stands: a heavy run counts only for
the commit it ran on.

## Why

It lets a check count for code it did not see, so it loosens step 4 of the finish skill, and loosening a gate is the
maintainer's to decide (`RULES.md` §4).

Evidence from AP-77:

- The live deploy suite (H1) ran once, at `61b9b98`, in the heavy slot, for about 13 minutes on this 2-core server
  beside the live show (`runs/AP-77/09-test.md`, "Heavy slot").
- The round 2 tester did not repeat it: "The result relies on an earlier run for H1 ... If a test record must hold its
  own live run, this one does not." It quoted the diff: "`61b9b98..HEAD` outside `board/`, `runs/`: two lines of
  `infra/prod-server/README.md`" (`runs/AP-77/12-test.md`, Decisions 1 and case P4).
- The round 2 reviewer decided the carry-over on its own from the same diff: "A heavy run carries over to a later commit
  here because every file it exercises is unchanged" (`runs/AP-77/13-review.md`, Decisions), and checked record 09's
  timing against the test units' journal.
- Two agents had to judge this without a rule. The alternative was a second 13-minute live run for two README lines.

## Cost

No money. One answer. A yes saves a heavy run (about 13 minutes of a 2-core server beside the live show) whenever a
round changes only files the run does not use.

## Cheapest alternative

If the answer is no, the coordinator gives the tester the heavy slot again in every round where an item rests on a heavy
run, and a record that leans on an earlier run does not count for that item.

## Answer

