---
ticket: AP-40
stage: test
role: tester
result: fail
commit: 3d183130799a6627937e42d98b03442f90085bee
model: claude-sonnet-5-5
tokens_out: total 107790
started: 2026-12-16
ended: 2026-12-16
---

## Summary

fail: my own cases found three behaviours that break a Definition-of-Done item or its spirit: the 20 MB cap
is not kept for recent minute readings, two overlapping rounds send the same push twice, and a state file that is valid
JSON of the wrong shape stops every later round. The builder's suites (45 + 106 checks) and the 41 mutations pass.
Everything else in the ticket held under my own cases (about 120 checks, listed below). Nothing was started on the server.

## What was done

Cases written first, then run in copies of the clone, with fake probes (the builder's `Fake`/`Box` classes imported, my own
scenarios), a local stand-in for ntfy, a stub `docker` first in the path for the show script, and the real system probes
(disk, memory, load, `du` of the project's own folders) with every critical level and the scratch roots switched off so that
nothing could be deleted. No real container, image, user service or push was touched; no image or show named
`agent-percent-lab-t40` was created (the stub stood in), nothing of mine is left running.

## Evidence

| # | What was run | Expected | Happened |
|---|---|---|---|
| 1 | `python3 infra/monitor/test_monitor.py` (nice) | green | 45 tests OK |
| 2 | `python3 services/runner/test_show.py` (nice) | green | 106 tests OK |
| 3 | `seen_to_fail.py` (41 mutations) | each caught | 41 mutations, 0 not caught |
| 4 | film.py: removed the hold check in `render_turn` and the cut in `render`, ran `test_show.py` | tests fail | 2 failures (seen to fail) |
| 5 | real `measure` with a stub docker | every field of the ticket's list present | disk (both filesystems), memory, load, show/page flag, parts (checkouts, results, runs, films, scratch), cost; images/cache absent only because docker was stubbed |
| 6 | real probes, `run` twice, disk warning forced to 50 % | alarm, public line without figure, state folder mode 700, brief names it | as expected; a round cost 0.34 s of processor; no private text |
| 7 | critical (95 %) with fake daemon: complete film, film being written, other project's file, file outside, links to both, old/young/mixed scratch folders, odd names | hold marker in results and state; old scratch folder deleted; everything else kept | all kept, old folder deleted, `allows-build` refuses |
| 8 | the same at 88 % then 80 % | hold stays at warning level, lifts below; clearing logged | as expected |
| 9 | hold marker after the results folder is moved away while critical | marker comes back | came back |
| 10 | free space 2 GB at 50 % used | critical by absolute level | critical |
| 11 | boundaries 84.9 / 85 / 91.9 / 92 % | none / warning / warning / critical | as expected |
| 12 | free space just below 3 GB | critical | critical |
| 13 | five critical rounds 20 min apart, then close and reopen | exactly one request text; reopening adds a line, not a second | one text |
| 14 | thresholds changed in the configuration (disk 60, load 1.5, memory 60) | alarms follow the file | disk, load, memory alarms |
| 15 | disk growing 1.2 %/h for 7 h from 70 % / 0.3 %/h | pace warning / none | warning with pace flag / none |
| 16 | game at 40 % of a core for 14 min, agent resting / working | lab warning / none | as expected |
| 17 | memory low five readings, game small / game large | person asked once / not asked | as expected |
| 18 | clean-up order: images enough / cache enough | later steps not run, scratch kept, cache prune has the `until=24h` filter, no `-a`, no system prune, no volume | as expected |
| 19 | non-rootless daemon; daemon socket not the user's | no prune | no prune (the read-only `system df` of the measurement still runs on a foreign socket path; no write) |
| 20 | docker raising during clean-up | scratch still cleaned, hold on, run does not crash | as expected |
| 21 | clean-up repeated each minute while critical | at most once in 15 min | once |
| 22 | scratch root writable by others; scratch root a link; read-only subfolder inside an old folder | skipped; skipped; no crash | as expected |
| 23 | full disk, nothing of the project's own to free: complete film, film in writing, film link, other project's file | all kept, a person asked | as expected |
| 24 | ntfy stand-in: memory low 8 rounds, 5 more, then recover | one message on opening, none while open, one on clearing; headers only Title/User-Agent/Content-Type/Content-Length/Host | as expected; body "8 % available, 08:04 UTC" |
| 25 | stand-in answering 500, load high 6 rounds | 3 tries, counted, monitor goes on, other channels work | push_failed 3, dropped 1, alarm and brief intact |
| 26 | unreachable and hanging stand-in | no crash, bounded | 10 s bound per message |
| 27 | topic file: `../x/y`, with a space, with a header injection, world-writable, empty, 65 characters, valid | only the valid one used | as expected |
| 28 | no topic | monitor runs, brief says "push off" | as expected |
| 29 | private test values (host, address, port, login, path, unit, container, error text, token) put into config, probe errors, probe failures, page failures | none reaches any output, request or push | none reached |
| 30 | page failing: 1 check, 2 checks, 2 more, a failure inside the hour, 40 more rounds, then recovery | no restart; one restart; no second; one request; no spam; clears | as expected |
| 31 | show not meant to be on and the page not answering | no alarm, no restart | none |
| 32 | restart probe raising | no crash, one record | as expected |
| 33 | real page probe against a local listener: 200, 500, 8 s slow, refused | ok, failure, bounded by 3 s timeout, failure | as expected |
| 34 | `show start` with stub docker, hold marker, no image | refuses in plain words, no build | exit 2, no build call |
| 35 | the same with an image present | starts from the image, no build | no build call; ran on to `docker run` |
| 36 | the same without the marker | builds | `docker build` called |
| 37 | `allows-build` through the command line with hold state | exit 1 with reason | exit 1 |
| 38 | `SessionStart` command from `.claude/settings.json`: alarms open; no state; corrupt state; checkout without the monitor | alarms first; silent; silent, exit 0; silent | as expected |
| 39 | `file-requests` twice; answered request with alarm open; text with a token and an address planted in the outbox; missing checkout | one file per condition, no duplicate; refused by the private scan; polite message | as expected |
| 40 | 3 simulated days of rounds | folder under 20 MB, thinning to hourly | about 1 MB, hourly files written |
| 41 | 60 hourly files + 3 big logs, 30 MB | oldest removed, under 20 MB | 19.7 MB |
| 42 | log of 30000 lines | rotates, at most two old copies | as expected |
| 43 | all probes failing at once | round completes | completes |
| 44 | `state.json` truncated / binary | tolerated | tolerated |
| 45 | `state.json` valid JSON of the wrong shape (`{"alarms": 5}`) | tolerated | **FAIL** `AttributeError` in every later round |
| 46 | `state.json` = `[]` | tolerated | **FAIL** `AttributeError` |
| 47 | an alarm in state without `level` | tolerated by `run` and `brief` | **FAIL** `KeyError('level')` |
| 48 | `readings.jsonl` with a line whose `t` is a string, at thinning | tolerated | **FAIL** `TypeError` (thinning, hence every round after it) |
| 49 | 30 MB of recent minute readings already in the folder, one round | folder under 20 MB | **FAIL** 32.5 MB: `cap()` removes only hourly files and rotated logs, never minute readings |
| 50 | five rounds started at once, load high, push on | one message, one "opened" log line | **FAIL** 5 messages and 5 "opened" lines (no lock; the installed timer cannot overlap rounds, a manual `run` can) |
| 51 | request text and public line, read for private words | none | none; docs hold no address |

Cases of my own that failed because of my harness, not the code, and were rerun or explained: the first hold-lift check
(the fake counts a written byte as a freed megabyte; I re-measured after my own writes), "young folder kept" (clock),
"free 3 GB" (my 50 % input implied 92 % used), "other channels with push failing" (my assertion looked for a word the
line does not use), "socket not ours" (the measurement's `system df`), and two `file-requests` assertions that counted
the second legitimate request file.

## Failing kinds (one fix for each)

1. **A damaged state or history file that is valid JSON but of the wrong shape stops the monitor for good** (cases 45-48;
   `load_state`, `update_alarms`/`brief`, `thin`). The run exits 2 each minute and nothing repairs the file; only the
   brief's "has not run for N minutes" says so. One fix: validate shapes on load and start from an empty state, skip
   non-numeric readings.
2. **The cap and the single-round rule are not enforced against abnormal input** (cases 49, 50). `cap()` cannot trim
   minute readings (readings dated in the future after a clock step stay "recent"), and rounds take no lock, so a manual
   `run` beside the timer repeats a push. One fix each: trim the oldest minute readings in `cap()`; take an `flock` on
   the state folder at the start of `run`.

## Decisions and open points

- Not run: a real image build and a real test show named `agent-percent-lab-t40`. The ticket's items that touch them
  (no build at critical, no new film at critical) were proven with a stub `docker` and the film writer's own tests plus
  a mutation; installing on the server is AP-24's. Say if a real build is wanted.
- A broken `thresholds.toml` makes `allows-build` exit 2, which `show start` treats as "held": with no image the show
  then refuses to start. Fail-closed and arguably right; noted, not counted.
- The service has `TimeoutStartSec=300` but a daemon prune is allowed 600 s; a very slow prune would be cut. Note.
- Items by reading: `docs/monitoring.md` says in plain words what is measured, the levels, what happens and where an
  alarm shows; no address in it or in the install README. `thresholds.toml` holds loopback page address only.

## Workflow observations

Auto mode refused a real `run` of the monitor and a `rm -rf` of my own copy; I used in-process runs with the real probes
and a copy made by `git clone` instead.
