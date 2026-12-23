---
title: May a pre-push failure in a test of code the branch does not change let the push go?
status: answered
kind: rule-loosening
raised_by: the supervisor (`runs/AP-72/retro.md`, proposal 2)
blocks:
created: 2026-12-22
answered: 2026-12-23
---

## What is needed

Say yes or no: may `.claude/skills/finish/SKILL.md` step 1 get, after "Keep each failed test's name and message in the
build record, not only the summary line.", this sentence:

> A failure in a test of code the branch does not change holds the push unless the same test also fails on `base` under
> the same load, or an open Bug already names it. Then the record names that Bug and the push goes on.

Until this is answered, step 1 stays as written: every failure, in any test file the pre-push run finds, holds the push
until the build fixes it.

## Why

Step 1 says "A failure is the build's to fix before the push, even one that passes on a second run." In AP-72's pre-push
run four tests failed, all of them timing tests of code the ticket does not touch (the deploy's wait for an idea and the
worker pool), while the live show thought and two other suites ran on the two cores (`runs/AP-72/05-build.md`, after the
build). The coordinator filed the two deploy failures as a Bug (AP-81), added a pool failure to AP-71, and pushed anyway;
CI was green and the checks passed. The rule as written held that push, and practice did not. One of the two has to
change, and letting such a push go is a loosening of a gate, so it is the maintainer's to decide.

Options:

- **(a) Keep the rule as it is.** Any failure holds the push. A flaky test in unrelated code stops every ticket whose
  changed files it names until its own Bug (AP-71, AP-80, AP-81) is fixed.
- **(b) The sentence above.** The push goes on only when the failure is shown to be independent of the branch: the same
  test fails on `base` under the same load, or an open Bug already names it. The record names the Bug.
- **(c) Only the Bug condition**, without the rerun on `base`: cheaper, but a new failure the branch did cause could hide
  behind a Bug that names the same test for another reason.

Recommendation: (b). It keeps a failure the branch could have caused in front of the push, and it lets the line go on
while the flaky tests have their own tickets. The retro's proposal 1 (one test file at a time, at `nice -n 10`, one
test-running agent beside the live show) is applied and should make such failures rarer either way.

## Cost

No money. One answer.

## Cheapest alternative

If the answer is no (option a), a ticket whose pre-push run hits a known flaky test waits until that test's Bug is fixed,
or the flaky Bugs (AP-71, AP-80, AP-81) are ranked before every ticket their tests stop.

## Answer

Option (b), with a condition: "yes, but then the bug should be opened high prio" (the maintainer, admin session
2026-12-23). The Bug that lets such a push go is filed, or raised, at `priority: P1`. Recorded in
`docs/decisions/2026-12-23-push-with-failures-in-untouched-code.md`.
