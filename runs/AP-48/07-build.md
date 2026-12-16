---
ticket: AP-48
stage: build
role: developer
result: done
commit:             # the code commit is named in the hand-over; this field is for checks only
model: sonnet
tokens_out: total 106359
started: 2026-12-16
ended: 2026-12-16
---

## Summary

One helper, `write_whole(path, text)` in `infra/monitor/monitor.py`, now publishes every file that another program
reads: `alarms-public.json`, `state.json`, the request texts in the outbox and the request files filed into
`admin/requests/`. It writes `<name>.tmp` in the same folder and renames it over the final name. The monitor has 72
tests (63 before) and 76 mutations (66 before), all caught; the show's 116 tests are unchanged and green. A reader loop
on a scratch folder met 1883 torn reads on `main` and 0 on the branch.

## What was done

- `write_whole` (`monitor.py`, before `utc`): temporary file `<name>.tmp`, then `os.replace`. A write that fails
  (`Exception`) removes its temporary file and re-raises; a kill is not an `Exception`, so it leaves the file, as a
  real kill would. No `fsync` (the plan's reason: the file is rewritten every minute; see "cannot prove").
- Call sites: `round` (`alarms-public.json`), `save_state` (`state.json`; the byte content is unchanged, only the
  temporary name is now `state.json.tmp`, not `state.tmp`), `outbox` (request text), `file_requests` (the filed
  request, condition 4).
- `file_requests` deletes `outbox/*.md.tmp` older than 300 s (`LEFTOVER_SECONDS`, by file time), leaves newer ones
  alone, since a write may be under way (condition 3).
- `docs/monitoring.md` "What it keeps": one paragraph on the rule.
- A new class `Whole` in `test_monitor.py` (9 tests), ten new mutations in `seen_to_fail.py`.

How the writes are stopped (condition 1): a stand-in for `Path.write_text` writes half of the text to any file whose
name holds the stopped file's name (the final name or any temporary name, optionally restricted to a folder), counts
that it fired and raises `OSError` (an error) or `Kill`, a `BaseException` that skips clean-up (a kill). Every test
calls `attempt`, which asserts the count first: "the stop never fired: nothing was tested".

## The seven conditions

| # | Condition | How it is met |
|---|---|---|
| 1 | a stop that is seen to fire | `attempt` asserts `fired >= 1` before anything else. Mutation "the helper writes by a method the stop does not intercept" (`write_bytes`): 9 of 9 `Whole` tests fail, each with `AssertionError: 0 not greater than or equal to 1 : the stop never fired: nothing was tested` (run by hand to see the message) |
| 2 | a kill, not only an error | `test_alarms_public_after_a_kill`, `test_state_json_after_a_kill`, `test_a_request_text_after_a_kill_is_never_filed_half` and the `Kill` sub-test of the request file: a half file is left as a kill leaves it, the final file is the previous one byte for byte until the next write, then the new one, whole, and no leftover remains (state folder: no `*.tmp`; no file with the stopped name besides it). Test 5 (`test_a_stopped_write_leaves_no_temporary_file_behind`) does not use `cap()`. The plan's sentence that `cap()` deletes leftovers is wrong: `cap()` deletes `*.tmp` only while the folder is over its cap (`monitor.py`, `cap`). For the state folder the next write reuses the same temporary name and renames it, which is what removes the leftover |
| 3 | outbox leftovers | deleted by named code, `file_requests`, when older than 300 s; `test_an_old_leftover_in_the_outbox_is_deleted_and_a_new_one_is_not`; two mutations (never deleted; deleted at any age) |
| 4 | `admin/requests/` through `write_whole` | done; `test_the_request_file_is_whole_when_the_write_is_stopped` (error and kill): no file under the final name, the outbox text still waiting and equal, the next run files the whole text, and nothing else is in the folder. Temporary folder, nothing tracked. Mutation "the filed request written in place" |
| 5 | test 6 | dropped: its broken version could not happen (no temporary file can be made in a read-only folder). The reasons for the files left alone are in the table below |
| 6 | seen to fail, quoted | below. No test output or log line prints a request text: the tests compare texts and print only paths, names and bytes of the alarm file on a failed assertion |
| 7 | merging beside AP-24; the tester | for the merge and the tester. The builder ran a reader loop (below); the tester repeats it |

## Evidence

Condition 6: the new tests against `main`'s `monitor.py` (the helper does not exist there; the tests do not name it):

```
$ python3 infra/monitor/test_monitor.py Whole        (on main's monitor.py)
FAIL: test_alarms_public_is_whole_when_the_write_is_stopped
AssertionError: b'{\n[16 chars]15T08' != b'{\n[16 chars]15T08:00:00Z",\n "lines": [\n  "disk nearly fu[84 chars]]\n}'
FAIL: test_alarms_public_after_a_kill            (same assertion: the half file is under the final name)
FAIL: test_a_request_text_is_whole_when_the_write_is_stopped
AssertionError: Lists differ: [PosixPath('.../state/outbox/disk-main.md')] != []
FAIL: test_a_request_text_after_a_kill_is_never_filed_half
AssertionError: Lists differ: [PosixPath('.../admin/requests/...md')] != []      (the half text was filed)
FAIL: test_the_request_file_is_whole_when_the_write_is_stopped (error='OSError') and (error='Kill')
AssertionError: Lists differ: [PosixPath('.../admin/requests/...md')] != []
FAIL: test_a_stopped_write_leaves_no_temporary_file_behind
AssertionError: Lists differ: ['state/state.tmp'] != []
FAIL: test_an_old_leftover_in_the_outbox_is_deleted_and_a_new_one_is_not
AssertionError: True is not false
Ran 9 tests ... FAILED (failures=8)
```

The two `state.json` tests pass on `main`, as they should: `main` already wrote that file whole. They are seen to fail on
their own broken versions (mutations "state.json written in place" and "the helper writes into the final name").

On the branch:

```
$ python3 infra/monitor/test_monitor.py            Ran 72 tests ... OK
$ python3 services/runner/test_show.py             Ran 116 tests ... OK
$ nice python3 infra/monitor/seen_to_fail.py       (background)
...
76 mutations, 0 not caught
```

The ten new mutations (each caught): alarm file in place (2 tests fail); `state.json` in place (2); request text in place
(2); filed request in place (2); the helper writes into the final name (6, of 8); the temporary name is `<key>.part.md`
(2: a glob reads it); a failed write keeps its temporary file (1); the helper writes by a method the stop does not
intercept (9, all on the "stop never fired" assertion); an old outbox leftover stays (1); a new one is deleted (1).
A first full run stopped on a mutation's own indentation (the search text did not match, the script's guard worked);
it was corrected and the run repeated.

Condition 7, the builder's reader case. Fake probes through the test `Box`, a scratch folder, the state folder given as
`AGENT_PERCENT_MONITOR_STATE` in the scratch folder, no real probe, no push, nothing restarted; a second process reads
`alarms-public.json` in a loop and parses it while rounds alternate the alarm on and off:

```
main    rounds=1500 reads=119368 torn=1883     (first run, 300 rounds: reads=17831 torn=249)
branch  rounds=1500 reads=107677 torn=0
```

The tear was reproduced on `main`. The script is not committed (it lives in the session's scratch folder); the tester
writes their own.

## The table of writes, corrected

| File (folder) | Read by another program | Now | Why |
|---|---|---|---|
| `alarms-public.json` (state) | AP-25's exporter, any time | `write_whole` | the bug |
| `state.json` | the next round, `brief`, `file-requests` (a second process) | `write_whole` | was whole already; one way to do it. Temporary name `state.json.tmp` |
| `outbox/<key>.md` | `file-requests` | `write_whole`; a leftover `<key>.md.tmp` is deleted by `file_requests` when older than 300 s | a half text could be scanned and filed. The `.tmp` name is not matched by `glob("*.md")` |
| `outbox/<key>.md`, the "seen again" line | same | unchanged (one short append) | an append does not empty the file; proven only in practice, not by a test |
| `admin/requests/<date>-server-<key>.md` | a person's commit; the next `file-requests` (`open_request`) | `write_whole` (changed from the plan, condition 4) | a kill left a half request under its final name that the next run trusted (`status: open`, or "a file of that name exists") |
| `hold`, `disk-hold` | AP-22, AP-24: `exists()` only | unchanged | the text is never read; `write_text` creates the name at once; a stray temporary file in the show's results folder is a cost with no gain |
| `readings.jsonl`, `hourly-*.jsonl`, `*.log` | `tail`, a person | unchanged (appends) | an append never empties a file; a torn last line is already dropped (`measure`, `thin`) |
| thinned or trimmed readings, rotated logs | same | unchanged (already `tmp` + `replace`) | already right |
| `lock` | `flock` only | unchanged | no content |

## Decisions and open points

- The leftover `<name>.tmp` of a killed write in the state folder is removed by the next write of the same file (same
  name), not by `cap()`. The outbox leftover is removed by `file_requests` (condition 3).
- The kill is simulated by an exception outside `Exception`, which skips the clean-up as a kill does; the plan's
  tests raised only `OSError`, which tests the clean-up path alone.
- Nothing goes to `admin/requests/` (the folder of human-action requests): the change tightens.

## What this cannot prove

- A machine crash or power loss: no `fsync`; a zero-length file after a crash is possible on some filesystems.
- Disk full or a read-only folder: the write fails and the previous file stays; tested with a stopped write, not with a
  full disk.
- The reader loop is one run on a fast machine with fake probes; "0 torn" on the branch is the guarantee of `rename`
  on one filesystem, not a count that proves it. The state folder as a mount of two filesystems would make `replace`
  fail, not tear; not tested.
- A reader that opens the file twice and mixes the two reads (its own fault), and a monitor that writes a whole but
  wrong file.
- Appends (the "seen again" line, logs, `readings.jsonl`) are whole in practice, not by a test.
- The live server: nothing ran on it; AP-46 is the first time the real state folder is used.
- Condition 7's merge beside AP-24 is not done here: whoever merges second merges `main` in and runs both scripts again.

## Workflow observations

`seen_to_fail.py` guards its search text with `assert count == 1`, which stopped a run cleanly on the first mistake;
the run is long enough that a dry check of the replacement counts against the file (done here with a few lines of
Python) is worth doing before starting it.
