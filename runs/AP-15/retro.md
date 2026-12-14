---
ticket: AP-15
stage: retro
role: supervisor
result: done
model: claude-opus-5-5
tokens_in:
tokens_out: total 71573
started: 2026-12-14
ended: 2026-12-14
---

## Summary

The commit, push and CI checks were right the first time; the merge hook took three builds, because the first two
listed what is forbidden. Review and test together found every hole that was fixed, but each of them once saw a
hole and waved it through. Unrelated work travelled in both fix commits, and no check mentions it.

| Stage | Assessment |
|---|---|
| Build 1 | `check_emails.py` was never changed again. The merge hook matched text with a pattern and its tests held few `gh` forms. |
| Review 1 | Lost: by the second build record it reported `merge`, left no record, and called a hole a note. Its cost is unknown. |
| Test 1 | The most useful stage: 62 cases, three real holes. |
| Build 2 | Fixed the three holes and moved to reading words as a shell does, but still let any `--help` through. It also carried ADR-002 and the documents it changes. |
| Review 2 | Found the remaining hole with 23 probes of its own. |
| Test 2 | Passed the same code. It wrote that a `--help` anywhere allows the command and explained it as harmless without running the case that shows otherwise. |
| Build 3 | Fixed the cause: a merge passes only when every option is known. It also carried AP-17 and a change to AP-9. |
| Review 3 | Confirming, with its own probes. It does not mention the unrelated files. |
| Test 3 | Confirming. It re-ran the cases of review 2, which its instructions say not to read. |

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/agents/reviewer.md`, in the Verdict paragraph after "A finding is blocking when ...", add: "A way around a guard or gate that you saw work is blocking, unless the guard's own file names that limit." `.claude/agents/tester.md`, under Result, add: "A way around a guard or gate is a failure, unless the guard's own file names that limit. A limit you notice is a case: run it before you call it harmless." | `06-test.md`, last section: "`--help` anywhere in a merge command allows it; neither performs a merge". `05-review.md` made the same thing blocking, and the second version does let `--body --help` through (run again for this retro). `04-build.md`: the first review called a hole a note. The AP-13 retro says the same of its first review. | fix | applied in the next pull request (AP-17), which changes the same files; nothing in this ticket depends on it |
| 2 | `.claude/agents/tester.md`, step 1: replace `git diff base...HEAD` with `git diff base...HEAD -- . ':!runs'`. `.claude/agents/reviewer.md`, step 1: the same replacement; it already opens the build record and the evidence separately. | Step 1 of the tester forbids reading reviews, but its diff command prints them: at `b42d696` the diff contains `05-review.md`. `09-test.md` has rows named "rerun 05". Without `runs/` that diff shrinks from 74620 to 37151 bytes, for two agents in each round. | fix | applied in the next pull request (AP-17), which changes the same files; nothing in this ticket depends on it |
| 3 | `.claude/skills/finish/SKILL.md`, step 2, in the `change` or `fail` line, add: "The fix commit holds the fix and the records of this ticket, nothing else; other work goes on its own branch." `.claude/agents/reviewer.md`, step 4, add: "Name every changed file that no Definition-of-Done item needs." | `32e8a01` brings ADR-002 and changes to `CLAUDE.md`, the architecture, two READMEs and AP-4; `995456c` brings AP-17 and AP-9. Neither `05-review.md` nor `08-review.md` names any of them, although step 4 already asks for what the ticket does not need. The AP-13 retro noted unrelated work in a fix build too. | fix | applied in the next pull request (AP-17), which changes the same files; nothing in this ticket depends on it |
| 4 | New ticket "Process fixes from the retros of AP-13 and AP-15", ranked before AP-14: move the four items under "From the retro of AP-13" out of `board/backlog/002-AP-14.md` into it, and add those of proposals 1 to 3 that are not applied here. | All four AP-13 fixes are still open, and the missing one on applying fixes together matters now: any edit to an agent or skill file makes both records of this ticket stale. AP-14 has 12 items, the limit at which `docs/workflow.md` splits a ticket. | ticket | no new ticket: all of these fixes are small and are applied in the pull request of AP-17, and AP-14 no longer lists them |
| 5 | `board/backlog/002-AP-14.md`, third item under "Automatic checks": extend to "The text of a pull request or comment is scanned before it is sent; a command that sends text the scan cannot find or read is denied". | AP-14 has to read `gh` commands as this ticket did. Here listing forbidden forms failed twice (8 new cases failed against each of the first two versions); `07-build.md` says that listing what is allowed ended the series. | fix | applied |

## What was done

Read the ticket, its eight records, the log and diff of `main..HEAD`, the rules, the three agents, the `finish` skill,
the board tool, the hook and its tests, AP-3, AP-14, AP-16 and AP-17, and the retros of AP-11 and AP-13. AP-2 has no
retro.

## Evidence

- Second version of the hook (`32e8a01`), fed as JSON, no `gh` run: a merge with `--body --help` and one with
  `--body --disable-auto` are allowed (exit 0). The present version denies both (exit 2).
- `git diff main...b42d696 | wc -c`: 74620; with `-- . ':!runs'`: 37151. `main` was the merge base.
- `check_emails.py commits HEAD` over the whole history of the clone: no finding. `--self-test`: 7 tests OK.
- A search of both remaining reviews and all three tests for `ADR`, `AP-17` and `architecture.md`: no match.

## Decisions and open points

- Proposals 1 to 3 change agent and skill files, so applying them here needs another review and test. This ticket
  does not depend on them; proposal 4 is the cheaper way. Proposals 4 and 5 change only the board, which the gate
  does not count as code.
- `docs/decisions/2026-12-14-history-restarted.md` says that commit contents are unchanged. The old ids are not in
  the clone, so this retro could not check it.
- No deletion from `RULES.md` is proposed: this ticket showed no rule there to be useless.

## Workflow observations

- Known cost: 80760 tokens, for reviews 2 and 3 and test 2. Review 1, tests 1 and 3 and all builds are not counted.
- Missing token counts came back again: `03-test.md` and `09-test.md` have none, although the last line of the
  `finish` skill asks the session to fill them in. It can still do so by hand. AP-3 has the item for the tool.
- The lost review was noticed late. The `finish` skill now says that a check without its record does not count.
- The merge hook also stopped harmless commands that only contain the words of a merge (`03-test.md`, `08-review.md`,
  `09-test.md`). Its message names the way out, the file tools. No change is proposed; allowing more would loosen it.
