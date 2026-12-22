---
title: Agent% architecture outline
status: draft
owner: the architect
last_updated: 2026-12-22
---

# Architecture outline

A picture to argue with, not a decision. Decisions are ADRs; the stack is AP-4.

```
                     GitHub (public repo, pull requests, Actions)
                        ▲ push / PR                │ deploy
                        │                          ▼
┌─ development space ───┴────┐      ┌─ operational space (production) ──────────┐
│ never public               │      │ public later                              │
│ foreman                    │      │ agent desktop (virtual display)           │
│  picks ticket → /run       │      │   ├ runner: game + harness + experiments  │
│  stage agents (headless)   │      │   ├ windows the viewer sees: terminal,    │
│  board/, runs/ (git)       │      │   │   editor, board, attempt log          │
│  board export ─────────────┼─────►│   └ overlay: timer, splits, current ticket│
│                            │      │ broadcast: capture → encoder → platform   │
│                            │      │ studio: record run → cut → upload         │
│                            │      │ web: stream widget · viewer chat ·        │
│                            │      │   board (read) · CI/CD status · about     │
└────────────────────────────┘      └───────────────────────────────────────────┘
      one computer now, isolated from each other; two computers later (ADR-002)
        │
        │ SSH only, from the server; nothing back (docs/decisions/2026-12-18-worker-pcs.md)
        ▼
  worker PCs, lent by the maintainer: spare capacity that can vanish (infra/worker/)
```

**Worker PCs.** Since 2026-12-18 the server may open SSH to the maintainer's worker PCs and to nothing else
(`docs/decisions/2026-12-18-worker-pcs.md`); a worker cannot reach the server. The worker pool (`infra/worker/pool.py`,
AP-64) belongs to the development space only: it pushes a job's inputs, starts it detached under the worker's limits,
pulls the results back over the same connection, and runs the job on the server when no worker answers. A worker gets
nothing of either space's credentials, so ADR-002's two spaces stand; the pool is a third kind of machine bounded by the
maintainer's decision, not a new space, and its plan decision recorded that no ADR is needed
(`runs/AP-64/14-plan-decision.md`). Its notes: `infra/worker/POOL.md`.

## What each part must be true of

- **The stream shows real work.** The desktop on air is the one the agents use; nothing is re-enacted for the
  camera. What makes it watchable (window layout, pacing, commentary, replays) is built on top of that.
- **The website never writes to the system.** It reads an export of the board, the pipeline status and the
  run ledger. Chat goes to its own store and reaches agents only through triage.
- **Development and operations are separate spaces with separate credentials** (ADR-002), even while they share a
  computer. The foreman can open a pull request; only the pipeline deploys.
- **The speedrun loop is cheap.** Search, replay and measurement are code running at emulator speed. A model
  is called to choose what to try next and to explain what happened, on a budget.

## Open questions (each becomes an ADR)

1. The game and category: decided, ADR-003.
2. How the autonomous agents run: Claude Code headless, the Agent SDK, or managed agents; one long session or
   one per stage; how a stage is resumed after a limit (AP-10).
3. How the "agent at a desktop" is produced: computer use on a virtual display, or scripted windows driven by
   the agents' real tool calls. The second is far cheaper; the first is the more literal show.
4. Capture and encoding, and which streaming and video platforms.
5. Where chat lives and how it is moderated.
6. How the board export and pipeline status reach the website (static files from CI, or a small read API). For the board, answered for now (AP-28): the page server's read-only `/board` runs the board tool's export on the checkout it runs from, at most every 20 s, and sends the open tickets in the order they are taken; pipeline status is still open. Since AP-61 an open ticket shows the column of its own pushed branch, read by `infra/prod-server/board-status` every five minutes, and only the column (`docs/decisions/2026-12-18-board-columns-from-pushed-branches.md`); `dist/board.json` from CI keeps `main`'s columns and says so, until the website's route for it is decided (AP-4).
7. Hosting: how the operational space is isolated on the shared computer, how the website is reached without exposing
   a home address, when a second computer is worth it, GPU or not, and the monthly ceiling.
