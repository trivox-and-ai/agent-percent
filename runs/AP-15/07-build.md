---
ticket: AP-15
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

Fixes the second review's blocking finding. A merge now passes only when every option in it is known to the check.

## What was done

- `.claude/hooks/merge_email.py`: options are read one by one, with their values. An unknown option, `--admin` among
  them, denies the merge. `--help` counts only on its own. A variable in place of the command word is treated as `gh`.
- The docstring says what the check cannot see: a merge inside a script, an alias or a file.
- AP-9 has a new measurement and AP-17 is a new ticket; both travel in this pull request.

## Evidence

- `evidence/merge-options-before.txt`: the new cases against the second version; 8 fail.
- `evidence/merge-options-after.txt`: all tests pass with the third version.

## Decisions and open points

- The review's third note, that the CI check looks at the whole history on a first push of `main`, is intended.

## Workflow observations

- Review and test disagreed for the first time: the test passed a version in which the review found a way around.
  Listing what is allowed ended the series that listing what is forbidden had started.
