---
ticket: AP-22
stage: build
role: developer
result: partial
model: claude-opus-5-5
tokens_in:
tokens_out:
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Built as planned, with item 3 of the plan added because the first after-measurement called for it. On the server, at
rest with a page open, the lab now uses **5.1 % of one core** over ten minutes; before, it used **83.0 %**. With nobody
watching it uses **0.4 %**, with no game and no grabber running and no picture written. Two measured thresholds are
**not met**, and this build does not claim them (decider's condition 1):

- **Start for a new viewer when no film is stored:** 2.39 to 3.80 s, against 2 s. With a stored film: 1.07 to 1.64 s.
- **Moving picture:** a viewer receives 3.7 distinct frames a second on average over ten minutes, against 20. The
  present show gives 11.7. So the threshold fails before and after the change, and the change makes the picture
  less smooth.

The cause of both is measured below. They need a decision at the plan stage: rendering the film off-line at full
frame rate, a lower threshold, or a warm game. Retuning inside this build would not reach them.

## What was done

- `services/runner/lab/film.py`: each attempt is filmed once into `results/films/<n>/<ms>.jpg`. A `complete` mark is
  written last. A cut recording is deleted and older films go once a new one is complete. A complete film is replayed
  by copying the stored frames to `live.jpg` at their times, with no process started. The projector records or
  replays only while `results/watched` is younger than 5 s; otherwise it checks every 0.2 s and does nothing else.
  Films from an earlier start of the lab are removed when the projector starts.
- Plan item 3, built after the first after-measurement (condition 4): a thread lists the windows every 0.15 s while the
  grabber runs. Each frame is held in a `Gate` until a listing that *began after the frame was read* found only the
  game. Only then is it written to `films/` and to `live.jpg`, one frame at a time, at least 0.03 s apart. Another
  window, or a listing that fails, drops every held frame and stops the picture, as before. The check before the
  grabber starts is unchanged; the pause before it is 0.2 s instead of 0.6 s.
- `services/web/live/serve.py`: `Presence` touches `results/watched` (content: the word `watched`) every 0.5 s while a
  picture stream is open or `/story` was asked for in the last 3 s, and at once when either happens. The picture
  stream now notices a closed connection while the picture stands still; before, it noticed only when a write failed.
  `Server.handle_error` prints only the kind of fault (compliance condition). The port can be set with
  `AGENT_PERCENT_PORT`; the default is 8018.
- `services/runner/measure` (new): read-only. It reads the lab container's control group (`cpu.stat`, `cgroup.procs`,
  `/proc/<pid>/comm`) and prints numbers only. `load` gives the share of one core, how often the game and the grabber
  ran (sampled every second), whether `live.jpg` changed, and with `--watch` the distinct frames received through
  `/picture` while `/story` is asked every 400 ms. `arrive` gives the time to the first new frame, then the game,
  grabber and unfinished-film counts after the viewer left. `now` is the line in `show status`. It is Python, not
  shell as the plan said, because it has to be an HTTP client that counts frames.
- `services/runner/show`: `LAB_NAME` and `AGENT_PERCENT_PORT` allow a second show for a test; `stop` removes
  `watched` and `films/`; `status` uses `measure now`. `services/runner/README.md`: two lines.

## Unit checks, seen to fail first

`services/runner/test_show.py`, 23 checks, all without the game.

| Check | Seen to fail on the code before it |
|---|---|
| nothing filmed or replayed while nobody watches; a complete film replayed without a process; a whole recording kept and marked; a cut one deleted; older films go | ERROR, `Projector` had no `turn` (commit 11daf41 tree) |
| `watched` touched while a picture is sent, not after; `watched` holds no address | ERROR, no `serve.Presence`; then FAIL "not after" until the stream noticed a closed connection |
| a failing request prints no address | FAIL on the present server class: its standard error held `127.0.0.1` and the port |
| a frame waits for a clean listing that began after it; after another window nothing is released; frames cleared together go one at a time | ERROR, no `film.Gate` (commit 25181fa tree) |
| a frame with another window on the screen is neither shown nor stored | passed on the per-frame check it guards; FAIL, with the frame-waits check, when `Gate.ready` was changed to release without a listing, then restored |

What CI runs, on commit a0662c4: board self-test OK; usage guard OK; show tests OK (23); board valid (26 tickets);
export OK; `check_private.py files` clean. `check_private.py --self-test`: one ERROR,
`test_the_data_hook_denies_when_it_takes_too_long`, its 10 s subprocess timeout under a load average of 8 to 14; the
file is not touched here. The private list is missing in this checkout, so the scan ran without names; the hooks warn
about it.

## Measurements on the server

All runs used `services/runner/measure` (above). The lab ran with a limit of one core. The server's load average was
8 to 14 on two cores throughout, mostly from work outside this project.

**Before:** the present show (`agent-percent-show`, other checkout, AP-18 code), left running and not restarted.

| Command | Window | Result |
|---|---|---|
| `measure load 600 --watch --results <show's results>` | 13:49:02 to 13:59:03 UTC | **83.0 %** of one core, throttled in 2765 of 5999 periods; game in 596/596 samples, grabber 580/596; 7022 frames received, **11.7 a second** |
| `measure load 60 --results <show's results>` (this client not watching) | ended 13:48:50 | 82.9 %; game 60/60, grabber 58/60; `live.jpg` changed |

**After:** a second show from this branch, run from this checkout (`LAB_NAME=agent-percent-lab-ap22`,
`AGENT_PERCENT_PORT=8022`, `LAB_CPUS=1`, `LAB_MEMORY=1g`, its own results folder, 127.0.0.1). It used 150 MiB of memory
and ran beside the present show. It was stopped after each run; no container or process of it is left. The commands
were run in this order, as soon as `show start` returned.

Run 2 (commit a0662c4, the code of this record), 14:18 to 14:37 UTC:

| Command | Result |
|---|---|
| `measure arrive --tries 3 --stay 5` (no film stored; tries 2 and 3 after the cut recording was deleted) | first new frame after **3.80, 2.39, 2.50 s**; after leaving each time: game 0, grabber 0, unfinished films 0, complete films 0 |
| `measure load 600 --watch` (the first whole recording falls inside) | **5.1 %** of one core, throttled in 9 of 5990 periods; game 49/596 samples, grabber 48/596; 2226 frames received, **3.7 a second** |
| `measure arrive --tries 3 --stay 5` (a film stored) | **1.56, 1.61, 1.64 s**; after leaving: game 0, grabber 0, unfinished 0, complete 1 |
| `measure load 60`, 15 s after the last viewer | **0.4 %**; game 0/60, grabber 0/60; `live.jpg` changed: **no** |
| `du -sk results/films`; frames counted | 47880 KB, 584 frames |

Run 1 (commit 25181fa, a window listing for every frame), 13:59 to 14:16 UTC: cold 2.55 and 2.53 s; 600 s at
6.1 % with 4.5 frames a second; warm 1.23, 1.25, 1.07 s; nobody watching 0.3 %, game and grabber 0/59, no change.

**Why the picture is slow** (a shorter run of the same code, 12 windows of 15 s each with `--watch`): 5.6 to 8.6 frames a
second, in recording and in replay alike. The film held 713 frames over 47.5 s but only 381 distinct pictures
(`md5sum`), with 40 gaps over 200 ms. The game renders about 8 distinct pictures a second while it shares one core
with the grabber and Xvfb on this loaded server. A replay passes on what was recorded: replaying 240 stored frames at
12 a second through the page server and `measure` off this lab gave 11.8 a second received. So frames are lost when
recording, not when replaying or serving.

**Why a cold start takes more than 2 s:** it starts the game and waits for its window, pauses 0.2 s, checks the
windows, starts the grabber, and waits for the first frame and a listing after it. Each of these starts a process on a
server with a load average of 8 to 14. The warm case, with no process started, is 1.1 to 1.6 s.

## Definition of Done and conditions

| Item | State |
|---|---|
| DoD 1: at most 25 % of one core over ten minutes, and a moving picture | Load **met** (5.1 %, before 83.0 %). Moving picture at the plan's threshold of 20 a second **not met** (3.7; before 11.7). Not claimed. |
| DoD 2: no film while nobody watches; it starts within two seconds | Nothing while nobody watches **met** (0 game and grabber samples, no picture change, 0.4 %). Two seconds **met warm, not met cold** (2.39 to 3.80 s). Not claimed. |
| DoD 3: measured on the server, with the method, seen to fail first | Met for the measurements above. The before-run is the failing run. |
| Decider 1: a cold start counts | Measured cold right after `show start` and after a discarded recording; 2.39 to 3.80 s. The item goes back to the plan stage. |
| Decider 2: frames counted where the viewer sees them, same count before | Met: distinct frames through `/picture`, in both runs. |
| Decider 3: the viewer comes and goes on the server | Met: after each of 6 departures, game 0 and grabber 0. After the cut cold recordings, unfinished films 0 and complete 0, so they were deleted. |
| Decider 4: item 3 only if measured; check before any frame is stored | Built after run 1 measured 4.5 frames a second. It did not raise the rate (run 2: 3.7). A frame reaches `films/` and `live.jpg` only from `Gate.ready`, after a clean listing that began after it; this is checked by the tests above. The reviewer should read `film.py` `play` and `Gate`. |
| Compliance: `handle_error` prints no address, with a check | Met, check above. |
| Compliance: `measure` and `show status` print counts only | Met: they print no `ss` output, no process arguments and no addresses. Errors print "the lab is not running" or are dropped. |
| Compliance: evidence holds numbers and commands only | Met in this record. |

## Decisions and open points

- **Back to the plan for two thresholds.** Options for the plan stage:
  (a) the engine renders the film off-line at full frame rate and the lab stores the frames, so that no grabber or
  real-time CPU is involved; the window rule then needs a new form, because no screen is grabbed;
  (b) a lower threshold for the moving picture on this server;
  (c) for the cold start, keep the latest picture and accept a longer start, or keep the game ready while a page is
  open. The decider's "revisit" already names a choppy replay.
- Plan item 3 stays in: it costs no more and it frees the grabber from a process per frame, but it did not lift the
  rate. If the plan stage removes the grabber, it goes too.
- The branch is stacked on AP-18, and the other checkout has changes to `serve.py`, `lab.py` and `test_show.py` under
  review. Merging will need a rebase onto them.
- Disk: one complete film took 47.9 MB; the bound of the plan holds.

## Workflow observations

- A shared scratch folder let another agent's test output overwrite the first before-measurement's file. The
  ten-minute run was repeated with a file under this ticket's own name. Agents of one session should write to their
  own subfolder.
