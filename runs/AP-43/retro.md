---
ticket: AP-43
stage: retro
role: supervisor
result: done
commit: d060751
model: opus
tokens_out: total 48228
started: 2026-12-16
ended: 2026-12-16
---

## Summary

A sound ticket that took one round more than it needed. All nine README faults were fixed or answered, and every
check was seen to fail. The decider caught the narrow checks and the proofs that had been passed to AP-24. Round 1 was
lost because compliance, review and test all agreed on `7f47eac` before CI had run. CI then failed: the README test
expanded `~` to the runner's real home. On this server that home is the live show's checkout, so the test passed there
for the wrong reason. About 704000 tokens are recorded. Round 2 of the checks cost 132050 of them, and the second build
pass is only partly counted.

| Stage | Assessment |
|---|---|
| Plan (`01-plan.md`, 65418) | Clear mapping of F1 to F9 to a script, `show-checkout` or the README. It was too narrow in four places (a deny-list for F4, a hand-picked command list, the first outage only, a stand-in made by copying live pid files). It sent two proofs to AP-24, which will never run the cutover. |
| Compliance at the plan (22448) | `clear`, proportionate. It noted the missing private list again. That has an open request. |
| Plan decision (`03-plan-decision.md`, 90322) | The stage that earned its cost. Its eleven conditions turned the narrow checks into allow-lists, kept F8 in this ticket, and moved two real items to AP-24 word for word in a commit of their own. |
| Build (`04-build.md`, 180492) | The most expensive stage, and thorough: 23 broken versions, each seen to fail, and the live state was equal before and after. It did not see CI before handing over ("Condition 11's CI run is not done"). |
| Round 1: compliance, review, test (27990, 40049, 77984) | All three agreed. The review wrote "CI on the branch is not yet seen ... it runs the same commands" and said `merge`. Neither the review nor the test ran the tests as CI sees them (with an empty home). The test's notes found two real faults in `downtime`. The review's `model:` is empty. |
| Build, second pass (`08-build.md`, 67550 plus an uncounted round) | A good record of the kind of fault: why it was possible, a guard that keeps every command and path inside the temporary folder, and the other two test files fixed the same way. It also folded in the tester's `downtime` notes. The record does not follow the template (no Evidence or Workflow observations sections; a `commit:` on a build). |
| Round 2: compliance, review, test (31326, 39944, 60780) | Agreed. The review made a break of its own and saw it fail. The test ran the 52 tests twice, once with an empty temporary home. |

Recurring from earlier retros: AP-42 proposal 4 (fill `model:` when it is empty) is in the `finish` skill (`95155b9`,
on `main` before this ticket's round 1), and `06-review.md` still has an empty `model:`. That is the third time, after
AP-18 and AP-42, so the rule needs a check, not more wording (proposal 2). Two other problems came back and are
already covered: the hook friction on commands that name `HOME=` (`04-build.md`, `07-test.md`, `11-test.md`) and the
missing private list (`02`, `05` and `09-compliance.md`). AP-41's retro left the hook alone because changing it would
loosen a guard, and the private list has an open request, so neither gets a proposal. The order problem of AP-27
(evidence files) does not apply here.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, step 1, after "Commit, push, open the pull request.", add: "Wait for CI on that commit before step 2. A red CI is a failed build: fix the kind of fault as in step 2 and push again. No check starts on a commit CI has not passed." | `04-build.md` Summary: "Condition 11's CI run is not done: it comes when the coordinator pushes." `06-review.md` line 49: "CI on the branch is not yet seen (the builder says so); it runs the same commands", and the verdict was `merge`. Commit `c1ca4b6`: "compliance clear, review merge, test pass, CI failed". `08-build.md`: the test "passed here for the wrong reason and could have run a README command inside the live show". Round 2 of the checks cost 132050 tokens (31326 + 39944 + 60780). CI has `timeout-minutes: 5` (`.github/workflows/ci.yml`). | fix | applied on branch `agent/process-ap43-retro` (139aaca), merged through its own pull request |
| 2 | `tools/board.py`, `check_records`, after `latest = self.latest(key, stage, wanted)`: refuse when `latest.get("model")` or `latest.get("tokens_out")` is empty ("`<name>` has no model or token count"), and add a case to `--self-test` that fails on a check record with an empty `model:`. In `.claude/skills/finish/SKILL.md`, the last paragraph can then drop ", and, when `model:` is empty, the model it ran on", because `ready` enforces it. | `06-review.md`: `model:` is empty. The skill line that asks for it came in with `95155b9` (2026-12-16 00:27), before round 1 (`7f47eac`, 07:55). Seen before in AP-18 (compliance) and AP-42 (`06-review.md`, proposal 4). A rule that was ignored three times belongs in the tool (`RULES.md` §6). | fix | built with tests on branch `agent/process-ap43-retro`, merged through its own pull request with compliance, review and test |
| 3 | `.claude/skills/finish/SKILL.md`, first paragraph, replace "is moved word for word to a follow-up ticket before the build" with "is moved word for word into the Definition of Done of a follow-up ticket whose own work runs that check, before the build; the same holds for any proof the plan leaves to another ticket" | `01-plan.md` Summary: "The steps that stop the live service are proven by the next real deploy (AP-24), not here." `03-plan-decision.md`, lines 44 to 45: the plan's "two deferrals to AP-24 point at work no one will do", and its Workflow observations: "The plan pushed two proofs to a ticket that does not hold them ... The same discipline should apply to a plan's proof claims, not only to Definition-of-Done items." Conditions 7 and 9 had to repair this. | fix | applied on branch `agent/process-ap43-retro` (139aaca), merged through its own pull request |

## What was done

I read the ticket and all eleven records under `runs/AP-43/`, summaries first, then the decisions and workflow
observations of each. I also read `git log base..HEAD` (14 commits, with timestamps), `.claude/rules/RULES.md`,
`.claude/skills/finish/SKILL.md`, `check_records` and `ready` in `tools/board.py`, `.github/workflows/ci.yml`, AP-3,
and the retros of the last three closed tickets (AP-27, AP-44, AP-42) plus AP-41.

## Evidence

- Tokens by record, total 704303: plan 65418, compliance-plan 22448, plan decision 90322, build 180492, compliance
  27990, review 40049, test 77984, build 67550 ("and the downtime round, not counted"), compliance 31326, review 39944,
  test 60780.
- `git log --format='%h %ci %s' base..HEAD`: `7f47eac` 07:55:25 (in review), `18fb5ab` 08:00:04 (CI fix), round-1
  records committed in `c1ca4b6` at 08:02 with "CI failed". The only merge is from `origin/main` (`94ba066`), and AP-24's
  items are in a commit of their own (`cdfbc57`).
- `git log -- .claude/skills/finish/SKILL.md`: `95155b9` (the `model:` rule) is dated 2026-12-16 00:27, before the
  ticket's build.
- `grep -n CI .claude/skills/finish/SKILL.md`: CI is named only in steps 5 and 6 (close and merge), not before the checks.
- `tools/board.py` `check_records` reads `result` and `commit` of each check record and nothing else.

## Decisions and open points

- No proposal on the decider's note about live pid files in a stand-in. The gate caught it at the plan (condition 6),
  and one more line in every tester's prompt is not justified by a single case.
- No proposal on `08-build.md` and `10-review.md` leaving out template sections. The template already asks for them,
  and nothing was lost.
- Proposal 2 overlaps AP-3, whose run-log tool will fill `model` and `tokens_out`. The check in `ready` is still worth
  having now and stays valid after AP-3.

## Workflow observations

None beyond the above.
