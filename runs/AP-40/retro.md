---
ticket: AP-40
stage: retro
role: supervisor
result: done
commit:
model: claude-opus-5-5
tokens_out: total 60800
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The most expensive ticket so far: about 1270000 tokens were recorded, close to three times AP-27 or AP-42. The work
took two plans, two decisions and two build rounds. The gates worked. The second decision made the tester's real run
possible, and the tester's own cases found three faults that broke a Definition-of-Done item (the 20 MB cap) or its
intent. Two costs could have been avoided. The second round (about 333000 tokens, 26 %) came from limits that were
tested only with input the monitor writes itself. The pm's first run (91877 tokens) worked on a branch behind `main`.

| Stage | Assessment |
|---|---|
| Product review (`01-pm.md`, no count) | A clear support Task with measured facts and starting thresholds. It ranked AP-40 by a measured trend, which the board has no field for. |
| Plan (`01-plan.md`, 77220) | A sound design: a script on a timer, fixed words in every outgoing text, a clean-up limited to what the project owns. It applied the 3 GB absolute level to `/tmp` without checking its size. It named the limits (cap, one request and one push per condition) but not what else can grow against them or run beside them. It was approved holding three items only an install or a page could prove. The `finish` rule against that came during the ticket. |
| Compliance at the plan (`02`, 27582; `07`, 31839) | `clear` twice, proportionate. Its four notes were carried by the build. |
| Plan decision (`03`, 70481; `08`, 120208) | The most useful records again. `03` found the `/tmp` clash. `08` showed that the planned real `show start` would have tagged the live image and waited 840 s, past the command timeout. Conditions 1 to 5 made the tester's real run work. Both decisions passed row 16 (history cap) without asking what else fills the history. |
| Build (`04-build.md`, 217541) | Thorough on what it tested: 45 tests and 41 mutations, a committed mutation harness, an honest list of what waited for AP-22, AP-41 and the install. Every limit was tested only with the input the monitor itself produces. |
| PM and rewritten plan (`05-pm.md`, `06-plan.md`, 209162) | Correct and careful. No item was dropped, and each moved item landed word for word in AP-24, AP-25 or AP-32. 91877 of its tokens went to a first run on a branch that `main` was merged into only afterwards (`0bdc3fb`, two minutes before the pm's commit `afd77f0`). |
| Compliance (`09`, 38188; `13`, 31865) | `clear` both rounds. With the private list still empty, it read the records by eye and said so. |
| Review (`10`, 36778; `14`, 41768; `16`, 37412) | `10` reran the suites and the mutations, but its step 3 attempts were three commands that all exited 0. It said `merge` on a cap that the tester then broke with 30 MB of minute readings. `14` and `16` were sound. |
| Test (`11`, 107790; `15`, 78869) | The stage that earned its cost: about 120 cases of its own in `11`, six failures in two kinds, each with a suggested fix. `15` ran the real hold on the real daemon, with one deviation (an image built without network), and recorded it. |
| Build round 2 (`12-build.md`, 143020) | A model answer to the `finish` rule: it fixed two kinds, not six cases, said why each kind was possible, and tried every member it could find (18 state parts by 14 wrong values, every growing thing against its limit). |

Recurring from earlier retros: there is again no `test-intent` record. `admin/requests/2026-12-16-test-intent-stage.md`
is still open, so nothing new is proposed. The empty private list (`07`, `09`, `13`, `15`) is covered by
`admin/requests/2026-12-14-private-list.md`. The decider again wrote `result: approved-with-conditions`, as in AP-27,
where it was left until a decider agent file exists. Commands that outlast the 120 s foreground limit came back
(AP-42, AP-44): this time it was the mutation harness in `12-build.md` and a 200 s `sleep` in `15-test.md`.
Proposal 2 covers the harness. The `pgrep -f` and `setsid` traps of AP-42 and AP-27 did not come back. The rule
added after AP-27, that a plan proves every item before the merge, did its job here, at the cost of the pm round.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, first paragraph, after "A refusal check that passes on today's code shows nothing until that version makes it fail.", add: "For each limit the ticket promises (a size cap, one message or request per condition, one run at a time), the plan lists everything that can grow or run against it, including what the code did not write itself (a file of the wrong shape, a clock step, two runs at once), and its check feeds each one." | `11-test.md` cases 45 to 50, all **FAIL**: the 20 MB cap reached 32.5 MB because "`cap()` removes only hourly files and rotated logs, never minute readings"; five rounds at once sent "5 messages"; a state file of the wrong shape broke every later round. `12-build.md`, Kind 2: "each limit was tested with the expected input ... and because the plan named the limits but not what grows apart from them". `04-build.md`: the cap test used "13 hourly files ... three days of minute readings". `08-plan-decision.md` row 16 and `10-review.md` ("History tests, mutations ... caught") passed the same check. Cost of round 2: 143020 + 31865 + 41768 + 78869 + 37412 tokens. This is the same kind of fault as AP-44's proposal 1 (one broken version per refused case), applied to limits. | fix | applied on branch `agent/process-ap40-retro` after this ticket merges (fix 2 edits files this ticket adds), merged through its own pull request |
| 2 | `infra/monitor/seen_to_fail.py`, docstring: replace "(about a minute; it changes nothing in the checkout)" with "(several minutes, longer than a tool call's 120 s foreground limit: run it in the background and read its output when it ends; it changes nothing in the checkout)". `infra/monitor/README.md`, line 3: after "Tests: `python3 infra/monitor/test_monitor.py`" add "; seen to fail: `python3 infra/monitor/seen_to_fail.py`, in the background, several minutes" | `12-build.md`, Workflow observations: "The mutation script takes several minutes and the shell's two-minute limit moved it to the background twice; output through a pipe stays empty until the end." The harness grew from 41 to 66 mutations (`12-build.md`), so "about a minute" is now wrong. It is run in every review and test (`10`, `11`, `14`, `15`, `16`). The README does not name it at all. AP-44's proposal 2 made the same fix for `tools/tests`. | fix | applied on branch `agent/process-ap40-retro` after this ticket merges (fix 2 edits files this ticket adds), merged through its own pull request |
| 3 | `.claude/agents/pm.md`, in the description, replace "Give it its clone, the feedback in the maintainer's words and the record path." with "Give it a clone of the ticket's branch with `main` merged in, the feedback in the maintainer's words and the record path." | `05-pm.md`: `tokens_out: total 209162 (two runs: 91877 on a stale board, 117285 redone)`. `git log`: `0bdc3fb` (merge of `origin/main`) at 07:18:32, the pm's commit `afd77f0` at 07:20:37. The pm reads "every open ticket in `board/`" and reasons about AP-42 being done (`05-pm.md`), which only a current board shows. The finish skill's clone recipe does not cover the pm, and `pm.md` says nothing about the clone's state. | fix | applied on branch `agent/process-ap40-retro` after this ticket merges (fix 2 edits files this ticket adds), merged through its own pull request |

## What was done

Read the ticket (`board/in-review/001-AP-40.md`), the summaries and then the workflow observations of all seventeen
records in `runs/AP-40/`, and the bodies of `05-pm.md`, `10-review.md`, `11-test.md` and `12-build.md`. Read
`git log base..HEAD`, `.claude/rules/RULES.md`, `.claude/skills/finish/SKILL.md`, `.claude/agents/reviewer.md`,
`.claude/agents/pm.md`, `infra/monitor/README.md`, the head of `infra/monitor/seen_to_fail.py`, and the retros of the
last three closed tickets: AP-27, AP-44 and AP-42.

## Evidence

- Tokens recorded per stage (from the `tokens_out` fields): 77220, 27582, 70481, 217541, 209162, 31839, 120208, 38188,
  36778, 107790, 143020, 31865, 41768, 78869, 37412; sum 1269723. `01-pm.md` has no count.
- Round 2 (after `11-test.md` failed): `12-build.md` to `16-review.md`, 333000 tokens in all.
- `git log --format='%h %ad %s' --date=iso base..HEAD`: `f0579fa` 07:12:48, `0bdc3fb` 07:18:32 merge of `origin/main`,
  `afd77f0` 07:20:37 the pm's change.
- `grep -rn seen_to_fail --include=*.md . | grep -v runs/`: no hit outside the run records. The docstring of
  `infra/monitor/seen_to_fail.py` says "about a minute".
- `11-test.md` lines 57 to 62: cases 45 to 50 with their failures.

## Decisions and open points

- No proposal for the reviewer's thin step 3 in `10-review.md`. `reviewer.md` already asks it to "try to break the
  change: wrong input, missing files", and proposal 1 puts the same input in the plan, which the decider and the review
  check against.
- No proposal for a "proven before the merge" column in the plan (`05-pm.md`, `06-plan.md`). The `finish` skill
  already asks the plan to name, for each item, the check that proves it before the merge. The first plan came before
  that rule.
- No proposal for the decider's `result:` value or its `model: opus` short name. Both were left in AP-27 until a decider
  agent file exists.
- The disk was 86 to 87 % used during the ticket, and the monitor waits for AP-24's deploy to be installed. That is a
  product risk, not a process one. `05-pm.md` handled it with a comment on AP-24.

## Workflow observations

None beyond the proposals.
