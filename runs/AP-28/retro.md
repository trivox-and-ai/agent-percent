---
ticket: AP-28
stage: retro
role: supervisor
result: done
commit: 5cbdbdc6f941bf6c71871dc708a3a624b407ce35
model: claude-opus-5-5
tokens_out: total 72276
started: 2026-12-17
ended: 2026-12-17
---

## Summary

A light product ticket that ran cleanly. Compliance, review and test agreed in one round on `b24965f`. The real-browser
test found nothing that the builder's 40 scripted broken versions had not already covered. About 752000 tokens are
recorded, and the build took 269657 of them (36 %) in two parts around AP-24. The plan decision did the most useful
work: it found two static checks that already failed on `main`, the empty "in work" mark on the live site, and the
stand-in's 404. These findings became conditions, and the build met every one. The process held. The two gaps it left
are small: the test record says nothing about the heavy slot it used, and one record has the wrong ticket key.

| Stage | Assessment |
|---|---|
| Pick and its checks (`01` to `03`, 143466) | The pick was shared with AP-49 and the forge request, and its reasons were sound. `01-pm.md` is filed in `runs/AP-28/` but has `ticket: AP-49`. It is the only record under `runs/` whose key differs from its folder. Its observation about a `heavy:` field is already a comment on AP-30 (AP-48 retro proposal 3). |
| Plan (`04-plan.md`, 84156) | Thorough. Every DoD item had a change, a check and a broken version. The plan said what it could not prove, and it put the design and test intent in its own sections. It missed that `index.html` already calls `location.reload()` on `main`, the stand-in's 404 for `/board`, and that `main` never holds an `in-progress` ticket. |
| Compliance at the plan (27585) | `clear`, with four notes. All four were carried into the build: the stderr kept out of the log, `fullmatch`, a scan of the real board, and the comments. |
| Plan decision (`06`, 95099) | Earned its cost. It read AP-24's branch and found the three gaps above by reading `main`. It ruled the build light with a stated test of what counts as light. It split the build so that it could run beside AP-24, and it scoped the static checks so that they could fail. It also made the pm file AP-51 and give AP-45 an epic, and both were done. |
| Build (`07`, 106906 + 162751) | Met all 13 conditions. The rule "a check counts only once it has been seen to fail" caught a weak test: the first 60 s cache mutation did not fail, because the test used the `CACHE` constant. Part B's broken versions are a script in the kitchen. Part A's script (`broken.py`) stayed in a scratch folder and is gone. The record has no Decisions or Workflow observations section, so whatever the builder learned did not reach this retro. |
| Compliance, review, test (33728, 34732, 63274) | Agreed in one round. The reviewer ran its own mutations. The tester ran 35 cases in a real server and headless Chrome, and it named an honest method limit (case 11). A browser is on the heavy list, and condition 12 allowed the run only "if the heavy slot is free". `10-test.md` never says whether it was. Case 28 failed while the tester ran three suites at once. |

Recurring from earlier retros:
- The private list is still missing (`02`, `08`). It has an open request, so there is no proposal.
- `test_the_data_hook_denies_when_it_takes_too_long` failed again, but only under load the tester made itself (`10-test.md` case 28). It passed alone after the AP-34 fix, so there is no proposal.
- A record again leaves out template sections, as `09-review.md` did in AP-48. It happened once more, so there is no proposal.
- The heavy/light field is a comment on AP-30. The design and test-intent stages are folded into the plan, which `admin/requests/2026-12-16-test-intent-stage.md` covers.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/agents/tester.md`, step 3, after "work nowhere else.", add: "Run anything on the heavy list of `docs/decisions/2026-12-16-one-heavy-build-light-beside.md` (a browser, a container, a show) only when your caller says the heavy slot is free, and say so in the record. Without that word, the case is not run, and the record says what it needs. Run one suite at a time." | `06-plan-decision.md` condition 12: "If the heavy slot is free, one browser run ... If the slot is not free, the record says the run was skipped". `10-test.md` ran headless Chrome (cases 2 to 12) and does not mention the slot. The tester agent is given "the ticket key, its clone, the commit and the record path, nothing else", so it cannot know whether the slot is free. Case 28 failed "while two other suites ran" and passed alone. | fix | applied on the process branch `agent/process-ap28-retro`, with its own compliance and review |
| 2 | `tools/board.py`, `check_records`: refuse when any `runs/<KEY>/*.md` has a `ticket:` other than `<KEY>`, with a test in `tools/tests/test_board.py` that is seen to fail. In the same change, set `ticket: AP-28` in `runs/AP-28/01-pm.md`. | `runs/AP-28/01-pm.md` line 2 is `ticket: AP-49`, inside `runs/AP-28/`. A loop over every `runs/AP-*/*.md` finds no other mismatch. The kitchen is published per ticket, so a visitor reading AP-49's record will not find it under AP-49, and a reader of AP-28's kitchen sees a record that claims to belong to another ticket. | fix | applied on the process branch `agent/process-ap28-retro` (the check and its test seen to fail; `01-pm.md` set to `ticket: AP-28` there), with its own compliance and review |

## What was done

I read the ticket (`board/in-review/001-AP-28.md`) and the summaries of all ten records in `runs/AP-28/`. I then read
the Decisions, Findings and Workflow observations sections, the full build record, the decision's Evidence and
Conditions, and the Evidence of the review and the test. I also read `git log base..HEAD` (15 commits),
`.claude/agents/tester.md`, the first paragraph of `.claude/skills/finish/SKILL.md`, `tools/board.py` `check_records`,
`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`, AP-12 and AP-51, and the retros of AP-24, AP-48 and
AP-22, the last three tickets closed.

## Evidence

- Token sum of the records: 79874 + 26227 + 37365 + 84156 + 27585 + 95099 + 269657 + 33728 + 34732 + 63274 = 751697.
- Ticket key against folder: `for f in runs/AP-*/*.md` comparing `ticket:` with the folder name prints only
  `runs/AP-28/01-pm.md AP-49`.
- `grep -n -i "heavy\|slot" runs/AP-28/10-test.md` gives nothing. The browser cases are in its Evidence table, rows 2 to 12.
- `grep -n "^## " runs/AP-28/07-build.md` gives Summary, What was done, two broken-version sections, "What the plan
  left out" and Part B. It has no Evidence, Decisions or Workflow observations heading.
- The decider's notes to the pm were followed: `board/backlog/035-AP-51.md` "The board on main shows the tickets in
  work", and `board/backlog/002-AP-45.md` `epic: EPIC-06`.
- Timing-test history: `grep -rn takes_too_long runs/` finds AP-14, AP-18, AP-22 and AP-34, all before the AP-34 fix.
  In AP-28 it failed once, under load the tester made itself.

## Decisions and open points

- No proposal on `check_private.py` taking a file or stdin (`08-compliance.md` observation). The build met the need
  with a lasting test (`BoardPath.test_the_servers_answers_over_the_real_board_hold_nothing_private`), which is
  better than a one-off command.
- No proposal for a `blocked_by` set by the decider (`01-pm.md` observation). In this ticket the wait covered only part
  B, and a `blocked_by` on the whole ticket would have stopped part A, which was allowed to run.
- No proposal to make the plan run its absence checks against `main`. The decider caught the problem at its first look,
  and `SKILL.md` already has 1701 words.
- No deletion proposed. No rule this ticket touched turned out to be idle: the "seen to fail" rule caught the cache
  test, and the decider's file-overlap reading came from the decision file.

## Workflow observations

- Splitting the build around another ticket's merge cost a second context for part B, 162751 tokens against 106906 for
  part A. Most of part B was the page, the server branch and 24 more broken versions, so the split does not look
  wasteful. One case is not evidence for a rule.
