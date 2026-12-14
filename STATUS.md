---
title: Agent% status
status: active
owner: the maintainer
last_updated: 2026-12-14
---

# Status

**Phase: scaffold.** The repository layout, the always-on rules and the seed backlog exist. No skill, agent,
guard, tool or service is written. No server is rented. The repository is public on GitHub.

**Next:** build the smallest workflow that can run itself (epic 01), in this order: AP-2, AP-3, AP-6, AP-10, AP-9,
AP-8, AP-7. Then one supervised run of a small real ticket, then the foreman starts on AP-1.

## Decision log

Newest first. A decision is superseded by a new entry that links the old one.

- **2026-12-14 — Two ways to run agents, one workflow.** Prototyping uses the CLI on the maintainer's
  subscription, started from a console with the maintainer in control. Autonomous running uses the API. The
  subscription mode stays as an option for debugging the flow when the admin dialogue is not enough. Decided by
  the maintainer; the technical design is AP-10. The 80% pause below applies to the subscription mode; the API
  mode is bounded by a spend ceiling.
- **2026-12-14 — Usage pause at 80%.** The autonomous workflow pauses when either the 5-hour or the weekly plan
  limit reaches 80%, and resumes after that window resets (AP-9). Decided by the maintainer.
- **2026-12-14 — Order of the bootstrap.** The foreman (AP-8), the usage pause (AP-9) and how agents run (AP-10,
  split from AP-4) are tickets of their own; the admin dialogue (AP-7) moves up to P1, ahead of AP-1.
- **2026-12-14 — PROPOSED, not in force: bootstrap exception.** AP-2, AP-3 and AP-6 to AP-10 are built in the
  maintainer's session without the full stage path, because that path does not exist yet. It would end with the
  first supervised run. It loosens a gate, so it needs the maintainer's explicit confirmation.

- **2026-12-14 — Name: Agent%** (directory and repository `agent-percent`, ticket prefix `AP`). Chosen by the
  maintainer over Splitwright, Open Kitchen and Ghostline. Domain and trademark availability not checked.
- **2026-12-14 — One public repository for everything** (ADR-001): agents, rules, services, board and kitchen.
- **2026-12-14 — Workflow baseline:** the staged workflow of the maintainer's earlier private plugin, as a concept
  only, with every human gate replaced by a decider agent and people entering through the admin dialogue.
- **2026-12-14 — Human escalation is limited** to money, accounts, legal doubt, deleting public content and
  loosening a guard (`.claude/rules/RULES.md` §4).

## Open items

- [ ] Which game and category first (AP-1). Blocks the runner, the overlay and the videos.
- [ ] Stack and hosting of the three servers (AP-4).
- [x] Create the public GitHub repository and push.
- [ ] Confirm or reject the bootstrap exception (decision log, 2026-12-14).
- [ ] API account, key and monthly ceiling for autonomous running: the maintainer's action, after AP-10 has a
      cost estimate from measured stages.
- [ ] First CI check, and then branch protection on `main`: needs something to check (AP-2).
- [ ] Accounts on a streaming platform and a video platform: the maintainer's action, after AP-1 and AP-4.
- [ ] LinkedIn URL for `README.md` and the website.
- [ ] Check the name: domain, handle on the streaming and video platforms, trademark.
- [ ] Technical design of the two run modes, and the ceilings in `docs/token-budget.md`: AP-10.

## Key facts

- GitHub account: `trivox-and-ai`.
- Ticket keys: `AP-n`, next free number in `board/README.md`.
