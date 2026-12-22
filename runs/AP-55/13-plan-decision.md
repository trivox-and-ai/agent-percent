---
ticket: AP-55
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 7e36e130af980bfbf63c45ba096f58abcf42f6fc
model: opus
tokens_out: total 98438
started: 2026-12-21
ended: 2026-12-21
---

## Summary

An addendum to `08-plan-decision.md`, on two points of the retro.

1. **The design stands, without a change** to the code or the README, although opening every group cuts the way from the start to
   the blue key.
2. **A new reviewer runs `ways.py groups` once before the merge.** This replaces the last sentence of condition 9 in `08`,
   "`groups` is not run again", which was my mistake. Everything else in `08` stays in force.

**What the maintainer must do:** nothing.

## Ruling 1: the fall-back stands

**What came true.** `08` named as a reason to revisit: "The walker with every group opened raises an error or finds no way where
`USED` finds one." The build's output has "start to blue, USED [3, 17, 32, 34]: 3371" and "start to blue, every group: no way". The
build should have brought it back; it did not. It is the only such case in the output: on the other three legs of the route every
group gives the same length as `USED` (5127, 6049, 722), from (976,-2437) it finds a way that `USED` has not, and no line says FAIL,
so the walker raised no error.

**Why it does not matter there.** `far` asks the walker with every group only after `USED` has found no way from that place. From the
start `USED` finds 3371, so the cut way is never searched. Broken version L7, the fall-back measured first, fails its test, so that
order is held by a check.

**Where it can matter.** An attempt can end at a place from which `USED` finds no way, every group finds none either, and some other
set of groups would. It gets 99999. The output makes this most likely before the blue key, where the cut is seen.

- That is what the lab gave before this ticket to every place without a way, so no attempt is judged worse than before for want of
  a fall-back. It never ranks above a measured way with the same keys; it only ties with other attempts without one.
- It is not known to have happened. By `08`, 57 attempts held both keys and had 99999, and one more, idea 32, held the blue key. The
  first case is what group 32 mends; idea 32's place now gets 52939. No attempt without a key is among them.
- The plan named this risk ("can make a pit. Such a place would get 99999 though a way exists"), and `08` approved the plan.

**The ticket's words.** Item 2 says "Only an attempt with no way at all gets 99999", and item 6 says that 99999 means "no way even with
every group opened". I read item 2 by item 6: no way in either of the two measures. The design meets that. It does not promise that
no set of groups has a way.

**The README is right.** It says that 99999 means no way even with every group opened, that opening every group can also cut a way,
and names this leg. The reason it gives, that a group which is not a door is lowered, agrees with `Walker.__init__`; which group cuts
this leg was not measured, and the README does not claim it.

**Not chosen:** trying each group, or sets of groups, as a further fall-back. It would cost about 20 more searches for a judgement
that finds nothing, some of 15 s and more, for a case nobody has seen. Changing the walker so that it raises what the game raises
is a change of the model of the level, not of this measure.

## Ruling 2: item 1 needs a checker's run of `groups`

| Part of item 1 | Proven by a run that is not the builder's? |
|---|---|
| The script is committed; its output is in the record, numbers only | yes, by reading |
| 3, 17 and 34 alone give no way from the three places | yes: the tester's `ways.py check`, old lab, and W1, 99999 three times |
| 3, 17, 32 and 34 give one, and 32 is what makes the difference | yes: `check` gives 6024, 4547, 3341; W2, without 32, gives only fall-back measures |
| `USED` is `[3, 17, 32, 34]` | yes, by reading |
| **The script tries each group of the level, and 32 alone opens the way** | **no**: only the builder's `groups` |
| The other legs keep their way with the new `USED` | **no**: only the builder's `groups` |

So the value of `USED` is well supported, but the search that item 1 describes is not. `reviewer.md` step 2 says that a run only the
builder made does not prove an item. A condition of mine cannot loosen that gate (`RULES.md` §4). The run costs minutes, by the
script's own estimate about 10, and needs nothing that a checker lacks except the heavy slot. "Run once" in the item asks the build for
one run; it does not forbid a check.

`ways.py check`, W1 and W2 need no repeat: the tester ran them, so items 4 and 7 do not rest on the builder alone. The reviewer may
run `check` as well.

## Conditions

**The coordinator, before the reviewer starts**

1. Commit this record and `retro.md` first. Give a **new** `reviewer` a fresh clone of that commit, the heavy slot, the CI run on that
   commit and its conclusion, the record path `runs/AP-55/14-review.md`, and this record as something to read. No other heavy job and
   no deploy runs meanwhile.

**The new reviewer**

2. Run `python3 services/runner/ways.py groups` once, from the clone, detached, with its output and its exit code written to files
   beside the clone: it can outlast a command's limit of 10 minutes, and its own limit is an hour.
3. **Read the numbers, not only the exit code.** `groups` ends with 0 whatever the lengths are, unless a walker raises an error. The
   run proves item 1 when it exits 0 and its output equals the output in `09-build.md`, line by line. That includes: 32 is
   the only added group with a way (6024), and each leg of the route has a way with the new `USED`.
4. Note the id and start time of the public lab's container before and after; they are equal, or a deploy explains the change.
   Afterwards `docker ps --all --filter name=agent-percent-ways --quiet` prints nothing.
5. Write a full review record in the usual form, with the output of `groups` and its seconds. An exit code of 2 is "not run", not a
   result: item 1 is then unproven and the finding is blocking.

**The coordinator, afterwards**

6. Any difference in the output stops the merge and comes back to the decider. Item 1 keeps its tick only when the new review shows
   it proven; `move done` waits for that.
7. The compliance and test records stay valid as long as only records change. A change to anything else before the merge needs a new
   round of all three, as the `finish` skill says.
8. Conditions 11 and 12 of `08` stay as they are: the disk command before `move done` and again right before the merge, and `main`
   merged in with CI green.

## What would make me revisit

Whoever sees one of these brings it back; the coordinator compares the new review with the first line before the merge.

- The new run of `groups` differs from the build's.
- After the merge, an attempt gets a `left` of 99999. The planner of the next ticket that changes the lab reads the live results for
  this; with one, a finer fall-back is a ticket of its own.

## Evidence

- Read: the ticket; `06` (risks and open questions), `08`, `09`, `11`, `12` and `retro.md`; `Lab.far` and `Lab.judge`; `Walker`; `ways.py`;
  the diff of the README; `reviewer.md`; the `finish` skill; `check_records` in `tools/board.py`.
- No container was started and no way was searched on the real level: this stage does not hold the heavy slot. All lengths are
  quoted from `09` and `12`; the counts of live attempts are from `08`.
- `python3 tools/check_private.py files`: run after writing; its result is in the final message.

## Workflow observations

- A decider's condition that spares a checker a run must be checked against `reviewer.md` step 2. Mine was not.
