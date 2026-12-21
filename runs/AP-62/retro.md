---
ticket: AP-62
stage: retro
role: supervisor
result: done
commit:
model: opus
tokens_out: total 77338
started: 2026-12-18
ended: 2026-12-18
---

## Summary

A P1 bug that the pm called "small and light" became a 1002-line change and cost about 648000 recorded tokens: filing
and its two board checks 118484 (18 %), plan, compliance and decision 223245 (34 %), build 184472 (28 %), the three
checks 121524 (19 %). The fix to the red test was two words; most of the rest is the CI test-file checker, written to
the `finish` skill's guard rules (bad input for every file it reads, 43 broken versions). That was worth it: writing
the broken versions found two holes nobody had named (continuation lines, folded `run: >` blocks). The decider again
did the most useful work. It found the plan's wrong close order, its substring allow-list, its wrong file count and a
check command that a hook refuses. One gap is new: the tester ran `devstate.py begin AP-62 close coordinator` and
`end` and does not say they ran against a scratch state folder. The plan and compliance had both said never to run them
against the real one.

| Stage | Assessment |
|---|---|
| Product review (`01`, 57970) | Good. It reproduced the failure on 20f3ea2 and counted the 13 test files against `ci.yml` by hand. It filed the kind (a CI step for any unrun `test_*.py`), not only the instance, and it folded in the role, template and `decision` gaps left by AP-25's retro. |
| Board checks (`02` 27875, `03` 32639) | `clear` and `merge`. The reviewer repeated the pm's reproduction and count independently. That is the point of a second agent. It found nothing to block. |
| Plan (`04`, 75750) | Right in shape (one closed vocabulary compared by tests, an allow-list in CI). Wrong in four places: close placed after deploy, although `docs/workflow.md` below the table says otherwise; substring matching, which `\|\| true` or `continue-on-error` would defeat; "18 on 0a5e255" where the true count is 13 (its own list has 13); and an `env -i ... HOME=` check that `private_data.py` denies. `finish` already asks for measured figures and hook-clean commands, but the planner read without running anything. |
| Compliance at the plan (`05`, 26355) | `clear`, with three notes. Note 1 (never run `devstate.py begin` live) was the only safety point of the ticket. The build kept it; the tester's record does not show it kept it. |
| Plan decision (`06`, 121140) | Earned its cost. It ran the counts, the test in a `--depth 1` clone and every planned command through the hooks. Its 13 conditions fixed all four faults. Conditions 2 (Roles table, `finish` step 5) and 7 to 8 (broken versions, bad input) roughly doubled the build, but only as `finish` already requires. |
| Build (`07`, 184472) | Thorough. It met all 13 conditions one by one, ran 43 broken versions from a committed script with `-B` (AP-25 proposal 3 held), produced the test-file table with `--table` so it cannot drift, and wrote a "For the pm" note on the 8 `seen_to_fail*.py` scripts. Red on base and green on the branch are both quoted. |
| Compliance (`08`, 27031), review (`09`, 38430), test (`10`, 56063) | One round on `886d670`, all three quoting CI run 50307908120 (AP-54 proposal 2 held). The review repeated the DoD proofs and found nothing the build had missed. The test ran 55 cases and named conditions 10, 11 and 13 (AP-53 proposal 3 held). It also found the checker's real limit, cases 53 and 54: a test line after `exit 0`, or inside a heredoc, in a multi-line `run: \|` block counts as run. Both make sense only as a way round the guard, so they are notes under `tester.md`. Cases 9 to 11 ran `begin` and `end` with no state folder shown (proposal 1). |

Recurring from earlier retros:
- **CI named in the checks** (AP-25 proposal 2, AP-54 proposal 2): held. All three records quote run 50307908120.
- **Decider conditions named by the tester** (AP-53 proposal 3): held.
- **Plans not measured on the code** (AP-53: "did not run today's code"; AP-54: the decider moved the setting; here: a
  count, an order and a refused command). The rule exists in `finish` (measured figures, hook-clean commands) and the
  decider enforces it every time. No new wording would change a planner that does not read it. There is no planner
  agent file yet, so there is no proposal.
- **Findings for the pm** (AP-53 proposal 1): the build's note on the `seen_to_fail*.py` scripts waits for the pm's next
  record. Not yet testable.
- **The private list is still missing** (`08`). It has an open request, so there is no proposal.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/agents/tester.md`, step 3: after "Run each case against the code as it is, in copies of your clone; work nowhere else." add "A tool whose state or cache folder lies outside the clone by default (`tools/devstate.py`: `AGENT_PERCENT_DEV_STATE`) runs with that variable set to a scratch folder, and the case row says so." | `10-test.md` cases 9 to 11: "`devstate.py begin AP-62 close coordinator`, twice", "`end AP-62 close` twice", and no mention of a state folder in the record. `tools/devstate.py` `marker_folder()` defaults to the user's state folder, which the Lab publishes. Against `04-plan.md` DoD 1 ("never by the live command (it would write the real private state)") and `05-compliance-plan.md` note 1 ("do not run `devstate.py begin` live"). | fix || applied on `agent/process-ap61-retro` (82f8b24), with that branch's compliance and review. The real state folder was checked: it does not exist on this server, so the tester wrote nothing live |
| 2 | `tools/devstate.py`, `STEPS["plan-decision"]` and `STEPS["decision"]`: replace `("plan", "rejected")` with `("plan", "sent back")`, so the Lab's verdict word matches the decider's result value `sent-back` in `docs/templates/run-record.md`. | `06-plan-decision.md` Workflow observations: "The result values in the template (`decider: … sent-back`) and in `STEPS` (`rejected`) are a third vocabulary kept in two places." `grep` finds `rejected` only at `tools/devstate.py` lines 118 and 120, and one committed record has `result: sent-back`. No test names the word. | fix || applied on this branch with a test that every result word the page maps is one the template lists, seen to fail; step 2 is repeated with new agents |

## What was done

Read the ticket `board/in-review/001-AP-62.md`; every record in `runs/AP-62/` (`01` to `10`), summaries first and
then the bodies of `04`, `06`, `07` and `10`; `git log base..HEAD` (8 commits, f92dc79 to 660ed70) with file stats;
`.claude/rules/RULES.md`; `docs/workflow.md` (path table); `.claude/agents/tester.md`; the plan paragraph of
`.claude/skills/finish/SKILL.md`; `STEPS` and `marker_folder()` in `tools/devstate.py`; and the retros of AP-54, AP-25
and AP-53.

## Evidence

- Tokens from the `tokens_out` lines: 57970 + 27875 + 32639 + 75750 + 26355 + 121140 + 184472 + 27031 + 38430 + 56063
  = 647725.
- `git log base..HEAD --stat`: `d7ddd0e` changes 12 files, +1002 / -19. Of that, `tools/check_ci_tests.py` 250,
  `tools/tests/test_check_ci_tests.py` 391, `tools/tests/seen_to_fail_ci_tests.py` 247 and `tools/devstate.py` 20.
- `grep -n "AGENT_PERCENT_DEV_STATE\|scratch\|temporary" runs/AP-62/10-test.md`: no match.
- `grep -rn "rejected\|sent-back" tools/ services/web`: only `tools/devstate.py:118` and `:120`.
- `result:` values across `runs/*/*.md`: `sent-back` 1, `approved-with-conditions` 21, `approved` 2.
- Test record cases 53 and 54 (multi-line `run: |` with `exit 0` or a heredoc) are accepted by the checker. The current
  `ci.yml` has a step that runs two test files in one block ("The show's reusable checks"), so a one-command-per-step
  rule would mean restructuring CI. Under `tester.md` these are only notes, and they get no proposal.

## Decisions and open points

- No proposal for the plan's errors. See "Recurring" above: the rule exists, and the decider enforces it.
- No proposal on the cost of the board checks (`02`, `03`, 60514 tokens with nothing blocking). Making them lighter
  would loosen a gate, and this ticket gives no evidence that they are worthless: the reviewer reproduced the claims
  independently.
- Whether cases 9 to 11 of `10-test.md` really wrote the real state folder cannot be told from the record. The retro
  works only in its clone and did not look.

## Workflow observations

- The decider's hook probe (feeding the planned commands to `private_data.py`) took one call and found the `HOME=`
  denial. That is cheap enough to stay at the decider. A planner agent file, when one is written, is the place to move it.
