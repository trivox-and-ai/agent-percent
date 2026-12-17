---
ticket: AP-53
stage: build
role: developer
result: done
commit:
model: sonnet
tokens_out: total 127690
started: 2026-12-17
ended: 2026-12-17
---

## Summary

`snapshot()` in `infra/prod-server/deploy` now accounts for every entry it meets and returns what it did not copy. The
deploy record carries `checks.not_copied` (up to 20 paths under the results folder) and `checks.not_copied_count`, and a
comparison of less than the results is `not-run`, never `ok`. Built under the nine conditions of
`03-plan-decision.md`, which win over the plan. Stubs and the existing test world only: no container, no browser, no
show, nothing run against the live show.

## What was built

- `snapshot(folder)` walks with `os.scandir` and `lstat`, never `rglob`. Every entry is copied, skipped by `skipped()`,
  or named. A folder that cannot be listed is named once; a link, pipe, socket or device is named and never opened.
- `skipped(name, folder)` has the meaning of `results-check`'s, including its quirks (a top-level name of any type; `in`
  only as a folder; the suffixes only for non-folders). The three constants are copied, and a test compares both
  functions by behaviour on a table, not only the constants (condition 1).
- `copy_entry()` opens every regular file with `O_RDONLY|O_NONBLOCK|O_NOFOLLOW|O_CLOEXEC`, checks `S_ISREG` with `fstat`,
  and only then copies or hard-links it, so a large unreadable file is named, not linked (condition 2). `ENOENT` and
  `ENOTDIR` mean gone and are not named; `ELOOP` and everything else are named. A failed copy removes its partial file.
- `named()` is the only way a name enters the record: escaped (`\xNN`), cut at 200 characters, at most 20 listed, the
  rest counted. No error text, no absolute path, no content.
- Verdict table in `switch_and_check()`: exit 0 and nothing left out `ok`; exit 0 and something left out `not-run`;
  exit 1 `failed`; anything else `not-run`. After a rollback `results_check` stays `null` and `not_copied` keeps the
  names (condition 7, one new test, README says so). Group `nothing`: both fields `null`.
- Where names are printed: nowhere. The deploy's console line says only the count ("the snapshot left out N of the
  results: the record names them"); the names are in the record only (compliance note 3).
- `infra/prod-server/README.md` (the copy step, "The record", the `results-check` row), `CHANGELOG.md`, `STATUS.md`.
  `results-check` and the runner are untouched.

## Answer to the ticket's last item

Found by the planner and confirmed by the decider: the snapshot skipped anything whose first part is `in`, so a top-level
**file** `in` was left out while `results-check` compares it. Now `in` is skipped only as a folder; a link named `in` is
named, as `results-check` calls it "not a regular file". The skipped top-level names and the `.pid` and `.log` suffixes
are now the same on both sides.

## Tests

New class `TheSnapshot` in `infra/prod-server/test_deploy.py`, 15 tests. Mode-000 tests fail as root and assert the
`PermissionError` right after the `chmod` (condition 3); stubs count their firings (condition 4); the pipe test runs the
snapshot in a thread with a 15 s deadline and opens the pipe's other end on a hang (condition 5); the names test reads the
record and the console for the home path, the file's content and the secrets scan (condition 6).

| Run | Result |
|---|---|
| `test_deploy.TheSnapshot` | 15 tests, OK |
| `test_deploy.py` whole | 109 tests, OK, 383 s, first run (no timing failure seen) |
| `test_checks.py` | 58 tests, OK |
| `test_readme_commands.py` | 8 tests, OK |
| `tools/check_private.py files` | no finding (the private list is not on this machine, so names are not checked) |

## Broken versions seen to fail (`seen_to_fail_deploy.py AP-53`, 17 rows, 0 not caught)

The unchanged copy passed its 13 tests first. Each row is an exact-text replacement the runner asserts occurs once.

| Row | Failed test (all in `TheSnapshot`) |
|---|---|
| A: an unopenable file left out silently | `test_an_unreadable_results_file_is_named_and_the_check_is_not_ok` |
| B: always `not-run` | `test_a_deploy_that_copied_everything_records_ok_and_an_empty_list` |
| C: `watched` missing from the deploy's list | `..._by_behaviour` and `test_the_snapshot_copies_exactly_the_expected_set` |
| D, cond. 1: `in` skipped whatever its type | the same two |
| E: an unlistable folder dropped | `test_an_unreadable_folder_is_named_as_the_folder` |
| F: the listing follows links | `test_a_link_a_pipe_and_a_dangling_link_are_named_and_never_opened` |
| F, cond. 2: open without `O_NONBLOCK` | the same (the deadline turns the hang into a failure) |
| F, cond. 2: open without `O_NOFOLLOW` | the same |
| G: a partial copy stays | `test_a_failed_copy_is_named_and_leaves_no_partial_file` |
| H: a vanished entry named | `test_an_entry_that_vanishes_during_the_copy_is_not_a_loss` |
| I: absolute name; no cut; all names listed (3 rows) | `test_the_names_are_escaped_cut_capped_and_relative` |
| J: a loss found reads `not-run` | `test_a_failed_comparison_wins_and_a_check_that_did_not_run_is_not_run` |
| K: another key name | `test_the_checks_of_a_record_have_these_keys_...` |
| cond. 2: a large file linked without an open | `test_a_large_unreadable_file_is_named_and_not_linked` |
| cond. 7: a rollback drops the names | `test_a_rollback_keeps_what_the_snapshot_left_out_and_no_verdict` |

On the unchanged `main` code, test A fails (`KeyError: 'not_copied'`: the old record says nothing about what was left out).
Output of the runner: every row printed `FAILS`, last line `17 mutations, 0 not caught`.

## Checks of rule 7 (the grep)

`results_check`, `not-run`, `downtime_seconds` and `snapshot` over `STATUS.md`, `docs/`, `board/` and the service
READMEs: only `infra/prod-server/deploy`, its README and its tests read the `checks` object. Nothing under
`services/web` reads it: `/deploys` serves `deploys.json` as `application/json`, so the two fields are JSON-escaped
there; whoever prints `not_copied` in a page must escape it as text (compliance note 1).

## Open for the close stage

- Live evidence: the first public deploy record that carries `not_copied` (the first deploy after the one that installs
  this code, condition 8). None exists yet.
- Nothing merged from `main` since the branch point touches `infra/prod-server/`; if AP-46 or another change lands first,
  merge `main` and rerun the suites and the rows (condition 8).

## Workflow observations

- `test_deploy.Records` alone takes about three minutes; the whole file takes much longer under load.
