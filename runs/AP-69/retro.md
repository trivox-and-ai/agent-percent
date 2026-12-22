---
ticket: AP-69
stage: retro
role: supervisor
result: done
commit:
model: opus
tokens_out: total 50749
started: 2026-12-22
ended: 2026-12-22
---

## Summary

A sound fix, for 780673 recorded tokens (plan, its compliance and decision 38 %, build 23 %, checks 24 %), but in two rounds of
test: the decider gave the tester a run against GitHub that `tester.md` forbids, so the first test (59107 tokens, 8 %) could
only fail. Again no checker was given the CI run, although a green one existed on the checked commit.

| Stage | Assessment |
|---|---|
| Product review (`01`, 116013) | Made three items stricter with measured reasons (the eight old branches, the share of descriptions in the answer). The second test of item 3 came from it and is what forced the memory design. |
| Plan (`02`, 150562) | Right design; it saw that a smaller page alone keeps new branches in the backlog. Two faults the decision found: `read(65536)` does not bound a trickle, and the one-branch check would fail on 2455557 for another reason. |
| Compliance at the plan (`03`, 32042) | `clear`. |
| Plan decision (`04`, 116031) | Earned its cost: it measured the trickle (8.4 s against a 2 s deadline) and the `--heads` effect before ruling. Its condition 8 gave the tester a call to GitHub and was checked against the hooks only, not against `tester.md`. |
| Build (`05`, 181692) | Thorough: 52 broken versions in a committed script, the hand run with the size of the answer. Two empty starts from a stand-in that did not read its arguments as the script does. |
| Compliance (`06`, 27212) | `clear`; no CI run named. |
| Review (`07`, 43705) | `merge`. Repeated the tests after the merge from `main`, the 52 broken versions and the hand run itself; answered the decision's "What would make me revisit" (AP-55 proposal 3 held). No CI run named, and the reviewer did not look it up. |
| Test (`08`, 59107) | `fail`, correctly: item 6 needs a call its rules forbid, and the caller had not allowed it. The other 59 cases all held. |
| Test (`09`, 54309) | `pass`, with the caller's word to reach GitHub, which `tester.md` gives no caller the power to grant. It did not measure the answer's size and relies on the builder's figure. |

**What the review caught that the build should have:** nothing. **What it missed:** the missing CI run (proposal 3).

**Rules ignored or unclear:** `finish` step 1 ("The prompt of each of the three agents in step 2 names the CI run and its
conclusion") was not followed for any of the four checkers. `finish`'s plan paragraph asks for a check "the tester can run in its own
clone with its own permissions", but tells the decider to check commands against the hooks only; the tester's own rules were
missed (proposals 1 and 2).

Recurring from earlier retros:
- **CI before the checks** (AP-66 proposals 1 and 2; held in AP-68 and AP-55): missed again. Proposal 3.
- **A proof that only the builder made** (AP-55 proposal 2): avoided by design here; condition 8 gave the run to the tester, and that is
  what met the tester's ban.
- **The decision's revisit lines** (AP-55 proposal 3): held in the review.
- **The decider's conditions named by the tester** (AP-53): held in both test records.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/agents/tester.md`, step 3: replace "Never push or call an outside service." with "Never push. Call an outside service only for a run that a condition of the latest `*plan-decision.md` gives to the tester, read-only and without a login, no more often than the condition says, and only when your caller says so; the record names each call." This turns a ban into a ban with an exception, so the maintainer decides. If it is refused, a decider must not give such a run to the tester (proposal 2 makes the decider check it), and the reviewer makes it instead. | `08`: "the tester's rules forbid a call to an outside service, and the caller did not allow it". `09` made the call with the caller's word, which today's text does not allow anyone to give. `04` ruling 4 allowed the run "once by the builder and once by the tester". The commit message of ff24988 says "The first tester was not told it may reach GitHub". | maintainer |  request: `admin/requests/2026-12-22-tester-outside-call.md`. Not applied. Until it is answered no tester is given an outside call. |
| 2 | `.claude/skills/finish/SKILL.md`, the plan paragraph: replace "and the decider checks each command it sets as a condition against them." with "and the decider checks each command it sets as a condition against them and against the rules of the agent it gives the command to (`.claude/agents/<role>.md`)." | `04`, "Checked against the finish skill's first paragraph": "I gave the command of condition 8 to each hook script in `.claude/hooks/` and none refused it". The ban it missed is in `tester.md` step 3. The result was one wasted test round, 59107 tokens. | fix |  accepted: applied on a process branch after this merge, with its own checks. |
| 3 | `.claude/agents/reviewer.md`, the last paragraph: replace "If your prompt names the CI run and its conclusion, quote them under Evidence." with "Quote the CI run on the checked commit and its conclusion under Evidence. If your prompt names none, find it with `gh run list --commit <hash>`; without a successful run on that commit the finding is blocking." | `06`: "The CI run was not named in the prompt; not quoted." `08` and `09` the same; `07` does not mention CI. Looked up for this retro: run 51036439893 on 3ae24e8 succeeded, so the gate held by luck and no record shows it. AP-66 ran its checks with no CI run at all. Only the reviewer of the three may reach GitHub today. | fix |  accepted: applied on a process branch after this merge, with its own checks. |

## What was done

Read the ticket, the nine records of `runs/AP-69/` (summaries first, then the workflow observations, the decision whole, and the
evidence of both test records), the commits from `base` to ff24988, `.claude/rules/RULES.md`, the `finish` skill's plan paragraph and
steps 1 and 2, `.claude/agents/tester.md` step 3, `.claude/agents/reviewer.md` and the CI line of `.claude/agents/compliance.md`, and
the retros of AP-55, AP-68 and AP-66.

## Evidence

- Tokens from the records: `01` 116013, `02` 150562, `03` 32042, `04` 116031, `05` 181692, `06` 27212, `07` 43705, `08` 59107, `09`
  54309; total 780673.
- `gh run list --branch agent/AP-69-board-status-answer-size`: run 51036439893 on 3ae24e80f4026b4a819548c299f0f0c4f9e4ea6f, `success`,
  created 2026-12-22T10:39:48Z; run 51040431612 on ff24988 (the records commit), not finished when read. Pull request 68, open.
- `grep -n "outside service" .claude/agents/*.md`: only `tester.md:26`, "Never push or call an outside service."
- `.claude/agents/reviewer.md:45` and `.claude/agents/compliance.md:42` both make the CI quote conditional on the prompt.

## Decisions and open points

- Not proposed: a rule that a fake of an outside service is given a real answer's size (`02`'s observation). The `finish` skill already
  asks for "everything that can grow against" each limit; AP-61's plan missed growth over time, and a second wording would not have
  caught it better.
- Not proposed: moving the job's tests out of `services/runner/` to spare a show restart (`02`). The decider accepted the one restart,
  and AP-36 already concerns how these tests run.
- Not proposed: the alarm for a status job that keeps failing (`01`). The `pm` named AP-63 as the place to decide it.
- Proposal 3 does not hold this merge: the green run on the checked commit exists.

## Workflow observations

None beyond the above.
