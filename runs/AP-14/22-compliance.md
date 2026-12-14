---
ticket: AP-14
stage: compliance
role: compliance
result: clear
commit: 4adbf598a2b5919781c6e70874cb27931c226e8b
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 27298
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Verdict: `clear`. Since the last look (`18-compliance.md`, commit 0256fe2) the change turns the git check of the hook
into an allow list, adds a rule for fixing the kind of fault, one story (AP-20), one decision and records. It adds no
place where data is written, sent or shown. The private list is still missing, so names and streets are checked nowhere.

## What was done

Read the last compliance record and the diff from 0256fe2 to this commit (hook, tests, finish skill, tester agent,
board, decision, session record, STATUS, records and evidence). Ran `python3 tools/check_private.py commits base..HEAD`
and `files`. `install` was not run; the private list was not opened.

## Evidence

- Scan of commits and files: exit 0, no finding; both warn that the private list is missing or empty.
- Commit identities: one author and committer, a no-reply address.
- Hook (`.claude/hooks/private_data.py`): `GIT_COMMANDS` allow list, denial of variables that give git other settings,
  and of commands that run others (rebase, bisect, submodule) when they carry a denied git command. It only denies more;
  a denial names neither the command nor the finding. No new log, file or send.
- Finish skill and tester agent: wording about fixing a kind of fault. Nothing private, no new data flow.
- `board/backlog/007-AP-20.md`, `docs/decisions/2026-12-14-when-a-video-is-published.md`, AP-1 and AP-4 additions, STATUS,
  session record: no private value. AP-20 forbids upload anywhere else than the project's own website and requires a
  compliance look at picture, sound and text before the first video goes online.
- Renamed board files, evidence files and build, review and test records: no private value, path or token found.

## Decisions and open points

No block. Notes:

- For the maintainer: fill the private list (request `admin/requests/2026-12-14-private-list.md`); until then the scan
  finds forms only.
- For AP-20 and AP-1: the best published result keeps the holder's public name and a link, and a script looks it up
  again. Which site is read, and its terms for automated reading and for naming the holder, are not yet checked. Check
  at the plan of AP-20 and at AP-1. Hosting and traffic money fall under AP-4.
- No licence or money is added by this change.

## Workflow observations

The scan cannot see names until the list is filled; this has been the open point of every look so far.
