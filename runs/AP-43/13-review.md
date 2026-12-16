---
ticket: AP-43
stage: review
role: reviewer
result: merge
commit: d1747341a9c218f847987a3e9d878d008538bf7d
model: sonnet
tokens_out: total 37656
started: 2026-12-16
ended: 2026-12-16
---

## Summary

All four Definition-of-Done items are proven; no blocking finding. The three test files pass here (52 tests, with an empty temporary home that stays empty). Nothing was run against the live show.

## What was done

Read the ticket, the diff against `base` (12 files outside `runs/`), the build and test records, and the plan's F1 to F9 table. Ran the test suites under `nice`, and tried the three checks by hand.

## Definition of Done

1. F1 to F9 fixed or recorded: the plan's table (`runs/AP-43/01-plan.md`, section 1) maps each. F1 (`show think 0` proof), F8 (hook command), F9 (literal `31feace`, which is a commit and an ancestor of main, checked here) are in the README diff. F2/F6 and F3/F7 by the new scripts. F4/F5 in `show-checkout`. Proven.
2. F4/F5 with tests seen to fail: `show-checkout` refuses a clone without `services/runner/results` unless `--move-from` or `--fresh`, and the failed-start hint differs for the cutover. `test_show_checkout.py` passes (24 tests). The tester's record 11 shows the tests failing with the fix reverted (rows 3 and 4). Proven.
3. No public name or home path in README commands: `public-check` and `show-log` read the name with sed and never print it. `test_readme_commands.py` runs every README command in a temporary home and confines paths to it. Passes here; record 11 shows it fails on a leaking `public-check` and on a leaking README command. Proven.
4. Downtime and results check: `downtime` hand cases (one outage gives 2 s; a log ending down says "still down" and exits 1; clean log gives 0). `results-check` searches the whole `story.jsonl` (not the 400-event window). It gave `FAILED` with names only, exit 1, for a missing file. Record 11 shows the "last 400 only" and "whole-file" mutations failing. Proven.

## Evidence

- Ran `test_checks.py` (24 tests), `test_readme_commands.py` (4) and `test_show_checkout.py` (24) under `nice`, with a temporary home from a script file: all OK, home left empty.
- Broke input by hand. `downtime` on a log with a 000 outage, on a log ending in 502, and on a log with no failure gave the right numbers and exit codes. `results-check` with best.json missing from the new folder, and with another file missing, failed with names and no content.
- Checked `31feace` exists and is an ancestor of `base`.
- Looked for private text in the README and the scripts (`/home/`, user names): none.
- Every changed file is needed. `.github/workflows/ci.yml` runs the new tests. `board/backlog/006-AP-24.md` is the follow-up that hands the deploy to the new checks; the plan names it.

## Findings

No blocking findings.

Notes:
- `infra/prod-server/downtime`, last print: "1 outages" (a plural for a still-finished log with one outage). The still-down message has the plural, the normal one does not. Cosmetic.
- `infra/prod-server/README.md`, cutover section: the procedure on a live service is not proven, and the README says so itself. It ran once in AP-42 and is not repeated; it was exercised in order against a stand-in in the build record. No ticket here claims more.
- Prose in the README is not scanned by the README test (tester row 8); only indented command blocks are. Same for the "better" mark in `results-check` (tester row 12). Neither is named by an item.

## Workflow observations

The first CI failure came from a test that used the real home; it was caught in round 1 and fixed with a guard on paths, which is a good fix.
