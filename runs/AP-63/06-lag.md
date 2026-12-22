---
ticket: AP-63
stage: deploy
role: tester
result: done
commit: bdceaebe1b33e2c32535f059c4cd123a52a8a33f
model: sonnet
tokens_out: total 29660
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Measuring run of condition 1 of `04-plan-decision.md`. AP-63's own push to in review showed in the Lab row 325 s
after the commit time, against the ticket's limit of 900 s. `board-lag` exited 0. No heavy slot was held and no outside call was made.

## What was done

- Pushed-at time taken from the commit: `git log -1 --format=%cI bdceaebe1b33e2c32535f059c4cd123a52a8a33f` gave
  `2026-12-22T12:54:23Z`. The commit is made before the push, so the true lag is at most the measured one.
- Started detached: `python3 -B <clone>/infra/prod-server/board-lag AP-63 in-review 2026-12-22T12:54:23Z`, output to `lag.out`, exit code to `lag.exit`.
- The first poll line appeared; the coordinator was told, and it pushed the branch afterwards.
- Waited until `lag.exit` existed, then ran `board-lag --look AP-63 in-review` once.

## Evidence

Commit: `bdceaebe1b33e2c32535f059c4cd123a52a8a33f`, committer time `2026-12-22T12:54:23Z`.

Whole output of the run (`lag.out`):

```
timer: active, enabled
page: head 87d590fbca2c9d1f80005dbbbb8e802bb0ecfd80
+21 s: other, source branches, columns 12 s old
+51 s: other, source branches, columns 42 s old
+81 s: other, source branches, columns 73 s old
+112 s: other, source branches, columns 103 s old
+142 s: other, source branches, columns 133 s old
+173 s: other, source branches, columns 164 s old
+203 s: other, source branches, columns 194 s old
+234 s: other, source branches, columns 225 s old
+264 s: other, source branches, columns 255 s old
+294 s: other, source branches, columns 286 s old
+325 s: in review, source branches, columns 6 s old
shown AP-63 in review after 325 s
```

Exit code (`lag.exit`): `0`.

`board-lag --look AP-63 in-review`, run once after the exit, exit 0:

```
timer: active, enabled
page: head 87d590fbca2c9d1f80005dbbbb8e802bb0ecfd80
look: in review, source branches, columns 28 s old
shown AP-63 in review
```

Reading: timer active and enabled, source `branches`, no `cannot render`, 11 polls about 30 s apart, last line at +325 s (limit 900 s), exit code matches the last line.

## Decisions and open points

- Result of the measurement for item 2: 325 s, within 15 minutes. The step-2 tester judges this record (condition 7) and
  checks the measured commit against the checked commit for the instrument paths (condition 2).
- The run began before CI on the pushed commit, as ruled; this is an observation, not a check of the commit.
- Lag is counted from the commit time, so it includes the time between the commit and the push (up to the first poll line).

## Workflow observations

- The run needed about 5.5 minutes of waiting; the `columns` file age (up to 286 s) shows the timer's state refreshed only at the end, which is the timer's rhythm, not a fault of the check.
