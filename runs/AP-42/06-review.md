---
ticket: AP-42
stage: review
role: reviewer
result: merge
commit: c869954540ddd0d62681e0921f64ba7ad52b5ad5
model:
tokens_out: total 32024
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Merge. The live server state matches what the deploy record claims for all three items. No blocking finding.

## What was done

Read the ticket, the diff (board files and run records only, no code) and `runs/AP-42/04-deploy.md`. Checked the live
server read-only.

## Definition of Done

1. Show, user service and `show think` run from their own checkout at a commit of `main`: proven on the server now.
   `systemctl --user cat` shows `ExecStart`/`ExecStop` under `%h/show/agent-percent`; service active; the page process
   runs `~/show/agent-percent/.../serve.py`; the checkout is at fdc9bbd (a main merge commit), clean, marked `show`.
   `show check` there says allowed; in the development checkout (now at f6ba296) it says refused. The `show think`
   run and the hook denial were seen in the record, from a worktree with main's code (stated openly).
2. Page answers, tests pass: local page answers 200 now. Public name and the 70 + 19 tests rest on the record
   (probe codes, seen-to-fail 502 during the move); I did not re-run the tests so as not to load the live lab. The
   diff since that run touches no code, so the record stands.
3. Results kept: `best.json` is byte-identical in old and new folders; `out/` has 96 files old and 98 new; old folder
   still present (nothing deleted); `story.jsonl` is in the new folder.

## Evidence

- Server: unit, state, process lines, curl 127.0.0.1:8018 -> 200, `show check` in both checkouts, `cmp` of best.json.
- Tried to find private data: searched the diff for the public host name (read by a script, not printed): absent; no
  `/home/` paths; homes are written as `~`.
- Tried the loose end: the development checkout is no longer at 31feace (it has the guard and refuses), so the open
  point of the record is already closed.
- A diff of base...HEAD touches 7 files: all are needed (ticket move, board counter for AP-43, AP-43 follow-up,
  four run records).
- The page's own `/story?after=0` window holds 400 events with 2 `better`; the record's own note about this window is
  accurate and is carried to AP-43.

## Findings

- note: `runs/AP-42/04-deploy.md` item 1: the refusal of `show think` and the hook denial were proven in a worktree,
  not in the development checkout; now moot because that checkout refuses on its own.
- note: items 2 (public name, tests) were not re-run by me; they depend on the record.

## Workflow observations

None beyond those in the deploy record.
