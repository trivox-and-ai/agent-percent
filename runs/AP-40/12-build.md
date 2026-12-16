---
ticket: AP-40
stage: build
role: developer
result: done
commit:             # the code commit is d38aeda; this field is for checks only
model: sonnet
tokens_out: total 143020
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Round 2 of the build, after the failed test of `11-test.md` (items 45 to 50). Two kinds of fault are fixed, not six cases:
a file the monitor reads back that is valid but of the wrong shape, and a promised limit that abnormal input broke. The
monitor now has 63 tests (45 before) and 66 mutations (41 before), all caught; the show's 106 tests are unchanged and green.

## What was done

### Kind 1: a file read back, valid but of the wrong shape, stopped the monitor for good

What kind: the code checked that a file parsed, never what the parsed thing was. `load_state` took the JSON as it came, so
`[]` or `{"alarms": 5}` gave an `AttributeError` in every later round, and the next round read the same file again. Thinning
took any line with a `t` for a reading. It was possible because the tests damaged files only by making them unparseable (cases 44),
and the code trusted what the monitor itself had written. The same shape of fault was in every place that reads a file:

| File read back | Fault before | Now |
|---|---|---|
| `state.json` | any shape accepted; a wrong part raised in a later round | `clean_state` checks every part (alarms, pace, clean, pushes, counters, lab_samples, restarts, cleared, the numbers, the cgroup text). A mapping keeps its sound entries and drops the bad ones; any other part of the wrong shape starts from empty; a file that is not a mapping, not JSON, binary, deeply nested or over 2 MB starts as an empty state. `run` logs in plain words, without a path: "the state file was damaged or of the wrong shape; the damaged part starts from empty". `brief` and `measure` tolerate the same and write nothing |
| `readings.jsonl` | a line with a string, null, list or giant `t`, a line that is not an object, a reading too deep to average, bytes that are not UTF-8: `TypeError` at thinning, hence every round | thinning drops such a line (counted, one log line: "N unreadable line(s) dropped"); bytes are decoded with replacement; one hour that cannot be written is skipped, the rest goes on |
| the whole history step | any error in it ended the round | `history` catches it, logs "the history could not be written or thinned", and the round saves its state |
| `readings.jsonl` as a folder, `outbox` as a file | `OSError` ended the round | a failed request text is logged ("a request text could not be written") and the round goes on |
| outbox and request files (`file-requests`, `brief`) | a folder named `x.md`, or bytes that are not UTF-8, raised and ended the command | only files are read, with replacement for bad bytes |
| the ntfy topic file | bytes that are not UTF-8 raised `UnicodeDecodeError` out of the round | read as "push off" (already owner-, mode- and form-checked) |
| `thresholds.toml` | a missing section or a wrong type surfaced later as a `KeyError` or `TypeError` | `load_config` names the section ("the configuration has a missing or wrong value in load"), never a path. The monitor cannot guess levels, so a bad configuration still exits 2 for `run`; `brief` stays silent, the hook is never in a session's way |
| hold marker, `alarms.log`, hourly files | only `exists()`, appended to, or sized, never parsed | tried: a folder in place of a marker, an hourly file that is a folder (test below); nothing to validate |

Tried besides the four cases found: every part of a rich state replaced one at a time by each of 14 wrong values (`[]`, `{}`,
a string, 5, -1, null, true, `["a"]`, `[["a",1]]`, `{"a":1}`, nested mappings, NaN, 1e300, a list with 1e300), 18 parts
by 14 values, with the game running and the page failing so that the lab and page code read those parts; each followed by two
rounds and a brief.

### Kind 2: a promised limit that abnormal input broke

What kind: a limit enforced only on the inputs the monitor itself produces. `cap()` knew only hourly files and old log copies,
so readings dated in the future after a clock step stayed "recent" and uncapped; a round took no lock, so a manual `run` beside
the timer sent the same push twice. It was possible because each limit was tested with the expected input (a year of hourly
files; one round at a time by the clock) and because the plan named the limits but not what grows apart from them. Every growing
or timed thing was listed and checked:

| Thing | Limit | How it is kept now |
|---|---|---|
| the state folder (20 MB) | the cap | `cap()` removes leftovers (`*.tmp`), hourly files, rotated logs, then trims the oldest minute readings (to 10 % under the cap), and last the current logs. A readings file more than twice the cap is read by its tail only |
| `readings.jsonl` | the cap | as above; thinning also runs when it is larger than a quarter of the cap (at most 4 MB) |
| hourly files, logs | cap, 1 MB rotation | already; the huge current log is a case of the last step |
| a request text in the outbox | grows by a line per reopening | stops appending past 20 kB |
| `state.json` | lists and mappings | each list or mapping is limited when loaded (50 pushes, 20 restarts, 200 samples, 500 pace points, 50 entries); a file over 2 MB is not read |
| one round at a time | one request, one push per change | an exclusive non-blocking `flock` on `lock` in the state folder at the start of `run`; a second round prints "skipped: another round is still running" and exits 0, doing nothing |
| `TimeoutStartSec=300` against a 600 s prune | agree | the prune now has 120 s (`PRUNE_SECONDS`), every other command at most 120 s (`PROBE_SECONDS`, `du` included, was 600 s); the unit keeps 300 s; a test reads every `timeout=` in `monitor.py` and the unit and requires twice the longest to fit. A prune cut at 120 s is taken up again at the next clean-up, 15 minutes later |

### Other changes

`runs/AP-40/04-build.md`: counts corrected to 45 tests and 41 mutations (the review of round 1 noted 46 and 43). `docs/monitoring.md`
"What it keeps" says the cap, the single round and the shape rule. `infra/monitor/agent-percent-monitor.service` carries the reason
for the 300 s as a comment line (a trailing comment would not parse in a unit file).

## Evidence

Each new check was seen to fail on a broken version (a copy in a temporary folder), then the original restored, in
`infra/monitor/seen_to_fail.py`. 25 new mutations, among them: state taken as it is; an alarm, push, sample entry not checked;
no note in the log; a state of any size read; a reading without a good time kept; one too deep to average kept; an hourly file
that fails keeps the old readings; a history or outbox failure ends the round; a folder or bad bytes read as a request text;
a topic of bytes stops the round; the configuration taken as it is; no trim of minute readings; newest trimmed first; a huge
file read whole; leftovers not removed; a huge current log kept; a request text grows; no lock; a skipped round not said;
a prune longer than the unit; a unit that ends before its commands.

```
$ nice python3 infra/monitor/test_monitor.py        Ran 63 tests ... OK
$ nice python3 infra/monitor/seen_to_fail.py        66 mutations, 0 not caught
$ nice python3 services/runner/test_show.py         Ran 106 tests ... OK
```

The first run of the new mutations caught 21 of 25. Four passed, each for a reason in the test, not the code: the sample list
was never read because no game ran in the sweep (the sweep now runs the game and fails the page); a 3 MB text is not JSON, so
it failed to parse anyway (now a valid 3 MB mapping); a leftover named `state.tmp` is overwritten by the round itself (now
`left-over.tmp`); and the "mean that fails" guard was not reachable until a reading nested 1100 deep was added (and then the
guard moved from the hour to the line, so that one bad line does not cost its good neighbours). A first version of the lock
test recursed without end when the lock was removed (a round nested in a round of itself); the nesting is now one level.
Nothing was run against the real home: no `monitor.py run`, no show, container or image build; the live service, `~/show`,
port 8018 and `agent-percent-lab` were not touched.

## Decisions and open points

- A bad `thresholds.toml` still stops `run` (exit 2, with the section named). Starting from empty is not possible: the monitor
  has no level of its own by design (the configuration is the one file). It is the repository's file, not a runtime one.
- `allows-build` on a broken configuration still exits 2, read as "held" by `show start` (the tester's note, fail closed).
- Trimming minute readings loses the oldest ones first; a clock stepped far forward then back can cost recent history. That is
  the price of a hard cap.

## Workflow observations

The mutation script takes several minutes and the shell's two-minute limit moved it to the background twice; output through a
pipe stays empty until the end. A mutation that removes a guard can make a test recurse; mutations need a bound in the test.
