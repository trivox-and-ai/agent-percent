---
ticket: AP-45
stage: retro
role: supervisor
result: done
commit: 31d5a366321142f2ddd5f2b813cda9d19872ccef
model: claude-opus-5-5
tokens_out: total 61599
started: 2026-12-17
ended: 2026-12-17
---

## Summary

A light P2 bug that went cleanly. Compliance, review and test agreed in one round on `003522c`. The build met all
fifteen conditions and checked 55 broken versions with a script: all 55 failed. About 961000 tokens are recorded. The
build took 262199 (27 %), and the plan with its two decisions took 335941 (35 %). The second decision was caused by the
plan-ahead wait on AP-24 (condition 9). It earned its cost. Applying the AP-24 retro's file-shape rule (proposal 3), it
found three faults in the current code that the first plan did not cover: a pipe that hangs three scripts, a folder
whose path `awk` prints, and a file name that does not decode and ends in a traceback. One process gap came back from
AP-28: a decider's condition addressed to the tester did not reach the tester.

| Stage | Assessment |
|---|---|
| Pick and its checks (`01` to `03`, 116860) | This pick was shared with AP-28's order. It was sound, and it planned AP-45 ahead while AP-24 held the build. The review checked the hand renames against `board.py`'s rules. The `rank` friction is already a comment on AP-30. |
| Plan (`04`, 92233) | Good. It grouped the eleven rows into six kinds of fault, gave one fix per kind and listed broken versions row by row. It was written before the file-shape rule of the `finish` skill, so it lists no file shapes. |
| Compliance at the plan (`05`, 28126) | `clear`, with three notes. Proportionate. |
| Plan decision (`06`, 99027) | Found real gaps: row 4 read the wrong way round, an unreadable folder, the clamp miscount and the missing helper leaking its path. Condition 9 tied the plan to AP-24's merge and named its own trigger. That was the right guard. |
| Re-pick, its checks, re-decision (`07` to `10`, 243772) | The pm ran condition 9's diff and found that it tripped (`deploy` reads `(\d+) seconds`, and `test_deploy.py` asserts the plural fault). It did not resolve this itself. `10` kept six conditions, changed four and added five. Condition 12 found three live hangs and leaks. Condition 11 kept AP-24's reader. Of this ticket's records, this is the costliest part that was not the build. Most of it was a fair price for planning ahead, and the skill rule paid for itself. |
| Build (`11`, 262199) | Thorough. One name reader, an allow-list filter, clock steps taken from differences, and `lstat` walks. `seen_to_fail_checks.py` asserts that each replaced text occurs exactly once. The build's own observation: the script "showed one broken version that cannot fail here ... which prose alone would have let stand". It wrote an honest "What this cannot prove". |
| Compliance, review, test (`12` to `14`, 118312) | One round. The review ran its own probes. The tester ran 33 cases and seven broken versions of its own, and it read the ticket row on skipped names explicitly. Gap: condition 10 of `10-plan-decision.md` gave the tester a run over a real `journalctl --output=short` of its own transient unit, "If the tester's own permissions do not allow `systemd-run --user`, the test record says so". `14-test.md` neither runs it nor mentions it. The review says "condition 10 belongs to the tester". |

Recurring from earlier retros:
- **Decider conditions for the tester are lost.** In AP-28, condition 12 (the browser run, only if the heavy slot is free) was not mentioned in `10-test.md`. Here condition 10 is missing too. `tester.md` gives the tester "the ticket key, its clone, the commit and the record path, nothing else". Its step 1 reads only the ticket and the diff. The AP-28 fix covers only the heavy slot. This is proposal 1.
- **The test suites are slow, and a combined run timed out** (`14-test.md`: `test_deploy` about 7 min, and one 500 s call with all suites timed out; `13-review.md`: 663 s under load). "Run one suite at a time" is on `agent/process-ap28-retro`, which was not yet on `main` when this tester ran. AP-12 owns CI time. No proposal.
- **The broken-version scripts.** AP-28 part A's `broken.py` was lost in a scratch folder. AP-24, AP-28 part B and AP-45 each kept one, and AP-28's decision had to ask for it as a condition. This is proposal 2.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/agents/tester.md`, step 1, after "If an earlier test record of this ticket says `fail`, run its failed cases first.", add: "Read the conditions of the latest `*plan-decision.md` that name the tester, and run each one or say in the record why not." | `runs/AP-45/10-plan-decision.md` condition 10 names "The tester's run of the new filter over a real `journalctl --output=short`" and asks for a line in the record if it cannot run. `14-test.md` has neither (`grep -i journal` finds only the stub cases). `13-review.md` line 29: "condition 10 belongs to the tester". In AP-28, `06-plan-decision.md` condition 12 ("What the tester runs") also went unmentioned in `10-test.md` (AP-28 retro). The tester's input is "nothing else", so these conditions cannot reach it. | fix | applied on the process branch `agent/process-ap45-retro`, with its own compliance and review |
| 2 | `.claude/skills/finish/SKILL.md`, first paragraph, after "A refusal check that passes on today's code shows nothing until that version makes it fail.", add: "The build applies the broken versions by a script committed with the change. Each version is an exact-text replacement that the script asserts occurs once. The record lists each version with the test that failed." | `11-build.md` Workflow observations: the script "made each one checkable. It also showed one broken version that cannot fail here (the empty-name guard under `index()`), which prose alone would have let stand." AP-28 retro: "Part A's script (`broken.py`) stayed in a scratch folder and is gone". AP-28 `06-plan-decision.md` line 178 had to ask for an "exact-text change applied by a script that asserts the text occurs exactly once". Three scripts already follow this: `infra/monitor/seen_to_fail.py`, `infra/prod-server/seen_to_fail_deploy.py` and `seen_to_fail_checks.py`. | fix | applied on the process branch `agent/process-ap45-retro`, with its own compliance and review |

## What was done

I read the ticket (`board/in-review/001-AP-45.md`) and the summaries of all fourteen records in `runs/AP-45/`. I then
read the Workflow observations, Findings and Decisions sections, the condition headings of `10-plan-decision.md` with
condition 10 in full, the build record's section list, its "What this cannot prove" and its seconds handling, and the
test record's Evidence. I also read `git log base..HEAD` (5 commits), the diff stat, `.claude/agents/tester.md`, the
first paragraph of `.claude/skills/finish/SKILL.md`, and the head of `seen_to_fail_checks.py`. I read the retros of
AP-28, AP-24 and AP-48, the last three tickets closed.

## Evidence

- Token sum of the records: 61876 + 24934 + 30050 + 92233 + 28126 + 99027 + 67280 + 26918 + 33019 + 116555 + 262199 +
  31618 + 35558 + 51136 = 960529.
- Condition 10 absent from the test: `grep -n -i journal runs/AP-45/14-test.md` finds only line 15 (stand-in
  `journalctl`) and case 20, a stub case.
- The tester rule is not on `main` yet: `grep -n "one suite" .claude/agents/tester.md` in the clone finds nothing, and
  on `origin/agent/process-ap28-retro` it finds line 20, "Run one suite at a time."
- The broken-version scripts: `git ls-tree -r --name-only base | grep seen_to_fail` gives `infra/monitor/seen_to_fail.py`,
  `infra/prod-server/seen_to_fail_deploy.py` and `runs/AP-28/seen_to_fail_part_b.py`. This branch adds
  `infra/prod-server/seen_to_fail_checks.py`.
- The DoD boxes were ticked in the checks commit `31d5a36`, not by the build (`git log -p base..HEAD -- board/`).

## Decisions and open points

- No proposal on "1 seconds down" (`14-test.md`, cosmetic). It is not in the ticket, and `deploy` reads the line by
  `(\d+) seconds` (condition 11). A fix would change AP-24's reader, so it belongs in a ticket of its own if anyone
  wants it.
- No proposal for a shared broken-version tool in `tools/`. The four scripts share about 40 lines of harness; the rest
  is each ticket's own mutation table. The saving is too small for a ticket.
- No proposal to make the board-pick checks lighter. `02`, `03`, `08` and `09` cost 114921 tokens and found only notes.
  But the AP-48 pick review found an unwritten rule, and a lighter check would loosen a gate. One ticket's cost is not
  enough evidence to bring this to the maintainer.
- No proposal for a planned-ahead ticket waiting on another merge. Condition 9 named its own trigger, the pm read it
  mechanically, and the re-decision found real faults.
- The branch does not hold `main`'s AP-28 merge (`git diff --stat base..HEAD` shows AP-28's files and `tools/board.py`
  as deletions). It must take `main` in before the pull request, as the merge step does. This is not a process fault.
- No deletion proposed. Every rule this ticket touched was used: "seen to fail", the file-shape paragraph,
  condition-style triggers.

## Workflow observations

- The re-decision did not rewrite the plan. It stacked conditions on top, so the builder had to read three layers: the
  plan, the ten conditions of `06` and the fifteen of `10`, of which four changed. It worked this time, because the
  build met all of them. If a later build misses one, a rule that a plan with more than about ten changed conditions
  is rewritten would be worth proposing.
