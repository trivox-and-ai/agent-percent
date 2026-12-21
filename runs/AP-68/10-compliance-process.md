---
ticket: AP-68
stage: compliance
role: compliance
result: clear
commit: defeabf1fe64338dd14717631ba17be882ded7f3
model: sonnet
tokens_out: total 23218
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Clear. The follow-up change (reviewer wording, `infra/worker/` restarts nothing, `--part` for the mutation script,
a CI timing note) writes, sends and shows no new data, adds no licence or cost, and no private value is in it.
It does not loosen a rule, guard or gate (see Decisions).

## What was done

Read the diff `base...HEAD` (7 files, records included) and `runs/AP-68/09-process-build.md`. Checked that nothing on
this server reads `infra/worker/` (grep of units, timers, workflows and code: only the worker scripts, docs and the
private-check tool's own exception list mention it). Checked the new argument parser for what it prints and runs.

## Evidence

- CI run 50852973211 on this commit: success.
- `python3 tools/check_private.py commits base..HEAD`: no finding; it warned that the maintainer's private list is
  missing or empty, so names and streets were not checked by pattern. I read the diff by eye for a person, address or
  secret: none.
- The new mutation script option takes only digits and `--part`; it prints counts and mutation names, no environment
  or argument echo beyond a fixed message.
- `python3 tools/check_private.py files`: run before handing over, result in the reply.

## Decisions and open points

- Loosening: the list of paths that restart nothing now includes `infra/worker/`. This is not a loosened gate: the
  scripts are for worker PCs and nothing here runs them; the default for an unlisted path stays "restart the show";
  a test and a seen-to-fail mutation pin the entry. It only avoids needless stream restarts.
- Mutation-script change makes an unmatched name exit 2 instead of passing silently: a tightening.
- The reviewer agent now answers the build record's open points: a tightening of wording.
- Note: the private list is missing on the clone, so the name check could not run; the maintainer installs it.

## Workflow observations

The private-list warning means this check is blind for names on every clone made from the scratchpad.
