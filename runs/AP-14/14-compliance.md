---
ticket: AP-14
stage: compliance
role: compliance
result: clear
commit: 8f20820994a37a43aa27da87d67dde038f72e589
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 23815
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Verdict: `clear`. The change since the last look only closes a fail-open path in the hook: a check that runs too long
now denies. It adds no place where data is written, sent or shown. The private list is still missing, so names are not checked.

## What was done

Read the ticket, `10-compliance.md`, `12-test.md`, `13-build.md` and the diff from the last looked-at commit to this one
(hook, settings, tests). Ran `python3 tools/check_private.py commits base..HEAD` and `files` and the tests. `install` was not run.

## Evidence

- Scan of commits and files: exit 0, no finding; both warn that the private list is missing or empty.
- Tests: 70 run, all pass.
- Commit identities: one author and committer, a no-reply address.
- Hook: a 30 second alarm turns a timeout into a denial; settings give it 60 seconds, so the hook's own limit comes
  first. Files named by a command above 10 MB together are denied unread. Both have tests that failed on the earlier
  version (`evidence/round-3-tests-before.txt`).
- Messages still name place and kind only. No network call, no dependency, no money, no licence question.
- New record `13-build.md` and evidence files: no private value found.

## Decisions and open points

No block. Notes:

- For the maintainer: fill the private list (`tools/check_private.py install`); until then names and streets are checked nowhere.
- Named limits remain: `gh` aliases, commands built from pieces, a hook killed from outside by a signal, text in pictures.
- Board renames and `002-AP-18.md` in the diff carry no private data.

## Workflow observations

The gate worked: the earlier record was for an older commit, so this look was needed. A small fix with a failing-first test made it cheap.
