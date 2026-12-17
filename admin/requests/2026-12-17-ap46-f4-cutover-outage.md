---
title: May AP-46's F4 accept the one-time outage of the cutover?
status: open
kind: loosening a gate
raised_by: the decider of AP-46's plan (`runs/AP-46/07-plan-decision.md`, ruling 1)
blocks: AP-46's close only; its build and the first live deploy go ahead
created: 2026-12-17
answered:
---

## What is needed

**May AP-46's F4 accept the one-time outage of the cutover?** F4 says that the live page "answers at every sample of
a 1 s poll from before the first step to after the last". The first step in AP-24's README is `show-checkout`. It
restarts the show before any stand-in exists, so the page is down for a few seconds, once (about 5 s the last time it
was measured). No order of the existing scripts avoids this, and this switch happens only once on this server. The
proposed wording: "... and the record holds the `downtime` figure of a 1 s poll from before the first step to after
the last; outside the restart of the first step, the live page answers at every sample". Cost: none. What waits: only
AP-46's close. The build and the first live deploy go ahead now, and the record gives the measured outage. Cheapest
alternative: none useful. A ticket that keeps the page up through this switch would only matter on a server that has
not had it yet. The other option, moving the clause to AP-23, was refused because there it would be true without a
test (`runs/AP-46/07-plan-decision.md`, ruling 1).
