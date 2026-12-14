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

Built first at the maintainer's request: no personal email address gets into a
commit, a push or a merge.

## What was done

- `tools/check_emails.py` checks author, committer and message. Git hooks run it before each commit and each push,
  CI runs it on each pull request and on `main`. It never prints the address it found.
- `.claude/hooks/merge_email.py` denies an agent's merge that does not name the no-reply address, because GitHub
  otherwise writes the merge commit with the account's own.

## Evidence

- `evidence/email-tests-before.txt`: the tests with the checks switched off; every refusal fails.
- `evidence/email-tests-after.txt`: the same tests with the checks on; all pass.

## Decisions and open points

- The git hooks are copied into each clone by `install`; a clone without them is still covered by CI.
- The merge hook reads the command text. It stops a mistake, not somebody who hides the command in a script. A merge
  made on the website depends on the account's own email privacy setting.
- The compliance agent and the scan for other private data are AP-14; the audit is AP-16.

## Workflow observations
