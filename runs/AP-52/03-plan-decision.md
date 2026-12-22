---
ticket: AP-52
stage: plan-decision
role: decider
result: approved-with-conditions
commit: c5001ea8b874641dd8ba7480c76ae5dcfce3727c
model: opus
tokens_out: total 100716
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Approved, with fourteen conditions, and with a split: **part A (the measure) leaves this ticket.** It becomes a Bug of its
own, filed by the `pm` (the Definition of Done is below), built and merged first. AP-52's build covers parts B, C and
D, the readers and the page, and is planned against A's merge.

The plan's diagnosis holds against the code. `Lab.judge` (`lab/lab.py` lines 113-128) measures the way to the next goal
with `USED = [3, 17, 34]` (line 26) and returns 99999 when there is no way. The score is
`[len(reached), -(attempt.time or left)]` (line 179). So once both keys are held, every attempt scores `[2, -99999]`,
and no attempt can be better until one takes the yellow key. The wall is in large part a flat measure. A is the cheapest
way out: no tokens, a constant and a fall-back. Each `show think 15` run on the flat measure costs about 525k tokens
(the plan's figures). That is the reason to ship A alone and first.

B, C and D stay. A wall of the agent's own making will come again after A, and the change of search is the part a
viewer watches. Several conditions tighten the plan where the code contradicts it:

- the lab's search is not deterministic: `search.py` uses an unseeded `random.Random()`
- a route that only ran out of orders is not a repeat when it is made longer
- the live usage guard is still asked during a stand-in replay
- the walker check starts a container, so it is heavy under the 2026-12-16 decision, not "medium"

## What was done

I read `CLAUDE.md`, `RULES.md`, `docs/workflow.md`, `docs/token-budget.md`, the opening of the finish skill, the
2026-12-16 decision on heavy and light work, the ticket, `01-plan.md` and `02-compliance-plan.md`. On the plan's commit
I read these ranges:

- `lab/lab.py`: `USED`, `judge`, `try_route`, `look`
- `lab/level.py`: the walker and `way`
- `lab/search.py`, whole
- `lab/pilot.py`: the stop texts, lines 144-188
- `agent/agent.py`: `usage_left`, `think`, `shown`, `lines`, `Agent.__init__`/`recover`, `fly`, `invent`, `attempt`,
  `run` and `main`
- `show`: its header and `think`, and `guard`'s header
- in `test_show.py`, the class list and the `Page` harness

I ran nothing heavy and started no container.

## Claims checked by reading

| Plan claim | Code | Verdict |
|---|---|---|
| Every attempt holding both keys scores 99999 when there is no way | `judge`: `left if left is not None else 99999`; walker built with `USED` only | holds |
| "Better" cannot happen with two keys while `left` is flat | `score = [len(reached), -(time or left)]`, `better = score > against` | holds |
| Only group 32 opens the way; ways of 6024/4547/3341 units | needs the lab image (a walker over the WAD) | **not checkable by reading**: the Bug's build repeats the per-group script in a throwaway container and records the output |
| The best is re-measured at every start, so `best.json` needs no change | `run()` flies `start` while `self.best is None`, so the order has no `against` and the result becomes the best | holds |
| A folder crashes `lines()`, and a pipe blocks it | `path.exists()` then `read_text()` | holds |
| `best.json` given as a folder is not caught | `run()` catches `FileNotFoundError, ValueError, KeyError, TypeError`, not `IsADirectoryError` | holds |
| "The lab is deterministic for a route" | `engine.py` says so for one flight, but `search()` uses unseeded `random.Random()` and records the route it found | **holds only for `search_seconds` 0**: conditions 5 and 9 |
| A route with the same orders up to the stop stops there again | holds for "died at order N" and "order N not done" (`pilot.py` 144-146); a route that ran out of orders ("plan ended") or "the level was not left" goes on when it is made longer | **partly**: condition 6 |
| A stand-in `claude` first on `PATH` gives 0 tokens | `think()` calls `claude` by name; `usage_left()` still runs the real `usage_guard.py` | holds for tokens, but the replay can be stopped by the real guard: condition 10 |
| A test show may run from any clone | `show`: results are `$here/results`; `guard` allows another `LAB_NAME` and port | holds |
| Story texts go through `shown()`, and the page writes them only through `textContent` | `shown()` allows digits and commas; `take()` exists | holds for the design |
| The walker check 2e is "medium (CPU, no model)" | it starts a container | **heavy** under the 2026-12-16 decision ("anything that starts a container"): condition 12 |

## Answers to the plan's questions

**1. Part A in this ticket or a Bug of its own? A Bug of its own, merged first.**

- It is a fault with a version, steps, an expected result and an actual one: a ticket type of its own (`CLAUDE.md`).
- It is small and almost all light. Its one heavy step is minutes of CPU in a throwaway container, and it fits the
  heavy slot after AP-21 well before AP-52's build is ready.
- It alone may end the wall on the live page. Every run on the flat measure costs about 525k tokens and teaches nothing.
- It changes the ground that B is measured on. After A, the live agent's history still carries `better: false` from
  the flat measure. The stuck rule reads that field, so B's first live act will be a `far` re-fly that the new measure
  judges better. That is the intended behaviour, but AP-52's tests should run against the measure that will be live.
- Keeping it inside AP-52 holds the fix back behind the heavy replay, the page work and a review of a much larger diff.

The extra cost is one more finish cycle of light agents, which is less than one wasted run of 15. AP-52 keeps its five
DoD items. Its replay (DoD 5) is built on top of A.

**The Bug the `pm` files** (type Bug, P1, epic EPIC-02):

- *Version:* `main` at c5001ea, `services/runner/lab/lab.py`.
- *Steps:* hold the blue and the red key, die anywhere past the red door.
- *Expected:* `left` is the length of a way to the yellow key, so an attempt that got nearer is better.
- *Actual:* `left` is 99999 for every such attempt (ideas 40 to 119), so none can be better.

Its Definition of Done:

- [ ] The judge measures the way to the next goal with the switch groups the way needs. The group that was missing is
      found by a script that tries each group of the level, run once in a throwaway lab container (`--rm`,
      `--network none`, the clone's `lab/` mounted read-only, never the public lab container). The script is committed,
      and its output (group numbers and lengths, no paths) is in the build record. `USED` is that result (expected
      `[3, 17, 32, 34]`).
- [ ] When there is still no way with `USED`, the judge measures with every group of the level opened. Such a
      fall-back measure ranks below every measure with `USED` at the same number of keys (for example a fixed offset
      above any real way, stated in the README), so a way through doors that were not opened never beats a real way.
      Only an attempt with no way at all gets 99999. `left` stays a number and `score` keeps its shape.
- [ ] A light check with a stand-in walker shows three cases: no way with `USED` and a way with all groups gives that
      way's length plus the offset, not 99999; a fall-back measure ranks below a measure with `USED`; and of two
      attempts at 6024 and 3341 units the second is better. Each case is seen to fail on its own broken version:
      the fall-back removed, the offset removed, and the comparison reversed.
- [ ] A walker check in a throwaway lab container shows that the old code finds no way from (654,-2928), (944,-1648)
      and (1104,-1200) with the blue and red keys, and that the new code finds ways to the yellow key whose lengths
      decrease in that order. It is run by one committed command that the tester can run in its own clone.
- [ ] A light check shows that the agent's first flight at a start carries no `against`, so the best is re-measured
      under the new judge and `best.json` needs no migration.
- [ ] `services/runner/README.md` states the measure: `USED`, the fall-back and its offset, and that 99999 means no way
      even with every group opened.
- [ ] Judging time is measured in the container for one attempt with a way and one with none, and is in the record.

**2. Is a replay with a stand-in model enough proof for DoD 5? Yes, under conditions 8 to 11.**

DoD 5 tests the agent's search, and in this plan the search is code: the mode, the step-back, the re-flies and the
refusals. A stand-in model makes the replay repeatable. That makes it possible to see it fail on a broken version,
which `RULES.md` §3 requires and a real-model run cannot give. A real-model run of 15 ideas costs about 525k tokens and
proves the model, not the code. It is not wanted in the pass.

The replay proves the item only if the stand-in cannot leave the wall by itself, and only if the record says honestly
what produced the new best or the new place: a re-measured earlier attempt, a step-back, a way around, or a new idea.
With A merged first, a `far` re-fly of an earlier attempt will probably give the new best at the first idea. That counts
for the item ("a new best attempt"), but the record must say it was a re-measure.

The first live run after the deploy shows whether the model's own ideas leave the next wall. The background agent pays
for it anyway, and the retro reads it (condition 14).

**3. The numbers.** I accept the stuck rule's numbers: 10 ideas, 5 stops within 256 units. 10 sits above the 7 seen in
normal progress. I also accept 3 ideas per mode, up to 3 re-flies and steps back of 10 orders, as choices. Every number
is a named constant written in the README and read by check 1d (condition 3). The retro moves them with evidence from
live runs after A. Note that 10 was measured on history scored by the flat measure. Under the new measure, ideas that
are better will come more often, so the rule will hold less often. That is the right direction.

**4. The fixture.** Compliance allowed it under five conditions. They bind the build (condition 13). One point I add:
the `result` text of an idea is made by the agent from the lab's `end` (fixed words and coordinates). It is not the
output of `shown()`. It may be copied because it is made by code from fixed words and numbers, and it is already on the
public page. `check_private.py` still runs on it.

**5. Is the pm's ticket comment enough as a product review? No.** `RULES.md` §3 says "Every stage ends with a run record
in `runs/<KEY>/`. No record, no next stage", and stage 2 belongs to the `pm` (`docs/workflow.md`). The `pm` writes
`runs/AP-52/04-pm.md` before the build. The same record files the Bug, sets the order (the Bug before AP-52's build) and
says that AP-52's build is planned against the Bug's merge (condition 1). It is light and cheap.

## Conditions

For the `pm`, before the build:

1. Write `runs/AP-52/04-pm.md` (product review). File the Bug above with its DoD word for word, as a ticket of its own.
   Rank it so that it takes the heavy slot before AP-52's build. Note in AP-52 that part A has moved to that Bug.

For the build of AP-52 (after the Bug's merge, with `main` merged in):

2. Part A is out of AP-52's diff. `lab.py`'s `judge`, `USED` and the fall-back are not changed here. If the Bug's merge
   changes the measure differently from what is written above, the planner writes a plan addendum before building.
3. Every number of the rule and of the rotation is a named constant, written with its value in
   `services/runner/README.md`: `STUCK_IDEAS`, `WALL_IDEAS`, `WALL_RADIUS`, the ideas per mode, the re-flies in `far`,
   the step-back depth, and the size cap of the `STUCK` block. Check 1d reads all of them, not three.
4. A `far` re-fly that is judged better becomes the best in `best.json`, as an idea's better attempt does today, and is
   recorded. Either it is an idea record (number, `end`, the number of the re-flown idea, tokens 0) or a story event
   that names the re-flown idea. The page and the next start then see it. Check 2b asserts that `best.json` was
   written. Broken version: the file is not written.
5. The refusal of repeats (DoD 3) uses only stops of the kind "died at order N" and "order N not done". "Plan ended",
   "the level was not left" and "finished" never refuse a route. One row of the test table per kind, each with its
   broken version: a longer route after a "plan ended" stop is refused, and the check fails.
6. A route whose answer asks for `search_seconds > 0` counts as a repeat only when an earlier idea with the same prefix
   up to the same stop also searched for at least as many seconds. Otherwise it is flown, because the search is random
   and may get through. One row in the test table, with its broken version: the search is ignored in the comparison.
7. Check 4c is kept. In addition, the `STUCK` block alone is tested against its own cap of 600 characters, with a
   history that has many wall ideas. The broken version (the cap removed) fails it.

For the replay (DoD 5):

8. The stand-in model must be unable to leave the wall by itself. Its answers are fixed and committed, and each answer
   is the change of a recorded idea from the fixture that died at the wall: same `base`, same `replace_from`/`replace_to`
   and orders, `search_seconds` 0. When the code sets `replace_from` (`back`), the stand-in's orders are taken as
   given. The stand-in never reads the map.
9. The replay is run with search off (every answer `search_seconds` 0), so that it repeats exactly. The record shows
   two runs of the replay that give the same result.
10. The replay record states the usage guard's answer. The guard is not bypassed or loosened for the test (`RULES.md`
    §4). If the guard stops the replay, the result is "not run", never "passed", and the tester waits for the window.
11. The record of the replay names what gave the result: a re-measured earlier attempt (and which idea), a step-back, a
    way around, or a new stand-in idea, and whether it is a new best or a new place of death. The replay is seen to
    fail on the broken version "rotation off, measure of the Bug kept". The plan's broken version ("old measure and
    rotation off") is no longer the right one, because A is merged first.

Process and test:

12. The heavy checks are named heavy in the build and test records: the replay, and any container run (the walker
    check now belongs to the Bug). They run only when the caller says the heavy slot is free (2026-12-16 decision). The
    light checks run beside other work.
13. Compliance's five fixture conditions (`02-compliance-plan.md`) bind the build and are checked at the change look.
    The fixture is made by a committed script that selects fields and reads the other checkout read-only. Only the
    listed fields are copied, plus `best.json`.
14. The retro reads the first live run of 15 after AP-52's deploy and records three things: whether the rule held,
    which modes ran, and the run's tokens from the `rest` event against the 500k to 549k measured before. This is not
    part of the pass.

**Conditions for the tester** (each runnable in the tester's own clone, committed and named in the build record):

- **8, 9, 10, 11:** run the replay with `LAB_NAME=agent-percent-lab-<suffix>`, a port other than 8018, and the clone's
  own `results/` seeded by the committed script. It is one committed command and needs the heavy slot. The tester
  applies its broken version with a committed script (AP-45 retro), sees it fail, and restores the code.
- **4, 5, 6, 7:** run the light checks and their broken versions in `test_show.py`.
- **3:** check 1d. The tester also records that `node` was present, so that the `Page` class ran and was not skipped:
  a skipped page check counts as not run.
- The Bug's walker check is the Bug's tester's, not this one's.
