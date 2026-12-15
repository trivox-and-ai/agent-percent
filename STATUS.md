---
title: Agent% status
status: active
owner: the maintainer
last_updated: 2026-12-15
---

# Status

**Phase: scaffold.** The repository layout, the always-on rules and the seed backlog exist. The board tool
(AP-2) and the review, test and retro agents (AP-11, AP-13) are written. No service is written, only a proof that a script can
play the first game, and no server is rented. The
repository is public on GitHub.

**Next:** a first working prototype: the game is chosen (AP-1, ADR-003); now a script speedruns it on a screen
that can be watched (AP-18). After that product and support take turns, and an obvious bug goes before both. The order is the rank
of the tickets in `board/backlog/`.

Decisions are in `docs/decisions/`, one file each; structural ones are ADRs in `docs/adr/`.

## Open items

- [ ] Stack and hosting of the two spaces, development and operations (AP-4, ADR-002). The maintainer will
      provide a small rented server; its size is not known yet.
- [ ] API account, key and monthly ceiling for autonomous running: the maintainer's action, after AP-10 has a
      cost estimate from measured stages.
- [ ] An account on a streaming platform: the maintainer's action, after AP-1 and AP-4. Videos are hosted on the
      project's own website (AP-20); the maintainer adds a video platform later.
- [ ] A limited GitHub login for the foreman: `admin/requests/2026-12-14-foreman-github-login.md`.
- [ ] The command line GitHub login of the development server keeps its token as plain text; agents are
      denied reading it (AP-34).
- [ ] The list of private values is empty, so names and streets are not checked:
      `admin/requests/2026-12-14-private-list.md`.
- [ ] Claim the name: the maintainer's action. On 2026-12-14 `agentpercent` was not registered under .com, .dev, .ai,
      .tv, .live and .net, and no GitHub or YouTube account had it. Twitch gave no clear answer, and the official
      trademark registers are not searched yet.
- [ ] Technical design of the two run modes, and the ceilings in `docs/token-budget.md`: AP-10.

## Key facts

- First game: Freedoom, level E1M2 on the lowest difficulty; the time to reach is 55.49 s (ADR-003).
- GitHub account: `trivox-and-ai`.
- Ticket keys: `AP-n`, next free number in `board/README.md`.
