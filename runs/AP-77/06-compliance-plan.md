---
ticket: AP-77
stage: compliance-plan
role: compliance
result: clear
commit: 4be64e4c2e5cc4765f762a03aeead8d898cfd6a0
model: sonnet
tokens_out: total 37274
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. The amended plan (decision conditions 3 and 4, the fifth item) only adds a test-settings environment line to the
page unit, moves test assertions to the test state folder and tightens a check. Nothing new is written, sent or shown;
no money, no licence. Three notes for the build.

## What was done

Read the ticket as amended by `runs/AP-77/05-pm.md`, `04-decision.md`, `01-test-intent.md`, and my earlier look
(`02-compliance-plan.md`). In `base` (which holds AP-82) I read `publish`, `marker_folder` and the `/dev-state` handler
with `dev_state_folder` and `dev_state` of the page. Read the branch's change to `deploy` (render and the unit lists).
Ran `python3 tools/check_private.py commits base..HEAD`: exit 0, with its warning that the private list is empty, so
names are not checked by it.

1. Touches: `render()` gets one more `Environment=` line for the page unit in test settings only; the test suite reads
   the test state folder instead of the test checkout's results; the four documents drop the old file path. The
   data is the development state file AP-25 already cleared (ticket, stage, public alarm lines, filtered, size capped).
2. Ends: the file lives in the exporter's markers folder (mode 700, the project's user), is served by the page's
   `/dev-state` and shown on the public page, as before AP-82. The test copy has its own folder (`<test state>/dev`),
   so it never reads or writes the live one. Nothing goes to another company.
3. Less: the move takes the file out of the show's results folder; the page reads one fixed file name only, never lists
   the folder. Retention is unchanged (one file, rewritten).
4. Failure: the exporter writes through a temporary file and a rename and sweeps only its own temporary prefix; a
   failing page read gives the empty "not known" state; the page unit line is absent in a live render, so a missing or
   different line cannot expose a test folder on the live page.

Licences, platform terms and money: nothing added, nothing spent.

## Evidence

- `base` `services/web/live/serve.py`: `dev_state_folder()` from `AGENT_PERCENT_DEV_STATE`, `XDG_STATE_HOME`, `HOME`;
  `dev_state` opens with `O_NOFOLLOW`, regular file only, 64 KiB cap; the route reads the fixed name `dev-state.json`.
- `base` `tools/devstate.py`: `publish` writes into the markers folder (mode 700 on creation), removes only names
  starting `.dev-state.json.devstate-`.
- Branch `deploy`: the new `AGENT_PERCENT_DEV_STATE` line is added only where the unit text runs the exporter. Condition 3
  of the decision still has to add it for the page unit (the build's job).
- `python3 tools/check_private.py commits base..HEAD`: exit 0 (warning above). No server path, user or host is named in
  this record.

## Decisions and open points

Notes, none blocks:

1. The markers folder also holds the development sessions' markers and the exporter's lock. The page must stay limited to
   the one fixed file name; the build should not add any listing or second route there. The `O_NOFOLLOW` guard covers
   the file, not a link in the folder path; the folder is the project's own, mode 700, so this is not worse than before.
2. The page unit's line must exist in test renders only. A live render with it would point the live page at a test
   folder; the planned test (live half, seen to fail) covers this. Keep that row.
3. The live drop-in must never hold `AGENT_PERCENT_DEV_STATE` (decision condition 6), and no output may print the drop-in's
   values.

## Workflow observations

- Two records named `05-` exist on this ticket (pm and the look the decision named); this one is `06-` by the stage's
  order of writing.
