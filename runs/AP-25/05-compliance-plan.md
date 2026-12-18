---
ticket: AP-25
stage: compliance-plan
role: compliance
result: clear
commit: c18ebf324476c504f9e33c57e80dec0b7e69306d
model: claude-sonnet-5-5
tokens_out: total 34190
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. `04-plan.md` keeps the design that `02-compliance-plan.md` cleared and adds the alarm lines. These are read from
the monitor's public file and pass an allow-set of the monitor's own sentences. Nothing private, no licence doubt, no
money. Three notes go to the build.

## What was done

Read the ticket (DoD item 6 included), `04-plan.md`, `02-compliance-plan.md` and `03-plan-decision.md`. Checked the
plan's claims about AP-40 against `infra/monitor/monitor.py` at the commit.

1. **What it touches.** As before: stage markers (key, stage, role, time), run records and branch names, the usage
   guard's memory, the last event of the operational story (kind and reason only), board titles, agent descriptions, a
   yes/no from the process table. New: `alarms-public.json` from the monitor's state folder.
2. **Where it ends.** One file, `dev-state.json`, in the ignored results folder (`git check-ignore` confirms the path
   is matched), served read-only at `/dev-state` and shown on the page. Markers stay in a private folder outside Git. No
   other company, no model call.
3. **Less data.** The alarm lines are the closed set that `public_line()` can write (verified: fixed sentences, no
   figure). The plan accepts only those exact sentences, caps them at 10 and does not copy `at`, the folder path or any
   extra key. Present state only, no history. Nothing more can be cut.
4. **Failure.** A missing, stale, torn, linked, oversized or wrongly shaped alarm file gives a fixed state and never
   changes `state` or `line`. The monitor folder's path (it may hold the login) is never read into a value. `begin`,
   `end`, the exporter's stderr and the journal carry fixed words only (condition 7 of the decision); the whole file is
   scanned before the rename.

Confirmed against the code: `alarms-public.json` is written as `{"at", "lines"}` by `write_text`, so a torn read is
possible, as the plan says; the plan handles it and hands the monitor's side to the `pm`. The page uses `textContent`,
so markup cannot run.

## Evidence

- `infra/monitor/monitor.py`, `public_line` (line 88) and the public file write (line 1157): shape and sentences as
  the plan states.
- `git check-ignore -v services/runner/results/dev-state.json`: matched by `services/runner/results*/`.
- The plan's L3 table puts a known test value of each kind into every input, including the new alarm file and the
  monitor folder path, with a broken version for each row.

## Decisions and open points

Notes for the build and the second look:

- Importing `public_line` runs the monitor's module code in the exporter. The plan says module code runs only under
  `main()` and tests it. Keep that test, and check that the import raises no output and reads no file.
- The follow-up ticket (AP-25b in the plan) is not on the board yet. The plan says the `pm` files it before approval;
  this is a request to the `pm`, not a block. The things that only the installation proves must not be claimed as proven
  in the build record.
- The public page shows that a maintainer session is open (accepted in `02-compliance-plan.md`, unchanged).
- Licences and terms: standard library only, a headless browser in the evidence (already used by AP-18), no new
  service. Money: none; a user timer on the project's computer.
- Nothing is for the maintainer.

## Workflow observations

The plan's size (about 270 lines) cost a full re-read to find what changed against `01-plan.md`; the Summary named the
changes well, which made the second look cheap.
