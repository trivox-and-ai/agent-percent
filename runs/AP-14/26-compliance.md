---
ticket: AP-14
stage: compliance
role: compliance
result: clear
commit: 27a33b7e4bb42e29964bc55d82d48f239b88af25
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 28712
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Verdict: `clear`. Since the last look (`22-compliance.md`, commit 4adbf59) the change makes the hook deny more (unknown `gh`
commands, git options put together by the shell), names the hook's limit in a decision, and changes the finish skill, the
reviewer and the tester. It adds no place where data is written, sent or shown. The private list is still missing, so names
and streets are checked nowhere.

## What was done

Read the last compliance record, the build record `25-build.md` and the diff from 4adbf59 to this commit (hook, tests,
agents, finish skill, decision, session record, board). Ran `python3 tools/check_private.py commits base..HEAD` and `files`.
`install` was not run; the private list was not opened. One of my own search commands was denied by the hook because it
named the private list's place; I did not repeat it.

## Evidence

- Scan of commits and files: exit 0, no finding; both warn that the private list is missing or empty.
- Commit identities: one author and committer, a no-reply address.
- Hook: `SENDS` and `BUILT_OPTION` only add denials; a denial names neither the command nor the finding. No new log, file,
  or send.
- Decision `docs/decisions/2026-12-14-what-the-command-hook-is-for.md`: names the maintainer as owner and the session that
  decided; it loosens what reviewer and tester block for this hook only. Because a deliberate bypass is now a note, a private
  value could leave by that route until AP-4 and AP-8 separate the agents. This is the maintainer's recorded decision, and
  the gap is a requirement of those tickets, so it is not a block here.
- Finish skill: after the third round no stop for the maintainer; after the sixth a request is filed. Loosening a check is
  still never the way out. No data flow.
- No licence, platform term or money is added.

## Decisions and open points

No block. Notes:

- For the maintainer: fill the private list (request `admin/requests/2026-12-14-private-list.md`); until then the scan
  finds forms only.
- Until AP-4 and AP-8 are done, nothing outside the agents' own care stops a deliberate publication of a private value
  through the shell. Keep both tickets on the near side of AP-1 and of any first video.

## Workflow observations

The scan cannot see names until the list is filled; this has been the open point of every look so far.
