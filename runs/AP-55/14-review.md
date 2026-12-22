---
ticket: AP-55
stage: review
role: reviewer
result: merge
commit: e5105873e98c33e1ed71921da3e455748935204c
model: sonnet
tokens_in:
tokens_out: total 40475
started: 2026-12-21
ended: 2026-12-21
---

## Summary

A second review, as `13-plan-decision.md` conditions 2 to 5 ask. I ran `ways.py groups` once in a throwaway container: exit 0, 389 s,
and its 39 lines equal the 39 lines in `09-build.md` exactly (diff empty). Item 1 is now proven by a run that is not the builder's.
Since the first review (083b7a8) only records changed. No blocking finding. Item 8 (the room check on the day of the merge) is
open by design and belongs to the coordinator right before the merge.

## What was done

Read the ticket, `13-plan-decision.md`, the build and test records, and the diff of `base...HEAD` outside `runs/`. Ran `groups`
from this clone, detached, output and exit code in files beside the clone. Held the heavy slot; one container only.

## Evidence

CI run 50906001589 is green on this commit (success), as named by the caller.

- `python3 services/runner/ways.py groups`: exit 0, 389 s. Output compared line by line with the block in `09-build.md`: identical.
  It shows 32 as the only added group with a way (6024); the other 21 added groups give "no way"; start to blue 3371, blue to red
  5127, red to yellow 6049, yellow to exit 722 with the new `USED`; from the place before the red key no way with `USED`, 2939 with
  every group (so 52939).
- The public lab container: same id and same start time (2026-12-21 16:00:14 UTC) before and after.
  `docker ps --all --filter name=agent-percent-ways --quiet` printed nothing afterwards. `git status --short` in the clone: clean.
- Nothing built, pulled, pruned or removed.

Definition of Done:

1. Group script and `USED = [3, 17, 32, 34]`: script committed; my run reproduces the build's output exactly, 32 alone opens the
   way, every leg has a way. Proven.
2. Fall-back and caps: read `Lab.far` in `lab.py` and the README; light tests per the first review (`11-review.md`) and the test
   record (`12-test.md`, 20 of 20 broken versions fail). Diff since then touches only records. Proven.
3. Light check with its three cases, each seen to fail: L1, L2, L3 in `12-test.md` (tester's own run). Proven.
4. Walker check in a container: the tester ran `ways.py check` (99999 three times old, 6024, 4547, 3341 new; W1 and W2 fail).
   Not re-run by me; the tester's run is a checker's run on the same code. Proven.
5. First flight carries no `against`: A1 and A2, tester's run. Proven.
6. README states the measure: read the diff (`USED`, `CLOSED = 50000`, `NO_WAY = 99999`, the cut way from the start to the blue
   key); R1 to R3 fail on a changed number. Proven.
7. Judging time: 15.2 s with a way, 29.4 s with a way only through closed doors, 29.1 s with none (build); the tester repeated
   it with 12.9 to 14.9 s, 34.2 to 41.8 s and 37.8 s. Runs differ by less than a factor of two to three of the same measure
   only through the first-use cost of the walker; later judgements 0.1 to 0.2 s. Recorded.
8. Room check on the day of the merge: not yet provable; the box is unticked in the ticket. The tester's reading was "merge" with
   5167 MB free (3429 MB after a build against a critical 3197 MB); the build's at 21:24 said "wait". The coordinator reads it
   again right before the merge, and `move done` waits for it (conditions 8 and 11 of `08`).

Open points for the reviewer: the build's two (extra broken versions R2, R3, C5 to C7; the merge-day disk command) are accepted as
in `11-review.md`; they add checks and loosen no gate. `13-plan-decision.md` ruling 1 (the fall-back leaves "no way from the
start to blue with every group" as is): I read `Walker` use in `far` and it stands as the decider says, `USED` is tried first.

Changed files outside `runs/`: `lab.py`, `ways.py`, `seen_to_fail_judge.py`, `test_show.py`, the runner README, CHANGELOG,
STATUS and the ticket move. Each is needed by an item; none without a use.

## Findings

- note, `STATUS.md` line 46: it says AP-55's checks come next; stale after the close. Update at close.
- note, ticket item 8: the disk figure moves by hundreds of MB; if the reading says "wait" on the day, the merge waits.
- note, `13-plan-decision.md` ruling 1: a place with no way under `USED` and none with every group gets 99999 although some other
  set of groups might give one. Named and accepted by the decider; not seen live.

No blocking finding.
