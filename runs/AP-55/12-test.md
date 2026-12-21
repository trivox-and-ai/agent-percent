---
ticket: AP-55
stage: test
role: tester
result: pass
commit: 083b7a8ec3dbb7c1b36f2ff3542f5be1cfc641f8
model: sonnet
tokens_in:
tokens_out: total 52283
started: 2026-12-21
ended: 2026-12-21
---

## Summary

All eight Definition-of-Done items hold on this commit. 20 cases run, 0 failed. The container check finds 99999 three times with the old lab and 6024, 4547, 3341 with the new one; every one of the 22 broken versions (20 light, 2 container) fails for its own reason.
CI run 50902883066 is green on this commit (named by the caller; not re-queried). The heavy slot was held (caller's word) and used for one throwaway container at a time.

## What was done

Cases written from the ticket's Definition of Done and the conditions marked for the tester in `08-plan-decision.md` (1, 4, 5, 6, 7, 9, 10), then run in a clone of the commit. No state folder outside the clone was used. Nothing was built, pulled, pruned or removed; the public lab container was only read.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | DoD 4, condition 9: `ways.py check` in a throwaway container (`--rm`, no network, lab mounted read-only), own clone | old lab 99999 three times; new lab 6024 > 4547 > 3341 (all below 50000); fall-back 50000 to 99998; no way 99999; exit 0 | exit 0. Old lab 99999, 99999, 99999. New lab 6024, 4547, 3341. Fall-back 56024. No way 99999. Peak memory 61 MB (below the 250 MB of condition 2) |
| 2 | DoD 7: seconds of one judgement | numbers in the record | with a way 14.9 s first use, 0.1 to 0.2 s later; fall-back only 34.2 s; no way 37.8 s (the first run of case 1; the second run in case 3 gave 12.9 to 14.1 s for a way and 41.8 s for the fall-back) |
| 3 | DoD 3, condition 5 (W1, W2): `seen_to_fail_judge.py --container` | W1 and W2 each exit 1 with the failing line of the case | W1 (lab of before AP-55): exit 1, `FAIL lab: 99999, 99999, 99999`. W2 (group 32 out of `USED`): exit 1, `FAIL lab: 56024, 54547, 53341` (shorter, but not below 50000). 2 of 2 fail for their own reason |
| 4 | DoD 3, conditions 4, 5, 6: `seen_to_fail_judge.py` light rows | unchanged copy passes; each broken version ends in a failed assertion, not an error | unchanged copy passes; 20 of 20 fail with an AssertionError of the named test: L1 to L8, A1, A2, R1 to R3, C1 to C7 (C4 `--rm` dropped is among them; L5 compares a `USED` way against the fall-back of 53341: "60000 not less than 53341") |
| 5 | Light tests of the classes `Lab`, `Ideas`, `Ways` | all pass | 33 tests, OK |
| 6 | DoD 5: the first flight of a start carries no `against` (A1, A2 above) | A1 fails when the stored best is taken before the first flight; A2 fails when the stored score is sent | both fail with their own assertion (`'against' unexpectedly found`; `[2, -99999] != [2, -6024]`), so `best.json` needs no migration |
| 7 | DoD 6: README states `USED`, the fall-back, the offset, 99999 | R1 to R3 fail when the README is altered | read the README diff: it names `USED = [3, 17, 32, 34]`, `CLOSED = 50000`, `NO_WAY = 99999`, the caps and that 99999 means no way with every group opened; R1, R2, R3 fail on a changed number |
| 8 | DoD 1 and condition 1, the file list (`git diff base...HEAD --name-only`) | only `lab.py` in the lab; walker, search, agent, `show`, deploy unchanged | changed: `lab/lab.py`, `ways.py`, `seen_to_fail_judge.py`, `test_show.py`, README, CHANGELOG, STATUS, the ticket file and run records. No walker, search, agent, show or deploy file. `USED` is `[3, 17, 32, 34]`. The committed `groups` output in `09-build.md` has group 32 as the only added group giving a way (6024) |
| 9 | Condition 7: image name that does not exist (`--image` with a missing name) | fixed words, exit 2, no Docker text | "not run: the lab image is not there, or Docker does not answer", exit 2 |
| 10 | Wrong input: missing lab folder; folder with a colon in its name; unknown part; Docker address that does not answer | exit 2 with fixed words, or a usage error; no traceback | missing folder and colon folder: "not run: the folder given holds no lab, or has a colon in its name", exit 2. Unknown part: argparse usage error. Docker address that does not answer: image-not-there words, exit 2 |
| 11 | Damaged input: a lab folder whose `lab.py` ends the process with a text holding a path-like word | no quoting of the text, not a result (not 0 or 1) | old lab part ran, then "the measurement stopped with an error", "not run to its end: the container or the measurement failed", exit 2. Nothing of the planted text was printed |
| 12 | Same command twice (case 1 run again inside case 3) | same results | same 99999s and same ordering; times differed by a second or two, figures equal |
| 13 | Condition 10: the public lab's container id and start time before and after all container runs | equal | before and after: same id (starts 52c92ecf1275) and same start time (16:00:14 UTC, 2026-12-21) |
| 14 | Condition 10: leftover containers | `docker ps --all --filter name=agent-percent-ways --quiet` prints nothing | printed nothing, after cases 1, 3, 11 and at the end |
| 15 | Condition 10: `git status --short` in the clone | only the tester's own record | empty before the record was written |
| 16 | DoD 8 and condition 11, the plan's disk command, run once, read only (it loads the show's copy of the deploy script) | one room check and an estimate above the critical level | "room check: no hold"; free 5167, image 912, cache 825, after 3429, critical 3197 MB: "merge". The show's checkout stayed clean. The build record had 4852 MB free at 21:24 UTC, which said "wait" at that moment; the coordinator must run it again on the day of the merge and right before it (condition 11) |
| 17 | Condition 11, 12 (for the coordinator) | not mine to run | not run: the merge-day disk reading and the merge of `main` belong to the coordinator |
| 18 | Judge cases from DoD 2 and 3 | no way with `USED` gives the way plus 50000; a fall-back ranks below a `USED` measure; 6024 vs 3341 the second is better | covered by case 4 (L1, L2, L3, L5, L6) and by case 1's fall-back line (56024) |
| 19 | Very large input | a length beyond the caps still ranks apart | L5 (60000 capped to 49999) and L6 (110000 capped to 99998) fail when their cap is removed |
| 20 | Condition 4 and the container's own limits | the command line holds `--rm`, a name beginning with `agent-percent-ways-`, no network, read-only mount, time limit | C1 to C5 fail when each is broken |

CI: run 50902883066 is green on this commit, as the caller states.

## Decisions and open points

- Items that need a deploy (the disk after the first lab rebuild) are not in this ticket any more (they moved to AP-56).
- Condition 8 of DoD (the room check on the day of the merge) is for the coordinator: my reading says "merge" with 5167 MB free; the build record's reading at 21:24 said "wait". The figure moves by hundreds of MB, so it has to be read again right before the merge.
- Not run: `ways.py groups` (condition 9 says it is not run again).

## Workflow observations

- The container check takes about 90 s, mostly the 30 to 40 s of the fall-back and no-way searches; the whole cases took under 10 minutes with other work beside them.
