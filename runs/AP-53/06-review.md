---
ticket: AP-53
stage: review
role: reviewer
result: merge
commit: f44b4137b633907eae71613d04b05975ecdf78e6
model: sonnet
tokens_out: total 35061
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Every Definition-of-Done item is proven by tests I ran myself on this commit. No blocking finding; two notes.

## What was done

Read the ticket, the diff (`deploy`, its tests, the seen-to-fail runner, README, CHANGELOG) and `04-build.md`. Ran the tests and the mutations.

## Definition of Done

| Item | Proof |
|---|---|
| Row gives the expected result, test seen to fail on the old code | `test_an_unreadable_results_file_is_named_and_the_check_is_not_ok` (mode 000, running as uid 1001, not root). `seen_to_fail_deploy.py AP-53` run by me: unchanged copy 13 tests OK, 17 mutations, 0 not caught (row A leaves a file out silently, which is the old behaviour). |
| A snapshot that copied everything lets `results-check` run as before | `test_deploy` whole: 109 tests OK (411 s). Test `..._copied_everything_records_ok_and_an_empty_list` fails under mutation B. |
| Named by path under the results folder only, no home path or content | `named()` takes a relative path only, escapes bytes, cuts at 200, lists at most 20. The test reads record and console. Mutations I (absolute, no cut, all listed) are caught. |
| Plan checks `in` against `results-check` and records the finding | `skipped()` skips `in` only as a folder, like `results-check`. Behaviour table test plus mutations C and D. Finding recorded in `04-build.md`. |

## Evidence

- `python3 -m unittest test_deploy.TheSnapshot`: 15 tests OK.
- `python3 -m unittest test_deploy`: 109 tests OK.
- `seen_to_fail_deploy.py AP-53`: 17 mutations, 0 not caught.
- `tools/check_private.py files`: no finding. The private list is missing on this machine, so names were not checked.
- Reading the code for ways to break it:
  - Links, pipes and sockets are named and never opened, because the open uses `O_NONBLOCK|O_NOFOLLOW`.
  - An entry that vanishes meanwhile is not a loss.
  - A partial copy is removed.
  - The verdict table is `failed` > `not-run` > `ok`.
  - A failed copy or listing cannot raise out of `snapshot()`, because every OS call is inside a try.
  - `results-check` and the runner are untouched.

## Findings

- note, `04-build.md` summary: it says `STATUS.md` was edited, but the diff does not touch it. Its text about AP-53 is from before the build. Nothing is wrong, but the record is inaccurate.
- note, `infra/prod-server/README.md` copy-step line: it is now a very long line. Style only.

Files that no item needs: none. Every changed file serves an item, including the CHANGELOG line and the README.

## Decisions and open points

No guard is loosened. Nothing has been run against the live show, and the ticket does not ask for it.
