---
title: May the reviewer rely on CI for the test files CI runs, and re-run only what the change adds or alters?
status: open
kind: a question about loosening a check (RULES section 4)
raised_by: the retro of AP-61 (`runs/AP-61/retro.md`, proposal 5)
blocks: nothing; reviewers keep re-running whole suites until this is answered
created: 2026-12-18
answered:
---

## What is needed

**Should the reviewer re-run only the test classes a change adds or alters, plus any test file CI does not run,
and count a green CI run named in its prompt as proof for the rest?**

## Why it is asked

On AP-61 the three checks ran at once on this machine, and the reviewer's own time limit killed its full run of
`test_show.py`. The test still ran everything, and CI had run everything green on the same commit. The checks took
about 25 minutes of wall time, and the reviewer repeated what CI and the tester had already shown.

## Why it waits for the maintainer

Today the reviewer repeats any test it relies on. The proposal lets it rely on CI instead, so the reviewer would
see less with its own eyes. That loosens a check, and loosening is the maintainer's call (`.claude/rules/RULES.md` section 4).

## Cost, risk and the alternative

- Cost: none; it saves time and tokens on every ticket.
- Risk: a test that passes on CI but fails on this server would be seen only by the tester. Since AP-62, CI must run
  every committed test file or list it with a reason, which narrows that gap.
- Cheapest alternative: keep things as they are, and give the reviewer a longer time limit for whole suites.
