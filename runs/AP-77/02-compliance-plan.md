---
ticket: AP-77
stage: compliance-plan
role: compliance
result: clear
commit: e336d8f932f0564780cfaa1c9436b365565c80b7
model: sonnet
tokens_out: total 34614
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. The plan (AP-47's C1 to C4 and C6, as decided) moves two existing, public unit files into the deploy's lists and
changes tests and documents. It adds no new place where private data is written, sent or shown, spends no money and
adds no licence. Three notes for the build.

## What was done

Read the ticket, `runs/AP-47/01-plan.md` (what changes, the drop-in, how the install reaches the server, leftovers),
`runs/AP-47/02-compliance-plan.md` (the earlier look at the whole plan), `03-plan-decision.md` (conditions 1, 2, 4, 9,
10) and `runs/AP-77/01-test-intent.md`. Ran `python3 tools/check_private.py files` (exit 0; the private list is
empty, so names are not checked by it).

1. Touches: the deploy's unit lists and `render()`, two unit files that are already public and not edited, tests, four
   documents. The settings drop-in (development repository, work folder, public host name) is written by the
   coordinator outside the repository, mode 600; this Task does not write it.
2. Ends: unit files in the live user unit folder (no values in them). The test copy gets a markers folder of its own
   (C2), so it never reads or takes the live exporter's state. The exporter's output is ticket, stage and public alarm
   lines, as AP-25 cleared. Nothing goes to another company.
3. Less: the deploy never writes the drop-in; the stop is `disable --now`, kept off by `units.json`. Nothing is kept
   longer than before.
4. Failure: a unit that fails is a short oneshot with `TimeoutStartSec=15`, `Nice=10`, idle I/O; `units-failed` is
   recorded and the old units are kept; without the drop-in the page says "not known".

Licences, platform terms and money: nothing added, nothing spent.

## Evidence

- `python3 tools/check_private.py files`: exit 0 with the empty-list warning.
- The ticket, plan sections and test intent hold no secret, absolute path, user or host name.

## Decisions and open points

Notes for the build, not blocks:
- Tests and the live suite print fixed words only (the test intent says so). A failure must not print the drop-in's
  values or the live drop-in's path; the second look checks the suite's output and the committed files for this
  (condition 10).
- Tests that render with test settings must use a scratch state folder, never the live one; the live suite's
  assertion reads `systemctl show` fields, not the unit's environment.
- Documents (C6) describe the drop-in by its kinds of setting, never with a value or the live path.

## Workflow observations

None.
