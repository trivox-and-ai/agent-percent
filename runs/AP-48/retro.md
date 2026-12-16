---
ticket: AP-48
stage: retro
role: supervisor
result: done
commit:
model: opus
tokens_out: total 49275
started: 2026-12-16
ended: 2026-12-16
---

## Summary

A small bug, fixed well. The checks agreed in one round, and the tester's own reader loop found 6341 torn reads on
`base` and 0 on the commit. The decider did the most useful work. The plan's tests could have passed with nothing
stopped, they raised an error where the ticket is about a kill, and they missed the same fault in `admin/requests/`.
About 532000 tokens are recorded. Of these, 156732 went to the first pick under the new re-prioritisation rule (the pm
and the checks of its rerank), and 145124 to the plan and its decision for a change to one helper.

| Stage | Assessment |
|---|---|
| Pick (`01-pm.md`, 96503) | This was the first pick under the admin session's re-prioritisation rule, and it was thorough. It counted product against support, moved two tickets up for stated reasons and named the next five. It applied a rule that no document holds, "one heavy job at a time, light work beside it", and took AP-24 out of rank order beside AP-48. `docs/workflow.md` line 71 still says "One ticket in build at a time". The record said so openly. |
| Compliance and review of the rerank (25094, 35135) | `clear` and `merge`. The review checked that 26 of the renamed files were pure renames. That work exists only because `board.py rank` renumbers the whole column. It also flagged the unwritten heavy/light rule. |
| Plan (`04-plan.md`, 71739) | It named the kind of fault, listed every write in `monitor.py` and chose one helper. It had four weak points: a stop that never fires once the fix is in, a raised `OSError` treated as a kill, a wrong claim about `cap()`, and an impossible test 6 mutation. It also said that nothing reads `admin/requests/` before `file-requests` ends. |
| Compliance at the plan (23259) | `clear`, proportionate. Its note 1 (outbox leftovers) became decision condition 3. |
| Plan decision (`06-plan-decision.md`, 73385) | The stage that earned its cost. It checked every write line by line. It found that a mutation on `main` cannot show whether a stop fires on the fixed code. It extended the fix to `admin/requests/` and asked for an independent reader loop. All seven conditions can be checked, and all were met. |
| Build (`07-build.md`, 106359) | Met every condition. It simulated the kill with an exception the clean-up does not catch, added ten mutations that were all caught, and wrote an honest "What this cannot prove". |
| Compliance, review, test (26317, 31914, 42703) | Agreed in one round on `a58287d`, after `main` was merged in. The review and the test each wrote a reader loop of their own. The test's 15 cases cover symlinks, read-only folders and stale `.tmp` files. `09-review.md` departs from the template: it has a stray `tokens_in:` field and no What was done or Workflow observations section. |

Recurring from earlier retros: the private list is missing again (`02-compliance-board.md`). It has an open request,
so no proposal. There is no `test-intent` record, which is covered by `admin/requests/2026-12-16-test-intent-stage.md`.
An empty `model:` did not come back now that `board.py` refuses it (AP-43 proposal 2). The rule about broken versions
(AP-44 proposal 1) was in place, yet the plan's checks still had a gap that the rule does not cover: a stub that
never fires after the fix.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, first paragraph, after "A refusal check that passes on today's code shows nothing until that version makes it fail.", add: "A test that stops, breaks or fakes a step counts how often its stop fired and asserts that it did: seeing it fail on the old code does not show that it still fires on the new. A kill or crash is simulated so that the code's own clean-up does not run, not by an error the code catches." | `06-plan-decision.md`: "The tests could pass with nothing stopped ... The tests on `main` (1, 3, 4) would still fail correctly, so seeing them fail there does not catch this", and "A raised `OSError` is not a kill ... They do not test what a kill leaves behind". Conditions 1 and 2 repaired this. `07-build.md`: "the plan's tests raised only `OSError`, which tests the clean-up path alone." AP-18 had a test of the same kind that passed with the guard removed (AP-44 retro). | fix | applied on branch `agent/process-ap48-retro`, merged through its own pull request |
| 2 | Maintainer, in the admin dialogue: decide whether "one heavy job (real docker, the show, a deploy) at a time, light work beside it" replaces "One ticket in build at a time until there is a reason for more" in `docs/workflow.md` line 71. Record the answer as a dated decision. Until then, `STATUS.md` lines 20 to 21 state a rule that no decision carries. | `01-pm.md`, Decisions: the rule "came to me from the coordinator as how the line runs. `docs/workflow.md` still says 'One ticket in build at a time'". `03-review-board.md`: "A foreman following the rank would take AP-25 first. The rule should be written or the rank made to match." Commit `42c713d`: "start the build (rank 2 in progress, beside AP-24)". `grep -ri heavy docs/ admin/sessions/ .claude/` finds nothing. Allowing two builds at a time loosens a stated limit. | maintainer | written as `admin/requests/2026-12-16-heavy-and-light-builds.md` on branch `agent/process-ap48-retro`; the maintainer was also asked in the admin dialogue |
| 3 | `board/backlog/013-AP-30.md` (the board tool keeps impact and complexity): add a comment that asks for two Definition-of-Done items. (a) `board.py rank` moves one ticket without renaming the others when a free number exists, or the numbering leaves gaps. (b) The complexity field can say heavy or light, so that the pick and later the foreman read it from the ticket and not from each plan. | `01-pm.md`, Workflow observations: "Moving one ticket between two adjacent numbers rewrote 30 file names" and "The board has no field for heavy or light. The pick had to infer it from each plan." `03-review-board.md` repeats the 30 renames and had to prove that 26 files were pure renames. `runs/AP-24/08-pm.md` asked for `--rank` on `new`. | ticket | comment added to AP-30 on branch `agent/process-ap48-retro` |
| 4 | `docs/templates/run-record.md`: add `plan-decision` to the `stage:` comment. Add `decider: approved \| approved-with-conditions \| sent-back` to the `result:` comment. | 17 records already use `stage: plan-decision`, 19 use `result: approved-with-conditions` and 2 use `sent-back` (`grep -h '^result:\|^stage:' runs/*/*decision*.md`). The template lists none of them, including `06-plan-decision.md` of this ticket. | fix | applied on branch `agent/process-ap48-retro` |

## What was done

Read the ticket `board/in-review/001-AP-48.md` and the summaries, then the bodies, of `runs/AP-48/01-pm.md` to
`10-test.md`. Read `git log base..HEAD` (eight commits, `a333c13` to `a9dda4a`, with the merge of `main` at `a58287d`),
`.claude/rules/RULES.md`, the first part of `.claude/skills/finish/SKILL.md`, `docs/workflow.md` "Choosing the next
ticket", `docs/templates/run-record.md`, `board/README.md` and the retros of AP-44, AP-43 and AP-42.

## Evidence

- Tokens by record: 96503, 25094, 35135, 71739, 23259, 73385, 106359, 26317, 31914 and 42703, about 532400 in all.
- `grep -rn -i heavy admin/sessions/ docs/ .claude/` gives no output. `STATUS.md` lines 20 to 21 hold the rule.
- `docs/workflow.md` lines 70 to 71: "One ticket in build at a time until there is a reason for more."
- `grep -h '^result:\|^stage:' runs/*/*decision*.md | sort | uniq -c` gives 19 `approved-with-conditions`, 2
  `sent-back`, 17 `plan-decision` and 4 `plan`.
- `tools/board.py` line 246 refuses an empty `model` or `tokens_out` in a check record. No AP-48 record has one.

## Decisions and open points

- The reader loop was written three times, by the build, the review and the test. Decision condition 7 asked the
  tester for an independent one, so committing it as a shared script would weaken that. No proposal.
- The test's note that a killed filing leaves `admin/requests/<name>.md.tmp`, which a broad `git add` could commit, is
  about the product, not the process. RULES §5 already forbids `git add -A`. It is left to the reviewer's judgement and
  is not a proposal.
- Three of the full checks, 60229 tokens in all, went to a board rerank. RULES §3 requires compliance on every change.
  Making that lighter would loosen a gate, and one pick is not enough evidence to ask for it.

## Workflow observations

None beyond the proposals.
