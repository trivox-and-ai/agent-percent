---
ticket: AP-45
stage: plan
role: developer
result: done
commit:
model: sonnet
tokens_out: total 92233
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The eleven rows of the ticket are five kinds of fault. The plan fixes each kind in one place and does not patch the
eleven rows one by one:

1. **A value is checked by its shape, not by what it means** (`downtime`: 99:99:99; a clock that steps back read as
   midnight).
2. **A text made for one case, not for the count** (`downtime`: "1 outages").
3. **A rule applied to the wrong set of files, or not written for a failure** (`results-check`: the skip list matches
   by name at any depth; an unreadable file ends in a traceback; the best attempt is judged against a file that the
   running show rewrites).
4. **The same line copied into two scripts, so one fix lands in one of them** (`public-check` and `show-log` read the
   public name with the same pipeline: CRLF is wrong in both, and case in the second).
5. **A filter that names what to remove instead of what may stay** (`show-log`: the journal's host name).
6. **A test that checks the output it was shown, not the rule behind it** (the two tests rows, and the README test that
   reads indented blocks only).

Nothing here changes the show, a service, a unit or a number the page shows. No new dependency. One new small file
(`infra/prod-server/public-name`, sourced by two scripts). Nothing goes to the maintainer. Nothing is left for a deploy
to prove: every Definition-of-Done item is proved by a test run before the merge (see the table at the end).

Read for this plan: the four scripts, `test_checks.py`, `test_readme_commands.py`, `README.md`, `runs/AP-43/14-test.md`
(notes 1 to 6), `runs/AP-45/01-pm.md`. The reviews of AP-43 (06, 10, 13) are read through the ticket's table and the
test record; where a row has one reading only, it is the one in the table.

## What was done

(Plan only. No code written, nothing run against the live show, its port 8018, its results folder or its journal. Every
test below runs on stubs in a temporary home, as the existing ones do.)

### Rows, grouped by kind

| # | Row of the ticket | Kind | Change | Test (new unless it says "changed") | Broken version it is seen to fail on (one per case) |
|---|---|---|---|---|---|
| 1 | `downtime`: 99:99:99 | shape, not meaning | The time pattern becomes `([01][0-9]\|2[0-3]):[0-5][0-9]:([0-5][0-9]\|60)` (60 for a leap second that `date +%T` can print). | `test_a_time_that_is_not_a_time_is_refused`: for each of `99:99:99`, `24:00:00`, `12:60:00`, `12:00:61`: exit 2, nothing printed but the usual sentence, and the line not quoted. One more: `23:59:60` is read. | Row 1a: the old pattern `[0-9][0-9]:[0-9][0-9]:[0-9][0-9]`. Row 1b: hours checked but not minutes (`12:60:00` must fail the test). Row 1c: a pattern that refuses `23:59:60`. Three copies, three failures. |
| 2 | `downtime`: "1 outages" | text for one case | One `plural(n)` in the awk text, used by the normal line and the "still down" line (the latter has its own ternary today). | `test_one_outage_is_not_plural_in_either_message`: 0, 1, 2 outages in the normal line; 1 and 2 in the "still down" line. Changed: the five existing assertions that now expect `in 1 outages` (they encode the fault) expect `in 1 outage`. | Row 2a: the normal line back to always "outages". Row 2b: the still-down ternary removed. |
| 3 | `downtime`: clock steps back a few seconds | shape: a step back means only "midnight" | Midnight is a step back of more than 12 hours (`last - now > 43200`). A smaller step back is a clock step: the sample counts at the time of the one before it (a gap of 0), and the number of such samples is printed on stderr as `clock stepped back N times`, exit unchanged. No refusal: the log of a cutover cannot be taken again. | `test_a_clock_that_steps_back_is_a_short_gap_not_a_day`: a 3 s step inside an outage gives the right seconds (not 86400 more) and the stderr note with 1; a step of 11:59:59 back also counts as a step; a step of 12:00:01 back counts as midnight. Changed: the midnight test stays. Counts how often the note fired (asserted equal to the steps fed, 0 for the midnight log). | Row 3a: the old rule (any step back = midnight): fails by "86398". Row 3b: the clamp present but the note removed: the count assertion fails. Row 3c: the threshold at 0 (every step back midnight again). |
| 4 | `results-check`: best attempt moves after the start | rule applied to a file the running show rewrites | `best.json` is no longer compared byte for byte (that is the "changed" failure). It is judged by the copy at the start: `new/best.json` must exist, be a JSON object and be an event (with `better`) of the whole new `story.jsonl`, as today. When `old/best.json` differs from it, the old one is the best that came after the start: it is not compared, and the line `ok:` says `the best moved on after the start`. If `old/best.json` is the same, nothing is said. **Decision for the decider:** "the best at the start of the deploy" is read as the one in the new folder, which `show-checkout` copies after it stops the show; the check cannot see the start any other way with two arguments (see "cannot prove"). | `test_a_best_that_moved_on_in_the_old_folder_after_the_copy_is_judged_by_the_copy`; `test_the_best_of_the_copy_must_still_be_in_the_story` (best of the copy in no event: FAILED); `test_a_copy_with_no_best_fails` (old has best.json, new has none: FAILED, "best.json is not in the new folder"). Changed: the existing "best in no event" test feeds the new folder's file. | Row 4a: the old code (byte compare): the moved-best test fails. Row 4b: the best check removed entirely: the story test fails. Row 4c: `new/best.json` not required: the missing-file test fails. Row 4d: the moved best accepted with no judging of the copy (old file read, copy ignored): the story test fails. |
| 5 | `results-check`: an unreadable old file | failure not written for | Every read of a file (`same`, `best.json`, `story.jsonl`) catches `OSError` and gives `FAILED unreadable: <relative name>`, exit 1; nothing of the error text (it holds the absolute path and the user's home) is printed. | `test_an_unreadable_file_is_a_plain_failure_and_prints_no_path`: `chmod 000` on an old file, on a new file, on `best.json` of the old folder, on `story.jsonl` of the new one: exit 1, one `FAILED unreadable: ...` line each, no `Traceback`, no home path in stdout or stderr. The test asserts the open really failed (the file is unreadable to the test user; if the suite runs as root it fails loudly instead of passing without the case). | Row 5a: the old code (traceback). Row 5b: `same()` guarded, `best.json` read not: the `best.json` case fails. Row 5c: the message with `str(error)` in it: the no-path assertion fails. |
| 6 | `results-check`: files named `in`, `watched`, `beat.json`, `level.json` | rule applied to the wrong set | Skip only what a running show rewrites at the top of the folder: the folder `in` (a file at `in/...`), and the top-level files `level.json`, `live.jpg`, `live.new`, `watched`, `beat.json`. A file called `in` at the top, and any of the names deeper than the top (`films/1/watched`), are compared like any other. `*.pid` and `*.log` stay skipped at any depth: not in the ticket, and a running show writes them (the docstring says so). | `test_a_file_named_like_a_rewritten_one_is_compared_when_it_is_not_at_the_top`: each of the four names, deeper (`films/1/level.json`, ...) changed in the new folder: FAILED naming it; a top-level file `in` changed: FAILED; a top-level `level.json` and `beat.json` changed: still ok (the existing test keeps `level.json`; one case added for `beat.json`, `watched`). | Row 6a: the old `skipped()` (by name at any depth). Row 6b: only the folder rule fixed, the names still any depth: the deeper-name cases fail. Row 6c: top-level names stop being skipped: the top-level ok case fails. |
| 7 | `public-check`: CRLF settings | same line copied twice | One helper `infra/prod-server/public-name`, sourced with `. "$(dirname "$0")/public-name"`, defines `read_host` (the pipeline, with `\r` among the characters `tr` deletes). `public-check` and `show-log` call it; neither keeps its own copy. If the helper is missing, both end `name not set` / exit 2 with no text of the path. | `test_a_settings_file_with_crlf_gives_the_name_without_cr`: CRLF on every line, and on a list `a,b\r\n`: the stub curl is called with `https://NAME/` and the recorded argument has no `\r`; the same settings file feeds `show-log`, which drops the name's line (so the CR fault would show there too). A test that both scripts source one file: neither script holds the string `AGENT_PERCENT_HOST`. | Row 7a: the old `tr -d ' \t"'"'"` in `public-check`: the called argument holds a `\r`, the test fails. Row 7b: fixed in `public-check` only, with `show-log` on its own copy: the show-log leg and the "neither script holds the string" test fail. |
| 8 | `show-log`: public name in other letter case | filter names what to drop | `grep -viF`. The name read from the file is compared without case. | `test_the_name_in_any_letter_case_is_dropped`: the journal stub prints the name in lower case, upper case and mixed; the settings hold a mixed case name and, in a second run, the journal prints another case than the file: no line holding it appears, the other lines do. The test counts the lines it expected to drop (3) and asserts exactly that many were absent. | Row 8a: the old `grep -vF`. Row 8b: only one of the cases (lower to upper) handled by a `tr`: the mixed-case line fails. |
| 9 | `show-log`: the machine's host name on every journal line | filter names what to drop | Two steps, neither names the host in the repository or prints it. (a) Positional: on a line that begins like the journal's `short` format (`Mon DD HH:MM:SS <host> <unit>[pid]:`), the fourth word is replaced by `host`, whatever it is. (b) Anywhere else on any line, a fixed-string case-insensitive replace of the machine's name, read at run time from `uname -n` (and its first label), by `host`. Both in awk, so no name is put into a regex or a sed program. The journal is asked in the format `short` explicitly (`--output=short`) so the position is known. The home folder `sed` stays after them. | `test_the_machines_name_is_replaced_on_every_line`: `uname` is a stub that answers a made-up name (`fakebox-7.example.org`, reserved example domain; never the real one), and the journal stub prints it as the 4th word on every line and once more inside a message, in two letter cases. Expected: every line begins `Dec 16 10:00:00 host agent-percent-show[1]:`, the message holds `host`, the fake name appears nowhere. A second case: the journal's 4th word is a different made-up name than `uname` answers: still replaced (the positional step alone). The old lines `the lab did not start (exit 125)` and `ActiveState=failed` are still shown. | Row 9a: the old script (names shown): fails. Row 9b: positional step removed: the different-name case fails. Row 9c: the `uname` step removed: the in-message case fails. Row 9d: `uname` read but compared with case: the upper-case message fails. |
| 10 | tests: remove the `better` requirement of `results-check` | a test that checks the output it was shown | A story whose only matching event has `better` false, and one with the key missing: FAILED. | `test_an_event_that_matches_but_is_not_a_better_attempt_does_not_count`. | Row 10: `event.get("better") and` removed from `best_in_story`: the test fails (it passes today, which is the tester's case 43). |
| 11 | tests: accept a grown non-`.jsonl` file | same | A grown `film.mp4` (the old bytes with more after) fails as `changed`; a `.jsonl` that grew passes; a `.jsonl` with its first byte changed fails. | `test_a_grown_file_that_is_not_jsonl_is_changed`. | Row 11a: `prefix_only` true for every file: fails. Row 11b: the `.jsonl` suffix test misspelled so no file may grow: the grown `.jsonl` test (exists) fails. |
| 12 | tests: README commands outside indented blocks | the test reads one shape of a command | `readme_commands()` also reads (a) the lines of fenced blocks (a README line of three backticks starts and ends one; each non-blank, non-comment line is a command, a leading `$ ` cut), and (b) inline code spans whose first word is a command: a path under `infra/prod-server/`, `services/runner/`, `~/`, or one of `git`, `systemctl`, `curl`, `python3`, `nice`, `sh`, `cp`, `kill`. Each is either run (rule kind `run`, written against the stand-in) or listed with its reason in a new `PROSE` list of the same shape as `RULES`: kind `named`, "named in prose, not told to run" (for example `show-checkout --move-from`, which the README says is not repeated) or "has a placeholder: the command in a block is the one run" (for `downtime <log>`, `results-check <old> <new>`). `infra/prod-server/show-log` becomes a `run` rule (`~/show/agent-percent/infra/prod-server/show-log`, copied into the stand-in) so a line the README tells the reader to run is run and leak-checked. A prose span in neither list fails the test; a rule matching no line fails, as today. The README gains one sentence that says what the test reads: indented blocks, fenced blocks and inline code spans that start with a command. | `test_a_command_in_prose_or_a_fenced_block_is_read`: the reader run on a broken copy of the README (a temporary folder via `PROD_SERVER_DIR`, as the existing "seen to fail" works) that adds a fenced `curl https://x.example.org/` and a prose span `` `systemctl --user stop agent-percent-show` ``: both are found, and the main test names both as unlisted. Changed: the main test also reads the new commands. `README.md` rows of the four checks get the new behaviour (below). | Row 12a: the old reader (indented only): the new test fails (finds nothing). Row 12b: fenced blocks read, spans not: the span half fails. Row 12c: spans read, fenced not: the fenced half fails. Row 12d: prose span listed with no reason: the "has a reason" assertion fails. |
| 13 | DoD: no check prints a public name, a home path or file content on these paths | no test counted the paths | See the next section. | See the next section. | See the next section. |

The rows 7 and 9 give `show-log` a dependency on `uname` and `awk`, both in the base system the scripts already use
(`awk` in `downtime`). `public-check` is not changed otherwise: it still prints only the code, 000, or `name not set`.

### How no check prints a public name, the host name, a home path or file content, on any path

The existing tests assert it path by path, so a new path can escape. The plan makes it a property of the test base:

- `stub_environment` gains a stub `uname` that answers `HOSTNAME_FAKE = "fakebox-7.example.org"` (reserved example
  domain). The test never reads, prints or compares the real host name; it is never written into a file or a message.
  The journal stub prints that fake name as the fourth word of every line.
- `Base.run_script` records the stdout and stderr of every run. A `tearDown` on `Base` asserts that none of them holds,
  in any letter case, `NAME`, `OTHER`, `HOSTNAME_FAKE` (and its first label `fakebox-7`), `SECRET`, `str(self.home)`
  or a content marker `CONTENT_MARKER` written into the files and logs the tests feed (a log line, a story event, an
  old file's bytes). The two scripts that print names of files (`results-check`) are allowed their relative names,
  nothing else of the folder.
- `tearDown` also asserts it ran against at least one recorded run (`len(self.runs) > 0`): a base class that stops
  recording would otherwise pass every test.
- Paths this adds, each fed with the markers: `downtime` with 99:99:99 and a clock step (the line holds the fake host
  name and the marker, and the message must quote neither); `results-check` with an unreadable file (the error text of
  Python holds the absolute path), a moved best, and a differing file whose bytes are the marker; `public-check` with a
  CRLF file and the failing curl (whose stub error text names the host); `show-log` with every journal line carrying
  the fake host, the name in three letter cases and a home path; a usage error of each script.
- The README test already asserts no `NAME` or home path from each command it runs; it gains the fake host name and
  the marker the same way, and runs `show-log` (row 12).

Broken versions that must make the base fail, one each: **(i)** `downtime` that prints the refused line on 99:99:99
(the marker); **(ii)** `results-check` that prints `str(error)` for an unreadable file (home path); **(iii)** `show-log`
with the host-name step removed (fake host name; the same as row 9a, seen through the base); **(iv)** `public-check`
that lets curl's stderr through (name); **(v)** a base whose `tearDown` is removed: the "ran at least one check" test
fails, since a second small test calls the base with a deliberately leaking script copy and expects the base to raise
(`assertRaises(AssertionError)` on the check function itself).

### Counting that a stop fires

Every refusal and every note this plan adds is counted by its test and the count is asserted: the clock-step note
(`N times`, equal to the steps fed), the unreadable failures (one `FAILED` per file fed), the dropped journal lines
(three name lines in three cases, three absent), the README unlisted commands (the exact two fed), and the base's
`len(self.runs)`. A simulated crash is not part of this plan: no step here is a clean-up that a kill would skip.

### Limits the checks promise, and what can run against them

| Limit | What can grow or run against it | The check feeds it |
|---|---|---|
| `downtime` counts time from samples | a clock that steps back (new); a clock that steps forward a long way (counts as down only if a down sample precedes it: already so); two midnights in one log (the day counter, already tested for one); a very long log | the step back of 3 s and of 11:59:59 and 12:00:01; a log across two midnights (`23:59:59 -> 00:00:00 -> ... 23:59:59 -> 00:00:01`): one test added; a log of 50 000 samples is not added (awk reads line by line, there is no cap to cross) |
| `results-check` never prints content | a name that holds a newline or a very long line (tester case 18, existing); a file nobody can read (new); a file whose bytes are the marker | all three fed, the marker asserted absent |
| `show-log` shows the last N lines | the argument (`1;touch ...`, `--output=json`: the tester's case 27, existing; the argument stays a number only: a non-number argument now ends `usage: show-log [lines]`, exit 2, because `--output=short` is set before it and a line argument that starts with `-` would otherwise reach `journalctl`) | one test: `--output=json`, `-x`, `1;touch x`, an empty string: exit 2 each, no file `x`, nothing called |

(The last row is a small change that follows from row 9: `show-log` now fixes the journal format and so must be sure
the argument cannot change it. Broken version: the argument passed through unchecked: the `--output=json` case fails,
since the stub journal records its arguments and the test asserts they hold no `--output=json`.)

### Merge with AP-24, and files touched

`infra/prod-server/`: `downtime`, `results-check`, `public-check`, `show-log`, new `public-name`, `test_checks.py`,
`test_readme_commands.py`, `README.md` (the four rows of the table, one sentence on what the README test reads,
one row for `public-name`). Also `board/` (move AP-45 to `in-progress`; the tool refuses it before this plan is cleared)
and `runs/AP-45/`. `STATUS.md` is not touched by the build.
AP-24's approved plan runs `public-check`, `downtime` and `results-check` as recorded evidence and does not change them.
If AP-24 merges first and touches `infra/prod-server/`, this plan is read again against that `main` before the build
(the builder runs `git diff base..origin/main -- infra/prod-server` and records it in the build record).
The output of `downtime` changes in one word ("outage" at one), and `results-check`'s `ok:` line may gain the clause
about the best; AP-24's evidence reads these lines as text, not by a pattern the plan could find in `runs/AP-24/05-plan.md`
(to be checked by the compliance agent on that branch; if it matches the words `1 outages`, it is a reason to stop).

### What the Definition of Done needs, and the check that shows it before the merge

| Item | Check before the merge |
|---|---|
| Every row gives the expected result, each shown by a test seen to fail on the current code | rows 1 to 12 above; the build record lists each broken copy (a copy of the folder under `PROD_SERVER_DIR` with the old script from `base` put back, or with the one change reverted), its failing test and the pass of the new code |
| The README test reads every command, or the README says which it does not | row 12; the README sentence names the three shapes it reads and that placeholders in prose are covered by the block that runs them |
| No check prints a public name, a home path or file content on these paths, shown by a test | the property above, with (i) to (v) |

Nothing in the table needs the live show, a deploy, the server's journal or a later ticket. No figure the pass rests on
(a threshold, a rate) depends on a measurement of the machine: the 12-hour midnight rule is a chosen value, not a
measured one, and it is named so (it is a rule: a log is of a period shorter than a day; tested at its edges).

## What this cannot prove

- That the **journal on the server** prints its lines in the `short` format with the host name as the fourth word. The
  test feeds a stub in that format and journald's documented output; the real first run of `show-log` is in AP-24's
  and AP-46's deploys, where the output is read before it is shown. The `uname` step covers a name elsewhere on a line;
  a journal that prints a host as something other than `uname -n` (a pretty name) is not covered. That is stated in the
  README row; it is a limit, not a ticket: the scripts print what the check keeps, and the deploy reads it first.
- That **`new/best.json` is the best at the start of the deploy**. With two arguments, the check can only say that the
  copy's best is an event of the whole story and that the old file, if different, came later. It cannot see a copy taken
  too late or a `best.json` the show wrote into the new folder after it started. `show-checkout` copies after the stop
  (its own tests), which is the only reason the reading is safe.
- That a **real `curl`** with a name from a CRLF file answers (the test shows the argument has no `\r`, not the answer).
- That `chmod 000` is **unreadable on the machine that runs the test** when it is run as root: the test fails loudly
  then, it does not pass. CI runs as a normal user.
- That the clock-step rule is **right for every clock**: a step of 12 hours or more is read as midnight; a real step back
  of more than 12 hours inside a log of a cutover is not a case the watcher can produce.
- That **no other command** exists in the README in a shape the reader does not know (a command in a table cell that does
  not start with the listed words, an image, a link text). The README sentence says which shapes are read.
- That a **new script** added to the folder prints nothing private: the base asserts it for the four scripts and the
  README commands only.
- That **the whole of the show** works: nothing here runs the live show. Evidence for it stays in the deploy records of
  AP-24 and AP-46.
