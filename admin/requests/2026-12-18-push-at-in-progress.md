---
title: Push a ticket's branch as soon as the ticket moves to in progress?
status: open
kind: a question about a new workflow rule
raised_by: the decider of AP-61's plan (`runs/AP-61/06-plan-decision.md`, ruling 6)
blocks: nothing; AP-61 is built and merged either way
created: 2026-12-18
answered:
---

## What is needed

**Should a ticket's branch be pushed as soon as the ticket moves to in progress?**

AP-61 makes the live board show the column of a ticket's pushed branch within 15 minutes. Today a branch is pushed only
at the `finish` step, after it has already moved to in review. So the page will show "in review" for tickets being
checked, but it will almost never show "in progress" for tickets being built. That is the half of the maintainer's
report of 2026-12-17 (`admin/sessions/2026-12-17-board-status-lag.md`) that AP-61 alone does not fix.

## The proposed rule

Right after `board.py move <KEY> in-progress`, the build pushes its branch once. That commit holds only the plan
records, which compliance has already cleared, and the move. Later build commits are pushed at `finish`, as now.

## Cost, risk and the alternative

- Cost: no money; one push per ticket.
- Risk: an unfinished ticket's plan is public a few hours earlier. The plan is public at the merge anyway.
- What waits: nothing.
- Cheapest alternative: keep things as they are, and accept that "in progress" shows only for a branch that happens to
  be pushed early.
