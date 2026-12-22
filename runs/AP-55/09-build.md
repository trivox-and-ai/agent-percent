---
ticket: AP-55
stage: build
role: developer
result: done
commit: 0a9e2202b05305f921fad765dd1d7189f20a3e9a
model: opus
tokens_in:
tokens_out: at least 145289; the second part was stopped by a pause and its count was not reported
started: 2026-12-21
ended: 2026-12-21
---

## Summary

The judge measures the way to the next goal with switch group 32 beside 3, 17 and 34. Without such a way it measures again with
every group opened, plus 50000; 99999 is left for no way at all. On the real level the three places past the red door, all
99999 before, now give 6024, 4547 and 3341. Group 32 is the only one that opens the way, as the plan expected, so nothing went
back to the decider.

Two agents built it. A pause stopped the second after its container runs had ended; the coordinator checked its last three text
edits against the output, merged `main` (0a9e220) and wrote this record from the saved output.

## What was done

- `services/runner/lab/lab.py`: `USED`, `CLOSED`, `NO_WAY` and `far`, as in the approved plan. The walker, the search, the
  agent, `show` and the deploy are not changed.
- `services/runner/ways.py`: `groups` and `check`, in a throwaway container.
- `services/runner/seen_to_fail_judge.py`: the broken versions. `services/runner/test_show.py`: the light cases.
- `services/runner/README.md`, `CHANGELOG.md`, `STATUS.md`.

## Evidence

**`ways.py groups`**, exit 0:

```text
groups of the level: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 32, 34, 35, 41]
from (654, -2928) to the yellow key with the blue and the red key:
  [3, 17, 34]: no way
  [3, 17, 34] and 1: no way
  [3, 17, 34] and 2: no way
  [3, 17, 34] and 4: no way
  [3, 17, 34] and 5: no way
  [3, 17, 34] and 6: no way
  [3, 17, 34] and 7: no way
  [3, 17, 34] and 8: no way
  [3, 17, 34] and 9: no way
  [3, 17, 34] and 10: no way
  [3, 17, 34] and 11: no way
  [3, 17, 34] and 12: no way
  [3, 17, 34] and 13: no way
  [3, 17, 34] and 14: no way
  [3, 17, 34] and 15: no way
  [3, 17, 34] and 16: no way
  [3, 17, 34] and 18: no way
  [3, 17, 34] and 19: no way
  [3, 17, 34] and 20: no way
  [3, 17, 34] and 32: 6024
  [3, 17, 34] and 35: no way
  [3, 17, 34] and 41: no way
start to blue, old USED: 3371
start to blue, USED [3, 17, 32, 34]: 3371
start to blue, every group: no way
blue to red, old USED: 5127
blue to red, USED [3, 17, 32, 34]: 5127
blue to red, every group: 5127
red to yellow, old USED: no way
red to yellow, USED [3, 17, 32, 34]: 6049
red to yellow, every group: 6049
yellow to exit, old USED: 722
yellow to exit, USED [3, 17, 32, 34]: 722
yellow to exit, every group: 722
(976, -2437) to red, old USED: no way
(976, -2437) to red, USED [3, 17, 32, 34]: no way
(976, -2437) to red, every group: 2939
```

The last three lines of it are condition 3's and are only recorded: from there to the red key no way exists with `USED`, so such an
attempt gets 52939. "start to blue, every group: no way" shows that opening every group can also cut a way; the README says so,
and `far` tries `USED` first.

**`ways.py check`**, exit 0, about 90 s:

```text
old lab: from (654, -2928) to the yellow key: 99999 (13.7 s)
old lab: from (944, -1648) to the yellow key: 99999 (0.1 s)
old lab: from (1104, -1200) to the yellow key: 99999 (0.2 s)
ok old lab: 99999, 99999, 99999 (99999 three times)
lab: from (654, -2928) to the yellow key: 6024 (15.2 s)
lab: from (944, -1648) to the yellow key: 4547 (0.1 s)
lab: from (1104, -1200) to the yellow key: 3341 (0.2 s)
ok lab: 6024, 4547, 3341 (below 50000 and shorter each time)
ok fall-back: 56024 (50000 to 99998, with the old USED; 29.4 s)
ok no way: 99999 (99999, to a goal off the map; 29.1 s)
peak memory: 61 MB
```

**Seconds of one judgement** (the walker's first use with these keys): with a way 15.2 s; with a way only through closed doors
29.4 s; with none 29.1 s. A later judgement with the same keys took 0.1 to 0.2 s. Peak memory 61 MB, below condition 2's 250 MB.

**Broken versions.** The container rows, `seen_to_fail_judge.py --container`:

| Row | Exit | The case that failed |
|---|---|---|
| W1, the lab of before AP-55 | 1 | 99999, 99999, 99999: not below 50000 |
| W2, group 32 taken out of `USED` | 1 | 56024, 54547, 53341: shorter each time, but not below 50000 |

The light rows, run again on 2026-12-21 before the merge of `main`: the unchanged copy passes, and 20 of 20 end in a failed
assertion of the named test.

| Row | Broken version | Test that failed |
|---|---|---|
| L1 | fall-back removed | `Lab.test_without_a_way_the_judge_measures_with_every_group_opened` |
| L2 | offset removed | `Lab.test_a_way_through_closed_doors_ranks_below_a_real_one` |
| L3 | comparison reversed | `Lab.test_the_attempt_with_the_shorter_way_is_better` |
| L4 | no way returns CLOSED | `Lab.test_no_way_at_all_is_99999` |
| L5 | cap of a real way removed | `Lab.test_the_longest_real_way_still_ranks_above_a_way_through_closed_doors` |
| L6 | cap of the fall-back removed | `Lab.test_the_longest_way_through_closed_doors_still_ranks_above_no_way` |
| L7 | fall-back measured first | `Lab.test_a_real_way_costs_one_walker` |
| L8 | walkers kept by keys only | `Lab.test_the_second_measure_uses_a_walker_with_every_group` |
| A1 | the stored best taken before the first flight | `Ideas.test_the_first_flight_of_a_start_is_compared_with_nothing` |
| A2 | the stored score sent | `Ideas.test_the_second_flight_is_compared_with_the_new_measure_of_the_best` |
| R1 | the README names the old USED | `Lab.test_the_readme_states_the_measure` |
| R2 | the README names another offset | `Lab.test_the_readme_states_the_measure` |
| R3 | the README names another number for no way | `Lab.test_the_readme_states_the_measure` |
| C1 | the container has a network | `Ways.test_the_container_has_no_network` |
| C2 | the lab mounted writable | `Ways.test_the_lab_is_the_only_mount_and_read_only` |
| C3 | the public lab's name | `Ways.test_the_container_has_a_name_of_its_own` |
| C4 | --rm dropped | `Ways.test_the_container_removes_itself` |
| C5 | one limit for both parts | `Ways.test_the_time_is_limited` |
| C6 | a limit or a crash passed on | `Ways.test_a_limit_or_a_crash_is_no_result` |
| C7 | the words of Docker printed | `Ways.test_a_missing_image_is_told_without_the_words_of_docker` |

**Tests.** The whole `test_show.py` before the merge of `main`: 248 tests, OK, 96 s. After it the classes `Lab`, `Ideas` and `Ways`:
33 tests, OK. CI runs the whole file on the pushed commit.

**A missing image** ends with "not run: the lab image is not there, or Docker does not answer" and exit 2, no path (condition 7).

**The public lab** had the same container id and start time before and after the container runs, and no `agent-percent-ways`
container was left.

## Decisions and open points

- R2, R3, C5, C6 and C7 are more broken versions than the plan names: the README's other two numbers, the two time limits of
  condition 2, and the exit codes and fixed words of conditions 5 and 7.
- **For the merge** (conditions 11 and 12): the disk command is run before `move done` and right before the merge. On 2026-12-21
  at 21:24 UTC about 4852 MB were free, below the 4934 MB it needs, so at that moment it says "wait".

## Workflow observations

- A pause that stops an agent loses its token count and its unwritten record. Saving the raw output first made this record possible.
