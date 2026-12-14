---
ticket: AP-14
stage: build
role: developer
result: done
model: claude-opus-5-5
tokens_in:
tokens_out:
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Fixes the failure of `12-test.md`: a check that takes too long is now a denial.

## What was done

- `.claude/hooks/private_data.py` gives up after 30 seconds and denies the call; its timeout in the settings is 60.
- It denies a command whose files are larger than 10 MB together, without reading them.

## Evidence

- `evidence/round-3-tests-before.txt`: the new cases fail on the version that was tested.
- `evidence/tests-after.txt`: all tests pass.
