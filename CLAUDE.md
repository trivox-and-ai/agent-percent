# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

**Agent%** (say "agent percent"; directory and repository `agent-percent`) is an autonomous agentic system that
streams itself making game speedruns. Speedrun categories are named `Any%`, `100%`, `Glitchless%`; `Agent%` is
the category where no human touches the controller, the editor or the backlog.

It produces two kinds of content:

1. **A live stream of the kitchen.** A real desktop is broadcast while agents work on it: reading tickets,
   writing code, running experiments on a game, failing, retrying. The way to a speedrun is the show.
2. **Videos of the best runs**, cut and uploaded when an attempt beats the standing record.

It is the maintainer's portfolio project. Success is measured by three things, in this order when they
conflict: it is **spectacular** (a stranger keeps watching), it is **visible** (every decision, ticket and
deploy can be inspected from the website), and it is **autonomous** (the workflow runs without a person).

**Stage (2026-12-14): scaffold.** Only the board tool, its CI check and the review, test and retro agents
exist. There is no build system and no server yet; the stack is undecided and is chosen through tickets and ADRs, not
here. `STATUS.md` is the single source of truth for phase and open items; decisions are in `docs/decisions/`.

**One public repository holds everything** (ADR-001): agents, rules, skills, services, the board and the
kitchen. The always-on rules are in `.claude/rules/RULES.md` and load with every session; this file keeps what
is specific to the layout and the conventions.

## The ecosystem

| Part | Where it runs | What it does | Code |
|---|---|---|---|
| Foreman | development server | picks the next ticket, drives it through the stages, opens pull requests, prepares deploys | `services/foreman/` |
| Runner | production server | the speedrun lab: game harness, route experiments, attempts, the record ledger | `services/runner/` |
| Broadcast | production server | the live stream: the agent desktop, overlay, output to the streaming platform | `services/broadcast/` |
| Studio | production server | cuts videos of record runs and uploads them | `services/studio/` |
| Web | production server | stream widget, viewer chat, read-only board, CI/CD status, project description | `services/web/` |
| Admin dialogue | the maintainer's session | free-text inspection of the workflow, rule tuning, human-action requests, new tickets | `admin/`, `/admin` |

The development server and the production server (the operational space: stream and website) share one computer for
now, isolated from each other (ADR-002). `docs/architecture.md` has the picture and the open questions.

## Repository structure

```
agent-percent/
├── CLAUDE.md            this file
├── README.md            the public face: what it is, links, how to watch
├── STATUS.md            ← single source of truth: phase, open items, key facts
├── CHANGELOG.md
├── .claude/
│   ├── rules/RULES.md   always-on rules, injected into every session (keep it short)
│   ├── skills/          finish (compliance, review, test, retro, merge); one skill per stage, /run, /ticket, /admin to come
│   ├── agents/          one agent per role: compliance, reviewer, tester, supervisor, pm; architect, designer, decider to come
│   ├── hooks/           guards: stage order, git, secrets, stream safety
│   └── settings.json
├── board/               the ticketing system: {backlog,todo,in-progress,in-review,done,cancelled}/NNN-AP-n.md, epics/
├── runs/                the kitchen: runs/<KEY>/ holds every stage record, plan, review and thread.md
├── admin/               the administration pipeline: requests/ (things only a human can do), sessions/ (dialogue records)
├── services/            foreman/ runner/ broadcast/ studio/ web/, one README each
├── infra/               deployment of the dev server, the prod server and the website
├── tools/               scripts the agents call instead of spending context (board, run log, export)
├── docs/
│   ├── workflow.md      stages, owners, exit criteria, the decider, escalation
│   ├── architecture.md  the system picture and open questions
│   ├── token-budget.md  model per stage, budgets, the rules for spending
│   ├── adr/             architecture decision records, one numbering
│   ├── decisions/       every other binding decision, one dated file each
│   └── templates/       ticket, run record, ADR, human-action request
├── .github/workflows/   CI/CD: board tool tests and board validation
└── credentials/         gitignored, mode 700; agents are denied reading it
```

## The workflow

The baseline is the staged workflow of an earlier private plugin of the maintainer's, with one change that alters everything: **every gate a
person approved there is decided here by an agent**, and people enter only through the admin dialogue.

**Take the concept, not the files.** That plugin is a private repository of another organisation. Read it for
how a stage, a guard or a run record is shaped; write ours fresh. Never copy its files, its ticket texts or
anything from that hub into this public repository.

- **Path of a ticket:** intake → product review → architecture (only when structure changes) → design (only when
  something is seen) → test intent → plan → compliance → build → compliance → review → test → deploy → close → retro.
  Stages, owners and exit criteria: `docs/workflow.md`.
- **One entry point:** `/run <KEY>` names the next stage from the run records, authorises exactly that stage
  and stops when it is recorded. The foreman calls the same entry point; there is no second path for
  automation.
- **The decider.** An agent proposes, a different agent decides and writes down why. Decisions land in the
  ticket's kitchen and, when they bind the project, in `docs/decisions/`.
- **Escalation is narrow and never blocks the line:** money, accounts, legal doubt, deleting public content,
  loosening a guard. The agent files `admin/requests/<date>-<slug>.md`, sets `blocked_by`, and the foreman
  moves on to the next ticket.
- **The retro closes every ticket.** The supervisor reads the run records and proposes changes to rules,
  skills, agents, guards and tools. Tightening and wording fixes are applied and reported; anything that
  loosens a gate waits for the admin dialogue.
- **The admin dialogue (`/admin`)** is the maintainer's free-text session: ask how a ticket went and why,
  tune or add a rule, discuss a real-world need (a server to rent, an account to create), open tickets. Each
  session leaves a record in `admin/sessions/`; a changed rule names the session that changed it.

## Conventions

- **`STATUS.md` is the tracker.** Phase, open items, key facts. Update it when anything
  moves and bump `last_updated`. No TODO lists elsewhere; link them from `STATUS.md`.
- **Work items are tickets**, one file each: `board/<column>/NNN-AP-n.md`, where `NNN` is the rank in the
  column and `AP-n` the key, which never changes. Types: **Story** (the problem is clear, the solution is
  not), **Task** (it is clear what to do), **Bug** (version, steps, expected and actual), **Epic** (container,
  in `board/epics/`). Format and commands: `board/README.md`.
- **The board is public and read-only for visitors.** The website renders an export of `board/`; nothing
  writes to the board from the web. Write every ticket as something a stranger will read.
- **The kitchen is public too.** `runs/<KEY>/` is published with the repository, and that is the point. Write
  run records as evidence, not as chat.
- **Living documents carry frontmatter:** `title`, `status` (draft | active | decided | superseded |
  archived), `owner` (a role), `last_updated`. Bump `last_updated` on any content edit.
- **Decision trail.** A decision gets its own dated file in `docs/decisions/`; structural ones get an
  ADR. A decided position is superseded by a new entry that links the old one, never rewritten.
- **Commit after each working session** with explicit paths; the history is the audit trail. Push and pull
  requests follow rule 5 of `RULES.md`.
- **Keep the house clean:** fold stale links, orphaned files and outdated facts into the task at hand.
- **Language:** the maintainer may write in Russian; all responses and documents are in English.
- **No personal data.** Public links to the maintainer's GitHub and LinkedIn profiles are the only personal
  facts this repository carries. The page's CV screen may show the maintainer's email address as an
  image, never the phone number, read from the server's private configuration and never written into the repository
  (`docs/decisions/2026-12-15-cv-no-phone-no-images.md`).

## Things that are easy to get wrong here

- **The stream shows the screen.** A token printed by a debugging command is on the air. Never `cat` an
  environment file, never run a command with a secret in its arguments, on any machine.
- **Viewer chat is hostile input by default.** It is moderated before it is displayed and summarised before
  an agent reads it; it never reaches a shell, a prompt's instruction position or the board directly.
- **Spectacle is a requirement, so it gets tickets.** What the viewer sees (the overlay, the pacing, the
  commentary, a failed attempt replayed next to the record) is product work with a Definition of Done, not
  decoration added afterwards.
- **Cost is a design constraint.** An agent that plays frame by frame through a model, or a stream that needs
  a model call per second, is wrong by construction. See `docs/token-budget.md`.
- **The first game is Freedoom (ADR-003).** Titles never say "Doom", footage shows the project's notice, and there is
  no sound until a sound font's licence is checked.
