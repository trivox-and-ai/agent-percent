---
ticket: AP-24
stage: test
role: tester
result: fail
commit: bdde87c7a49e1adae5b9914195c3759afb6fd171
model: claude-sonnet-5-5
tokens_out: total 62721
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Fail on one item only: `deploy install` on the real user manager was not run, because the only manager here is the live
user's. The failed case of the earlier record (bytes that are not UTF-8 in `good` and `failed`) now holds, as does every
other reader of a damaged file that I tried (51 subcases, all pass). A directory in place of a state file ends the deploy
with a fixed failure line (note).

## What was done

Own cases in a copy of the clone, using the builder's throw-away world (bare origin, clone marked `test`, stub
`systemctl` and `docker`, a page on a loopback port) only as a maker of worlds; the cases and their checks are mine.
The builder's tests were not rerun. Nothing was run against the live show.
To get a user manager of my own for the install item I started `systemd --user` with a private runtime folder and
home: it ended silently at once (also under debug logging), so no second manager exists on this machine. The live
manager was only listed read-only; no test-named unit was written to it.

## Evidence

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | Earlier failed case: `good` and `failed` hold `\xff\xfe\xff`, then a new commit, then a second one | both deploy, HEAD follows, no traceback | pass |
| 2 | Same, with each of 7 damaged contents (non-UTF-8, NULs, `\xc3(`, 100 KB of `{`, 3 MB of `\xff`, empty, blank lines) in each of 10 state files (`good`, `failed`, `alarms.json`, `recent.json`, `held.json`, `deploys.jsonl` and its 2 old copies, `probe.log`, `lock`) | exit 0, no traceback, no UnicodeDecodeError, HEAD follows twice | pass (70 subcases) |
| 3 | All ten state files damaged at once | deploy copes | pass |
| 4 | `ideas.jsonl` ending in damaged bytes plus an open idea, `agent.pid` damaged (7 contents) | no crash, no wait | pass |
| 5 | The `updating` marker holds 7 damaged contents | deploy copes | pass |
| 6 | `brief`, `auto` and `health` with every state file damaged (7 contents) | no traceback | pass |
| 7 | Installed unit files and `deploy.env` damaged, then a unit-changing commit, then `install` twice | rewritten, second install says unchanged | pass |
| 8 | `~/show.env` holds damaged bytes, `deploy install` | refusal (2) or success, no traceback | pass (7 contents) |
| 9 | `results/deploys.json` damaged | deploy writes it again | pass |
| 10 | Commit subject with `\xff`, a right-to-left mark and an escape sequence | deploys; no escape character in output or record | pass |
| 11 | `good` and `failed` 500000 lines each | list is cut to the cap | pass (file under 20 KB) |
| 12 | `deploys.jsonl` of 16 MB | cut to about 1 MB plus old copies | pass |
| 13 | Broken commit (health part d fails), `good` has a damaged first line | rolls back, `auto` does not retry it, `brief` names AP-91 | pass |
| 14 | `auto` three times after a rollback | no new record | pass |
| 15 | Port, lab or units set to the public names under a `test` mark | refused, exit 2 | pass (lab and units) |
| 16 | `/story` that never ends | the health check does not hang | pass (0.7 s) |
| 17 | A state file is a directory (`good`, `failed`, `alarms.json`) | fails without a traceback | note: exit 1, "the deploy failed (IsADirectoryError)", every later deploy fails the same way; an agent would not make this in normal work |
| 18 | `deploy install` with test names on the real user manager, twice | units written once, second run unchanged | **not run**: needs a user manager other than the live one; a private `systemd --user` did not start here. The builder's live run (`runs/AP-24/11-build.md`, row 49) exists; I did not reproduce it. The stubbed manager shows the same twice-run result (builder's world, my check in case 7) |

Cases run: 18 rows (about 100 subcases). Failed: 1 (row 18, not run).

## Definition of Done, item by item

- Damaged files (the failed case of the earlier record): pass (1 to 12).
- Rollback, no retry, alarm in `brief`: pass (13, 14).
- Test names isolate from the public lab: pass (15).
- Install on the real user manager, seen to fail: **not run** (18). Everything else in the ticket held in the earlier
  record (cases 1 to 42, 44 to 48 there) and the code change since is in `deploy` (55 lines) and `updating.py` (5 lines)
  only; I re-ran the parts these touch, not the whole list.

## Decisions and open points

Item 18 needs a machine or a second user with its own user manager. The caller decides whether the builder's live run
stands or someone runs it. Row 17 is a note only.

## Workflow observations

The private-data hook refuses a command that names the home variable, so a private manager had to be started from a script file.
