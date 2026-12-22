---
ticket: AP-67
stage: close
role: coordinator
result: done
commit: f6ff435deb8ec8bfc3c820292690b4764e1692d8
model: opus
tokens_out:
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Closed after one round of checks on 6990793, where CI run 51108200014 succeeded: compliance `clear` (05), review `merge`
(06) and test `pass` (07, 28 cases and about 140 inputs; all four broken versions of condition 6 caught). All six
Definition-of-Done items are ticked, and each is proven in both records.

Two detours, both in the retro. The first branch carried a merge of `main` that the wider check refuses, so the ticket's
commits were replayed onto `main` under a new branch name without a force push (`04-build.md`, "After the build"). Then
the first commit of the check records was refused by this ticket's own check: the test record quoted six invented
inputs written as IPv6 addresses. The coordinator wrote them in words and noted the change in the record.

## Retro

| # | Kind | Outcome |
|---|---|---|
| 1 | fix | on a process branch after this merge, with its own checks |
| 2 | fix | on a process branch after this merge, with its own checks |
| 3 | fix | accepted with a corrected reason (AP-52 is in progress, not idle); AP-67 merges first, and AP-52's branch is replayed onto `main` before its next push |
| 4 | fix | on a process branch after this merge, with its own checks |

## After the merge

Condition 7: the main checkout runs `python3 tools/check_private.py install` and compares the installed copy with the
merged one. That is recorded with the process branch's records, because this record is written before the merge.

## For the pm

- An IPv6 address written directly after a colon is still not refused. The check's docstring and `tools/README.md` say
  so, and compliance reading covers it. The build record asks for a ticket.
- The tester measured 15.8 s on a 5 MB input of one repeated short form, twice the old check's time. Noted, not a
  failure.
