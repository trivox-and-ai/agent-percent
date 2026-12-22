---
ticket: AP-55
stage: plan-decision
role: decider
result: approved-with-conditions
commit: b8b93d19402612094dda983c0b2c8d63b7556557
model: opus
tokens_out: total 156173
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Approved, with twelve conditions. The design of the measure stands as written: `USED` with the missing group, one
fall-back with every group opened, offset 50000, two caps, 99999 for no way. No migration, and the merge does not wait
for AP-57. The conditions tighten the container script, what counts as "seen to fail", and the disk reading.

**What the maintainer must do:** nothing.

## The proposal

`runs/AP-55/06-plan.md`, as it is in the working tree; it differs from b8b93d1 only in its `tokens_out` line. I read it
with the ticket, `07-compliance-plan.md` (clear), AP-52's plan and decision on their branch, `docs/workflow.md`, the lab
(`lab.py`, `level.py`, `engine.py`, parts of `film.py`), the agent's `Agent` class, `show`, the deploy, the monitor's hold
and levels, and the classes `Lab` and `Ideas` of `test_show.py`.

`.claude/skills/finish/SKILL.md` was read, and the plan checked against its first paragraph: each Definition-of-Done item
has a check that the tester can run before the merge, none needs a deploy, the step that reads the show's checkout is
marked, and the pass rests on no unmeasured figure. One case the ticket names has no broken version (condition 4).

I started no container and searched no way on the real level.

## The claims, checked

| Claim | Found |
|---|---|
| The best is measured again at each start | true. `Agent.__init__` sets `best` to None, `run` takes only `route` from `best.json`, and `fly` sends `against` only when `best` is set. The lab calls an order without `against` better |
| A deploy keeps the state without harm | true. `results/` stays, `show start` stops the agent first, and the film's name and pins do not include `lab.py`, so the stored film is used. The live best is `[2, -99999]` at (654,-2928) |
| The order is keys, then real way, then fall-back, then none | true. `score` is `[keys, -(time or left)]`; the bands 0 to 49999, 50000 to 99998 and 99999 cannot meet |
| No reader of `left` or `score` breaks | true. The script search ranks by `worth()`, not `left`; the page's only `.left` is the seconds of a search; `results-check` does not read them |
| The agent does not give up during a second walk | true. In the phase `judging` only the beat counts |
| The deploy builds while the old show runs | true. `deploy()` calls `build()` before `switch_and_check()`, the first step that stops anything; a failed build returns before it. `show start` builds with the same labels and files, so it finds the layers |
| The 180 s were another case | true. AP-61's merge touched no `lab/` file, so the deploy built nothing beforehand |
| The disk command and its figures | run here: no hold; free 5190, image 912, after 3453, critical 3197 MB. Both critical levels match the monitor's own rule |
| 57 ideas hold both keys, all at 99999 | true, ideas 40 to 119; the largest other `left` is 5813 |
| 32 is the group; the lengths and the times | not checkable without a container; `ways.py` proves them |

**The light broken versions.** I put the plan's `far` into a scratch copy and ran L1, L2 and L4 to L8 against a stand-in
walker. The sound version passes every case, and each broken one fails the case named for it. L3, A1 and A2 follow from
the code: the reversed comparison calls 3341 after 6024 not better, and A1 puts `against` into the first order.

**What the disk figure counts twice.** Docker reports 824.7 of the 824.8 MB of build cache as shared with the image. The
estimate therefore counts nearly the whole cache twice, and also the layers of the base image that both lab images
share. The free space after a full build is likelier near 4280 MB than 3453. With today's cache the build adds
almost nothing. The error is on the safe side.

### What the plan has wrong

1. **"In a clone `allows-build` always allows"** is not true. The monitor writes its hold marker in two places, and one is
   its state folder, which every checkout of this user shares. A clone sees a real hold. The command stays as it is.
2. **`timeout 1200` does not fit `groups`.** The plan expects about 10 minutes and says that times may double. That is the
   limit itself (condition 2).
3. **"Memory under 100 MB"** is doubtful for `groups`. A walker keeps every cell it looked at, about 30 MB for 100000 cells
   by my estimate, and `groups` builds more than twenty (condition 2).
4. **The history has one more case.** Idea 32 held only the blue key and also has 99999, at (976,-2437). The fault is not
   limited to attempts with both keys (condition 3).

## Answers to the open questions

1. **Offset 50000 with two caps? Yes.** The ticket demands that a fall-back never beats a real way. Without the caps that
   rests on a longest way that nobody measured. The price, a tie at 49999 units or more, is eight times the longest known way.
2. **Does the merge wait for AP-57? No.** The build comes before the page stops, and the disk reading guards the room.
   Whichever of the two merges second merges `main` first.
3. **Tell the model what 50000 or more means? Not here.** It is no worse than today's 99999, and AP-52 rewrites the prompt.
4. **What if `groups` finds something else? Stop and come back to the decider,** as recommended. That holds for any result
   but 32 alone, and for a leg that has a way with the old `USED` and none with the new. A changed length is only recorded.
5. **May the estimate count a full image and a full cache? Yes.** If it says "wait", the merge waits. Only a new decision
   may replace it by a measured figure, and that figure must still show the room the ticket asks for.

## Conditions

**For the builder** (the tester checks those marked T)

1. **The design stays as written.** `far` tries `USED` first and every group second, with `CLOSED = 50000`, `NO_WAY = 99999`
   and both caps. The walker, the search, the agent, `show` and the deploy are not changed. **(T: the file list)**
2. **Time and memory of `ways.py`.** `groups` gets a limit of 3600 s and drops each walker after its use; `check` keeps
   1200 s. A run that meets its limit or runs out of memory ends with an exit code other than 0 and is no result. The build
   record gives the peak memory of `check`. Above 250 MB it comes back to the decider, because the live lab has 1 GB.
3. **`groups` also prints** the way from (976,-2437) to the red key with the blue key: old `USED`, new `USED`, every group. It is
   recorded only.
4. **One more broken version, C4:** `--rm` dropped from the container's command line. The test also asserts that the container's
   name begins with `agent-percent-ways-`. **(T)**
5. **A broken version counts only when it fails for its own reason.** For the light rows the named test must end in a failed
   assertion, not in an error such as a failed import. For W1 and W2 the script must see exit 1 and the line of the case
   that failed: 99999 three times, or a length of 50000 or more. A missing image (exit 2), a limit or a crash is "not
   run". **(T)**
6. **Case L5 compares** a `USED` way of 60000 with a fall-back of 3341. With a fall-back above 10000 the broken version would
   pass. **(T)**
7. **Output holds numbers only.** Compliance's four notes bind the build. An error from Docker, Git or the walker is told in
   fixed words, without a path or a traceback. **(T: with an image name that does not exist)**
8. **The build record** has the output of `groups` and `check`, the seconds of a judgement with a way and of one with none, and a
   table of the broken versions with the test that failed for each.

**For the tester**

9. With the heavy slot: `ways.py check`, W1 and W2, each in its own clone. Without it: the light tests and their broken
   versions. `groups` is not run again.
10. Before and after the container runs, note the id and start time of the public lab's container. They are equal, or a
    deploy in `deploys.json` explains the change. Afterwards
    `docker ps --all --filter name=agent-percent-ways --quiet` prints nothing, and `git status --short` in the clone shows
    only the tester's own record.

**For the merge** (the coordinator)

11. The disk command runs on the day of the merge, before `move done`, with its output in a record, and again right before the merge
    command. In place of 825 it uses the larger of 825 and the build cache that `docker system df` shows then. "wait", or any room check but
    "no hold", stops the merge both times. No other heavy job runs from the merge until its deploy has ended.
12. The branch has `main` merged in, with CI green on that commit. If AP-57 landed first, its changes in `test_show.py` and the
    runner's README are kept.

## Options considered

- **Send back:** not needed. The faults are in limits and wording, not in the measure, and the conditions are exact.
- **An offset without caps:** smaller, but it rests on an unproven longest way.
- **99999 with no fall-back, only 32 added:** smaller still, but the ticket asks for the fall-back, and the next missing
  group would build the same wall again.
- **Wait for AP-57:** it would protect later restarts, not this one, and hold back a P1 bug.

## What would make me revisit

- `groups` finds anything but 32 alone, or a leg loses its way.
- The walker with every group opened raises an error or finds no way where `USED` finds one.
- The disk reading says "wait" on two days in a row.

## Evidence

- The plan's disk command, run as written: the figures in the table above. The show's checkout was clean afterwards.
- `docker system df` and `docker buildx du --verbose`: 824.8 MB of cache, 824.7 MB of it shared.
- The live results, read only: 119 ideas, the stored best, and restarts with the page away for 5, 7, 7 and 180 s.
- `git diff --stat c5001ea HEAD -- services/runner`: no file under `lab/` changed.
- `python3 tools/check_private.py files`: run after writing; its result is in the final message.

## Workflow observations

- The ticket names the deploy's room check, but `main` has no command for it, so the plan had to load the deploy as a
  module. AP-57 brings `deploy room`.
