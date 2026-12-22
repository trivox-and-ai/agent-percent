---
title: Admin session 2026-12-22, three general IPv6 ranges in the worker script
status: active
owner: the maintainer
last_updated: 2026-12-22
---

# Admin session 2026-12-22: three general IPv6 ranges in the worker script

- **The question:** `admin/requests/2026-12-22-worker-script-ipv6-ranges.md`, raised by the decider of AP-67's plan
  (`runs/AP-67/03-plan-decision.md`, condition 1). Once the privacy check sees IPv6 addresses in their shortest form, it
  also sees three general ranges on the worker install script's line of networks a job may not reach. The exception the
  maintainer allowed on 2026-12-21 covers eight values and no ninth.
- **Asked:** "For AP-67, may I add exactly those three general IPv6 ranges to the privacy check's exception for the
  worker install script?"
- **The maintainer:** "Yes and yes (the answers)". The first yes answers this question; the second answers whether to
  cancel AP-51, recorded with that ticket's close.
- **What changes:** the exception holds eleven values; nothing else in it moves. Widening a guard is the maintainer's
  (`RULES.md` §4), and this session is the approval of these three values only.
- **Recorded in** `docs/decisions/2026-12-22-worker-script-ipv6-ranges.md`. AP-67's block is lifted and its build
  follows its plan.
