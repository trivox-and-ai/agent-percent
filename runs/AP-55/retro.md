---
ticket: AP-55
stage: retro
role: supervisor
result: done
commit: 7e36e130af980bfbf63c45ba096f58abcf42f6fc
model: sonnet
tokens_out: total 91868
started: 2026-12-21
ended: 2026-12-21
---

## Summary

A small, well-proven fix in one round of checks, for at least 671081 recorded tokens, 59 % of them plan, its compliance and decision.
Two process steps were missed, and both should be settled before the merge: a result the decider had named as a reason to revisit was
not taken back to it, and the review said `merge` although Definition-of-Done item 1 rests on a run only the builder made.

| Stage | Assessment |
|---|---|
| Product review and board checks (`01` to `05`) | The first board review caught a cited record that did not exist; the second round cleared it. Shared with AP-52 and AP-54, so not counted above. |
| Plan (`06`, 213579) | Sound and complete: who reads the number, why no migration is needed, a broken version per case. The largest cost, for one changed function. It foresaw that opening every group can cut a way. |
| Compliance at the plan (`07`, 28556) | `clear`; its four notes were checked one by one in the second look. |
| Plan decision (`08`, 156173) | Earned its cost: it ran the light broken versions on a scratch copy, found that case L5 could pass wrongly, and corrected the time limit of `groups`. Condition 9 ("`groups` is not run again") left item 1 with no run by a checker, against `reviewer.md` step 2. |
| Build (`09`, at least 145289) | Thorough: 22 broken versions, each with its failing test, and the raw output survived a pause. It says "nothing went back to the decider", but its own output meets a line of the decision's "What would make me revisit". |
| Compliance (`10`, 34069) | `clear`; quotes the CI run. |
| Review (`11`, 41132) | `merge`. One broken version of its own, the light tests, the disk reading. It ran without the heavy slot, left items 1, 4 and 7 to the tester, and gave its verdict before those runs were proven. |
| Test (`12`, 52283) | `pass`. Repeated the container check and all 22 broken versions, and tried a missing image, a wrong folder and a crashing lab. "20 cases run" counts too many: row 17 is "not run", and rows 18 to 20 point to other rows. |

**What the review caught that the build should have:** nothing.
**What it missed:** the decision's revisit line (proposal 1) and its own rule on builder-only runs (proposal 2).

**Rules ignored:** `finish` step 2 says that after a build with container runs "the reviewer starts only after the test record is in
and holds the slot then". The review record says "no heavy slot" and "the tester must run it". The rule is clear, so it needs no new
words, only to be followed.

Recurring from earlier retros:
- **The review passes over something the records left open** (AP-68, proposal 1): again, in another place. Proposal 3.
- **CI before the checks** (missed in AP-66): held; run 50902883066 is on the checked commit.
- **The plan checked against the `finish` skill** (AP-61, proposal 2): held in the plan and in the decision.
- **The decider's conditions named by the tester** (AP-53): held.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | Before the merge: the `decider` rules, in a short addendum record in `runs/AP-55/`, on the line "start to blue, every group: no way". The question: does the fall-back stand as built, although opening every group can cut a way that `USED` has? No code change is proposed. | `08`, "What would make me revisit": "The walker with every group opened raises an error or finds no way where `USED` finds one." `09`: "start to blue, USED [3, 17, 32, 34]: 3371", then "start to blue, every group: no way"; its Summary: "nothing went back to the decider". `11` and `12` do not mention it. In favour of keeping it: `far` tries `USED` first, and the README states the effect. | fix | done: `13-plan-decision.md`. The design stands, with no change to the code or the README. |
| 2 | Before the merge, after 1: a new `reviewer`, holding the heavy slot, runs `python3 services/runner/ways.py groups` and `ways.py check` on the checked commit and writes a new review record. Item 1 stays ticked only if `groups` again gives 32 alone. The addendum of proposal 1 lifts the "not run again" of condition 9 for this run. | `11`, item 1: "The container run is the builder's only; it needs repeating by the tester". `12`: "Not run: `ways.py groups` (condition 9 says it is not run again)". `reviewer.md` step 2: a run "that only the builder made, and that you could not repeat, does not prove an item: the item is unproven and the finding is blocking." `check` and W2 were repeated and support 32, but not the claim that it is the only group. The script gives about 10 minutes for `groups` and 3 for `check`. | fix | accepted: `13-plan-decision.md` lifts the sentence of condition 9 and sets the conditions; a new reviewer with the heavy slot repeats `groups` and writes `14-review.md`. The ticket is closed only when item 1 is proven there. |
| 3 | `.claude/agents/reviewer.md`, step 1, after "your record answers each point left to the reviewer." add: "Read "What would make me revisit" in the latest `*plan-decision.md`: a line of it that came true without a later ruling of the decider is blocking." On a process branch after this merge. | Proposal 1: the build, the review and the test all passed over it. No agent file or skill sends anyone to that section; `tester.md` step 1 names only the conditions. | fix | accepted: applied on the branch `agent/process-ap55-retro` after this merge, with its own checks. |
| 4 | AP-57, a new Definition-of-Done item: "`deploy room` also prints the free space expected after a full lab build that keeps the previous image and fills the build cache again, and says whether it is above the critical level; the record says why the room `held()` asks for may be smaller than that build needs, or `held()` asks for it." | The estimate is a 17-line script pasted from the plan. The planner, decider, reviewer and tester each ran it, and the coordinator has to run it twice more. AP-57's branch has `deploy room`, without this estimate. The two gates also differ: `held()` allows a build from about 4368 MB free (AP-57's Problem), this ticket's estimate from 4934 MB (`06`). At 4852 MB (`09`) the deploy would build and the merge must wait. AP-52 changes the lab next and meets the same question. | ticket (AP-57) | done: added to the Definition of Done of AP-57, on its branch. |

## What was done

Read the ticket; the records `06` to `12` in full and the summaries of `01` to `05`; `git log base..HEAD`; the diff of the lab, the
README, `STATUS.md` and `CHANGELOG.md`; `ways.py`; `RULES.md`; the `finish` skill; `reviewer.md`, `tester.md` and
`compliance.md`; the heavy-slot decision; AP-56, AP-57 and `deploy room` on AP-57's branch; the retros of AP-61, AP-66 and AP-68.

## Evidence

- Tokens: 213579 + 28556 + 156173 + 145289 + 34069 + 41132 + 52283 = 671081. The build's figure is a lower bound.
- `gh run view 50902883066`: success, on 083b7a8; the job `deploy` took 4 min 58 s, the job `board` 2 min 41 s.
- `test_show.py Lab Ideas Ways`, run here: 33 tests, OK.
- No container was started: the retro does not hold the heavy slot. Whether `groups` gives the same result again is open.
- That the reviewer started before the test record was in is read from its text; the records hold no times.

## Decisions and open points

- Item 8 is open by design: the disk command runs before `move done` and again right before the merge (conditions 11 and 12).
- At the close, `STATUS.md` lines 35 and 46 still say that AP-55's checks come next.
- Weighed and not proposed: a rule for a pause that loses a token count (one case, and the output survived), and a note on the
  folder the test module runs from (the reviewer found it at once).
- No deletion is proposed: nothing in these records shows a rule that cost more than it gave.

## Workflow observations

- A decision's "What would make me revisit" is only useful when somebody compares the build's output with it.
