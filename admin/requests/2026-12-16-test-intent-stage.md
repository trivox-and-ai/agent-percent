---
title: Keep the test-intent stage and enforce it, or remove it from the workflow
status: open
kind: rule-loosening
raised_by: supervisor, retro of AP-22 (proposal 5)
blocks:
created: 2026-12-16
answered:
---

## What is needed

A choice between two options for stage 5 of `docs/workflow.md`, "Test intent":

1. **Enforce it.** Before the plan, the `tester` writes `runs/<KEY>/NN-test-intent.md`: what it will try to break and how
   each Definition-of-Done item will be shown. `/run` and the finish skill refuse a plan without it.
2. **Remove it.** The stage leaves the table; the plan keeps naming, per item, the check that proves it (finish skill),
   which is what it does today.

## Why

No ticket has a `stage: test-intent` record. AP-22 and every ticket before it went from the ticket to the plan, so the
stage is skipped silently, against `RULES.md` §3 ("Nobody skips a stage silently"). Removing a stage loosens the workflow,
which only the maintainer may do; enforcing it is a tightening the supervisor could apply alone, but it adds a stage to
every ticket, so the choice is asked here.

## Cost

No money. Option 1 adds one agent run per ticket (roughly 20 000 to 40 000 tokens) and some minutes before each plan.
Option 2 costs nothing.

## Cheapest alternative

Until answered, the stage stays in the table and each run records that it was skipped and why, so the skip is no longer
silent.

## Answer

