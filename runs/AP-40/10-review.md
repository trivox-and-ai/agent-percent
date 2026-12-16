---
ticket: AP-40
stage: review
role: reviewer
result: merge
commit: 3d183130799a6627937e42d98b03442f90085bee
model: claude-sonnet-5-5
tokens_out: total 36778
started: 2026-12-16
ended: 2026-12-16
---

## Summary

All 19 Definition-of-Done items have a proof that can be re-run on this commit; I re-ran the tests and the mutation harness. No blocking finding.
The real `show start` under a hold is reserved for the tester, as the approved plan says. Install and cost measurement belong to AP-24.

## What was done

Read the ticket (in-review), the diff against base (excluding runs), `04-build.md`, `06-plan.md`, `08-plan-decision.md`.

## Definition of Done

| Item | Proof |
|---|---|
| Script measures every part | `monitor.py measure` run here read disks, memory, load, show, lab, page, parts; `test_a_reading_has_every_field`, `test_no_model_is_called` |
| Intervals | `test_costly_probes_run_every_fifteen_minutes_only` (mutation caught) |
| Own user, nothing of the other project | unit test and `test_nothing_outside_the_project_is_walked` (mutation caught) |
| One configuration file | `thresholds.toml`; `test_levels_come_from_the_configuration_file` (mutation caught) |
| Alarm text, clearing recorded | `test_an_alarm_opens_rises_and_clears` (mutation caught) |
| Hold: no film, no build | `Hold` tests, show tests (106 pass), film writer tests; stand-ins. Real run under a real hold waits for the tester, which the plan allows |
| Clean-up keeps what it must, no film | `CleanUp` tests; mutations caught. Never run for real, by plan |
| Clean-up recorded; not-ours raised to a human; page restart once | tests with mutations caught |
| Session brief | SessionStart hook; `brief` run here exits 0 with an empty state |
| One request per condition; nothing private; ntfy; retries | tests with mutations caught |
| History cap and log rotation | History tests, mutations "no cap", "no thinning", "no rotation" caught |
| Units and steps written | `infra/monitor/*.service`, `.timer`, `README.md`; installing is AP-24's |
| Described in docs | `docs/monitoring.md`: says the monitor deletes no film and the page line is AP-25/AP-32's |

## Evidence

- `nice python3 infra/monitor/test_monitor.py`: 45 tests OK.
- `nice python3 services/runner/test_show.py`: 106 tests OK.
- `nice python3 infra/monitor/seen_to_fail.py`: 41 mutations, 0 not caught; checkout stayed clean.
- `monitor.py measure`, `brief`, `allows-build` with a temporary state folder: all exit 0, a sensible reading, no error. Nothing was written to the checkout.
- `tools/board.py validate`: valid. `check_private.py files`: ran; it warns that the private list is empty on this clone (not a finding).
- Rules: no guard loosened; the added SessionStart hook is read-only and ends with `|| true`.
- No changed file is without a need: settings.json (brief), ci.yml (tests), board files (moved items), film.py and show (hold), STATUS/admin/infra READMEs (described).

## Findings

- note: `runs/AP-40/04-build.md` still says 46 tests and 43 mutations; the code now has 45 tests and 41 mutations (the later plan already says 41). `08-plan-decision.md` says 45.
- note: `STATUS.md` says AP-40 is "in progress" while the ticket is in-review; the merge will settle it.
- note: the clean-up and the real hold run have not happened on a real machine; the tester's run is the proof for the hold, and AP-24 for the install.
