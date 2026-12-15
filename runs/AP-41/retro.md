---
ticket: AP-41
stage: retro
role: supervisor
result: done
commit:
model: claude-opus-5-5
tokens_out: total 55569
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The change is careful and well proven in the end, but it took three rounds and about 892000 tokens. Two rounds were
spent on faults that stages before them could have found. The plan wrote down that three Definition-of-Done items
needed this ticket merged first ("Requires AP-18 and this ticket merged to `main`"), and the decider approved it anyway.
Round 1 then failed on exactly that, and the pm had to split the ticket. In round 2 the review accepted the cutover in
the README because it was written there; the test ran it with stubs and it failed. The ticket branch was also cut from
an unmerged docs branch and merged with it. That put about 28 unrelated files, one of them `RULES.md`, in front of
every compliance look and review.

| Stage | Assessment |
|---|---|
| Plan (74241) | Thorough: what the guard allows, refuses and does not stop, and how each check is seen to fail. It wrote that items 1, 3 and 5 could be proven only after the merge, and did not draw the conclusion. |
| Compliance at the plan (22262) | `clear`, proportionate. |
| Plan decision (63782) | Found a real gap by reading `show`: `stop` and `forget` from a development checkout. It accepted a test-show rule written as "a port other than 8018", which is a deny-list, and a plan that could not be proven before the merge. |
| Build (261416, three rounds in one record) | Good records of each round: the kind of fault, why it was possible, the other members tried, and seen-to-fail. In round 1 it noted the blind spot of the cutover ("which unit stops the running process") but did not test it. Its `systemctl` stub only logged. |
| Round 1: compliance, review, test (32416, 37619, 47161) | Compliance `clear`, review `change`, test `fail`. Both checks were right. The review found the `08018` bypass, and both found the items that only the cutover could prove. |
| pm (49204) | It split items 1, 3 and 5 word for word to AP-42 without weakening anything. It also wrote a ticket into the main development tree by running the board tool from the wrong directory; it saw this and restored the tree. |
| Round 2: compliance, review, test (35285, 32873, 76962) | The review said `merge`, taking DoD item 3 as "Present; running it is AP-42's". The test's simulator found that the cutover's step 3 left the old lab running and that the rollback was refused by the new guard. |
| Round 3: compliance, review, test (33926, 48601, 75951) | Agreed. The test ran the failed cases first, as instructed, and about 120 more. |

Recurring from earlier retros: unrelated work on the ticket branch was raised in AP-13, AP-15, AP-17 and AP-18. AP-17
proposal 4 put "Every commit on the branch holds only this ticket's work" into the finish skill. That rule was kept
commit by commit, but the branch was started from `agent/board-lab-screens` and merged with it (`273cea2`), so the pull
request carries 14 commits of other work. AP-18 proposal 2 (an unrun item is `fail`) produced the round-1 fail here, as
intended. The cause sits earlier, in the plan.

The hook friction that the tests note (07, 11 and 14: commands that name git setting or home variables are refused, so
scripts are written with the file tool) costs one step and is called harmless. Relaxing it would loosen a guard, so
nothing is proposed.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, first paragraph, after "a list of what is bad is never complete and needs a reason.", add: "The plan names, for each Definition-of-Done item, the check that proves it before the merge. An item that only a deploy or a run on the server after the merge can prove is moved word for word to a follow-up ticket before the build, and the plan is not approved while it holds such an item." | `01-plan.md`, Cutover: "Requires AP-18 and this ticket merged to `main`". Its DoD items 1, 3 and 5 are checked in that cutover. `03-plan-decision.md` approved it. `06-review.md` finding 2 and `07-test.md` then failed on those items. `08-pm.md` split them to AP-42 and observed: "split them then instead of after review". This is the same kind as AP-18, where two items could not be run on the shared server and stayed unticked. It cost a round: 117196 tokens of checks plus 49204 for the pm. | fix | fixed in 21ebca8 on the board branch (agent/board-lab-screens), which reaches main by its own pull request, as proposal 3 asks |
| 2 | `.claude/agents/reviewer.md`, step 2, after "name the run it needs.", add: "A written procedure (a cutover, a deploy, a rollback) is proven only when it has been run in order: against stubs that do what the real commands do, from each state the system can be in on the day. A procedure that is present but has not been run is unproven." | `10-review.md`, DoD item 3: "the README has a cutover section with commands, proofs and rollback. Present; running it is AP-42's." The review said `merge`. `11-test.md`, FAIL-1 and FAIL-2: on the same commit, step 3 left the old lab writing while the results were copied, and the rollback was refused by the new guard. `04-build.md`, round 3: "`systemctl` was a stub that only logged, so no `ExecStop` or `ExecStart` of the old unit ever ran". | fix | fixed in 21ebca8 on the board branch (agent/board-lab-screens), which reaches main by its own pull request, as proposal 3 asks |
| 3 | `.claude/skills/finish/SKILL.md`, after "Other tickets and decisions that travel along get a commit of their own.", add: "The branch starts from `main`. Work on another unmerged branch, the ticket's own text included, reaches `main` through its own pull request first; never merge such a branch into a ticket branch." | `git log --graph base..HEAD`: the branch forks from `29556f7` on `agent/board-lab-screens` and merges it again in `273cea2`. That adds 14 commits of other tickets and decisions. `10-review.md` note 1 names about 28 files that no item needs, `.claude/rules/RULES.md` among them. `05-compliance.md`, `06-review.md` and `09-compliance.md` each make the same observation. Raised before in the retros of AP-13, AP-15, AP-17 and AP-18. | fix | fixed in 21ebca8 on the board branch (agent/board-lab-screens), which reaches main by its own pull request, as proposal 3 asks |
| 4 | `.claude/agents/pm.md`, in the list item "**split**, or a new ticket with `tools/board.py new`, ...", and in the line "Run `python3 tools/board.py validate`.": name the tool by the clone's path, `python3 <your clone>/tools/board.py`, and add once: "The shell returns to the main development tree between calls, so a relative path writes there." | `08-pm.md`, Workflow observations: the first `tools/board.py new` "ran without `--root` from the wrong working directory and wrote the ticket into the main development tree". The tool's default root is the repository the script lives in (`tools/board.py`, line 367), so calling the clone's own copy is enough. | fix | fixed in 21ebca8 on the board branch (agent/board-lab-screens), which reaches main by its own pull request, as proposal 3 asks |

## What was done

I read the ticket, all 14 records of `runs/AP-41/` (summaries, then workflow observations and the round sections of the
build record), `git log base..HEAD` with its graph, `.claude/rules/RULES.md`, the finish skill, the reviewer, tester and
pm agents, the default root in `tools/board.py`, and the retros of AP-34, AP-18 and AP-17.

## Evidence

- Tokens by record, total 891699: plan 74241, compliance-plan 22262, decision 63782, build 261416. Round 1: 32416,
  37619 and 47161. pm 49204. Round 2: 35285, 32873 and 76962. Round 3: 33926, 48601 and 75951.
- `git log --graph --oneline base..HEAD`: `4ca4f10` (plan) has the parent `29556f7` from `agent/board-lab-screens`.
  `273cea2` merges `f35ec18` from that branch. `git diff --stat base...HEAD -- . ':!runs'`: 70 files changed.
- `runs/AP-41/10-review.md`, lines 27 and 28 (item 3 accepted as present). `runs/AP-41/11-test.md`, FAIL-1 and FAIL-2
  (lines 28 and 29). `runs/AP-41/04-build.md`, "Round 3", "Why it was possible".
- `runs/AP-41/01-plan.md`, "Cutover, shortest page downtime", first line. `runs/AP-41/08-pm.md`, Workflow observations.

## Decisions and open points

- None of the proposals loosens a gate. Proposal 1 tightens the plan gate. Proposal 3 tightens the branch rule, and the
  work it keeps out goes through its own pull request.
- The decider recorded `result: approved-with-conditions`, which is not a value in the template. This is left as it is
  until a decider agent file exists.

## Workflow observations

None beyond the proposals.
