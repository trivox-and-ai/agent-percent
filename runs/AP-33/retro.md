---
ticket: AP-33
stage: retro
role: supervisor
result: done
commit: b7714952cf9b449f8ae4c918c8cf5681b25014ed
model: opus
tokens_out: total 70997
started: 2026-12-17
ended: 2026-12-17
---

## Summary

A well-planned P1 screen with a costly finish. The plan, the decision and the build were careful, but every check ran on a
commit whose CI was red. The `finish` skill says "No check starts on a commit CI has not passed", and that rule was
ignored three times. CI on `676e470`, `05302c7` and `2282a81` failed `Show tests`. The first failure is the one review
round 1 found by hand. The second still stands and no record mentions it: `BoardPath` gets a 503 because, once `main` is
merged, the board holds AP-33 in two files. About 711000 tokens are recorded. Build 224872 (32 %), plan and decision
201891 (28 %). Rounds 1 and 3 cost about 98000 (14 %), and a CI gate and the tester-first order would have saved most of that.

| Stage | Assessment |
|---|---|
| Plan (`01`, 107402) | Thorough. Every row had a check and a broken version, and both compliance and the decider say this made their work quick. One flaw: its own example file failed its digit rule. |
| Compliance at the plan (`02`, 36281) | `clear`, four notes. Proportionate. |
| Plan decision (`03`, 94489) | Earned its cost. It found that the example file would be refused (`"2021 - 2026"` counted as eight digits, condition 3), moved item 3 to AP-54 and settled four questions. Condition 7 asked for a command that the private-data hook refuses, so neither the builder nor the tester could run it (proposal 3). |
| Build (`04`, 224872) | Good code and a committed `seen_to_fail.py` with 48 versions, each asserted to occur once (AP-45 proposal 2 held). Its claim "199, all pass" was true before the record was written. The record then quoted part of a made-up value that `CvTree` forbids in `runs/AP-33/`, so the committed tree was red. The record does not mention CI. |
| Compliance and review, round 1 (`05`, `06`, 68335) | They ran on `676e470` without a tester, though condition 8 and `finish` step 2 say the tester runs alone first for screenshots. CI had already failed on this commit (run 50072450935: `CvTree` and `BoardPath`). The review found `CvTree` locally and did good work, but CI had shown that failure for free. Nobody saw `BoardPath`. |
| Round 2 (`07` to `09`, 148979) | All three ran together on `05302c7`. The tester made the screenshots, so the review could not judge item 12, and that cost round 3. CI on `05302c7` was red again (run 50073457567, `BoardPath`: "board export failed (exit 1)", `503 != 200 : /board`). The review reported "199 tests, OK", which is true in a clone without `main`. The tester did not run condition 7 and said so honestly (T4). |
| Review round 3 (`10`, 30354) | Limited to item 12, careful, and it read both images. It was only needed because of the ordering in round 2. CI on its commit `2282a81` is red with the same `BoardPath` failure (run 50077721145). |

Recurring from earlier retros:
- **The heavy slot** (AP-21 proposals 1 and 2) held. The build was light, the reviewers had no slot, and only the tester held it.
- **Decider conditions for the tester** (AP-45 proposal 1) held. `09-test.md` names condition 7 and why it was not run.
- **Broken-version scripts** (AP-45 proposal 2) were followed.
- **Rank renames against a moved ticket.** AP-30 already carries the AP-48 retro's wish that `rank` rename fewer files.
  The collision found here is proposal 2. The tool change belongs with AP-30.
- **The private list is still missing** (`04`, `08`). It has an open request, so there is no proposal.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, step 1: replace "Wait for CI on that commit before step 2." with "Wait for CI on that commit with `gh pr checks <number> --watch`. Its exit code is the gate, and the build record names the run and its conclusion before step 2." | CI failed on all three commits that were checked (`676e470` run 50072450935, `05302c7` run 50073457567, `2282a81` run 50077721145, all `Show tests`). The rule "No check starts on a commit CI has not passed" was already in step 1, but `04-build.md` never mentions CI. Round 1 (`05`, `06`: 68335 tokens) found by hand what CI had already reported. The `BoardPath` failure went unseen by all six checkers. | fix | applied on the process branch `agent/process-ap33-retro`, with its own compliance and review |
| 2 | `.claude/skills/finish/SKILL.md`, step 1, before "Commit, push, open the pull request.": add "Before every push, merge `origin/main` into the branch and run `python3 tools/board.py validate`. A `rank` on `main` renames the ticket's file while the branch moves it, which leaves the key in two files. Keep the branch's file and `git rm` the other." | `main` renamed `backlog/004-AP-33.md` to `backlog/006-AP-33.md` (`e71bbb8`, 13:57) after the branch moved the file to `in-progress`. Merging `origin/base` into `d396c4b` gives "CONFLICT (rename/rename)", and then `validate` says "in-review/001-AP-33.md: same key as backlog/006-AP-33.md" and `export` exits 1. That matches CI's "board export failed (exit 1)" and `BoardPath` 503. Locally the branch alone is valid, which is why the reviewers saw green. | fix | applied on the process branch `agent/process-ap33-retro`, with its own compliance and review |
| 3 | `.claude/skills/finish/SKILL.md`, first paragraph: after "the check is one the tester can run in its own clone with its own permissions", add "; a command that a hook of `.claude/hooks/` refuses is not one, and the decider checks each command it sets as a condition against them". | `03-plan-decision.md` condition 7 sets the history scan with made-up values in the private-data scan's extra-list setting. `.claude/hooks/private_data.py` line 76 denies any command naming that setting. `04-build.md` line 73: "Not run: condition 7's variant ... The shell hook of ...". `09-test.md` T4: "NOT RUN: the session's shell hook refuses any command that names that setting". Its Workflow observations: "A check the tester may not run should be settled before the stage, not found in it." | fix | applied on the process branch `agent/process-ap33-retro`, with its own compliance and review |

## What was done

Read the ticket (`board/in-review/001-AP-33.md`), every record in `runs/AP-33/` (summaries first, then Workflow
observations and the parts cited), `git log base..HEAD`, `.claude/rules/RULES.md`, `.claude/skills/finish/SKILL.md`, the
pattern of `.claude/hooks/private_data.py` and the retros of AP-21 and AP-45. AP-53's records are not on `main`; its retro
landed as the `3215797` process commit, which was read. Checked the CI runs of the branch and reproduced the board
failure locally.

## Evidence

- `gh run list --branch agent/AP-33-cv-screen`: `676e470` failure, `05302c7` failure, `2282a81` failure. On the same day,
  `main` `afa9a01` and `ea5e889` succeeded.
- `gh run view 50072450935 --log-failed`: `FAIL: ... CvTree ...` and `FAIL: ... BoardPath.test_the_servers_answers_over_the_real_board_hold_nothing_private`, "Ran 199 tests", "FAILED (failures=2)".
- `gh run view 50073457567 --log-failed` and `50077721145`: "board export failed (exit 1)", `AssertionError: 503 != 200 : /board`, "FAILED (failures=1)".
- In a scratch clone of `d396c4b`: `git merge origin/base` gives "CONFLICT (rename/rename): board/backlog/004-AP-33.md renamed to board/in-review/001-AP-33.md in HEAD and to board/backlog/006-AP-33.md in origin/base". `board.py export --out -` gives "refused: the board is not valid (2 problems)", exit 1. `validate` lists "backlog/006-AP-33.md: status is in-review" and "in-review/001-AP-33.md: same key as backlog/006-AP-33.md".
- In the clone without the merge: `test_show.py BoardPath` ran 8 tests, OK. `board.py validate` gave "board is valid: 55 tickets".
- `git log base --name-status -- 'board/*AP-33.md'`: `e71bbb8` (2026-12-17 13:57) `R100 board/backlog/004-AP-33.md board/backlog/006-AP-33.md`.
- Tokens from the records' `tokens_out`: 107402, 36281, 94489, 224872, 32823, 35512, 31069, 30305, 87605, 30354. Total 710712.
- Not tried: the GitHub merge ref itself. A `gh api` read of it was refused by the merge-address hook because the ref name contains "merge". The local merge with today's `main` stands in for it.

## Decisions and open points

- **Before step 5 the coordinator has to fix the branch.** Merge `main`, keep `board/in-review/001-AP-33.md`, `git rm`
  `board/backlog/006-AP-33.md`, and see CI green. Only board files change, so `board.py ready` decides whether a new round is needed.
- Item 7's variant with the extra list stays proven only by the unit test `CvCommits`. Running it needs either a changed
  hook (loosening, so it goes to the maintainer) or a scan option that takes values from a file. Neither is proposed here:
  the unit test covers the mechanism, and the decider can set a runnable condition next time (proposal 3).
- The order in rounds 1 and 2 (compliance and review before or beside a tester that makes files) went against a rule that
  the skill and condition 8 both state. One extra review (30354) was the cost. A third statement of the rule would not
  help, so there is no proposal.

## Workflow observations

The CI evidence was one `gh run list` away and changed this retro's findings. The records of a finish round could carry
the CI conclusion of the commit they judged, so that a retro does not have to look it up (proposal 1 covers the build
record).

## Blocking finding, settled before the close

The merge of `main` into the branch (b771495) kept `board/in-review/001-AP-33.md` and removed `main`'s re-ranked
backlog copy; `board.py validate` and `export` pass, `test_show` passes, and CI is green on b771495. Only board files
changed against the checked commit.
