---
ticket: AP-18
stage: retro
role: supervisor
result: done
commit:
model: claude-opus-5-5
tokens_in:
tokens_out: total 72972
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The product exists and the checks did real work: round 1 caught a test that could not fail and an out-of-date Definition
of Done. Round 2 is the weak spot. All three checks agreed, but the review accepted the agent's behaviour on evidence
from older code on another machine. The first live run on the server then found four kinds of fault. Round 3 "agreed"
too, but the test left one item unrun, and two items stay unticked. `tools/board.py` refuses `done`, so the agreement
cannot close the ticket.

| Stage | Assessment |
|---|---|
| Plan 1, compliance at the plan 1 | Sound, but replaced within a day: the maintainer wanted a page, not a video player. The pm's product review that followed cost 98400 tokens. |
| Plan 2, compliance at the plan 2 | Clear and short (21736). Its "this computer only" was overtaken by the decision on the first server. That decision did not rewrite the ticket in progress, though `RULES.md` §7 already asks for a grep of `board/`. |
| Build 1 (`06-build.md`) | A working agent, lab and page, with 15 live ideas. The record was written a day late, after the move to the server, and the Definition of Done was left stale. |
| Round 1: compliance, review, test | Compliance `clear` (41103 tokens). Review `change` (29610) and test `fail` (82154) were both right: unproven items, a usage-limit test that passed with the guard removed, leaking picture slots. |
| pm (`10-pm.md`) | Good value (37723). It rewrote one superseded item to match the decision and moved the stranger test to AP-21 word for word, without weakening anything. |
| Build 2 (`11-build.md`) | 203864 tokens. Fixes by kind, and a reusable mutation script that both reviews later praised. The agent was not run. |
| Round 2: compliance, review, test | All agreed (29282, 42446, 86813), so by the finish skill the ticket would have merged. The review took the agent-loop items "as in review 1", although `agent.py` had changed. The test could run neither `show start` nor a browser. The live run that followed found four kinds of fault: fixed waits that only hold on an idle computer, an abandoned idea losing its tokens and number, lab limits taken from the caller's environment, and a death called "further than ever". |
| Build 3 (`15-build.md`) | The best record of the ticket: one root cause for all four kinds, with every fixed time limit in the code judged in turn. It recorded no token count, and the second live run (55230 tokens, three ideas to the end) gave the proof. |
| Round 3: compliance, review, test | Compliance `clear` (28677, model field empty). Review `merge` (33911). Test `pass` (112716) with row 50, the ADR-003 time from the real engine, not run. The two items the checks could not run on this shared server stay open. |

Recurring from earlier retros: every review again lists more than a dozen files from the server move and the pm rule
that no item needs. This is within the current wording of the finish skill (own commits, same branch), but each
reviewer pays for it. Every compliance look again notes the missing private list. Its request,
`admin/requests/2026-12-14-private-list.md`, exists and is still open, so neither gets a new proposal.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/agents/reviewer.md`, end of step 2, add: "Evidence from a run counts only for the code and the machine it ran on. When the diff since that run touches the code it exercised, or the run was on another machine, the item is unproven until it is run again; name the run it needs." | `13-review.md` accepts the agent-loop items "as in review 1". `11-build.md` changed `agent.py` and says "the agent was not run (no model call in this build)". The round-1 run was on the maintainer's computer, before the move. The next run, on the server (`evidence/live-run/summary.txt`), saw an idea abandoned after 400 s with its tokens unrecorded, against items 1, 3 and 5. | fix || applied: `.claude/agents/reviewer.md` step 2 |
| 2 | `.claude/agents/tester.md`, Result paragraph, after "A case you could not run is not a pass; say so.", add: "If a Definition-of-Done item that a command could prove was not run, the result is `fail`: name the item as not run and what running it needs." | `18-test.md` says `pass` with row 50 (time by the ADR-003 rule from the real engine) "not run". `14-test.md` says `pass` without `show start` or a browser. After round 3, `555090c` ticks 11 of 13 items, and `tools/board.py` (line 260) refuses `done` with unticked items. So the finish skill's "agree" was reached on a ticket that cannot close. | fix || applied: `.claude/agents/tester.md`, Result |
| 3 | `services/runner/show`, line 18: take the lab's container name from `LAB_NAME`, default `agent-percent-lab`, and take the page port and results folder from the environment in the same way, so a copy can run beside the service. In `.claude/skills/finish/SKILL.md`, step 2, after "Do not describe the change to any of them.", add: "When an item can be proven only by a running service, tell the tester it may start one instance of its own under its own name, and when the shared computer can bear it." | `09-test.md`: `show stop` in a clone removes the service's container, "the script could take the name from the environment". `14-test.md`: `show start` was not run because "it needs the port and container name of the running service". `18-test.md`: the engine "exists only in the lab container, which was not to be started". The two open items are exactly these. | fix || split. The skill part applied (`finish/SKILL.md` step 2: the tester may run one instance of its own, today by stopping the service and starting it again). The code part (names, port and results folder of `show` from the environment) went into the Definition of Done of AP-36, the full regression suite, which needs the same; it touches `show`, which AP-22 rewrites next |
| 4 | `.claude/agents/tester.md`, step 3, add: "Stop a process you started by its process number, never with `pkill -f` or `pgrep -f`." | `14-test.md`: a `pkill -f` pattern ended the tester's own shell once. `18-test.md`: it did so twice. Both records ask for this. | fix || applied: `.claude/agents/tester.md` step 3 |
| 5 | `docs/templates/run-record.md`: delete the line `tokens_in:`. The run-log tool (AP-3) can add the field back when it fills it. | `tokens_in:` is empty in all 91 records under `runs/`, of every ticket. The finish skill fills only `tokens_out`, and the agents are told to leave token fields empty. | fix || applied: `docs/templates/run-record.md`; existing records keep their empty field |

## What was done

Read the ticket, all 18 stage records of `runs/AP-18/` (summary and workflow observations first, then the bodies of
`11`, `13`, `15`, `17` and `18`), the two live-run summaries, `git log base..HEAD` (22 commits), `RULES.md`, the finish
skill, `.claude/agents/reviewer.md` and `tester.md`, the `ready` and `move` paths of `tools/board.py`, line 18 of
`services/runner/show`, and the retros of AP-1, AP-14 and AP-17.

## Evidence

- `git show 555090c -- board`: 11 items ticked. "One command starts it ..." and "Every attempt is timed by the rule of ADR-003 ..." stay `- [ ]`.
- `git show 03c741c --stat`: round 2 "compliance clear, review merge, test pass" ticked no item.
- `tools/board.py` lines 258-262: moving to `done` raises "has open Definition-of-Done items" while any item is unticked.
- `grep -rln '^tokens_in:$' runs | wc -l` gives 91, and no record has a value.
- Tokens recorded for AP-18 stages: 848435 in total. The plans and builds 1 and 3 have none. The operational agent used 237445 (live run on the maintainer's computer) and 55230 (second live run on the server); the first live run on the server was not counted.

## Decisions and open points

- No proposal on decision propagation (`10-pm.md`): `RULES.md` §7 already names `board/`. It was skipped once, not unclear.
- `17-review.md` asks for a decision line on `LAB_RAISE`. The script names its limit ("stops mistakes"), and the override
  was added at the same time as the limits it lifts. There is no evidence of misuse, so no proposal.

## Workflow observations

The finish skill treats agreement as the end of the loop. Here, agreement came twice on code whose central behaviour no
independent check could run on this shared server. Proposals 1 to 3 make that visible as a `fail` and give the tester
the means to run what the items need.
