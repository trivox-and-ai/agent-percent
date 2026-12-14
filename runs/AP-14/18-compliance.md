---
ticket: AP-14
stage: compliance
role: compliance
result: clear
commit: 0256fe22f72396de8191f6d6480a3ec52767c4b6
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 29690
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Verdict: `clear`. Since the last look (`14-compliance.md`) the change closes a git-alias way past the hooks, adds a
request to the maintainer and some tickets and records. It adds no place where data is written, sent or shown.
The private list is still missing, so names and streets are checked nowhere.

## What was done

Read the last compliance record, `17-build.md`, and the diff from the last looked-at commit to this one (hook, reviewer
agent, finish skill, request, board, STATUS, tests, records). Ran `python3 tools/check_private.py commits base..HEAD`
and `files`. `install` was not run.

## Evidence

- Scan of commits and files: exit 0, no finding; both warn that the private list is missing or empty.
- Commit identities: one author and committer, a no-reply address.
- Hook: denial of `-c alias.*`, `include.*` and `git config` of those names; the message names place and kind only.
  A timeout is no longer reported as an unreadable file. It only denies more and logs nothing.
- Finish skill: commit the records and check the scan did not refuse one before the retro clone. This keeps a record
  from being lost, and publishes nothing new.
- `admin/requests/2026-12-14-private-list.md` and `STATUS.md`: ask the maintainer to fill the list and say never to
  put a value in a ticket; no private value in them.
- `board/backlog/007-AP-19.md`: no personal data; the DoD forbids the screens from showing where the system runs or
  who runs it. No licence, platform term or money in it.
- Renames in the board and `retro.md`, `17-build.md`, evidence files: no private value found.

## Decisions and open points

No block. Notes:

- For the maintainer: fill the private list (request above); until then the scan finds forms only.
- Named limits remain: an alias that was there before, changed or deleted hooks, commands built from pieces, a hook
  killed by a signal, text in pictures. The hook's own file says so.

## Workflow observations

A look at a new commit was needed again because records and code changed after the last one. Cheap, since the diff was small.
