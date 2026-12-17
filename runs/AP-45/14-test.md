---
ticket: AP-45
stage: test
role: tester
result: pass
commit: 003522c5721a8b9d26a8690ba439f8d082ef4ad9
model: sonnet
tokens_out: total 51732
started: 2026-12-17
ended: 2026-12-17
---

## Summary

All eleven rows of the ticket give the expected result on direct runs with stand-in `curl`, `systemctl`, `journalctl` and settings files. Seven broken versions made by hand were each caught by a test. No case failed.

## What was done

Ran the four scripts directly in a clone detached at the commit, with stub commands on PATH and temporary settings, logs and results folders. Mutated one line at a time in the clone, ran `test_checks`, and restored the file.

## Evidence

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | downtime: log with 99:99:99 | exit 2, refused | pass (exit 2) |
| 2 | downtime: 12:60:00; code `20x` | exit 2 | pass |
| 3 | downtime: one outage | "1 outage" | pass: "2 seconds down in 1 outage" |
| 4 | downtime: two outages | "2 outages", added up | pass: 3 seconds, 2 outages |
| 5 | downtime: clock steps back 5 s | short gap, noted | pass: 0 seconds, "clock stepped back 1 time" |
| 6 | downtime: step back while down | no day-long outage | pass: 0 seconds |
| 7 | downtime: across midnight; CRLF; ends down; empty; a folder given | 2 s; 1 s; exit 1 "still down"; exit 2; exit 2 | pass |
| 8 | results-check: same files, old best in a `better` event | ok, exit 0 | pass |
| 9 | results-check: best moved after start, new event is `better` | ok, "best moved on" | pass |
| 10 | results-check: best moved, no `better` event | FAILED | pass (exit 1) |
| 11 | results-check: old best is not a `better` event | FAILED | pass (exit 1) |
| 12 | results-check: non-`.jsonl` file grown | FAILED changed | pass |
| 13 | results-check: unreadable old file (mode 000) | plain FAILED, no traceback | pass: `FAILED unreadable: u` |
| 14 | results-check: `d/watched` changed, deeper than top | compared, FAILED | pass |
| 15 | results-check: top-level `watched` changed | skipped (as in base) | pass |
| 16 | results-check: link in old folder; one argument; file content in output | FAILED not a regular file; usage exit 2; content never printed | pass (0 hits) |
| 17 | public-check: CRLF settings file, mixed-case name | name without CR; curl called with it | pass (`https://Secret.Example.org/`), curl's stderr (which names the host) not shown |
| 18 | public-check: quoted list with a space; first name asked | first name | pass |
| 19 | public-check: bad name `a b;rm`, no line, missing file, FIFO, 3 MB file, `$(touch ...)` name | `name not set`, exit 2, nothing run, no hang | pass (all six; no file created) |
| 20 | show-log: name in other case on a journal line | line dropped | pass |
| 21 | show-log: host name as 4th word, host name in text in two letter cases, home path | `host`, `host`, `~` | pass |
| 22 | show-log: odd byte line | printed as a line, not "Binary file matches" | pass |
| 23 | show-log: `5x`, `-n 5`, no settings | usage exit 2; usage exit 2; `name not set` exit 2 | pass |
| 24 | no output of case 1-23 holds a public name, home path or file content | none | pass |
| 25 | Broken version: `better` requirement removed from results-check | a test fails | pass (1 failure) |
| 26 | Broken version: any file allowed to grow | a test fails | pass (4 failures) |
| 27 | Broken version: plural always "s" | a test fails | pass (8 failures) |
| 28 | Broken version: name match case-sensitive in show-log | a test fails | pass (2 failures) |
| 29 | Broken version: CR not stripped in public-name | a test fails | pass (1 failure) |
| 30 | Broken version: hours accepted up to 99; clock step back counted as a day; host name left in | a test fails | pass (1, 1 and 5 failures) |
| 31 | README with commands in a sentence (`results-check`, `show-log`) | README test fails | pass (2 failures, lines named) |
| 32 | README with a made-up script in a sentence | README test fails | pass (2 failures) |
| 33 | `test_checks` (58 tests), `test_readme_commands` (8), `test_deploy` (94, 407 s) on the unchanged commit | OK | pass |

Not run: `seen_to_fail_checks.py` (the builder's own harness) and `test_show_checkout.py`; neither is needed by an item. `test_deploy_live.py` is for the live server and was not run.

## Decisions and open points

- The ticket's row "files named `in`, `watched`, `beat.json`, `level.json` skipped" is read as: the skip applies at the top of the folder only; a same-named file deeper down is compared. Cases 14 and 15 hold on that reading.
- Cosmetic, not a failure: "1 seconds down" (singular for seconds is not in the ticket).
- Cases ran as an ordinary user, so a mode-000 file stands in for unreadable; as root it would not.

## Workflow observations

`test_deploy` takes about 7 minutes; running it together with the other test files in one 500 s call timed out, so the files have to be run separately.
