---
ticket: AP-53
stage: test
role: tester
result: pass
commit: f44b4137b633907eae71613d04b05975ecdf78e6
model: sonnet
tokens_in:
tokens_out: total 49083
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Pass. 12 cases run, 0 failed. The heavy slot was held for this test; no case needed a browser, container or the show
(stub tests and scratch folders only; nothing run against the live show). The unreadable-file row fails on `main`'s
`deploy` and passes on the branch; all 17 broken versions fail; my own direct cases on `snapshot()` agree with `results-check`.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | DoD 1: `TheSnapshot` run against `main`'s `deploy` (branch tests, old code) | row fails on old code | 12 errors, 3 failures, incl. check A (`not_copied` missing) |
| 2 | DoD 1: `TheSnapshot` on the branch | 15 pass | 15 OK |
| 3 | DoD 2: whole `test_deploy` (109), `test_checks`, `test_readme_commands` (66 together) | all OK | 109 OK in 419 s; 66 OK |
| 4 | Condition 9: `seen_to_fail_deploy.py AP-53`, detached | every row FAILS | 17 mutations, 0 not caught; unchanged copy 13 tests OK |
| 5 | DoD 3 and cond. 6: own scratch results (mode-000 file, mode-000 folder, links, pipe, dangling link, 30 links, newline/control-byte name) through `snapshot()` | named paths are relative `PurePosixPath`; no hang | named `films/1/a.json`, `locked`, `lnk`, `pipe`, `dang`, `u0..u29`; no hang |
| 6 | `named()` with escape bytes, lone surrogate, 300 chars | escaped, at most 200 | `\x1b`, `\xff`, cut: yes |
| 7 | Cond. 1: file `in` at top and `sub/in` copied; `a.log` and `sub/w.pid` skipped; folder `d.log` walked | per `results-check` quirks | as expected |
| 8 | Cond. 1: `skipped()` of `deploy` against `results-check`'s on 9 names x file/folder x top/one level; constants compared | agree | no disagreement; constants equal |
| 9 | Cond. 2 and 3: unreadable large file, mode-000 tests as non-root | named, not linked; tests assert `PermissionError` | inside the suite, cases 2 and 4 |
| 10 | Missing results folder | returns `[]` | `[]` |
| 11 | Same snapshot twice | same names | first run 35 names; my second run was after I restored modes, so it differed (my script's fault, not a failure of the code) |
| 12 | Record content (check A): home path, file content, error text | none present | asserted by test A (passes; its broken-name rows fail); `deploy` prints only the count |

Not run: nothing from the Definition of Done. DoD 4 (the `in` question) is answered in `04-build.md` and shown by case 7 and the
mutation row D. A rollback test and the `not_copied` README text were read by reading only; the rollback test runs in case 2.

## Notes

- Only the mode-000 cases depend on the tests not running as root; they fail as root by design (the user here is not root).
- Empty folders with nothing copyable are not created in the snapshot; `results-check` compares files only, so this is harmless.
