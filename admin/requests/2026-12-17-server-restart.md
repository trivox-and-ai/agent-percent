---
title: Restart the server once, at a time the maintainer chooses
status: open
kind: an action only the maintainer can take
raised_by: the plan of AP-46 and its decider (`runs/AP-46/07-plan-decision.md`, ruling 6)
blocks: one item of AP-46's observation follow-up; AP-46 and the rolling release do not wait
created: 2026-12-17
answered:
---

## What is needed

**Restart the server once, at a time you choose.** The monitor's and the deploy's timers are installed as timers of
the project's user, with `Linger=yes`. The follow-up of AP-46 has to see them survive a restart of the server. This
user cannot restart the server (no sudo), and the server is shared with another project. Cost: no money. During the
restart, the live page and every session are down for as long as the boot takes. What waits: only that one item of
the follow-up ticket. AP-46 and the rolling release do not wait. Cheapest alternative: wait for the next restart that
happens anyway.
