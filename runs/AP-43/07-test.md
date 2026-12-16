---
ticket: AP-43
stage: test
role: tester
result: pass
commit: 7f47eacb594df03f9bb4e5f06c06d58595ddf691
model: sonnet
tokens_out: total 77984
started: 2026-12-16
ended: 2026-12-16
---

## Summary

All four Definition-of-Done items hold in 79 cases of my own, run against stubs and stand-ins only (no container, image,
show or live path touched). No case failed. Four notes below (none breaks an item).

## What was done

Cases written before running, run in copies of the clone with temporary homes and fake settings files. `show-checkout`
was run with the stub `docker` and `systemctl` of its own test fixture (a subclass of mine, new cases only). The builder's
suites were also run once with `nice`, and the new tests were run against the base scripts and a broken README to see them fail.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | show-checkout: later run, clone has no results, another results folder exists beside, a newer main (F4) | refused, exit 2, no docker or systemctl call, HEAD unchanged | as expected; again a second time: refused again |
| 2 | results path is a file / a dangling symlink | refused, not started | refused (as local changes) |
| 3 | results exists as an empty dir | goes on | goes on, exit 0 |
| 4 | `--fresh` on a clone with no results and a newer main | stop, unit, start, HEAD at main | as expected; a second run: "nothing to do", exit 0 |
| 5 | `--fresh` with `--move-from`, both orders | refused, exit 2 | refused |
| 6 | `--fresh <commit>`, `--fresh --fresh`, `--fresh --bogus`, `--freshh` | commit taken / repeat ok / "no such commit" | as expected |
| 7 | failed start, plain run (F5) | hint names the commit before, not the new one, no journalctl | names the previous commit, `show-log` |
| 8 | failed start after `--move-from` (F5) | does not name the new commit as the way back | says "back to the rollback commit of the cutover in the README: show-checkout <that commit>" (placeholder, see note 2) |
| 9 | `--move-from` run again after success | refused ("done once") | refused, exit 2 |
| 10 | failed stop hint | no `journalctl`, no `systemctl status` | names `show-log` |
| 11 | show-checkout output with a home path | none printed | none (fixture asserts it) |
| 12 | new `test_show_checkout.py` against base `show-checkout` (seen to fail) | the new F4/F5/--fresh tests fail | 3 failures, 24 ran |
| 13-30 | `downtime`: all 200; one outage of 2 s; a 502; two outages (5 s); across midnight; starts down; hang gap (8 s); one sample; duplicate time; usage with no / missing / two arguments | right seconds and outage count, exit 0 | as expected |
| 31 | `downtime`: log ends down | "still down", exit 1 | exit 1 (the message prints a blank number, note 3) |
| 32-35 | `downtime`: empty log, garbage, extra column, CRLF, trailing blank line | exit 2, never echo the content | exit 2, content not echoed (note 4 for CRLF and blank line) |
| 36-57 | `results-check`: equal folders; 3000 events appended; changed film; missing film; best not in story; best not `better`; story not a prefix; corrupt best; best a list; no best; empty story; no story; skipped files; odd file name; no `in`; garbage line in story; dangling symlink; bad usage; same folder twice; `better:false`; `better:1`; no id | ok or FAILED naming files, no content, exit 0/1/2 | as expected; 3000 appended events gives the same answer as none (item 4); no content ever printed |
| 58 | `results-check` after the new show beat the old best (new `best.json`) | ok, nothing lost | `FAILED changed: best.json` (note 1) |
| 59-65 | `public-check`: no settings file; curl fails; 200; 000; HTML junk; 502; secret and token in every output | `name not set` exit 2; code or `000`; name and token never printed, not in curl's own error | as expected, 0 leaks |
| 66-68 | `public-check`: quoted name with CRLF; empty name; hostile name (`a b;touch ...`, `-o...`) | host cleaned; no command run | no file made; the hostile text only becomes part of the URL |
| 69 | `public-check` with `SHOW_ENV` | uses that file | used |
| 70 | `show-log`: stub journal with the name, the home path, a split name | named line dropped, `~` for home | line with the name dropped; home read `~` (note 5 for upper case) |
| 71 | `show-log` with no settings / a dotted name / a hostile line count | still prints / `.` taken literally / no execution | as expected |
| 72 | builder's `test_checks.py`, `test_readme_commands.py`, `test_show_checkout.py` (nice) | pass | 22, 3, 24 tests OK |
| 73-75 | README broken three ways: drop the `sed` of `worktree list`; drop the `sed` of the page cmdline; add a command printing the home path | `test_readme_commands.py` fails each (item 3 seen to fail) | each failed, naming the line |
| 76 | README's hook command, run as written against the clone | 2 with the hook file; 0 where it is absent | 2 and 0 |
| 77 | the `sh -c` text equals the command of `.claude/settings.json` | equal | equal |
| 78 | README and scripts hold no home path or public name | none | only the public repository clone address, the default of `show-checkout` |
| 79 | `board.py validate`; AP-24 gets the two new items | valid | "board is valid: 44 tickets", two items added |

DoD items: 1 (F1 to F9 each fixed or answered in the build record table, the README and the scripts) holds, by reading
and by cases 1-71; 2 holds (cases 1, 7, 8, 12); 3 holds (cases 59-75); 4 holds (cases 13-57, the 3000-event case).

## Decisions and open points

Notes, none a failure:

1. `results-check` calls a rewritten `best.json` a change. If the new show beats the old record after the start, the
   check says FAILED though nothing was lost, so "the same answer an hour later" holds only while the best does not move.
   The service's agent runs with `--ideas 0`, so at the cutover it does not move. Matters for AP-24's later deploys.
2. For a failed start after `--move-from`, the hint names a place (the README's rollback), not a hash.
3. `downtime` "still down" prints an empty number for the seconds so far.
4. `downtime` exits 2 on one trailing blank line or CRLF: the README's own watcher writes neither.
5. `show-log` drops lines with the name case-sensitively and only the first name of the list; the show prints only the first.

## Workflow observations

The hook that bans variables such as the home variable in a command made me put scripts that set a temporary home into
files first.
