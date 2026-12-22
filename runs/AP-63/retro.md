---
ticket: AP-63
stage: retro
role: supervisor
result: done
commit:
model: opus
tokens_out: total 63502
started: 2026-12-22
ended: 2026-12-22
---

## Summary

A clean ticket in one round of checks and about 50 minutes of wall time (12:22 to 13:12 UTC by the commits), for 670741 recorded
tokens: the plan, its compliance and the decision took 43 %, the build 26 %, the four check records 21 % and the pm 9 %. The live lag was
measured once, by a fresh tester, at 325 s against 900 s. The open process point is the one the decider handed to this retro: a check
started before CI under the name "observation". That needs a sentence in the `finish` skill, and the maintainer must approve it.

| Stage | Assessment |
|---|---|
| Product review (`01`, 63541) | Unblocked the ticket and opened AP-70 for the alarm. Its interim rule gave runs that need a push to "the reviewer or the coordinator". The coordinator writes no result, so the decider had to overturn that (proposal 2). |
| Plan (`02`, 137650) | Sound design: it renders the page's own Lab script, reads `LAB_NODE` by `ast` and checks loopback only. It found two faults in the ticket text: a "test install" that checkers may not make, and "the page's answer", which it made stricter. Its recommendation 1 took over the pm's coordinator error. |
| Compliance at the plan (`03`, 29386) | `clear`, with three useful notes that became condition 4. |
| Plan decision (`04`, 118687) | Earned its cost. It moved the live run from the coordinator to a fresh tester, found that `LAB_NODE` reads a file path (condition 3, a pipe in the build), and checked its commands against the hooks and the agents' rules (AP-69 proposal 2 held). Ruling 1 starts a measurement before CI and calls it "an observation, not a check". It asked the retro whether that is a loosening (proposal 1). |
| Build (`05`, 177629) | Thorough: 41 tests, 34 broken versions in a committed script run with `-B`, and the HTTP/1.0 socket problem found and fixed (`Kept`). A few turns went to `check_ci_tests.py` failing on a new test file that was not yet staged (proposal 4). |
| Measuring run (`06`, 29660) | Followed condition 1 exactly: committer time, detached start with pid and exit files, the push after the first poll, the whole output quoted. |
| Compliance (`07`, 32734) | `clear`. It names CI's conclusion but no run number. |
| Review (`08`, 44033) | `merge`. It quoted CI run 51063922374 itself (AP-69 proposal 3 held), proved item 1 with its own reads, checked condition 2 with `git diff` and answered every revisit line. It ran the builder's `seen_to_fail.py` and applied no broken version of its own. |
| Test (`09`, 37421) | `pass`, with 20 cases and good own cases on input (prefix key, odd characters, an unreachable port, limits). Condition 7 asked for four broken versions applied "by its own hand". It ran the builder's script instead and said so, so no checker applied a broken version independently (proposal 3). |

**What the review caught that the build should have:** nothing. **What it missed:** that the tester's condition 7 was swapped for
the builder's script. The reviewer runs beside the tester and does not read the test record, so this is the tester's rule to keep
(proposal 3).

**Rules ignored or unclear:** "No check starts on a commit CI has not passed" (`finish` step 1) was set aside by a ruling, not by a
rule (proposal 1). `tester.md` step 1, "run each one or say in the record why not", let "done by the committed script" pass as a
reason (proposal 3).

Recurring from earlier retros:
- **CI on the checked commit** (AP-66, AP-69 proposal 3): held. The reviewer quotes run 51063922374. Compliance and the tester give
  only the conclusion "named in the prompt". The run exists, so no proposal.
- **A proof only the builder made** (AP-55 proposal 2): avoided for item 2 by the measuring tester. It came back for item 3 in a new
  form: both checkers proved "seen to fail" only with the builder's script (proposal 3).
- **The decider checks the agents' rules** (AP-69 proposal 2): held (`04`, "Against the rules of the agents named").
- **The decision's revisit lines** (AP-55 proposal 3): held in `08`.
- **Plan and decision as the largest share** (AP-55 59 %, AP-69 38 %, AP-63 43 %): it recurs, but no record shows a line in the plan
  or the decision that bought nothing, so no proposal.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, step 1: after "No check starts on a commit CI has not passed." add "One exception: when the latest `*plan-decision.md` names a measurement that only the ticket's own push can produce, a fresh `tester` starts it from its own clone of the commit about to be pushed, before the push and as the decision orders it. The coordinator only pushes. The record is committed before step 2 and counts only if the instrument paths the decision names are unchanged on the commit that step 2 checks." | `04` ruling 1 starts a run before CI and rules it "an observation, not a check". Its "What would make me revisit" says: if the retro reads this as a loosening of "no check starts on a commit CI has not passed", it goes to the maintainer. `02` and `04` Workflow observations both say step 1 has no place for such a run. The ruling took a large part of the decision's 118687 tokens and will be needed again for any ticket that measures its own push. Condition 2 made it safe here (`08`, `09` case 1: empty diff). It is a written exception to a gate, so it is the maintainer's. | maintainer | request: `admin/requests/2026-12-22-measure-before-ci.md`. Not applied. |
| 2 | `.claude/agents/pm.md`, action 1 **comment**: after "when a fact or a wish has to be remembered;" add "a comment that gives a run to someone names the `tester` or the `reviewer`, never the coordinator, which writes no result (`docs/workflow.md`, roles table);" | Ticket comment of 2026-12-22 (`01`): "the plan gives any run that reads GitHub, or that needs a pushed move, to the reviewer or the coordinator". `02` recommendation 1 took it over. `04` ruling 1 overturned it: "In `docs/workflow.md` the coordinator never writes a test result". `04` Workflow observations: "The comment template could say so." | fix | accepted: applied on a process branch after this merge, with its own checks. |
| 3 | `.claude/agents/tester.md`, step 1: after "run each one or say in the record why not;" add "running the builder's script or tests in place of a step the condition gives you is not running it, and the result is `fail` unless you could not run the step and say why;" | `04` condition 7: the tester applies four broken versions "by its own hand". `09`: "Condition 7's own hand application of the four broken versions was done by the committed script, not by hand." `08` also ran only `seen_to_fail.py`. So item 3, "seen to fail", rests on the builder's script alone. `tester.md` already opens with "neither is running the builder's tests again", but step 1's "or say why not" accepted this as a reason. | fix | accepted: applied on a process branch after this merge, with its own checks. |
| 4 | `tools/check_ci_tests.py`: when a step's `run:` value has the form `python3 [-B] <path>` and `<path>` exists in the tree but is not tracked, print the fixed sentence "`<path>`: named by `ci.yml` but not tracked by Git; stage it" before the uncounted job's files. Add a test that runs the tool on an untracked test file named in a temporary `ci.yml` and checks for that sentence, and see it fail with the sentence removed. | `05` Workflow observations: "`check_ci_tests.py` counts only tracked test files, so a new test file fails it until it is staged. The failure names every file of the job, not only the new one, which makes the cause hard to see." `tracked_path()` returns None for an untracked path, so the step is unknown and the whole job goes uncounted. Every ticket that adds a test file meets this. The check stays as strict as it is. | fix | accepted: on a process branch after this merge, with a test seen to fail and its own checks. |

## What was done

Read the ticket, the nine records of `runs/AP-63/` (summaries first, then every Decisions and Workflow observations section, all of
`04-plan-decision.md`, the evidence of `06`, `08` and `09`), `git log` from 78e166a to b88aa82 with committer times,
`.claude/rules/RULES.md`, `.claude/skills/finish/SKILL.md` step 1, `.claude/agents/tester.md` steps 1 to 3, the comment actions of
`.claude/agents/pm.md`, the roles table of `docs/workflow.md`, the head and `tracked_path` of `tools/check_ci_tests.py`, the list of
`admin/requests/`, and the retros of AP-69, AP-55 and AP-61.

## Evidence

- Tokens from the records: `01` 63541, `02` 137650, `03` 29386, `04` 118687, `05` 177629, `06` 29660, `07` 32734, `08` 44033, `09`
  37421; total 670741.
- Commit times: `78e166a` (pm) 12:22:55, `a849397` (plan) 12:29:44, `ef1e48a` (decision) 12:36:32, `d40f885` (build) 12:53:02,
  `bdceaeb` (in review) 12:54:23, `508b91b` (lag record) 13:00:46, `b88aa82` (checks) 13:12:33, all 2026-12-22 UTC.
- `06`: 11 polls from +21 s to +325 s, "shown AP-63 in review after 325 s", exit 0. The `columns` age reaches 286 s before the change,
  so the lag is set by the timer's five-minute rhythm, as AP-61 calculated.
- `finish` SKILL.md step 1: "No check starts on a commit CI has not passed." `docs/workflow.md` roles table: the coordinator never
  "writes a verdict, a test result, a compliance result or the retro".
- `tester.md` line 1 of the body: "neither is running the builder's tests again"; step 1: "run each one or say in the record why not".
- `admin/requests/2026-12-14-private-list.md` exists, so `07`'s note about the empty private list needs no proposal.

## Decisions and open points

- Not proposed: a remote view for the reviewer (`08`: other pushes cannot be seen from a clone). `page: head` held still in every
  output, which answered the question this time.
- Not proposed: the ticket naming a way to fail that the tester cannot run (`02`). The plan caught it, and AP-61's retro wrote that
  text word for word. A new rule would not have changed this.
- Proposal 1 does not hold this merge. The decider ruled within its role, and condition 2 was checked by both checkers. The proposal
  only decides whether the next such ticket needs a fresh ruling.

## Workflow observations

None beyond the above.
