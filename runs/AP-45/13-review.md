---
ticket: AP-45
stage: review
role: reviewer
result: merge
commit: 003522c5721a8b9d26a8690ba439f8d082ef4ad9
model: sonnet
tokens_out: total 35558
started: 2026-12-17
ended: 2026-12-17
---

## Summary

All three Definition-of-Done items are proven by tests I ran myself on this commit. No blocking findings.

## What was done

Definition of Done:
1. Every row gives the expected result, each shown by a test seen to fail. I ran `test_checks` (58 OK), `test_deploy` (94 OK, 663 s) and `test_show_checkout` (24 OK). `seen_to_fail_checks.py` printed "55 mutations, 0 not caught". By hand, `downtime` refuses 99:99:99 and `results-check` compares a file named `in`.
2. README test reads every command or lists what it does not run: `test_readme_commands` 8 OK. It reads indented blocks, fenced blocks and inline spans, and `PROSE` lists the skipped texts with reasons.
3. No check prints a public name, a home path or file content: the `tearDown` of `test_checks` asserts this on every run, and the test passes. The mutation set includes leaks.

## Evidence

- Probes: 99:99:99 gave exit 2 "not a probe log". An unreadable `in` file gave `FAILED unreadable: in`, with no traceback. A changed `in` gave `FAILED changed: in`.
- Diff scope: eleven files under `infra/prod-server/`, plus the ticket move. `board/` and `STATUS.md` changes are only the ticket move, which the pipeline needs. The diff has no private paths. The only `/home/` hit is a test asserting its absence.
- Test timing: the `test_deploy` run (663 s) took long because other agents were running tests at the same time. I read nothing into it.
- Not run: the real journal, the live show and the tester's own run (condition 10 belongs to the tester).

## Findings

None blocking. Notes:
- Note: `seen_to_fail_checks.py` takes several minutes to run and is not wired into CI. This is acceptable as a manual tool.

## Decisions and open points

None.

## Workflow observations

The `test_deploy` run is slow (about 11 minutes under load).
