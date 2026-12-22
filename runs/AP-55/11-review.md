---
ticket: AP-55
stage: review
role: reviewer
result: merge
commit: 083b7a8ec3dbb7c1b36f2ff3542f5be1cfc641f8
model: sonnet
tokens_out: total 41132
started: 2026-12-21
ended: 2026-12-21
---

## Summary

The judge change is small and correct as read: `USED` gains group 32, a fall-back measures with every group opened plus 50000, and 99999 is left for no way. The light checks pass and fail on a broken copy as claimed. The container checks (items 1, 4, 7) were made only by the builder; I may not start a container, so they are for the tester, by the committed commands named below. No blocking finding.

## What was done

Read the ticket, the diff of `base...HEAD` outside `runs/`, and the build record. Ran the light classes myself, broke the code once, and ran the disk reading.

## Evidence

CI run 50902883066 is green on this commit (as given in the task).

Definition of Done:

1. Group script found group 32, `USED = [3, 17, 32, 34]`, script committed (`services/runner/ways.py groups`), output in the build record: committed and recorded. The container run is the builder's only; it needs repeating by the tester with `python3 services/runner/ways.py groups` (up to an hour). Not repeated by me (no heavy slot).
2. Fall-back and caps: read in `lab.py` `far`; README states offset 50000, caps and 99999. Proven by reading and by the light tests (33 tests in `Lab`, `Ideas`, `Ways`, run by me from `services/runner`: OK).
3. Light check, three cases, each seen to fail: I removed the offset by hand in `far` (every group, offset 0); 3 tests of `Lab` failed. The builder's table lists 20 broken versions; I repeated one, not all 20. `seen_to_fail_judge.py` (light rows) is the command a checker runs.
4. Walker check in a container, one committed command: `python3 services/runner/ways.py check`. Builder's run: 99999 three times on the old lab; 6024, 4547, 3341 on the new. Not repeated by me; the tester must run it.
5. First flight carries no `against`: tests A1 and A2 exist in `Ideas` and passed in my run.
6. README states the measure: read, and a test (R1 to R3) holds its numbers.
7. Judging time in the container: 15.2 s with a way, 29.4 s with a fall-back, 29.1 s with none, peak 61 MB; builder's run, repeated in the tester's `ways.py check`.
8. Disk before the merge: the plan's command run by me (reads the show's checkout, writes nothing): room check "no hold"; free 5166, image 912, cache 825, after 3429, critical 3197 MB: merge. The builder's reading earlier the same day said "wait" (about 4852 MB free), so this moves by hundreds of MB. It must be run again right before the merge, with the larger of 825 and the build cache then shown; that is the coordinator's step (decision, conditions 11 and 12).

What I tried to break:
- Offset removed in `far`: caught by the tests (3 failures); file restored with `git checkout`, tree clean.
- Ran the tests from the repository root with the dotted name: import error, so they run from `services/runner`; CI runs the whole file.
- Read `ways.py` for leaks: the container has no network, a read-only lab mount, `--rm`, a fixed name, limits; it prints numbers and fixed words only. No path or private value found in the diff.

## Decisions and open points

The build record leaves two points to the reviewer: more broken versions than planned (R2, R3, C5 to C7). They add checks and loosen nothing; accepted. The merge-day disk command is the open point above.

Changed files needed by the items: `lab.py`, `ways.py`, `seen_to_fail_judge.py`, `test_show.py`, the runner README, CHANGELOG, STATUS and the ticket move. None without a use.

Findings:
- note, `runs/AP-55/09-build.md`: the container evidence (items 1, 4, 7) rests on the builder's run; the tester must repeat `ways.py groups` and `ways.py check` and the container rows of `seen_to_fail_judge.py --container`.
- note, `STATUS.md` line 46: says AP-55's checks come next; fine until the close, then it is stale. Update at close.
- note, the disk estimate is 232 MB above the critical level now; if it reads "wait" on the day, the merge waits (ticket item 8).

## Workflow observations

The test module cannot be run by its dotted path from the root; the working directory matters.
