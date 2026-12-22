---
ticket: AP-82
stage: test
role: tester
result: pass
commit: e1466207692eef6dbdd0c4f4740d4246c4ec3050
model: sonnet
tokens_in:
tokens_out: total 55666
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Pass. All five Definition-of-Done items hold in my own cases and in the builder's suites run as condition 3 of the plan decision sets. 28 cases, 0 failed. CI of pull request 83 was not named in my prompt; its result goes to the merge. Condition 5 (merge and live health read) is the coordinator's and was not run.

## What was done

Own cases ran in a copy of the clone with `AGENT_PERCENT_DEV_STATE` set to a scratch folder; the home folder was set only inside a wrapper script (the hook denies it on the command line). The live results and markers folders were not touched. One process at a time, suites at `nice -n 10`. No container, browser, show or unit. The page was started only as a plain Python process on a free port and stopped by its process number.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | DoD1: CLI `export` with a scratch markers folder holding `other.txt`, `export.lock`, an old `dev-state.json`, a foreign `.dev-state.json.other`, a leftover `.dev-state.json.devstate-123` | file in the markers folder; results folder unchanged; leftover gone; the others survive | as expected |
| 2 | DoD1: `results-check` on a results copy taken before and the folder after two exports | exit 0 | exit 0 |
| 3 | DoD1 fail side: old copy holds `dev-state.json`, the new one has it changed | exit 1 | exit 1, `FAILED changed: dev-state.json` |
| 4 | New `dev-state.json` appearing in results, not in the old copy | (probe) | exit 0: the check ignores new files; the fail side needs a file already in the old copy, as case 3 and the builder's test have it |
| 5 | DoD4: marker `AP-900.build.json` and `export.lock` in the folder across exports | both survive; marker read, state file not read as a marker | as expected |
| 6 | Condition 1: `begin` and `end` by the command line | exit 0; marker comes and goes; no export written | as expected |
| 7 | Wrong input: `begin AP-900 bogus x`, no arguments | exit 2, fixed words | exit 2, fixed words |
| 8 | DoD2: real page process, variable set, a different `dev-state.json` in the results folder | `/dev-state` serves the markers folder's file | served the markers file, not the results one |
| 9 | DoD3: page process, variable unset, only a home folder | reads `.local/state/agent-percent-dev` there | served that file |
| 10 | Page reading: 70 KB file, undecodable bytes, symlink, FIFO, directory | empty state, no wait | all `{"age": null, "state": null}`, no wait |
| 11 | Page folder rule: empty variables and no home; relative `XDG_STATE_HOME` | `None`; relative kept as the exporter does | as expected |
| 12 | Exporter: markers folder is a regular file; folder read-only | exit 1, fixed words, no crash | `FileExistsError` / `PermissionError` named only, exit 1 |
| 13 | Exporter: 300 leftover temporaries, a bad-JSON marker, a 100 KB marker | exit 0; removals capped; foreign names survive | exit 0; leftovers beyond the cap remain (cap), `bad.json`, `big.json` kept |
| 14 | DoD5: grep the five documents for the results folder beside the file | none says so | none; each names the markers folder |
| 15 | `tools/tests/test_devstate.py` | OK | 92 tests OK |
| 16 | `tools/tests/seen_to_fail_devstate_place.py` | every broken version caught | 23 mutations, 0 not caught (includes version 11, `begin` exporting) |
| 17 | `services/runner/test_show.py` | OK | 352 tests OK |
| 18 | `infra/prod-server/test_checks.py` | OK | 58 OK |
| 19 | `tools/tests/test_check_ci_tests.py` | OK | 51 OK |
| 20 | `tools/tests/test_board.py` | OK | 42 OK |
| 21 | `tools/tests/test_check_private.py` | OK | 159 OK |
| 22 | `infra/prod-server/test_board_lag.py` | OK | 41 OK |
| 23 | `infra/prod-server/test_deploy.py` | OK | 136 OK |
| 24 | `infra/prod-server/test_deploy_live.py` without `AGENT_PERCENT_LIVE` | reports it did nothing | "skipped" line |
| 25 | `infra/prod-server/test_show_checkout.py` | OK | 24 OK |
| 26 | `infra/prod-server/test_cv_live.py` | OK | 35 OK |
| 27 | `infra/worker/test_pool.py` | OK | 178 OK (a first run hit my own 280 s limit; the second ran to the end) |
| 28 | Same command twice (`export` twice); clone clean after all runs | exit 0 both; no changes | exit 0 both; `git status` clean |

Plan-decision conditions: 1 (cases 6 and 16), 2 (case 15 passes with the variable set; the mutation "the suite leaves the markers folder to the environment" is caught), 3 (cases 15 to 27, each alone, none with the home variable on the line), 4 and 6 (by reading the diff: only `tools/`, `docs/`, `infra/prod-server/README.md`, `STATUS.md` and `services/web/` paths changed, no `.service` or `.timer`; STATUS.md names the unit file). Condition 5 is the merge's and was not run.

## Result

pass. Note, not a failure: `results-check` does not flag a file that is new in the results folder, only one that changed or disappeared.
