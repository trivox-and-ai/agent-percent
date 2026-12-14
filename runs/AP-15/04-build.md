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

Fixes the three ways around the merge check that the test found. The check now reads a command as a shell does.

## What was done

- `.claude/hooks/merge_email.py` is rewritten: comments, the next command in a chain and a longer domain no longer
  vouch for a merge; a quoted or nested command is looked into; unreadable input is denied.
- The `finish` skill says that a check without its record does not count.
- ADR-002 (two spaces, development and operations) and the documents it changes travel in this pull request.

## Evidence

- `evidence/merge-hook-before.txt`: the extended tests against the first version; 8 cases fail.
- `evidence/merge-hook-after.txt`: the same tests against the new version; all pass.

## Decisions and open points

- `02-review.md` does not exist. The first reviewer reported `merge` but left no record, so that review does not
  count. A new one follows.
- A command that only writes about merges, such as a here-document, can be denied too. That is the safe direction.

## Workflow observations

- The first review saw one of the three holes and called it a note; the test called it a failure.
- The session took the reviewer's word that the record was written and noticed only when copying it.
