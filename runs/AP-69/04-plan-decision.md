---
ticket: AP-69
stage: plan-decision
role: decider
result: approved-with-conditions
commit: ef25f5b8f4800c91615da95060e33aeb2387bc8f
model: opus
tokens_out: not reported
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Approved, with eleven conditions. The design is right: a smaller page alone would keep new branches in the backlog, and a small memory
per branch is the least that repairs it. All five recommendations of the plan are accepted, the fourth with one change.

Three things in the plan are wrong or do not prove what they say:

- **Reading in pieces of 64 KB does not bound a trickling answer** as the plan writes it. I ran it: a 2 s deadline ended after
  8.4 s (condition 1).
- **The check for the list of one branch would fail on 2455557 for another reason** than its size: with real sizes the old script is
  already stopped by the closed list (condition 3).
- **The run by hand cannot be left to the builder's record.** The `finish` skill does not count a proof that only the builder makes, and
  the tester can make this one (condition 8).

**What the maintainer must do:** nothing.

## The proposal

`runs/AP-69/02-plan.md`. I read it with the ticket, `01-pm.md`, `03-compliance-plan.md` (clear), the `finish` skill (its first paragraph
and steps 1 to 6), the decider's part of `docs/workflow.md`, the decision of 2026-12-18, `infra/prod-server/board-status` whole, its
tests in `services/runner/test_show.py`, its two units, its README limit L13 and `changed` in `infra/prod-server/deploy`.

## The plan's claims, checked against the code

| Claim | Found |
|---|---|
| Too large and no answer share the word `api` | true, in `ask` |
| One branch a run is asked about, in the order of names, and an unsettled one counts as nothing | true, in `counts` and `columns` |
| An entry that `keep` drops makes a full page look whole | true: `full` counts kept entries |
| The 10 seconds hold for each wait and not for the whole answer | true; the plan's repair does not fully close it (condition 1) |
| The pull request references come with the `ls-remote` made already, at no call | true only when `--heads` goes: with it Git leaves them out and says nothing (seen, condition 2) |
| A test file under `services/runner/` restarts the show once, `board-status` does not | true: `changed` gives `show`, no lab image, no unit |
| `test_the_state_of_a_pull_request_is_never_guessed` asserts the order by name | true; it has to change |
| 30 entries of the longest description fit | true: 12.4 MB with 6 bytes a character, 24.2 MB with 12; the limit is 31.5 MB, and 512 KiB for each would refuse the second |

**The memory's one rule holds**, by reasoning and not by a run. I went through a change between the two list calls, a clock step in both directions, a branch deleted and
made again, a merge that leaves the page, and a full open list. The 5 minutes taken off T cover the time between the calls, and each
other case ends in a question or in the lists' own answer.

**Not measured by the plan:** GitHub's sizes and counts, which I did not ask for again. They decide no check: the tests make their own.

**The longest description** is not measured either; the plan says so. It is the number GitHub's own refusal names, and measuring it would
need a public pull request made for that. No check passes because of an estimate: the limit has room for the other reading of the
number too, and a wrong guess ends in a refusal with its own word.

## Rulings on the open questions

1. **Questions a run: one.** Two would be 48 of 60 calls an hour on an address that others share, to help only a third branch pushed
   in the same minutes. `HEAD_CALLS` stays 1, so the item's "within what it promises today" is met with no reason needed.
2. **The order by pull request references: kept.** Newest head first would be smaller and right on most days. But on a first run or
   after a lost memory, a new branch with an old head commit would wait up to 40 minutes behind today's eight, and the ticket allows 15 with
   no exception. It sets the order only, never an answer.
3. **The one show restart at the merge: accepted.** The old test and its fake must change where they are. Moving the job's
   tests elsewhere touches the same file and restarts the show as well.
4. **The run by hand: allowed, once by the builder and once by the tester**, each with its own state folder (conditions 7 and 8). At most
   3 calls each; with the live job's 36 that is 42 of 60 even in one hour. AP-61's condition 4 stands for everything else.
5. **1 MiB for each pull request: accepted.** It is a ceiling, not a cost.

**Also ruled:** the new dated decision is right, although no number changes, because the job now keeps a second file and the
extra call is made by another rule. The alarm for a job that keeps failing stays out; the `pm` files it as the plan says.

**Options weighed:** a smaller page only (fails item 3); a higher limit with a page of 100 (fails item 3 once 100 are closed); the plan
without its references (ruling 2); two questions a run without a memory (the same first two branches would take them every time). The plan's
way is the smallest that meets every item.

## Conditions (B = the builder shows it in the build record, R = the reviewer checks, T = the tester checks)

1. **(R, T) The answer is read with `read1`**, or another call that returns after one wait, never `read(65536)`: that one waits until all
   64 KB are there. The trickle test sends pieces far smaller than 64 KB with gaps shorter than `API_SECONDS`, lowers `DEADLINE`, and asserts
   the time. It has two broken versions: one single `read`, and `read(65536)` in the loop.
2. **(R, T) `ls-remote` runs without `--heads`**, with the two patterns `refs/heads/agent/*` and `refs/pull/*/head`. The references never enter
   the list of branches. One added case: a repository with pull request references and no `agent/` branch says `read 0 branches`, makes no
   request, and fails when the references are counted as branches.
3. **(B, T) Each size check fails for its own reason.** The test asserts from the fake's request log that the list under test was
   asked for, and the build record names, for each of the three, the query that 2455557 refused. For the list of one branch the closed page
   given to the old script is full (100 entries) and small enough to pass its 1,000,000 bytes.
4. **(R) The descriptions in the tests are generated**, never copied from a real pull request, and no such answer is written into the
   repository (compliance's note).
5. **(R, T) The existing tests stay as strong.** Only `test_the_state_of_a_pull_request_is_never_guessed` changes what it asserts, as the plan
   says. Any other changed test of the job is named in the build record with its reason. The state folder's test for `known.json` uses the same
   shapes as for the other files.
6. **(R) The new decision and L13 in the README state the limits of the design:** the first run or a lost memory takes one run for each old
   branch; a third new branch pushed at once can pass 15 minutes; and while outsiders keep both lists turning over
   faster than a run, the same first branch can take the question every time and the others show `main`'s column. The plan's "branches then
   wait longer" is too mild for that last case. No code is asked for it.
7. **(B) The builder's run by hand** is made as the plan says, on the built commit, once. The record holds the line, the exit code, the two
   files' contents, and the size of the closed list as the script asks for it. No path and no address of a machine.
8. **(T) The tester makes the same run once**, in its own clone, and its result is what ticks item 6. A clone of the `finish` skill has no
   `origin`, and without one the job says `unreadable (origin)`. So, each command alone:
   1. `git -C <clone> remote add origin <the repository's public https address>`;
   2. `AGENT_PERCENT_BOARD_STATE=<new scratch folder> python3 -B <clone>/infra/prod-server/board-status`;
   3. `git -C <clone> remote remove origin`.

   Expected: exit code 0 and `read <n> branches`, `ok: true`, and `in-review` for each ticket whose pushed branch has an open pull request and
   says so in its own file name. If the word is `limit`, the tester waits until the hour is over and tries once more. A new round after a
   fault may make the run again, once.
9. **(T) The live service is left alone.** The live state folder, timer and units are neither written nor started; no record says that
   the live board is repaired. That is AP-63's first item.
10. **(T) The tester applies by its own hand** the broken versions for: the memory never read, the reach not compared, the order without
    references, the limit's comparison removed, and both of condition 1.
11. **(R) Placing the merge** follows AP-61's condition 8: nobody holds the heavy slot, no pause by the maintainer is in force, the
    deploy's last result is not `held`. The finish record states all three with the time. `git diff --name-only` against the live commit shows no
    `.service` or `.timer` and nothing under `services/runner/lab/` from this ticket. Nobody deploys or restarts by hand.

## Every item has a check before the merge

| Item | Check | Seen to fail on |
|---|---|---|
| 1 any size, three lists | full pages of the longest descriptions | the script of 2455557 (condition 3), `PULL_BYTES` halved |
| 2 bounded | one byte over, an endless answer, a trickle | comparison removed, no cap, both versions of condition 1 |
| 3 no wrong column | the branch outside the page; five old branches and a new one; the memory's cases | one broken version for each row of the plan |
| 4 own word | `large` against `api` | one word for both |
| 5 calls | 40 old branches, at most 3 requests a run | the limit on questions removed |
| 6 by hand | conditions 7 and 8 | the live job today: `unreadable (api)` on the same repository |

All but the last run in the tester's own clone with no network. None needs a deploy, a container or a browser.

## Checked against the finish skill's first paragraph

- One row for each case with its own broken version, exact text, `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`, in a committed script: yes.
- The limits and what can grow against them: size, time, questions, branches and the memory's own size are bounded. The trickle was not;
  condition 1 closes it.
- Every file the code reads is fed bad bytes and shapes: yes, `known.json` joins the test that exists.
- Proofs by the builder only: one, item 6, changed by condition 8. The live proof is already AP-63's.
- No command set here is refused by a hook: I gave the command of condition 8 to each hook script in `.claude/hooks/` and none refused it.

## Evidence

In a scratch folder, on loopback, a server that sends one byte every 0.1 s for 8 s, read in a loop that looks at a 2 s deadline before
each piece:

    read(65536)    80 bytes   ended after 8.4 s
    read1(65536)   21 bytes   ended after 2.0 s

In a scratch repository with one `agent/` branch and `refs/pull/7/head`, asked with both patterns:

    git ls-remote --heads    refs/heads/agent/AP-1-a
    git ls-remote            refs/heads/agent/AP-1-a, refs/pull/7/head

A closed page of 100 entries at 17,000 bytes is 1,700,000 bytes, above the old limit, so the old script never reaches the list of one
branch. No request was sent to GitHub, no suite was run, and no live service or state was touched.

## What would make me revisit

- GitHub's list is seen not to change `updated_at` on an opening, closing, merge or reopening: the one rule falls with it.
- `unreadable (large)` or `(limit)` shows on the live job.
- Three or more ticket branches are pushed at once as a habit, for example after the maintainer allows a push at in progress.
