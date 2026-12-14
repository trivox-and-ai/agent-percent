---
ticket: AP-14
stage: compliance
role: compliance
result: clear
commit: e1bb3529ce901586cb2c34688a54440450b5d2f8
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 24120
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Verdict: `clear`. Second look at the finished change after the fix commit. The fix only tightens the hook and the scan;
it adds no place where data is written, sent or shown. The private list was still missing, so names were not checked.

## What was done

Read the ticket, `06-compliance.md`, `08-test.md`, `09-build.md` and the fix commit (`e1bb352`: the hook, the scan, the
tests, the records). Ran `python3 tools/check_private.py commits base..HEAD` and `files`; ran the tests. `install` was
not run.

## Evidence

- Scan of the commits and of the files: exit 0, no finding; both warn that the private list is missing or empty.
- Tests: 67 run, all pass.
- Commit identities: one author and committer, a no-reply address.
- Fix commit: the hook now denies GitHub's API in any letter case and a pattern or variable in the path to the private
  list, and denies the call when its helper stops in any way (a denial that fails open is closed). The scan now removes
  invisible characters before matching, reads UTF-16 text inside binary files, and counts lines in linear time. Each
  has a case that failed on the tested version (`evidence/round-2-tests-before.txt`).
- Findings still print place and kind only. No network call, no new dependency, no money, no licence question
  (standard library only).
- New records (`06` to `09`, evidence files): no private value found by the scan or by reading their summaries.

## Decisions and open points

No block. Notes:

- **For the maintainer:** fill the private list (`tools/check_private.py install`). Until then names and streets are
  checked nowhere, in hooks or in a look.
- Limits that remain and are named in the files: a `gh` alias, a path or command put together from pieces, a value split
  over two lines, text in pictures or encodings, what a script sends by itself.
- The first look's conditions were met as recorded in `06-compliance.md`; the fix did not undo them.

## Workflow observations

The test round found two ways around the checks that the first compliance look did not; the second look was cheap
because the fix was small and each case came with a failing-first test.
