---
ticket: AP-47
stage: compliance-plan
role: compliance
result: clear
commit: 99c8082012ae89762e4c58c9ab785fa73937d003
model: sonnet
tokens_out: total 28353
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. The plan installs an existing exporter by the deploy and measures it; it adds no new place where private data
is written, sent or shown, spends no money and adds no licence. Four notes for the build.

## What was done

Read the ticket and `runs/AP-47/01-plan.md`; ran `python3 tools/check_private.py files` (exit 0, warning that the
private list is empty, so names are not checked by it; the plan was also grepped by hand for server paths, user names
and addresses: none).

1. What it touches: the deploy's unit lists, two unit files (already public), a settings drop-in holding the
   development repository, the sessions' work folder and the page's public host name, the exporter's output
   (`/dev-state`: ticket, stage, plain alarm lines), measuring scripts and their records.
2. Where each ends: the drop-in only in the live user unit folder, mode 600, written with the file tool, never in the
   repository, a record or a command argument. The page gets only ticket, stage and the monitor's public lines. The
   measuring scripts print times and fixed words. No other company receives anything.
3. Less: the scripts read the work folder from the unit's settings themselves and never print it; test copies use a
   test state folder so they never read the live markers. Nothing is kept longer than before.
4. Failure: the scripts treat an unreadable file as "not shown" and go on; leftover units are counted and fail the run.

Licences and terms: nothing added. Money: none. The `claude -p` stand-in is a script, so no tokens are spent.

## Evidence

- `python3 tools/check_private.py files`: exit 0 with the empty-list warning.
- The plan holds no absolute path, user or host name.

## Decisions and open points

Notes for the build, not blocks:
- Scripts and test failure output must not print an exception text that carries the drop-in's values (paths, host);
  catch and print a fixed word. The second look will check the evidence files for this.
- The measuring scripts' logs and the exit-code files stay in the scratch area, not in `runs/`, unless free of paths.
- `/dev-state` must never show the sentence of a session's working folder or the host name; the second look compares
  the page's output with the drop-in's kinds of value.
- The two-pull-request path (order A) and item 1's option are the decider's; nothing private depends on them.
  Option 2 stops the live monitor's timer for six minutes: marked as plan says, not a compliance matter.

## Workflow observations

None.
