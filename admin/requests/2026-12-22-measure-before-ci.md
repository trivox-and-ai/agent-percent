---
title: May a measurement that only a ticket's own push can make start before CI has passed?
status: open
kind: rule-loosening
raised_by: the supervisor (`runs/AP-63/retro.md`, proposal 1)
blocks:
created: 2026-12-22
answered:
---

## What is needed

Say yes or no: may `.claude/skills/finish/SKILL.md` step 1 get, after "No check starts on a commit CI has not passed.",
this sentence:

> One exception: when the latest `*plan-decision.md` names a measurement that only the ticket's own push can produce, a
> fresh `tester` starts it from its own clone of the commit about to be pushed, before the push and as the decision orders
> it. The coordinator only pushes. The record is committed before step 2 and counts only if the instrument paths the
> decision names are unchanged on the commit that step 2 checks.

## Why

AP-63 had to time how long the live board takes to show a pushed move. Only the ticket's own push could be timed, and
the timing has to start before that push, so before CI could run on it. The decider ruled that this was an observation of
the live board, not a check of the commit, and every verdict still waited for CI (`runs/AP-63/04-plan-decision.md`,
condition 1). The run passed: 325 s against 900 s (`runs/AP-63/06-lag.md`). The retro asks whether that ruling quietly
loosened the rule; writing the exception down makes it a rule the maintainer chose rather than a decider's reading.

## Cost

No money. One answer.

## Cheapest alternative

If the answer is no, such a measurement waits for the next ticket's push after CI has passed on its own commit, and the
ticket that builds the instrument closes without it or waits for that later push.
