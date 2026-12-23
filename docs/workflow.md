---
title: Agent% workflow
status: draft
owner: the supervisor
last_updated: 2026-12-23
---

# Workflow: stages, owners, exit criteria

One ticket travels this path. Every stage is done by the named agent, ends with a run record under
`runs/<KEY>/`, and starts only through `/run <KEY>`. This is the design; the skills, agents and guards that
enforce it are tickets AP-2, AP-3 and AP-6.

| # | Stage | Owner | Output | Exit criterion | Column |
|---|---|---|---|---|---|
| 1 | Intake | anyone: an agent, the admin dialogue, chat triage | ticket with type, Problem, Definition of Done | at least one checkable DoD item | backlog |
| 2 | Product review | `pm` | acceptance, a fix round, a split, or the ticket parked; priority; `ui:` set | accepted; above about 12 DoD items it is split first | backlog |
| 3 | Architecture (only when structure, stack, hosting or data changes) | `architect` proposes, `decider` picks | options with pros and cons, an ADR | ADR accepted by the decider | todo |
| 4 | Design (only when something is seen: site, overlay, video) | `designer` proposes, `decider` picks | prototype or mock, notes | design accepted by the decider | todo |
| 5 | Test intent | `tester` | per DoD item: what must be proven, the kind of proof, what the build must expose | every DoD item has an intent | todo |
| 6 | Plan | `developer` proposes, `decider` approves | implementation plan | plan approved by the decider; the plan and the decision name `.claude/skills/finish/SKILL.md` as read and check the plan against its first paragraph | todo |
| 7 | Compliance, first look | `compliance` | what private, outside or licensed things the plan touches, where each ends up, what it can do without | `clear`; `block` loops to 6; the board tool starts no ticket without it | todo |
| 8 | Build | `developer` | branch, focused commits, unit tests, docs, a happy-path run | checks clean, run record written | in-progress |
| 9 | Compliance, second look | `compliance` | the finished change, its records and evidence: does anything get out that should not | `clear`; `block` loops to 8 whatever the others say | in-review |
| 10 | Review | `reviewer` | DoD complete? anything unnecessary? verdict merge / change / park | `merge`; `change` loops to 8 | in-review |
| 11 | Test | `tester` | exact cases written against the code as built, run, evidence per DoD item | all DoD items ticked with evidence, CI green; `fail` loops to 8 | in-review |
| 12 | Deploy | the deploy timer (later the `foreman`, through the same command) | merged `main` taken into the show's own checkout, only what changed restarted, four health parts, rollback to the last good commit | the change is live and healthy, or rolled back, raised as an alarm and the ticket reopened | done |
| 13 | Close | `/ticket move <KEY> done` | ticket in done | retro triggered | done |
| 14 | Retro | `supervisor` | assessment of each stage, ranked proposals for rules, skills, agents, guards, tools | each proposal applied, ticketed, sent to the admin dialogue, or dropped with a reason | done |

Compliance (9), review (10) and test (11), retro (14) and close (13) run in that order inside the ticket's pull request,
through the `finish` skill, and the merge completes the close. The merge needs no person once compliance, reviewer and
tester agree on the same code; `tools/board.py` refuses to close a ticket otherwise.

The Column above is true on the ticket's own branch, where `tools/board.py move` changes it in the commit that starts
the stage; `main` learns it only at the merge. The live board shows an open ticket in the column of its pushed branch
where that is further along (`infra/prod-server/board-status`, AP-61,
`docs/decisions/2026-12-18-board-columns-from-pushed-branches.md`), within 900 seconds of the push
(`infra/prod-server/board-lag`, AP-63).

The page's Agentic Lab shows which agent works on which ticket and stage (AP-25). A run record marks the end of a stage,
never its start, so whoever starts a stage agent marks it: `python3 tools/devstate.py begin <KEY> <stage> <role>`
before, and `python3 tools/devstate.py end <KEY> <stage>` after (a record of that stage also ends it). Marking is for
the viewer only: a refused or failing `begin` or `end` is noted in the record and the stage goes on, and no gate
depends on it. Until the run-log tool (AP-3) or the foreman (AP-8) writes the marks, a stage nobody marked shows as
"no stage is running".

Releases are rolling (`docs/decisions/2026-12-17-rolling-release.md`): every merge into `main` goes live by itself,
and there are no release candidates. The deploy (12) runs after the merge, by itself (AP-24, `infra/prod-server/README.md`). A user timer on the server looks
at the public repository every five minutes and runs `infra/prod-server/deploy auto`: it brings the show's own checkout
to the newest `main`, restarts only what the change touches (nothing, the page, or the show), and checks four health
parts within 120 s: the page answers under its host name, the live search reaches a client, the lab's container runs
the image of the deployed commit, and the show reports that commit. A failed check rolls back by itself to the last
commit that passed one, never tries the failed commit again by itself, and raises an alarm that the admin session shows
at its start; the admin session reopens the ticket whose merge failed. Later the foreman starts the same command.

## Roles

| Role | Does | Never does |
|---|---|---|
| `pm` | accepts, splits, ranks, rewrites and cancels; turns the maintainer's feedback into the board; ranks by what a viewer would notice | writes solutions into a Story |
| `compliance` | privacy, credentials, outside data, licences, platform terms, spend; can stop any ticket | repeats a private value it found; waves a doubt through |
| `architect` | options with pros and cons, ADR drafts | picks its own option |
| `designer` | what the viewer sees: site, overlay, video look | approves its own design |
| `tester` | intent before the build, cases after it | writes cases before the code exists |
| `planner` | writes a ticket's plan when the developer hands that stage to an agent of its own | builds or approves its own plan |
| `developer` | plans and builds | reviews its own diff |
| `reviewer` | missing and extra, against the DoD and the plan | fixes what it finds |
| `decider` | decides on another agent's proposal and records why | proposes |
| `supervisor` | the retro; improves the process | judges anything but the process |
| `foreman` | takes the ticket the `pm` names before each pick, starts `/run`, deploys | decides inside a stage |
| `coordinator` | the session that runs the `finish` skill: starts the checking agents, closes the ticket (13) and merges it | writes a verdict, a test result, a compliance result or the retro |

## The decider

Where the baseline workflow stopped for a person, the decider decides. Its record names the proposal, the
options it considered, the choice and the reason, and what would make it revisit the choice. It runs with a
fresh context and reads only the proposal and the ticket, so that it cannot be talked into the proposer's
framing by the proposer's transcript. A decider that cannot choose escalates; it does not flip a coin.

A plan decision that sends work to a worker PC, or could, records where the work runs and how a worker job that
starts a container or builds an image relates to the server's heavy slot: beside it, holding it, a slot per worker, or
another strategy the plan argues for. It gives the reason in that case's terms: what the job reads or writes on the
server while it runs, its load there, what else runs, whether the worker is idle, and what a failure costs the live show.
There is no default (`docs/decisions/2026-12-23-worker-jobs-heavy-slot-per-case.md`). On the server itself, one heavy
job at a time still holds.

## Escalation

The list is in `RULES.md` §4. A request is one file in `admin/requests/` from the template: what is needed,
why, what it costs, what is blocked, and the cheapest alternative. The ticket gets `blocked_by:
request/<file>`. The foreman skips blocked tickets. The maintainer answers in the admin dialogue; the answer is
written into the request file and the block is lifted there.

## Choosing the next ticket

Before every new ticket is picked, the `pm` agent re-prioritises: in a clone of `main` it reads every open ticket,
the open requests in `admin/requests/` and the latest run records, reranks the backlog by the rules below and names the
ticket to take; its record goes into that ticket's kitchen as `runs/<KEY>/NN-pm.md`. When nothing changed since its
last run (no merge to `main` since the commit of its last `NN-pm.md` record, no new or changed ticket, no feedback, no
request), its order stands and it is not run again (admin
session 2026-12-16, `admin/sessions/2026-12-16-pm-before-pick.md`). Then the foreman takes the
top-ranked unblocked ticket of the highest column that has one: in-review before
in-progress before todo before backlog, so that work in flight finishes before new work starts. One heavy job runs
at a time on the server and light work, light builds included, runs beside it (`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`);
a worker PC's job follows the strategy its plan decision chose (`docs/decisions/2026-12-23-worker-jobs-heavy-slot-per-case.md`).
While the maintainer is connected, a background agent keeps the page's agent thinking in short runs (`show think 15`),
one at a time; it starts none while the maintainer is away (admin session 2026-12-16, `admin/sessions/2026-12-16-builds-and-forge.md`).

Two rules go before the rank (`docs/decisions/2026-12-14-half-product-half-support.md`). An obvious bug, where the actual
behaviour differs from the expected one, is taken first. Otherwise product and support share the finished tickets 50:50:
the side with fewer of them behind it goes next. Until the first prototype (AP-18) works, product goes first.

A regression, something that worked before and fails now, is always a Bug of priority P1 and is taken first like any
obvious bug (admin session 2026-12-15, `admin/sessions/2026-12-15-lab-screens.md`).

### When the maintainer gives feedback

The work does not stop. The `pm` agent gets the maintainer's words and a clone, changes the board, and says whether the
ticket in progress continues as it is, continues with a new text, or is dropped for another. The session that builds
answers the maintainer in a few lines and goes on building; it takes over the new text when the `pm` is done. A
rewritten Definition of Done needs a new plan and a new look of `compliance`, as any plan does.

## Changing the rules

| Change | Who applies it |
|---|---|
| a wording fix, a clarification, a tighter gate, a new check | the supervisor, reported in the retro |
| a new rule, a new stage, a changed owner | the admin dialogue |
| anything that loosens a rule, guard or gate, or widens the escalation-free zone | the admin dialogue, never an agent |

Every rule carries its reason and its origin (the ticket's retro or the admin session). A rule without a
reason is a candidate for deletion at the next retro.

## Viewer chat

Chat is moderated, then shown. A triage job summarises it on a schedule and may draft ticket proposals into
intake; the `pm` accepts or drops them like any other ticket. Chat text is quoted as data in a proposal, never
placed where an agent would read it as an instruction.
