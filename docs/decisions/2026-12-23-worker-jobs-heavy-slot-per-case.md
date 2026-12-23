---
title: Whether a worker job holds the server's heavy slot is decided case by case, and every retro reflects on it
status: decided
owner: the maintainer
last_updated: 2026-12-23
---

# Whether a worker job holds the server's heavy slot is decided case by case, and every retro reflects on it

**Decided by:** the maintainer, 2026-12-23, answering
[the request](../../admin/requests/2026-12-22-worker-jobs-and-the-heavy-slot.md) (`admin/sessions/2026-12-23-worker-slot-per-case.md`).
**Supersedes in part** [one heavy build, light beside](2026-12-16-one-heavy-build-light-beside.md), but only for jobs
that run on a worker PC. For the shared server itself it still holds: one heavy job at a time there.

## The decision

The maintainer's words: "decide based on situation, feel free use different strategies for different cases, decide each
time. Make worker involvement flexible and reflect on how it is used on retro to tune the workflow".

- **No fixed answer.** For a job that starts a container or builds an image on a worker PC, the decider of the plan
  chooses how it relates to the server's heavy slot. The choice is made each time and recorded in the plan decision
  with its reason. The usual strategies:
  - (a) It runs beside the server's heavy job, bounded by the worker's own limits.
  - (b) It holds the server's slot for its whole run.
  - (c) The worker has a slot of its own, with one heavy job per worker at a time.
  - Another strategy, if the plan argues for it.
- **What the choice weighs:**
  - whether the job reads or writes anything on the server while it runs;
  - how much it loads the server's two cores (copying files, watching the job);
  - what else runs on the server;
  - whether the worker is idle;
  - what a failure would cost the live show.
- **Worker involvement is flexible.** A plan may move work to a worker, keep it on the server or split it, case by case.
  Its decider records the choice in the same way.
- **The retro reflects on it.** Every retro looks at where the ticket's heavy and light work ran, whether a worker
  could have taken more of it, and how the slot choice turned out. It proposes changes to this practice when the
  evidence asks for them (`.claude/agents/supervisor.md`).

## Why

The server has two cores and also carries the live show. The worker PCs were lent to take load off it. One fixed rule
either wastes the workers, as (b) does, or allows more than one heavy job on the server, as (a) can when a job leans on
the server. Choosing case by case, with each choice recorded and reviewed in the retro, keeps both risks visible.

## What changed with it

- `docs/workflow.md`, the decider: a plan decision that sends work to a worker records the slot strategy and why.
- `.claude/agents/supervisor.md`: the retro looks at worker involvement and the slot choice.
- AP-85: the worker pool today enforces (b) for every job. The Task lets a job carry the strategy its plan decision
  chose.
