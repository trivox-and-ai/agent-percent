---
ticket: AP-43
stage: compliance
role: compliance
result: clear
commit: 51f4bdc3d18356bbb28a1919018120ffc26b0486
model: sonnet
tokens_out: total 25384
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. The change is a process rule, a board-tool refusal with tests, and AP-27's deploy record. Nothing private,
no new data flow, no licence or money.

## What was done

Read `git diff base...HEAD` (finish skill, board README, `tools/board.py`, its tests, `runs/AP-27/13-deploy.md`).
Ran `python3 tools/check_private.py commits base..HEAD`: no finding, but it warned that the private list is missing
or empty, so names, streets and the like were not checked by it. I read the deploy record by hand and grepped it for
home paths, addresses, emails and URLs.

## Evidence

- `board.py`: reads two frontmatter fields of run records and refuses if empty. No write, send or display of data.
- Deploy record: paths are written with `~`, scratch folder as "W", the public name is stated as read only inside
  the probe and not printed; only local `127.0.0.1` URLs appear; hashes are of a results file and an other-project
  snapshot (digests, no content). No environment file, token or phone/email.
- Records and tests add no external service, licence or spend.

## Decisions and open points

- Note: the private-list warning means the automatic name check did not run here; the maintainer may run
  `tools/check_private.py install`.
- Note: the record names an "other project" on the same machine only as a count and a digest; acceptable.

## Workflow observations

The `model:` and `tokens_out:` fields of this record are left empty as instructed; the new refusal will
ask the caller to fill them.
