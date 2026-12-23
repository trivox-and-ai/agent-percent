---
title: Does a job that starts a container or builds an image on a worker PC hold the server's heavy slot?
status: answered
kind: rule-loosening
raised_by: the decider (runs/AP-64/14-plan-decision.md)
blocks:
created: 2026-12-22
answered: 2026-12-23
---

## What is needed

Choose one answer to this question:

> Does a job that starts a container or builds an image **on one of the worker PCs** hold the shared server's heavy
> slot (`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`)? Choose one:
> (a) No. The slot is the shared server's; a worker job of any kind runs beside the server's heavy job, bounded by the
> worker's own limits and the pool's placing. (The plan's proposal; most throughput.)
> (b) Yes, as today. Whoever submits such a job holds the server's slot for its whole run, wherever it runs. (What the
> pool does until you answer.)
> (c) A slot of its own for each worker: one heavy job per worker at a time, independent of the server's slot.

## Why

The worker pool (AP-64, `infra/worker/pool.py`) runs jobs on the worker PCs you lent on 2026-12-18. Your decision of
2026-12-16 says "one heavy job runs at a time", with heavy defined as anything that starts a container or builds an image,
and RULES §6 lets an agent start a container only when whoever started it said it holds the heavy slot. The plan proposed
that a job on a worker does not hold the server's slot, because the decision's reason is the server's two processors and
its revisit line names a separate machine taking heavy jobs off the server. The decider ruled that reading the decision as
covering the server only would let more heavy work run at once than you allowed, so it is a loosening and yours to decide
(RULES §4). Nothing waits on the answer: until then the pool does (b).

## Cost

No money. One answer. Under (b), a container job on a worker (AP-65's item 2, for example) waits for the server's heavy
slot for its whole run, so the workers add capacity for heavy work only while the server's slot is free.

## Cheapest alternative

(b): the pool keeps doing what it does now. A job submitted with `--heavy` is started on no worker and not on the server
unless the pool command was given `--heavy-slot held`, and only one heavy job runs at a time, wherever it runs. An answer
of (a) or (c) becomes your dated decision, and a later ticket changes the one check that enforces (b)
(`NoWorker.test_a_heavy_job_without_the_slot_is_placed_nowhere` in `infra/worker/test_pool.py`).

## Answer

None of (a), (b) or (c) as a fixed rule: "decide based on situation, feel free use different strategies for different
cases, decide each time. Make worker involvement flexiple and reflect on how it is used on retro to tune the workflow"
(the maintainer, admin session 2026-12-23). Recorded in `docs/decisions/2026-12-23-worker-jobs-heavy-slot-per-case.md`;
AP-85 makes the pool follow the choice of each plan decision.
