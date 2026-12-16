---
ticket: AP-27
stage: retro
role: supervisor
result: done
commit:
model: claude-opus-5-5
tokens_out: total 53178
started: 2026-12-16
ended: 2026-12-16
---

## Summary

A clean ticket: one plan, one decision, one build, no `block`, `change` or `fail`. About 481000 tokens are recorded.
The decider did the most useful work again. It found two refused cases that no break let through, a CV test that
would fail on any correct page, and a browser run that would have started a second lab on the shared server. The only
avoidable cost was a second compliance and review round (64339 tokens, about 13 %). The DoD screenshots are made by the
tester, so the first review could not see them. It said `merge` anyway, "on the condition that the tester's browser run
passes", although `reviewer.md` makes an unproven item blocking.

| Stage | Assessment |
|---|---|
| Product review (`01-pm.md`, no count) | Split the maintainer's request into AP-27 to AP-33 with checkable items. No token count, as in earlier pm records. |
| Plan (`02-plan.md`, 72908) | The simplest design (one file, `pushState`, hide and never reload). It grouped refused cases under shared breaks without trying each one, although the finish skill had asked for a break per case since `10b9b25`, before this plan. It scoped the CV check to "the served page", which cannot pass on a correct page. |
| Compliance at the plan (22271) | `clear`, proportionate. Its screenshot notes (no browser chrome, user name, path or private address) were carried by every later stage. |
| Plan decision (`04-plan-decision.md`, 79190) | The best record of the ticket. It checked every claimed break against `serve.py` and measured the machine. Its eight conditions were all met. Conditions 4 and 5 (page server only, one browser found by its pid file) kept the live show untouched. |
| Build (`05-build.md`, 114519) | Thorough: 10 new tests and 18 breaks, each seen to fail. It found one break of its own that passed (a second sentence with the same words) and tightened the test. It handed the tester exact facts for the browser run. |
| Compliance (`06-compliance.md`, 28485) | `clear`. It noted that the screenshots were not yet in the diff and that it had not seen them, which is correct. |
| Review (`07-review.md`, 29267) | Careful on what it could run. Its verdict, though, was `merge` with the screenshot item "Not present. Tester's.", which is a conditional merge that its own rules do not provide for. |
| Test (`08-test.md`, 70185) | `pass`, 38 cases in a real headless Chrome, served by the page server alone. It measured exactly 1 `/picture` request over the round trip and found the `//lab` fold as a note. |
| Compliance and review again (`09`, `10`; 33734, 30605) | Needed only because the screenshots and the test record arrived after the first look. The second review proves all eight items. |

Recurring from earlier retros: there is again no `test-intent` record. `admin/requests/2026-12-16-test-intent-stage.md`
is open, so nothing new is proposed. The private list is still missing (`03`, `06`, `09`), and it is covered by
`admin/requests/2026-12-14-private-list.md`. The decider again wrote `result: approved-with-conditions`, outside the
template (seen in AP-41). It stays as it is until a decider agent file exists. The AP-44 rule of one break per case was
in force and the plan did not follow it. The decider caught it, as the rule intends, so the gate worked. The pid trap of
AP-42 came back in a new form, as proposal 2 shows.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, step 2, after "...tell `compliance` that this is the look at the change.", add: "When a Definition-of-Done item is proven by something the tester makes and puts in `runs/<KEY>/` (a screenshot, a recording), start the tester alone first. Commit its record and those files, then start compliance and review on that commit." | `07-review.md` Summary: "Merge, on the condition that the tester's browser run (below) passes before the merge itself", with the item "Laptop and phone, screenshot of each" marked "Not present. Tester's." `reviewer.md`, Verdict: a finding is blocking "when an item is unproven". `06-compliance.md`: the screenshots "are not in the diff ... Compliance has not seen them". `09-compliance.md` and `10-review.md` repeat both looks on `cc3635a`, and the code is unchanged ("`git diff 2953601 HEAD -- services board .claude docs`: empty"). Cost: 64339 tokens. AP-28, AP-32 and AP-33 are UI tickets of the same page and will hit the same order. | fix | applied on branch `agent/process-ap27-retro` (c053a41), merged through its own pull request |
| 2 | `.claude/agents/tester.md`, step 3, after "Stop a process you started by its process number, never with `pkill -f` or `pgrep -f`.", add: "`$!` after `setsid` is not the program's number; start it as `setsid bash -c 'echo $$ > <pid file>; exec <command>'`." | `05-build.md`, Decisions: "`$!` after `setsid` gave a wrong pid for me". `08-test.md`, Workflow observations: "`$!` after `setsid nohup ... &` gave a pid that was not the server's; I read the real pids from `ss -ltnp`". Both stages hit it on one ticket. The AP-42 rule ("found by their pid file") says what to use, not how to write the file correctly. | fix | applied on branch `agent/process-ap27-retro` (c053a41), merged through its own pull request |
| 3 | `.claude/skills/finish/SKILL.md`, first paragraph, replace "the plan names the broken version that lets exactly that case through" with "the plan names, one row per case and never one row for a group, the broken version that lets that case through" | `04-plan-decision.md`, table row "file next to the page": "**no** for two of four cases"; its Workflow observations: "The skill's 'exactly that case' wording is easy to read as 'per row'. A short line in the plan template could ask for one row per case." The rule was on `main` (`10b9b25`) before the plan (`9f8a192`). There is no plan template, so the skill is the place. | fix | applied on branch `agent/process-ap27-retro` (c053a41), merged through its own pull request |

## What was done

I read the ticket, all ten records under `runs/AP-27/` (summaries first, then the decisions, open points and workflow
observations of each, and the decider's conditions in full), and `git log base..HEAD` (11 commits, all AP-27's, except
`a6c2a58`, the AP-26 comment that condition 8b asks for, in a commit of its own). I also read `.claude/rules/RULES.md`,
`.claude/skills/finish/SKILL.md`, `.claude/agents/reviewer.md` and `tester.md`, the list of `admin/requests/`, and the
retros of AP-44, AP-42 and AP-22 (the last three in `board/done/`), and of AP-41.

## Evidence

- Tokens by record, total 481164 (the pm record has none): plan 72908, compliance-plan 22271, plan decision 79190,
  build 114519, compliance 28485, review 29267, test 70185, compliance 33734, review 30605.
- `git log --oneline base..HEAD`: no merge commits and no other ticket's work on the branch. The AP-41 problem did not
  come back.
- `git log --graph`: `10b9b25` (which merged the AP-44 per-case rule) is the parent of `9f8a192` (the plan).
- `docs/templates/`: ticket, run record, ADR and request. There is no plan template, so the decider's suggestion goes
  to the skill (proposal 3).
- `ls .claude/agents`: no `decider.md`.

## Decisions and open points

- No proposal on the review's conditional `merge` on its own. Proposal 1 removes the order that forced it. A `change`
  verdict there would have sent the builder into a fix loop with nothing to fix.
- No proposal on the CV test's scope ("the served page" of a one-file site). The build now has a reusable `Parts`
  helper in `test_show.py` for AP-28, AP-32 and AP-33, and the decider will see the same plans.
- No proposal on the missing pm token count. The run-log tool (AP-3) owns it.

## Workflow observations

None beyond the above.
