---
title: Agent% status
status: active
owner: the maintainer
last_updated: 2026-12-14
---

# Status

**Phase: scaffold.** The repository layout, the always-on rules and the seed backlog exist. The board tool
(AP-2) and the review and retro agents (AP-11) are written. No service is written and no server is rented. The
repository is public on GitHub.

**Next:** build the smallest workflow that can run itself (epic 01), in this order: AP-3, AP-6, AP-10, AP-9,
AP-8, AP-7. Then one supervised run of a small real ticket, then the foreman starts on AP-1.

Decisions are in `docs/decisions/`, one file each; structural ones are ADRs in `docs/adr/`.

## Open items

- [ ] Which game and category first (AP-1). Blocks the runner, the overlay and the videos.
- [ ] Stack and hosting of the three servers (AP-4).
- [ ] API account, key and monthly ceiling for autonomous running: the maintainer's action, after AP-10 has a
      cost estimate from measured stages.
- [ ] Branch protection on `main`: the CI check exists; needs the maintainer's yes.
- [ ] Accounts on a streaming platform and a video platform: the maintainer's action, after AP-1 and AP-4.
- [ ] LinkedIn URL for `README.md` and the website.
- [ ] Check the name: domain, handle on the streaming and video platforms, trademark.
- [ ] Technical design of the two run modes, and the ceilings in `docs/token-budget.md`: AP-10.

## Key facts

- GitHub account: `trivox-and-ai`.
- Ticket keys: `AP-n`, next free number in `board/README.md`.
