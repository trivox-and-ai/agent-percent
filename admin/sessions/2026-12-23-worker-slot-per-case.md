---
title: Admin session 2026-12-23, worker jobs and the heavy slot decided case by case
status: active
owner: the maintainer
last_updated: 2026-12-23
---

# Admin session 2026-12-23: worker jobs and the heavy slot decided case by case

- **The question:** `admin/requests/2026-12-22-worker-jobs-and-the-heavy-slot.md`, raised by the decider of AP-64's plan.
  Does a job that starts a container or builds an image on a worker PC hold the shared server's heavy slot? The options
  were (a) no, (b) yes, as today, and (c) a slot for each worker.
- **The maintainer:** "3 - decide based on situation, feel free use different strategies for different cases, decide
  each time. Make worker involvement flexiple and reflect on how it is used on retro to tune the workflow".
- **What changes:**
  - The decider of each plan chooses the strategy for that plan's worker jobs and records why.
  - Every retro reflects on how the workers were used.
  - On the server itself, one heavy job at a time still holds.
  - Loosening a gate is the maintainer's to decide (`RULES.md` §4), and this session is the approval of this change.
- **Recorded in** `docs/decisions/2026-12-23-worker-jobs-heavy-slot-per-case.md`. The changes are in `docs/workflow.md`
  and `.claude/agents/supervisor.md`, and AP-85 makes the pool follow a per-job choice.
- **Also asked in this session:** more context on the tester outside-call request, answered in the dialogue. That
  request is still open.
