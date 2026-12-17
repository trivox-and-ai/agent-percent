---
ticket: AP-53
stage: compliance
role: compliance
result: clear
commit: f44b4137b633907eae71613d04b05975ecdf78e6
model: sonnet
tokens_out: total 29162
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The change adds only `checks.not_copied` (at most 20 relative paths, escaped and cut) and `checks.not_copied_count` to the deploy record. Nothing new is sent, shown on stream, spent or licensed.

## What was done

Read the ticket, `02-compliance-plan.md` and `git diff base...HEAD` (deploy, its README, the tests, the mutation list, the records). Ran `python3 tools/check_private.py commits base..HEAD`: exit 0, no finding; it warned that the maintainer's private list is missing or empty, so names and streets were not checked by it. I looked by hand for home paths, hosts and secrets in the diff and the records and found none.

## Evidence

- Names enter the record only through `named()`: relative, `\xNN` escapes, 200 characters, 20 listed, the rest counted. No error text is kept; the deploy log line prints a count only.
- Links, pipes and sockets are named and never followed or waited on (`O_NOFOLLOW`, `O_NONBLOCK`, fstat check). A partial copy is removed. Files are copied into the same snapshot as before; nothing new is written elsewhere.
- Verdict is `not-run`, never `ok`, for a smaller comparison; `failed` still wins.
- Plan notes followed: `services/web` does not read `checks` (grep finds none) and the build record says so; names are logged by count only.
- Test content strings are placeholders, no real values.

## Decisions and open points

- Note: whoever later prints `checks.not_copied` on a page must escape it as text (the build record repeats this).
- Note: the private list is not installed, so the scan is weaker than intended; for the maintainer, not a block here.

## Workflow observations

None.
