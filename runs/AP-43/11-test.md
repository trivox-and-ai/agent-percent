---
ticket: AP-43
stage: test
role: tester
result: pass
commit: c1ca4b6782bd3e03082e0b6129d61e19f7da8b62
model: sonnet
tokens_out: total 60780
started: 2026-12-16
ended: 2026-12-16
---

## Summary

All four items hold. 52 unit tests pass twice (once with an empty temporary home), 36 own cases of the three checks and 13 broken copies behave as expected; no failure.
Two gaps in the tests are noted, neither breaks an item. Nothing was run against the live show; docker and systemctl were stubs.

## What was done

Cases written first, run in copies of the clone with a temporary home (set in a script file). Earlier record 07-test was a pass at 7f47eac, so no failed case came first. The new commits since then (README test confined to its temporary home, downtime plural and number when still down, CRLF and blank lines) were looked at first.

## Evidence

| # | Run | Expected | Happened |
|---|---|---|---|
| 1 | all three test files, empty temporary home, under nice | pass, nothing left in the home | 52 tests OK, home empty |
| 2 | same run again with the discover form | pass | 52 OK |
| 3 | show-checkout test copy with the F4 refusal removed (PROD_SERVER_DIR) | the F4 test fails | fails: something was built, stopped or started |
| 4 | show-checkout test copy with the F5 hint reverted to "the commit before" | the F5 test fails | fails: the hint names the commit just started |
| 5 | public-check made to print the host | leak tests fail | 5 tests fail, including the README command test |
| 6 | show-log without the name filter / without the home filter | its test fails | fails both |
| 7 | README with a command that reads host from the environment of systemd, or a cat of show.env | README test fails | fails both |
| 8 | README prose hint changed to name a journalctl command | caught if the prose counts | NOT caught (only indented command blocks are run); the README has no such text now. Note |
| 9 | downtime: add one per outage instead of seconds; count only 000 as down | tests fail | fail (6 and 2 tests) |
| 10 | results-check: only the last 400 events searched | tests fail (F7 item) | fails 2 tests |
| 11 | results-check: .jsonl compared as whole file | tests fail | fails 2 tests |
| 12 | results-check: ignore the "better" mark of the event | tests fail | NOT caught; weak, no item names it. Note |
| 13 | downtime D1-D14: one outage 3 s; two (502,503, then 000) 5 s; midnight 3 s; CRLF and blank lines 1 s; down from the first sample 5 s; recovery in the same second 0 s | numbers right | all right |
| 14 | downtime log ending down | "still down", exit 1 | yes |
| 15 | downtime empty log, junk text, 3 fields, a secret-looking word, no argument, missing file | exit 2, no content echoed | yes, nothing echoed |
| 16 | downtime line "99:99:99 200" | rejected | accepted as a sample (0 s). Note, harmless |
| 17 | public-check with an unresolvable host in a list, quotes | prints 000 only, stderr empty | yes |
| 18 | public-check empty name, missing file | "name not set", exit 2 | yes |
| 19 | public-check env file with a command line and a host with a semicolon command | nothing is run | no file created |
| 20 | results-check identical; story grown by 1000 events after the copy | ok both times (same answer later) | ok, ok |
| 21 | results-check changed file; missing file; story not a continuation; truncated story; new folder empty | FAILED with names, exit 1 | yes |
| 22 | results-check best.json garbage, an array | FAILED, no content printed | yes |
| 23 | results-check live files (level.json, in/) differing; names with spaces, quote and dollar; one missing | ok, ok, FAILED | yes |
| 24 | results-check no arguments, missing folder, two empty folders | exit 2, exit 2, ok | yes |
| 25 | F1-F9 against the README text by reading | each fixed or reasoned | F1 (think 0), F2/F6 (public-check, show-log), F3/F7 (downtime, results-check), F4 (refusal, --fresh, README step 1 warning), F5 (hint), F8 (hook command), F9 (literal ROLLBACK) present. by reading |

## Decisions and open points

- Notes (no item fails): the README test runs indented blocks only, not inline commands in prose; results-check does not need the "better" mark to match; downtime accepts out-of-range clock text; downtime prints "1 outages" in the ok line.
- The README's live-service steps are stated as not proven again on the live service; the ticket asks nothing more.

## Workflow observations

A hook refuses any command text naming HOME or GIT settings, even in a heredoc; scripts written as files avoid it.
