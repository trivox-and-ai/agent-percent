---
title: A pre-push failure in a test of code the branch does not change lets the push go only behind a P1 Bug
status: decided
owner: the maintainer
last_updated: 2026-12-23
---

# A pre-push failure in a test of code the branch does not change lets the push go only behind a P1 Bug

**Decided by:** the maintainer, 2026-12-23, with option (b) of
[the request](../../admin/requests/2026-12-22-push-with-failures-in-untouched-code.md) and one condition
(`admin/sessions/2026-12-23-push-with-failures.md`).

## The decision

In the pre-push run of `.claude/skills/finish/SKILL.md` step 1, a failure in a test of code the branch does not change
holds the push, unless:

- the same test also fails on `base` under the same load, or
- an open Bug already names it.

Then the build record names that Bug, and the push goes on. **The Bug is high priority:** it is filed at
`priority: P1`, or raised to P1 if it is open at a lower priority. The maintainer's words: "yes, but then the bug should
be opened high prio".

A failure in a test of code the branch does change is still the build's to fix before the push, even one that passes on
a second run.

## Why

Timing tests of the deploy and the worker pool fail under the load of the live show's thinking on two cores
(AP-71, AP-80, AP-81). As written, step 1 held every push whose changed files those tests name, and in AP-72 practice
went past the rule (`runs/AP-72/retro.md`, proposal 2). The condition on `base` keeps a failure the branch could have
caused in front of the push. The P1 condition keeps a flaky test from becoming something the line steps around for
good.

## What changed with it

- `.claude/skills/finish/SKILL.md` step 1 carries the rule.
- AP-80 and AP-81 are raised from P2 to P1. AP-71 was already P1.
