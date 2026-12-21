---
ticket: AP-55
stage: close
role: coordinator
result: done
commit: e5105873e98c33e1ed71921da3e455748935204c
model: opus
tokens_out:
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Closed. Compliance `clear` (10), review `merge` (11), test `pass` (12), all on 083b7a8. The retro's two points before the merge
were settled: the decider ruled that the design stands (13), and a second review with the heavy slot ran `ways.py groups` again on
e510587 with output equal line by line to the build's (14), so item 1 is proven by a checker. Only records changed between 083b7a8 and
e510587, so 10 to 12 still hold (13, condition 7).

## Evidence

The disk command of the plan (`06-plan.md`), with the larger of 825 MB and the build cache that `docker system df` shows (824.8 MB),
run on 2026-12-21 at 21:54 UTC, before `move done`; it reads the show's checkout and writes nothing there:

```text
room check: no hold
free 5163, image 912, cache 825, after 3425, critical 3197 MB: merge
```

The show's checkout was clean afterwards; the deploy's last result was `deployed`. The same command runs again right before the
merge command (condition 11); its output goes into the after-merge record.

## The retro's proposals

1. Settled by `13-plan-decision.md`. 2. Settled by `14-review.md`. 3. On the branch `agent/process-ap55-retro` after the merge.
4. Added to AP-57's Definition of Done on its branch.

## Decisions and open points

- The merge changes `services/runner/lab/`, so the deploy builds the lab image while the old show runs, then restarts the show once.
  No other heavy job starts until that deploy has ended (condition 11).
- After the merge, the planner of the next ticket that changes the lab looks for any `left` of 99999 in the live results (13).
