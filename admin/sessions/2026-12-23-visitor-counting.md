---
title: Admin session 2026-12-23, visitor counts and a consent dialog
status: active
owner: the maintainer
last_updated: 2026-12-23
---

# Admin session 2026-12-23: visitor counts and a consent dialog

- **The idea:** "New idea: to be estimated by PM. We have to collect visitor's count metrics, including site activity -
  to understand how many people are visiting and what exactly they are doing. Only locally, no 3rd party resources,
  overflow protection for storage should be implemented". The pm made it AP-86 (`runs/AP-86/01-pm.md`).
- **Added:** "In addition to metrics topic: metrics should be also visible within Agentic Lab screen - along with
  tabs/subpages for backlog, agentic diagram/schema, 2x2 matrix". This went to the pm (`runs/AP-86/02-pm.md`).
- **Asked:** whether counting with no identifier and a footer sentence is enough, and whether different people should
  be told apart: (a) a daily hash held in memory, (b) an identifier in the browser, which needs consent, or (c) neither.
- **The maintainer:** "yes, deal with consent dialog".
- **Read as:**
  - yes to the default design;
  - (b), only behind a consent dialog;
  - declining keeps the default counting.
- **Recorded in** `docs/decisions/2026-12-23-visitor-counting-with-consent.md`. AP-86's Definition of Done carries the
  dialog, and its block is lifted.
