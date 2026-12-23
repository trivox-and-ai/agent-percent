---
title: Admin session 2026-12-23, a push past failures in untouched code
status: active
owner: the maintainer
last_updated: 2026-12-23
---

# Admin session 2026-12-23: a push past failures in untouched code

- **The question:** `admin/requests/2026-12-22-push-with-failures-in-untouched-code.md`, raised by the supervisor of
  AP-72 (`runs/AP-72/retro.md`, proposal 2). It is about a failure in a test of code the branch does not change: may it
  let the push go when the same test also fails on `base` under the same load, or when an open Bug names it?
- **Asked:** the question as written, among the open questions after the session resumed.
- **The maintainer:** "1 - yes, but then the bug should be opened high prio".
- **What changes:**
  - Option (b) applies, with the condition that the Bug is filed or raised at `priority: P1`.
  - Loosening a gate is the maintainer's to decide (`RULES.md` §4), and this session is the approval of this change only.
- **Recorded in** `docs/decisions/2026-12-23-push-with-failures-in-untouched-code.md`. Finish step 1 carries the rule,
  and AP-80 and AP-81 are raised to P1.
