---
ticket: AP-43
stage: test
role: tester
result: pass
commit: d1747341a9c218f847987a3e9d878d008538bf7d
model: sonnet
tokens_out: total 76728
started: 2026-12-16
ended: 2026-12-16
---

## Summary

All four Definition-of-Done items hold. 24 own cases on the checks, 13 own cases on `show-checkout`, 10 broken copies (8 seen to fail, 2 survived: cases 43 and 44), the three suites green with a normal and an empty home.
Notes only: no failure that matters to the ticket.

## What was done

Own cases, written before they ran, against stand-ins only (stub curl, systemctl, journalctl, docker; a fake home and a fake settings file; throw-away repositories). No container, image, show, live service, port 8018 or live results folder was touched; no environment file was opened. Earlier test records (pass, pass) were not a reason to skip any case.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | Suites test_checks (24), test_readme_commands (4), test_show_checkout (24), with HOME an empty temporary folder, then again with the normal one | OK | OK, OK, OK both times; the empty folder stayed empty |
| 2 | `downtime`: all 200 | 0 seconds, exit 0 | 0 seconds in 0 outages, 0 |
| 3 | `downtime`: 3 samples 000 then 200 | 3 seconds | 3 seconds in 1 outage |
| 4 | `downtime`: 502 and 503 samples | counted as down | 2 seconds |
| 5 | `downtime`: a hang (10 s gap between stamps) | 10 seconds | 10 seconds |
| 6 | `downtime`: two outages | both added | 5 seconds in 2 outages |
| 7 | `downtime`: across midnight | 2 seconds | 2 seconds |
| 8 | `downtime`: log ends down; only down | exit 1, "still down" | exit 1, "still down" (both) |
| 9 | `downtime`: empty log, garbage line holding a host-like word, short code, extra column, file named `-n 200`, missing file, no argument | exit 2, content never printed | exit 2 each; the garbage line was not printed |
| 10 | `downtime`: CRLF line ends and blank lines; starts down; same second; `:60` seconds | accepted, sensible counts | 1 s, 2 s, 0 s, 0 s |
| 11 | `downtime`: stamps that go back by 2 s (clock step) | note only | counted as a whole day, 86398 seconds (note 1) |
| 12 | `results-check`: identical folders | ok, exit 0 | ok |
| 13 | `results-check`: new story has 2000 more events after the best | ok, the same as with none | ok (whole file read) |
| 14 | `results-check`: a file missing, a file changed, story diverged, story truncated, best not in story, best.json different in new, best.json garbage, a JSON list, `{}` | FAILED with names only, exit 1 | each exit 1 with the right sentence |
| 15 | `results-check`: the best event only present with `better` false, or without the flag | FAILED | FAILED both |
| 16 | `results-check`: no best.json in old | ok | ok |
| 17 | `results-check`: file content `SECRET-CONTENT` differing | content never printed | 0 leaks, name only |
| 18 | `results-check`: file name with a space and a newline; a 30 MB line and a binary line in story.jsonl; same folder twice; a missing folder; one argument | names only; no crash; usage exit 2 | as expected |
| 19 | `results-check`: skipped names (level.json, .pid, folder `in`) differ | ignored | ignored; a file `in` at top level and a file `watched` at any depth are also ignored (note 2) |
| 20 | `results-check`: an old file that is unreadable (mode 000) | exit 1 with a message | exit 1 with a Python traceback that names the script path only (note 3) |
| 21 | `public-check`: stub curl 200, 502, failing, garbage code | the code, 000 for a failure or a non-code | 200, 502, 000, 000; curl's own error text (which names the host) went nowhere |
| 22 | `public-check`: quoted list, leading commas, similar key `AGENT_PERCENT_HOSTS`, no key, empty, no file | first name read; else "name not set", exit 2 | as expected |
| 23 | `public-check`: any output contains the host (200, 502, empty code, empty value) | never | 0 leaks in all |
| 24 | `public-check`: a settings line that holds `$(touch ...)` | not run | not run, no file made |
| 25 | `public-check`: settings line with CRLF | note only | host keeps a CR for real curl (note 4) |
| 26 | `show-log`: stub journal with the name, a home path, other lines | name line dropped, `~` for home | dropped, `~` shown; no host, no home in output |
| 27 | `show-log`: list of two names; upper-case copy of the name; no settings file; a line argument `1;touch ...`, `--output=json` | only the first name filtered (the show prints only that); no shell | as said; upper-case variant is not dropped (note 5); nothing run |
| 28 | `show-checkout` F4: first run, then the same command again | refused (2), no docker or systemctl call, no results folder, HEAD unchanged | as expected; the message names `--move-from` and `--fresh` |
| 29 | F4: clone at main with the unit installed, second run | refused | refused (stricter than "nothing to do") |
| 30 | F4: dirty clone with no results | refused, nothing called | refused for local changes, nothing called |
| 31 | F4: empty results folder | goes on (the refusal is about absence, as its comment says) | goes on, rc 0 |
| 32 | F4: dangling results symlink; results as a file | refused | refused |
| 33 | F4: `--fresh` with a commit; `--fresh` with `--move-from`; `--move-from` with no value | rc 0; 2; 2 | as expected |
| 34 | F5: a failed plain start; follow the hint | names the commit before; no `journalctl` or `status` line; the hint works | named it; following it put HEAD back |
| 35 | F5: a failed start after `--move-from` | does not name the started commit; names the README rollback; names show-log | as expected; a second `--move-from` is refused ("done once"); rollback by commit then works (rc 0) |
| 36 | A stop that fails | plain words, no journalctl | as expected |
| 37 | Seen-to-fail, broken copies by PROD_SERVER_DIR: F4 refusal removed | suite fails | fails (1) |
| 38 | The F5 hint put back to the old text | suite fails | fails (1) |
| 39 | `downtime` counting only 000 | suite fails | fails (2) |
| 40 | `public-check` echoing the host | both suites fail | fail (1 and 4) |
| 41 | `show-log` with the name filter removed | suite fails | test_checks fails (1); test_readme_commands stays OK because the README only names `show-log` in prose |
| 42 | README with `sed "s#$HOME#~#g"` removed from its lines; README with `ROLLBACK` computed again | README suite fails | fails both |
| 43 | `results-check` without the `better` requirement | suite fails | suite stays OK; the script itself, by case 15, behaves right (note 6) |
| 44 | `results-check` with the prefix rule loosened to every file (a grown non-`.jsonl` file passes) | suite fails | suite stays OK (note 6); the first try of this edit did not apply and was redone |
| 45 | Board validate; DoD item 1 (F1 to F9) read against the README and scripts | valid; each fixed or reasoned | valid, 44 tickets. F1 `show think 0`; F2 public-check; F3 downtime; F4 refusal; F5 hint; F6 show-log and `~` sed; F7 results-check; F8 hook command with its before/after; F9 literal `31feace` (an ancestor of main). By reading. |

## Decisions and open points

Result pass. Notes, none against a Definition-of-Done item:

1. `downtime`: stamps that go backwards by seconds (a clock step) read as midnight and give a day-long figure.
2. `results-check` skips a top-level file named `in` and a file named `watched`, `beat.json`, `level.json` at any depth, not only at the top.
3. `results-check` on an unreadable old file ends in a traceback (path only, no content) instead of a FAILED line.
4. `public-check` with a CRLF settings file keeps the CR in the name, so a real curl would answer 000.
5. `show-log` matches the name case-sensitively.
6. No unit test fails when `results-check` drops its `better` requirement, and none when a grown non-`.jsonl` file is accepted as unchanged (case 44). The scripts behave as documented in my own cases; only the unit tests are weaker than the code.
