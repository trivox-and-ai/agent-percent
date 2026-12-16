---
title: One heavy build at a time, light builds beside it
status: decided
owner: the maintainer
last_updated: 2026-12-16
---

# One heavy build at a time, light builds beside it

**Decided by:** the maintainer, admin session 2026-12-16 (`admin/sessions/2026-12-16-builds-and-forge.md`), answering
`admin/requests/2026-12-16-heavy-and-light-builds.md`. It loosens the limit "one ticket in build at a time", so it is
the maintainer's decision (`RULES.md` §4).

**Decided:** one heavy job runs at a time; light work, including light builds, runs beside it.

- **Heavy:** anything that starts a container or builds an image, runs a show or a test show, deploys, runs a browser,
  or runs the speedrun agent's thinking on the live show.
- **Light:** plans, compliance, reviews, tests that start no container, retros, the `pm`, and builds whose tests start
  no container.
- A build is heavy when its plan or its tests need anything of the heavy list; the plan says which.
- Two builds that change the same files are not run at the same time; the second waits or is planned against the
  first's merge.

**Why:** the line ran this way since the move to the server, and the shared machine has two processors: one heavy job
fills it, light work does not. Idle time costs more than the risk of two light builds.

**Revisit when:** a build or check fails because another ran beside it, or the forge (a separate build machine,
`admin/requests/2026-12-16-forge-build-pc.md`) takes the heavy jobs off this machine.
