---
ticket: AP-61
stage: retro
role: supervisor
result: done
commit:
model: opus
tokens_out: total 65618
started: 2026-12-18
ended: 2026-12-18
---

## Summary

A sound P1 fix with one round of checks. It still cannot close as recorded. Definition-of-Done item 2 (measured from
the push to the page's answer) can be proven only after the deploy. The `finish` skill says such an item moves into a
follow-up ticket before the build, and that no plan holding one is approved. The plan, the plan's compliance and the
decision all left it to a "deploy-stage record" instead, and `board.py move AP-61 done` refuses an unticked item
(`tools/board.py` lines 366 to 368). A named pipe given as the statuses file makes the export hang. The skill says a file
that cannot be read must never cause a wait, and the tester recorded this as a note, as AP-54's tester did with a
traceback. The records show 800342 tokens: build 267178 (33 %), plan, compliance and decision 259011 (32 %), pm and
the board change's checks 110081 (14 %), the three checks 164072 (20 %).

| Stage | Assessment |
|---|---|
| Product review (`01`, 53278), board compliance (`02`, 27358), board review (`03`, 29445) | A correct Bug with steps, kept apart from AP-60 for a stated reason. 57000 tokens of checks for a text-only board change is the price of "compliance clears every change". No proposal. |
| Plan (`04`, 125815) | Chose the right one of the three ways and gave the bound in figures. It did not apply the plan rules of the `finish` skill: its read list leaves out `.claude/skills/finish/SKILL.md`, it put DoD item 2 into "the deploy-stage record" (line 201) and it does not list the files the code reads with their wrong shapes (no folder, pipe or dangling link). Every check it named asserted on `/board`'s JSON, not on the words the page shows. |
| Compliance at the plan (`05`, 31155) | `clear`, proportionate for its remit. |
| Plan decision (`06`, 102041) | Earned its cost. The grace went from 30 to 90 minutes because a deploy can hold the lock for 4200 s. Condition 6 found that the Lab row says "in work" for both columns, so every planned check could pass while the page still could not show what the maintainer asked for. It broke the skill's rule itself, though: condition 11 left DoD item 2 to the deploy-stage record instead of a follow-up ticket. |
| Build (`07`, 267178) | Thorough. It caught broken versions with a committed `seen_to_fail.py` run under `-B`. It merged `origin/main` before the push, as AP-33's proposal 2 asks, and that merge broke its own new folder test (AP-25's devstate units). The builder named the kind of fault, added `NOT_YET_INSTALLED` with a check that the named ticket is still open, and saw both versions fail (2df5baa). This was a good response. |
| Compliance (`08`, 34561) | `clear`, quotes CI run 50266417454. |
| Review (`09`, 50812) | `merge`, one round, quotes the CI run. Its own 500 s timeout killed its full `test_show` run, and `test_deploy` and `tools/tests` did not finish under load, so it fell back on CI and the new classes. It treated item 2's arithmetic bound as a note. It did not see that the item cannot be proven before the close. |
| Test (`10`, 78699) | `pass`, 35 cases, and it applied the decider's broken versions itself (condition 10). It found the pipe hang and called it a note, reasoning that "an agent would write it only to harm itself". Wall time was about 25 minutes, with the reviewer's suites running alongside. |

Recurring from earlier retros:
- **The CI run in every check record** (AP-54 proposal 2): held. `08`, `09` and `10` each quote run 50266417454.
- **Merge `origin/main` before the push** (AP-33 proposal 2): held, and it caught a real fault (2df5baa).
- **`python3 -B` for broken-version scripts** (AP-25 proposal 3): held (`seen_to_fail.py`, `07` tables).
- **The tester records a real weakness in reading input as a note**: AP-54's tester did it with tracebacks on a missing
  file (AP-54 retro, `07-test.md` cases 28 and 29), and AP-61's tester did it with the pipe. This is the second time (proposal 4).
- **The hook against git settings variables** cost the builder a few turns (`07` Workflow observations). This is the
  same hook as in AP-33's proposal 3. Nothing was loosened, and the cost is small, so there is no proposal.
- **Push at in-progress** has its own open request (`admin/requests/2026-12-18-push-at-in-progress.md`), so there is
  no proposal.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | Move AP-61's Definition-of-Done item 2 ("At most 15 minutes after a ticket's move ... fails above 15 minutes.") word for word into a new Task, "The live board's column is measured from a pushed move after AP-61's deploy". Its work is condition 11 of `runs/AP-61/06-plan-decision.md`: read loopback `/board`, run the Lab script under `node`, record the time from the pushed commit to the row saying "in review", and file a Bug above 15 minutes or after 48 hours with no move. In AP-61 the item becomes a line under `## Related` naming the new key. No open ticket is about this check: AP-47 proves AP-25's units and AP-60 is the list's look. | `finish` SKILL.md first paragraph: an item only a deploy can prove "is moved word for word into the Definition of Done of a follow-up ticket ... before the build ... and the plan is not approved while it holds such an item". `04-plan.md` line 201: "After the merge's deploy, check B(iii) ... in the deploy-stage record". `06` condition 11 says the same. d17c2d6: "2 waits for the deploy". `tools/board.py` lines 366 to 368 refuse `move done` with an unticked item, and the deploy runs after the merge (`finish` step 6). | ticket || ticket: item 2 moved word for word to the new Task AP-63 (no open ticket covered it); AP-61's ticket names the move in its Comments |
| 2 | `docs/workflow.md` line 21 (stage 6, Plan), exit criterion: replace "plan approved by the decider" with "plan approved by the decider; the plan and the decision each name `.claude/skills/finish/SKILL.md` as read and check the plan against its first paragraph". | The plan rules live only in the first paragraph of the `finish` skill. `04-plan.md`'s "Read for this plan" list leaves the skill out, and two of its rules were missed: the item that only a deploy can prove (proposal 1) and the file inputs "a folder, a pipe or a link to nowhere" (proposal 3). `05` and `06` cite `finish` only for where it moves and pushes (`06` lines 44, 66, 114). | fix || applied on `agent/process-ap61-retro` (e8abe3b), checked with that branch's compliance and review |
| 3 | `tools/board.py`, `read_statuses()`: open with `os.open(path, os.O_RDONLY \| os.O_NONBLOCK)`, `os.fstat` the descriptor and return `(None, None)` unless `stat.S_ISREG`, then read from it. Give the same treatment to every file `infra/prod-server/board-status` reads. Add a `BoardStatusFallback` case that passes a FIFO with no writer and asserts `source: main` within a timeout. See it fail (hang) with the check removed. | `10-test.md` line 89: "`board.py export --statuses <named pipe with no writer>` blocks". `finish` SKILL.md: tests feed "a path that is a folder, a pipe or a link to nowhere. A file that cannot be read counts as missing, never as a crash or a wait." `read_statuses` (lines 52 to 54) opens with a plain `open(path, "rb")`. | fix | applied on this branch (c3d3155) and widened to the kind: every file the board tool and the fetcher read is opened without waiting or following a link and used only if it is a regular file; 12 broken versions seen to fail (`07-build.md`, "Retro fixes"); step 2 is repeated with new agents |
| 4 | `.claude/agents/tester.md`, **Result** paragraph: after "Do not soften a failure and do not invent one." add "Behaviour that a rule of `.claude/skills/finish/SKILL.md` forbids, such as a file that cannot be read causing a crash or a wait, is a `fail`, whoever could write that input." | AP-61 `10-test.md` line 89 records the pipe hang as "Note (not a failure)", because "an agent would write it only to harm itself". AP-54 retro: the tester "found the two real weaknesses in the tool, a traceback on a missing input (cases 28 and 29) ... but recorded them as notes", and the retro then had to fix them (AP-54 proposal 4). | fix || applied on `agent/process-ap61-retro` (e8abe3b), in the `fail` definition of the Result paragraph rather than after the softening sentence, so that it reads as part of what a fail is |
| 5 | `.claude/agents/reviewer.md`, step 2: after "name the run it needs." add "When your prompt names a green CI run on your commit, that run proves the whole test files CI runs; repeat only the test classes the change adds or alters, and any file CI does not run." | `09-review.md`: "My first full run was killed by my own 500 s timeout ... `test_deploy.py` and `tools/tests`: I started them but they did not finish in my time budget under load ... CI success covers them." `10-test.md`: "with the reviewer's suite running beside it, the whole pass took about 25 minutes of wall time." `.github/workflows/ci.yml` runs `test_show.py` (line 22) and `test_deploy.py` (line 46). | fix || maintainer: it lets the reviewer see less with its own eyes, which loosens a check; `admin/requests/2026-12-18-reviewer-reruns-only-changed-tests.md` on `agent/process-ap61-retro`. Not applied |

## What was done

Read the ticket, the summaries and Workflow observations of `01` to `10`, the bodies of `06` (sections 7 and the
conditions), `09` and `10` where a summary pointed at them, `git log base..HEAD` and commit 2df5baa, `RULES.md`, the
`finish` skill, `tester.md`, `reviewer.md`, `docs/workflow.md` (stage table), `.github/workflows/ci.yml`,
`tools/board.py` (`read_statuses`, the close check), AP-47's and AP-62's Definitions of Done, and the retros of AP-25,
AP-54 and AP-33.

## Evidence

- `git log --oneline base..HEAD`: 12 commits from dcadf89 (plan) to d17c2d6 (checks on 5547bc3).
- `git log -S'test_every_unit_file_of_the_folders_is_installed' -- infra/prod-server/test_deploy.py`: added in 0727fba
  (AP-61's own build), broken by the merge of `main` in 1d44f83, fixed in 2df5baa.
- `tools/board.py` lines 366 to 368: `unticked = [...]` ... `raise Refused(f"{key} has open Definition-of-Done items: ...")`.
- AP-61's ticket: item 2 is `- [ ]`, and all the others are ticked.
- `grep -n -i "pipe\|fifo" runs/AP-61/*.md`: the only hit on the subject is `10-test.md` lines 16 and 89.
- `grep -n -i "finish\|SKILL" runs/AP-61/04-plan.md`: lines 48, 201 and 241 to 243 only, none of which cites the plan rules.
- Tokens from the records' `tokens_out`: 53278, 27358, 29445, 125815, 31155, 102041, 267178, 34561, 50812, 78699;
  sum 800342.

## Decisions and open points

- Proposal 1 must be settled before step 5 (close): otherwise `move done` refuses, or item 2 gets ticked without proof.
- The checks commit (d17c2d6, 13:43) came about 4 h 24 min after the commit it checked (5547bc3, 09:19). The test alone
  took about 25 minutes of wall time, and the records do not say where the rest went, so there is no proposal.

## Workflow observations

- The plan rules sit in the `finish` skill. This skill is loaded at the end of a build, but its first paragraph governs
  the plan stage, which is the root of proposal 2. A later ticket for `/run` (one skill per stage) is the natural home
  for these rules. Until then, the pointer in proposal 2 is the cheapest fix.
