---
title: Agent% status
status: active
owner: the maintainer
last_updated: 2026-12-15
---

# Status

**Phase: first prototype.** An agent invents a speedrun of Freedoom E1M2 and a page shows it live (AP-18, done
2026-12-15; no idea has finished the level yet, the best got past the blue key). Since 2026-12-15 the project, its development sessions and the page run on a small shared server, reached only
through the maintainer's VPN; the page is public there and linked from the README, not announced elsewhere yet
(`docs/decisions/2026-12-15-the-first-server.md`). The repository is public on GitHub.

**Next:** the backlog in rank: the live show runs from its own checkout of `main`, not
from a development checkout (AP-41, a bug against ADR-002, then its cutover on the server right after the merge,
AP-42), the load of a resting show (AP-22), a monitor that warns
before the shared server's disk or memory runs out and cleans up the project's own files (AP-40), the maintainer's
fixes to the page (AP-21), the development system's state on the page (AP-25). After that product and support take
turns, and an obvious bug goes before both: the server deploys from `main` (AP-24), the page gets three screens, the
live search first, the Agentic Lab and a CV placeholder (AP-27), the server is set up by script (AP-23), the Agentic
Lab lists the backlog (AP-28). The order is the rank of the tickets in `board/backlog/`; the Agentic Lab is EPIC-07.

Decisions are in `docs/decisions/`, one file each; structural ones are ADRs in `docs/adr/`.

## Open items

- [ ] Stack and hosting of the two spaces (AP-4, ADR-002). The first server is in use, shared with another project
      until it moves out; set it up by script (AP-23) and deploy from `main` (AP-24).
- [ ] API account, key and monthly ceiling for autonomous running: the maintainer's action, after AP-10 has a
      cost estimate from measured stages.
- [ ] An account on a streaming platform: the maintainer's action, after AP-1 and AP-4. Videos are hosted on the
      project's own website (AP-20); the maintainer adds a video platform later.
- [ ] A limited GitHub login for the foreman: `admin/requests/2026-12-14-foreman-github-login.md`.
- [ ] The list of private values is empty, so names and streets are not checked:
      `admin/requests/2026-12-14-private-list.md`. Once it exists, the email address and phone number of the CV screen
      go into it (`docs/decisions/2026-12-15-cv-contact-details.md`); the phone number is kept
      there though the page no longer shows it (`docs/decisions/2026-12-15-cv-no-phone-no-images.md`).
- [ ] How impact and complexity choose the next ticket: a proposal for the maintainer to accept (AP-29).
- [ ] What a release is, when its candidate is cut and what a regression found in it does: a proposal for the
      maintainer to accept (AP-35); then the regression suite (AP-36), the board tool (AP-37) and releases on the
      Agentic Lab (AP-38). Merging each ticket to `main` stays as it is.
- [ ] Ideas from published guides, demo files and videos of runs (AP-39): priority to be estimated by AP-29 and AP-30;
      the terms of each source kind are read before use, and a doubt goes to the maintainer as a request.
- [ ] The shared server's disk was 84 % used on 2026-12-15, up from 78 % the same morning: a resource monitor with
      alarms and a clean-up of the project's own files (AP-40, ranked second). Whether alarms are also pushed to the
      maintainer's devices, and by which channel: `admin/requests/2026-12-15-alarm-push-channel.md`.
- [ ] Claim the name: the maintainer's action. On 2026-12-14 `agentpercent` was not registered under .com, .dev, .ai,
      .tv, .live and .net, and no GitHub or YouTube account had it. Twitch gave no clear answer, and the official
      trademark registers are not searched yet.
- [ ] Technical design of the two run modes, and the ceilings in `docs/token-budget.md`: AP-10.

## Key facts

- First game: Freedoom, level E1M2 on the lowest difficulty; the time to reach is 55.49 s (ADR-003).
- GitHub account: `trivox-and-ai`.
- The public show runs only from its own checkout of `main`, `~/show/agent-percent`, brought to a newer `main` by
  `infra/prod-server/show-checkout` (AP-41). Until the cutover in `infra/prod-server/README.md` is done, the user
  service still starts it from the development checkout.
- Ticket keys: `AP-n`, next free number in `board/README.md`.
