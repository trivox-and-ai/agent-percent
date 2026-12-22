---
title: May a tester make the one read-only outside call that a plan decision gives it?
status: open
kind: rule-loosening
raised_by: the supervisor (`runs/AP-69/retro.md`, proposal 1)
blocks:
created: 2026-12-22
answered:
---

## What is needed

Say yes or no: may `.claude/agents/tester.md` step 3 change from "Never push or call an outside service." to

> Never push. Call an outside service only for a run that a condition of the latest `*plan-decision.md` gives to the
> tester, read-only and without a login, no more often than the condition says, and only when your caller says so; the
> record names each call.

## Why

AP-69's decision asked the tester for one run of the live board's job against GitHub's public interface (three requests
at most, no login). The first tester could not make it, because its rules forbid any outside call, and its test failed for
that reason alone (`runs/AP-69/08-test.md`). The coordinator then told a second tester it may make that one run, and it
passed (`09-test.md`). Today's text gives nobody the power to allow that, so the coordinator stepped past the tester's rule
on its own; the retro found it. This request asks whether that exception should exist.

## Cost

No money. One answer. Each such run is at most a few unauthenticated requests to a public interface.

## Cheapest alternative

If the answer is no, a decider must not give an outside run to the tester (the finish skill will make the decider check
each condition against the rules of the agent it names), and the reviewer, who may already reach GitHub, makes the run
instead.
