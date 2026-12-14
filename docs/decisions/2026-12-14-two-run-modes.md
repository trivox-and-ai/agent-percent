---
title: "Two ways to run agents, one workflow"
status: decided
owner: the maintainer
last_updated: 2026-12-14
---

# Two ways to run agents, one workflow

**Two ways to run agents, one workflow.** Prototyping uses the CLI on the maintainer's
subscription, started from a console with the maintainer in control. Autonomous running uses the API. The
subscription mode stays as an option for debugging the flow when the admin dialogue is not enough. Decided by
the maintainer; the technical design is AP-10. The [80% pause](2026-12-14-usage-pause-at-80-percent.md) applies to the subscription mode; the API
mode is bounded by a spend ceiling.
