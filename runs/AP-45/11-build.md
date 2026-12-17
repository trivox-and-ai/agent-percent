---
ticket: AP-45
stage: build
role: developer
result: done
commit:
model: opus
tokens_out: total 262199
started: 2026-12-17
ended: 2026-12-17
---

## Summary

The four checks of AP-43 now give the expected result on every row of the ticket, under the fifteen conditions of
`10-plan-decision.md`, which bind over the plan and the first decision. One new helper, `infra/prod-server/public-name`,
is the only reader of the public names: a small Python program that prints the names one per line. `public-check` and
`show-log` run it with stderr discarded and check every line it prints, so a helper that is missing, broken or replaced
fails closed (`name not set`, exit 2, zero calls). `show-log` keeps lines by an allow rule: names dropped in any case,
the machine's name replaced by position and by `uname -n` as text, and no journal at all without a name. `downtime`
counts time by differences (a step back up to 12:00:00 is a clock step, longer is midnight). `results-check` walks with
`lstat` and opens nothing but regular files, without waiting. The README test reads indented blocks, fenced blocks and
inline spans, and lists each that it does not run.

Tests: `test_checks.py` 58 (24 before), `test_readme_commands.py` 8 (4 before), `test_deploy.py` 2 more and one line
changed, `test_show_checkout.py` 24 unchanged; all pass. A new `seen_to_fail_checks.py` applies 55 broken versions, each
after asserting that every text it replaces occurs exactly once: 55 fail, 0 pass. Condition 9's diff is empty.

## What was done

Files: `infra/prod-server/` `public-name` (new), `public-check`, `show-log`, `downtime`, `results-check`, `README.md`
(the four rows, a `public-name` row, and a paragraph on what the README test reads), `test_checks.py`,
`test_readme_commands.py`, `test_deploy.py`, `seen_to_fail_checks.py` (new). `deploy` and `seen_to_fail_deploy.py` are
not changed. Nothing was run against the live show, its unit, its journal, its checkout or its results; every test runs
on stubs in a temporary home, with a made-up machine name (`uname` is a stub).

- **`public-name`** reads `SHOW_ENV` or `~/show.env` only when it is a regular file, opened with `O_NONBLOCK` and checked
  with `fstat` (a pipe is never waited on), up to 1 MB, as bytes. The last `AGENT_PERCENT_HOST=` line, split at commas,
  with space, tab, quotes and CR cut. Every name must match `[A-Za-z0-9][A-Za-z0-9.-]*`; anything else means no name.
  It prints nothing on any failure, exit 1.
- **`public-check`, `show-log`** run `"$here/public-name" 2>/dev/null` and refuse an empty answer or any line that is
  not a host name (`LC_ALL=C grep -qvE`). Neither holds the settings line any more.
- **`show-log`**: one argument at most, digits only, else `usage: show-log [lines]`, exit 2, before any call
  (06 cond. 8). The journal is asked with `--output=short`. The filter is one `LC_ALL=C awk`. It drops a line that holds
  any name of the list in any case, by `index()`. On a line that starts like `short` (`Mon DD HH:MM:SS `) the fourth
  word becomes `host`. `uname -n` and its first label become `host` anywhere, in any case, as text, and are skipped
  when empty. `$HOME` becomes `~`. Names come in through the environment (`ENVIRON`), so no value is ever put into a
  pattern or an awk program.
- **`downtime`**: `-f` and `-r` on the log; times `([01][0-9]|2[0-3]):[0-5][0-9]:([0-5][0-9]|60)`; one `plural()` for
  both messages; clock by differences (below -43200 add a day; -43200 to 0 is a step: 0 s, counted, noted on stderr as
  `clock stepped back N time(s)`); `LC_ALL=C`. The first stdout line still starts `<s> seconds down in <n> outage(s),`.
- **`results-check`**: an own walk with `scandir` and `stat(follow_symlinks=False)`. A non-regular entry is
  `FAILED not a regular file: <name>`, never followed. A folder that cannot be listed is `FAILED unreadable: <name>`. The
  skipped places are tested by depth: the five names and the folder `in` at the top only, `*.pid` and `*.log` at any
  depth, and nothing in them is read. Every file is opened through `open_regular`: by `dir_fd`, `O_NOFOLLOW` on every
  part, `O_NONBLOCK`, then `fstat`. A twin that is not a regular file is "missing in the new folder". `best.json`
  follows 06 condition 1 (a, b, c), and a moved best adds `, the best moved on after the start` to the `ok:` line. Names
  are printed with undecodable bytes (`backslashreplace`) and control characters escaped. A last-resort handler prints
  `results-check could not finish: <kind>`, exit 2, never a traceback.
- **Test base** (`test_checks.py`): stub `uname`; the systemctl and journalctl stubs count their calls, and
  `JOURNAL_FILE` feeds raw bytes. Every run is recorded and bounded: `bounded()` starts it in a session of its own and
  kills the whole group at `BOUND`. `tearDown` asserts that no output holds `NAME`, `OTHER`, the made-up machine name
  or its first label, `SECRET`, `CONTENT_MARKER`, the test home or root (case ignored), or a traceback, and that at
  least one run happened. `SHAPES` and `make_shape()` feed each file's wrong shapes.
- **README reader** (`test_readme_commands.py`): `readme_text()` opens with `O_NONBLOCK`, refuses a non-regular file
  and undecodable bytes with a plain `Unreadable` message, and the reader refuses a README with no command. The reader
  takes spans across line breaks within a paragraph. `RULES` gained one run rule (`infra/prod-server/(public-check|show-log)`,
  run in the stand-in's show checkout). `PROSE` lists 34 exact texts with a kind and a reason. `not_a_command()` is the
  one-word rule, where the names of executables are read from the two folders. An unused `PROSE` entry fails the test,
  as an unused rule does.
- **`test_deploy.py`**: line 1249 now `^[1-3] seconds down in 1 outage,`. `Health.test_the_deploy_reads_the_seconds_of_downtime_whatever_the_count_of_outages`
  reads deploy's pattern from its source and applies it to the first line of the real `downtime` for 0, 1 and 2
  outages. `TheDeploy.test_a_deploy_that_passes_records_the_code_of_public_check` uses a `curl` stub in the world's
  `bin` that answers 200 and a `deploy.env`, and asserts `checks.public_check == 200`. `public-name` is added to
  `CARRIED`.

## The fifteen conditions of 10-plan-decision.md

| # | How it is met | Test, and its broken version (all in `seen_to_fail_checks.py`) |
|---|---|---|
| 1 | old `best.json` is the start; (a) in the new story, (b) new `best.json` regular JSON object, (c) a moved one in the story too; a non-regular new `best.json` is "not in the new folder" | moved-best, start-stays, no-new-best tests; mutations 4a, (a), (b), (c) |
| 2 | unreadable file or folder: `FAILED unreadable: <name>`, no error text | 7 cases, 8 lines counted; mutations 5a, 5b, rglob-like skip, (ii) |
| 3 | differences, not a clamp; 3 s step with three earlier samples after it, one hour, exactly 12:00:00, 11:59:59, two steps, 12:00:01 = midnight; note counted (5) | mutations 3a, 3b, clamp |
| 4 | the helper is a program, run with stderr discarded, its output checked | helper as missing, link to nowhere, folder, pipe, undecodable bytes, printing a path, printing nothing, a name then garbage, an empty line: 18 refusals counted, zero calls; mutations: bare `.` of an sh helper, output not checked |
| 5 | every name must be a host name, in the helper and in both callers; `show-log` drops every name | 8 values incl. non-ASCII and `\xff`, 16 refusals counted; mutations: only the first dropped, helper takes any name, no check at all |
| 6 | empty `uname` (or empty first label) skipped | empty and `.example.org`; mutation: a pattern replace with no guard. The guard alone is not mutated (see below) |
| 7 | three shapes, `PROSE` with exact texts, the one-word rule, the line-162 command `silent` "it stops units; never run here"; README shapes fail plainly | mutations 12a-12d, journalctl let through, README read whatever it is, a README with no command passing |
| 8 | the argument test counts calls | 6 refusals, 0 systemctl and 0 journalctl calls; mutation: no check |
| 9 | see "Condition 9" below | |
| 10 | not the builder's: the tester's real-journal run is its own | |
| 11 | first line unchanged in form; line 1249 with the comma; reader test | mutations 11a (reworded), 11b (row 2 left out) |
| 12 | every file in every shape, table below; bound measured | one mutation per script: `downtime` without `-f`, `results-check` opening any entry, twin of any shape, helper reading the settings whatever they are, README read whatever it is |
| 13 | `public-name` in `CARRIED`, `curl` stub, record asserted | mutation: helper not carried |
| 14 | `show-log` with no name: `name not set`, exit 2, zero calls | mutation: the old `cat` branch |
| 15 | every refusal counts; the bound is the only measured figure; all on stubs in the tester's own clone | |

### Files read, and the shapes each test feeds (condition 12)

| Script | File | Shapes fed | Result | Test |
|---|---|---|---|---|
| `downtime` | the log | missing, link to nowhere, folder, pipe | usage line, exit 2, no path | `test_a_log_of_any_wrong_shape_is_refused_without_its_path` |
| `downtime` | the log | undecodable bytes, JSON, a line with `\xff` in its code | `not a probe log`, exit 2, nothing quoted | same |
| `results-check` | entries of the old folder | pipe, socket, link to a file inside, link outside, link to nowhere, link to a folder | `FAILED not a regular file: <name>`, one each (6) | `test_an_entry_of_the_old_folder_that_is_not_a_regular_file_fails_and_is_never_opened` |
| `results-check` | skipped places | `level.json` a pipe, `watched` a dangling link, `in/` holding a pipe, `x.pid` a dangling link | ok, nothing read | `test_the_skipped_places_are_not_read_whatever_they_hold` |
| `results-check` | twins in the new folder | missing, link to nowhere, folder, pipe, link to the old file, a parent folder that is a link | `missing in the new folder` | `test_a_twin_in_the_new_folder_that_is_not_a_regular_file_is_missing` |
| `results-check` | `old/best.json` | undecodable bytes | `best.json is not a JSON object` | `test_an_old_best_of_undecodable_bytes_is_not_a_json_object` |
| `results-check` | `new/best.json` | all six shapes | not in the new folder / not a JSON object | `test_a_new_best_in_a_wrong_shape` |
| `results-check` | `new/story.jsonl` | an undecodable line, a line that is not JSON | skipped, ok | `test_an_undecodable_line_of_the_story_is_no_event_and_no_failure` |
| `results-check` | file names | `\xffodd.bin` same and changed; a name with a newline | printed escaped | `test_a_name_that_is_not_utf8_is_printed_escaped` |
| `public-check`, `show-log` | `~/show.env`, and `~/deploy.env` through `SHOW_ENV` | all six shapes | `name not set`, exit 2, zero calls (24 refusals) | `test_a_settings_file_of_any_wrong_shape_means_no_name` |
| `public-check`, `show-log` | the helper | condition 4 | condition 4 | `test_the_helper_in_any_wrong_shape_fails_closed` |
| `show-log` | the journal | `\xff`, NUL, `-- No entries --`, a name line with `\xff` | others shown, name dropped, host replaced, no "Binary file" | `test_odd_bytes_and_lines_not_in_the_short_format_leave_the_other_lines` |
| `show-log` | `uname -n` | empty, `.example.org`, non-ASCII, `x[y*z.example` | as text | `test_an_empty_machine_name...`, `test_a_machine_name_is_matched_as_text_whatever_it_holds` |
| `test_readme_commands.py` | `README.md` | all six shapes (another shape: text with no command) | plain `Unreadable`, exit 1, no path, never waits | `test_a_readme_of_any_wrong_shape_fails_plainly_and_never_waits` |

**The bound.** A normal run of each script, measured on this machine (10 runs each, stub environment, a 60-line log,
two results folders of 1678 events and a 4 MB film): `public-check` median 339 ms, max 1052 ms; `show-log` 320 ms /
807 ms; `downtime` 15 ms / 36 ms; `results-check` 260 ms / 600 ms. `BOUND` is 5 s, about five times the slowest run
and at least the 5 s the condition asks for. A case still running at the bound fails, and its whole process group is
killed.

## Seen to fail

`python3 infra/prod-server/seen_to_fail_checks.py`. First the unchanged copy: `39 tests, OK`. Then each mutation (the
text it replaces is asserted to occur exactly once) and the test that fails:

```
FAILS | row 1a: the old time pattern | FAIL: test_a_time_that_is_not_a_time_is_refused_without_quoting_it
FAILS | row 1b: hours checked, minutes not | FAIL: test_a_time_that_is_not_a_time_is_refused_without_quoting_it
FAILS | row 1c: a leap second refused | FAIL: test_a_time_that_is_not_a_time_is_refused_without_quoting_it
FAILS | row 2a: the normal line always plural | FAIL: test_one_outage_is_not_plural_in_either_message
FAILS | row 2b: the still-down line always plural | FAIL: test_one_outage_is_not_plural_in_either_message
FAILS | row 3a, 3c: every step back is midnight | FAIL: test_a_clock_that_steps_back_is_a_short_gap_not_a_day
FAILS | row 3b: the note removed | FAIL: test_a_clock_that_steps_back_is_a_short_gap_not_a_day
FAILS | 10 cond. 3: a clamp, not differences | FAIL: test_a_clock_that_steps_back_is_a_short_gap_not_a_day
FAILS | row 4a, 06 cond. 1: best.json compared byte for byte | FAIL: test_a_best_that_moved_on_in_the_new_folder_after_the_start_is_judged_too
FAILS | 06 cond. 1 (a), the plan's design: the old best not looked for in the story | FAIL: test_the_best_at_the_start_must_stay_in_the_story_even_when_the_best_moved_on (failures=2)
FAILS | 06 cond. 1 (b), row 4c: the new folder needs no best.json | FAIL: test_a_new_folder_with_no_best_fails
FAILS | 06 cond. 1 (c), row 4d: a moved best not judged | FAIL: test_a_best_that_moved_on_in_the_new_folder_after_the_start_is_judged_too
FAILS | row 5a: an unreadable old file ends the run | FAIL: test_an_unreadable_file_or_folder_is_a_plain_failure_and_prints_no_path
FAILS | row 5b: best.json read without its guard | FAIL: test_an_unreadable_file_or_folder_is_a_plain_failure_and_prints_no_path
FAILS | 10 cond. 2: an unreadable folder skipped, as rglob does | FAIL: test_an_unreadable_file_or_folder_is_a_plain_failure_and_prints_no_path
FAILS | row 5c, (ii): the path of an unreadable file printed | FAIL: test_an_unreadable_file_or_folder_is_a_plain_failure_and_prints_no_path (failures=2)
FAILS | row 6a: skipped by name at any depth | FAIL: test_a_file_named_like_a_rewritten_one_is_compared_when_it_is_not_at_the_top
FAILS | row 6b: the folder at the top only, the names at any depth | FAIL: test_a_file_named_like_a_rewritten_one_is_compared_when_it_is_not_at_the_top
FAILS | row 6c: the top-level names compared | FAIL: test_what_a_running_show_rewrites_at_the_top_is_not_compared
FAILS | row 7a: the CR kept | FAIL: test_a_settings_file_with_crlf_gives_the_name_without_cr
FAILS | row 7b: show-log on its own copy of the old reading | FAIL: test_a_settings_file_with_crlf_gives_the_name_without_cr (failures=3)
FAILS | row 8a: the name compared with case | FAIL: test_the_name_in_any_letter_case_is_dropped (failures=2)
FAILS | 10 cond. 5: only the first name dropped | FAIL: test_every_name_of_the_list_is_dropped (failures=2)
FAILS | 10 cond. 5: the helper takes any name | FAIL: test_the_helper_prints_nothing_for_a_list_that_holds_anything_but_host_names
FAILS | 10 cond. 5: no check of the names at all (helper and callers) | FAIL: test_every_name_of_the_list_must_be_a_host_name
FAILS | row 9a, (iii): both steps removed | FAIL: test_the_machines_name_is_replaced_on_every_line (failures=2)
FAILS | row 9b: the step by position removed | FAIL: test_the_machines_name_is_replaced_on_every_line
FAILS | row 9c: the uname step removed | FAIL: test_the_machines_name_is_replaced_on_every_line (failures=2)
FAILS | row 9d: uname compared with case | FAIL: test_the_machines_name_is_replaced_on_every_line (failures=2)
FAILS | 06 cond. 6, 10 cond. 12: the name used as a pattern, with no guard | FAIL: test_an_empty_machine_name_changes_nothing_but_the_fourth_word (failures=2)
FAILS | 10 cond. 12: the journal passed through grep | ERROR: test_odd_bytes_and_lines_not_in_the_short_format_leave_the_other_lines
FAILS | row 10: better not required | FAIL: test_an_event_that_matches_but_is_not_a_better_attempt_does_not_count
FAILS | row 11a: every file may grow | FAIL: test_a_grown_file_that_is_not_jsonl_is_changed
FAILS | row 11b: no file may grow | FAIL: test_a_grown_file_that_is_not_jsonl_is_changed
FAILS | row 12a: the old reader, indented blocks only | FAIL: test_a_command_in_prose_or_a_fenced_block_is_read_and_must_be_listed (failures=2)
FAILS | row 12b, 10 cond. 7: indented and fenced, no spans (deploy install passes unread) | FAIL: test_a_command_in_prose_or_a_fenced_block_is_read_and_must_be_listed (failures=2)
FAILS | row 12c: spans, no fenced blocks | FAIL: test_a_command_in_prose_or_a_fenced_block_is_read_and_must_be_listed
FAILS | row 12d: a prose entry with no reason | FAIL: test_every_prose_entry_has_a_kind_and_a_reason
FAILS | 06 cond. 7: a journalctl span let through, as a list of first words would | FAIL: test_a_command_in_prose_or_a_fenced_block_is_read_and_must_be_listed
FAILS | 10 cond. 7, 12: the README read whatever it is | FAIL: test_a_readme_of_any_wrong_shape_fails_plainly_and_never_waits
FAILS | 10 cond. 7: a README with no command passes | FAIL: test_a_readme_of_any_wrong_shape_fails_plainly_and_never_waits
FAILS | 06 cond. 4, 10 cond. 4: a bare `.` of a helper in sh | FAIL: test_the_helper_in_any_wrong_shape_fails_closed (failures=4)
FAILS | 10 cond. 4: the helper's output not checked | FAIL: test_the_helper_in_any_wrong_shape_fails_closed
FAILS | 10 cond. 14: show-log without a name shows the journal | FAIL: test_without_a_name_it_shows_nothing (failures=2)
FAILS | 06 cond. 8: the argument not checked | FAIL: test_the_line_argument_is_a_number_and_nothing_else
FAILS | 10 cond. 12: downtime reads any readable path | FAIL: test_a_log_of_any_wrong_shape_is_refused_without_its_path
FAILS | 10 cond. 12: results-check follows and opens any entry | FAIL: test_an_entry_of_the_old_folder_that_is_not_a_regular_file_fails_and_is_never_opened
FAILS | 10 cond. 12: results-check takes a twin of any shape | FAIL: test_a_twin_in_the_new_folder_that_is_not_a_regular_file_is_missing
FAILS | 10 cond. 12: the helper reads the settings whatever they are | FAIL: test_a_settings_file_of_any_wrong_shape_means_no_name
FAILS | 10 cond. 11 (a): the first line reworded | FAIL: test_deploy.Health.test_the_deploy_reads_the_seconds_of_downtime_whatever_the_count_of_outages
FAILS | 10 cond. 11 (b): row 2 left out | FAIL: test_deploy.Health.test_the_probe_log_counts_the_stand_in_as_down
FAILS | 10 cond. 13: the helper not carried | FAIL: test_deploy.TheDeploy.test_a_deploy_that_passes_records_the_code_of_public_check
FAILS | (i): downtime quotes a refused line | FAIL: test_a_healthy_log_is_zero_and_a_log_that_is_not_one_is_refused_without_quoting_it
FAILS | (iv): curl's error text let through | FAIL: test_a_failing_curl_prints_000_and_never_the_name_in_its_error_text (failures=2)
FAILS | (v): the base without its check | FAIL: test_the_base_fails_a_test_that_leaks_and_a_test_that_runs_nothing
55 mutations, 0 not caught
```

**The pass after them** is the new code, unchanged. The script's own unchanged copy gives `39 tests, OK`, and the full
suites give `test_checks.py`: `Ran 58 tests ... OK`; `test_readme_commands.py`: `Ran 8 tests ... OK`;
`test_show_checkout.py`: `Ran 24 tests ... OK`; `test_deploy.py`: `Ran 94 tests ... OK`. On the code before the build,
`test_checks.py` failed 5 of its own 24 tests once `downtime` said `outage` (they asserted `in 1 outages`), and the
rows' new tests did not exist. The mutations stand in for the old code, one change each.

**No mutation of their own**, with the reason:

- Row 8b (a case fold from lower to upper only): the test feeds lower, upper and mixed case. Row 8a is the mutation,
  and a fold half-way fails on the same mixed-case line.
- 06 condition 6, the empty-name guard alone: `awk`'s `index()` never finds an empty string, so removing the guard
  leaves the replacement a no-op here. The guard stays in case an `awk` differs. The broken version that mangles lines
  (a pattern replace, as `sed` would do) is mutated above and fails.
- The plan's row 4 design ("check only the new file") is the same change as 06 condition 1 (a), and that one is
  mutated.

## Condition 9

`git fetch -q origin`, then `git diff --stat 5791ff1..origin/main -- infra/prod-server .claude/skills/finish/SKILL.md`
at `origin/main` = bf68b5c printed nothing. None of the four scripts, `deploy`'s calls, the tests of either, the
README test's `RULES` or the skill's first paragraph changed on `main` since the decision's base. The plan does not go
back to a decider. This diff runs again before the merge.

## Tests

- `python3 infra/prod-server/test_checks.py`: `Ran 58 tests`, `OK`.
- `python3 infra/prod-server/test_readme_commands.py`: `Ran 8 tests`, `OK`.
- `python3 infra/prod-server/test_show_checkout.py`: `Ran 24 tests`, `OK`.
- `python3 infra/prod-server/test_deploy.py`: `Ran 94 tests in 409.496s`, `OK` (92 before, plus the two of
  conditions 11 and 13).
- `python3 tools/check_private.py files`: exit 0; the commit hook (89a682e) passed too. It warned that the private list is missing in this clone, so names
  and streets were not checked, only the built-in kinds.
- `test_deploy_live.py` was not run: it starts real units (condition 9).

## What this cannot prove

- The real journal's `short` format on the server (the stubs feed it). The tester's real-journal run (condition 10) is
  extra evidence and not the builder's.
- A host name the journal prints other than as `uname -n` and not as the fourth word (a pretty name). The README row
  and the script's comment say so.
- A file swapped for a pipe between `downtime`'s `-f` test and its read. `downtime` is shell and checks before it
  opens. `public-name`, `results-check` and the README reader open with `O_NONBLOCK` and check with `fstat`.
- That `chmod 000` stops a read when the suite runs as root: the test fails loudly then and does not pass.
- Whether a moved best is really better than the old one: that is the runner's rule, as the docstring says.

## Workflow observations

- The plan, both decisions and this record name the broken versions in prose. A script that applies them by exact
  text, as `seen_to_fail_deploy.py` already does for AP-24, made each one checkable. It also showed one broken version
  that cannot fail here (the empty-name guard under `index()`), which prose alone would have let stand.
