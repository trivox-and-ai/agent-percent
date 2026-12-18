---
ticket: AP-61
stage: compliance
role: compliance
result: clear
commit: 591999319f4ff8195e1859b428eb88ad06145b5b
model: sonnet
tokens_out: total 21651
started:
ended:
---

## Summary

Process fixes (tester, workflow plan gate, one admin request): nothing private, nothing unlicensed, no money.
No gate is loosened; the one proposal that would loosen the reviewer is left as an open admin request.

## What was done

Read `git diff base...HEAD` (3 files plus the new request) and the commit list. Ran the private-value check.

## Evidence

- CI run 50317571974 on this commit: success.
- `python3 tools/check_private.py commits base..HEAD`: no finding. It warned that the maintainer's private list is missing or empty, so names and streets were not checked; I read the diff by eye and found none.
- `.claude/agents/tester.md`: (a) a tool with outside state runs with `AGENT_PERCENT_DEV_STATE` set to a scratch folder (keeps state out of real folders; an environment variable name only, no value); (b) a forbidden crash or wait named in the `finish` skill is now a `fail`. Both make the tester stricter or safer.
- `docs/workflow.md` row 6: the plan and decision must name the finish skill as read. Adds a requirement; tightens.
- `admin/requests/2026-12-18-reviewer-reruns-only-changed-tests.md`: status open, asks the maintainer; the reviewer's behaviour is unchanged. This is the right route under RULES section 4. No personal data; one time figure and a test name only.

## Decisions and open points

- Loosening check: none found. The reviewer stays as is until the maintainer answers the request.
- No licence, platform-terms or money questions.

## Workflow observations

The private list is absent on this clone, so the pattern check covers less than usual; not made worse by this ticket.
