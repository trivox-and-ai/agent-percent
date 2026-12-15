---
ticket: AP-22
stage: build
role: developer
result: done
model: claude-opus-5-5
tokens_out:
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Built to plan v3 (`09-plan.md`), on top of AP-18 at 59af298. Measured on the server: over the ten minutes from the
`show start` call, with no film stored, the lab and the page server together used **20.5 % of one core** (lab
19.4 %, page server 1.1 %). The viewer, who came and went, received 23.6 distinct pictures a second. Every try reached a
new picture in **0.10 to 0.22 s**: right after a cold start, during a restart while the best was still being flown,
and right after a new best while it rendered. At rest with nobody watching, nothing ran and no picture was written.
What is not shown: a try through a real browser and the public funnel (all tries used the loopback page, with the
browser's own requests), and the five-minute bound outside unit checks.

## What was done

**Rebase.** The branch was rebased onto `agent/AP-18-prototype` at 59af298. One conflict came up, in the first build
commit (`film.py`, `show`). It was resolved by keeping AP-18's `say`, `beat.json`, `show limits` and the safe LAB
defaults, and adding AP-22's resting replay. The trees of the rebased first-build commits (c8072a1 to 2cd8bbe) fail
one AP-18 check, `test_a_film_that_fails_never_stops_the_projector`, because their projector rests when nobody watches.
The check was rewritten in ca684cd, and the branch head passes all 81 checks.

**Commits of this build:**

| Commit | What |
|---|---|
| ca684cd | `lab/film.py` rewritten: off-line render with `-viddump` behind the input guard, the projector (render thread and replay thread), and the bounds. `lab/capture.cfg` added. `lab/lab.py` has no screen any more, and a film is asked for only when `better`. `lab/Dockerfile`: `xvfb` and `x11-utils` removed, `capture.cfg` copied in. `show`: `FIRST_FILM=840`, the page started last, `give_up`, and `stop` keeps complete films. `test_show.py`: the checks below. **The screen and the guard are in this one commit** (decider condition 2 of `08-plan-decision.md`). |
| 67203bc | `measure`: `load --from-start`, the split, the page server's processor time, `--cycle`; `arrive` asks for `/` before `/picture` and `/story`, as the page does; `--now`. |
| d1b95ff | `web/live/index.html`: a replay of the best is labelled "Best attempt so far", not "Replay of the last attempt". `runner/README.md`: three lines. |
| 7a8ae69 | The nice check allows for checks that themselves run at nice 10 (the kernel's limit is 19). |

**The guard, as built** (`film.py`): the command line is the one `command(first)` builds, and any other line is refused
as `input`. That line is `nice -n 10`, the engine, `-iwad` freedoom1.wad, `-noautoload -nosound -geometry 960x720
-vidmode sw -config capture.cfg -timedemo run.lmp -skiptic N -viddump film.mkv`. The SHA-256 of freedoom1.wad, of the
engine's `dsda-doom.wad` and of the render folder's read-only copy of `capture.cfg` must equal `PINS`, or the render is
refused as `pin`. The copy is checked before and after the render. A `DISPLAY` or `WAYLAND_DISPLAY`, an X socket or an
X server process is refused as `screen`. The engine's environment is built from nothing and holds no display. After the
render, the guard checks the exit code (`exit`), that the engine's log names exactly the two pinned files (`log`),
that the frame count is between the expected count minus `FRAME_TOLERANCE = 3` and the expected count rounded up
(`frames`), and that every frame is 960x720 (`size`). A refusal deletes the render folder and its log. The story then
says `the film is refused (<code>)`, and that film is not tried again.

**Pins, read from the built image** with `sha256sum` (`docker run --rm --network none` on the image built from this
branch's Dockerfile):

- freedoom1.wad `eacb07ab47aabb14a225d7084acfea1be6fb6a11172b20f0a1a10e4ef9cbf76d`
- `/usr/share/dsda-doom/dsda-doom.wad` `22d3e290841567a8dec3426a7c1691b2ad10ec8efbf6811d8fc1beaf1457ace8`
- capture.cfg `7405daf5a55bc5d8cd68a361bc38058d1e83308739e5e69c69c6dce5caaae2ad`; the same value in the repository,
  checked by `test_the_pins_are_the_projects_capture_config_and_full_hashes`
- engine version, recorded in each `film.json`: `dsda-doom 0.29.0+dfsg-1 freedoom 0.13.0-2`

**Constants with checks:** `NICE = 10`, one render thread with a newer best cutting the running render, `RENDER_EVERY =
300` kept in `films/started`, `KEEP = 2` (`tidy` deletes every folder but the one shown before a render and raises if
any is left), `FRAME_TOLERANCE = 3`, `FIRST_FILM = 840`.

**The systemd timeout (decider condition 2 of `11-plan-decision.md`).** `show start` is run on the server by the user
unit `agent-percent-show` (`~/.config/systemd/user/agent-percent-show.service`; `Type=oneshot`,
`TimeoutStartSec=900`). The unit file is not in the repository, so the claim is recorded in a comment in `show`, and
`test_the_deadline_is_below_the_timeout_of_the_unit_that_runs_start` checks that 840 + 30 ≤ 900 from that comment. A
change to the unit itself would not be seen by the check.

## Evidence

### Checks seen to fail first

32 new checks were written before the code. They ran on the tree before the change (60ecd80 with only the new
`test_show.py`): 32 of 81 failed (6 failures, 26 errors, because the functions did not exist or the old `show`
behaved otherwise). At 7a8ae69, `python3 services/runner/test_show.py`: `Ran 81 tests ... OK`.

The constants and the guard were then mutated one at a time in a copy of the tree, each run against its own check.
20 of 21 mutations were caught:

| Mutation | Check result |
|---|---|
| `NICE = 0`; `FRAME_TOLERANCE = 6`; tolerance doubled in `expected`; command check removed; pin check removed; log check removed; config left writable (`0o644`); size check removed; exit check removed | each FAILED |
| `RENDER_EVERY = 0`; the wait for the five minutes removed; `tidy` deletes nothing; `KEEP = 3`; non-best attempts filmed; replay while nobody watches; a refused film tried again | each FAILED |
| `show`: deadline removed; `stop` keeps unfinished folders; the page not started when the film completes; a `stopped` event ignored | each FAILED |
| `show`: the page not started before the agent when a film is stored | **survived**. With the mutation, the waiting loop starts the page in its first round, milliseconds after the agent. The behaviour is the same to within a loop round, so the mutation is equivalent, and the check cannot tell the two apart with a stand-in agent. |

### The guard with the real engine (in the lab image, a throwaway container: `--network none --cap-drop ALL --read-only --cpus 1 --memory 1g`, nice 10, removed afterwards)

A 10 s walking demo on E1M2:

```
whole render: stored, 311 frames (allowed 309 to 312), engine processor 6.5 s, wall 12.6 s
hook: -file freedoom2.wad added: refused (input), wall 0.0 s      after: folders under films 0, live.jpg untouched True
hook: footer naming freedoom2.wad: stored, 311 frames (allowed 309 to 312), engine processor 7.0 s, wall 18.1 s
engine alone with the footer: exit 0, adding lines 2: ['freedoom1.wad', 'dsda-doom.wad']
engine with ['-auto'] and the footer: exit 255, adding lines 0: []
```

- **Demo footer (condition 4 of `08-plan-decision.md`).** A PrBoom+ extended-demo footer (a PWAD after the demo's end
  with `PORTNAME`, `CMDLINE` and `PARAMS` naming freedoom2.wad) was written and tried with dsda-doom 0.29.0. The engine
  does not load the file. Its log names only the two pinned files, both through the guard and straight to the engine.
  The engine reads a footer only with `-auto`, which then failed with exit 255, and `-auto` is not on the fixed command
  line (`input`). So the footer render is stored, not refused: nothing foreign reached the engine. A footer that did
  load a file would be refused by the log check, as `test_a_demo_footer_that_names_a_file_is_refused` shows with a
  stand-in engine.
- Frame count against the engine's rule: 311 of 312 here, and 1150 of 1152 for the 61.0 s best below (551 for the
  shorter new best). The tolerance of 3 holds, and 4 short is refused (check above).

### On the server, with the public service stopped (17:15 to 17:44 UTC)

The show ran from this worktree as `LAB_NAME=agent-percent-lab-ap22 AGENT_PERCENT_PORT=8022`, with the default limits
(one processor, 1 GiB). The server's load average was 9.2 at the start and 1.8 to 3.7 later. The session scripts are
in the session's scratch folder, not in the repository. Each step is written below as commands.

**Item 1: the ten minutes from the call, no film stored.** `results/films` had 0 entries. In one script,
`nice -n 10 ./measure load 600 --from-start --watch --cycle 60,30 ...` was started in the background and `./show start`
right after it.

```
show start exit 0 after 158.2 s
window 600.0 s from the call, before the lab existed
lab processor 116.2 s, 19.4 % of one core; throttled in 102 of 5699 periods
page server processor 6.6 s, 1.1 % of one core
lab and page server together 20.5 % of one core
split: start and fly 79.6 s, render 23.6 s (1 render(s)), replay and rest after the first film 13.0 s, page server 6.6 s
engine running in 121 of 595 samples; encoder running in 31 of 595 samples
live.jpg changed: yes
watched 299 s of 600 s; frames received 7050, 23.6 a second while watched
```

The window's ends (decider condition 3): it begins when `measure` is called, milliseconds before `show start`. It ends
600 s later. The lab's container is new and is counted from its creation, which comes after the call. The page server
is counted from its own start. The split is taken at the moment the first film was complete: before it, the fly and the
render (the render's figure is the engine's own processor time, told by the lab); after it, replay and rest. Not
counted: the short-lived host processes of `show start` itself and `agent.py --ideas 0`, as the decider defined the
figure. The film: 1150 frames, 1150 expected minus at most 3.

**Item 2: arrivals.** Each try asks for `/` and then `/picture` and `/story`, as the page does. It is timed from the
request for `/` to the first picture that differs from the one before.

| Case | How | Result |
|---|---|---|
| Right after `show start` with no film stored (decider condition 1) | `show stop`, `rm -rf results/films` ("films at the call: 0 entries"), `show start` (exit 0 after 124.1 s), then at once `measure arrive --tries 3 --now` | try 1 **0.12 s**; tries 2 and 3, after rest, 0.19 and 0.11 s; 118 to 120 distinct pictures in 5 s |
| Restart with films kept, while the best is still flown | `show stop` (1 complete film), `show start` in the background; the page answered 3.3 s after the call while `show start` still ran (it ended at 98.5 s, after the fly); `measure arrive --tries 1 --now` at once (engine 1 running in the lab) | **0.13 s**, 115 distinct in 5 s |
| Right after a new best | an order written straight to the lab's inbox with a changed second order and no `against` (so the lab takes it as the best); the try as soon as the story had its attempt | **0.12 s**, with the engine rendering the new film (engine 1); the previous film played meanwhile. The render was told 16 s after the attempt: 551 frames, 12.4 s of processor |
| Two more orders whose film was the same as the stored one (the attempt stopped at the same order) | as above | 0.10 and 0.22 s; **no render**: the film was found stored by its name |

**Item 2: at rest.** After the last render, nobody watched for 60 s: `measure load 60` gave lab 0.6 % of one core, page
server 0.0 %, engine 0 of 60 samples, encoder 0 of 60, `live.jpg changed: no`. After each try had left: engine 0,
encoder 0, unfinished films 0 (and engine 1 only while a fly ran). Films are made once per new best. Over the session
there were three `rendered` events, one for each film that had not been stored before (the first start, the start after
`films` was emptied, the new best). There were none at the restart or for the two attempts whose film was already
stored. Two film folders were left at the end.

**Restored afterwards:** my show was stopped, `systemctl --user start agent-percent-show`, `is-active` gave `active`,
`curl` on the loopback page gave `200`, my image tag was removed, and no container or process of mine was left.

## Definition of Done, item by item (not ticked here)

1. **At most 25 % of one core over ten minutes from `show start` with no film stored, one render counted, the picture
   moving.** Measured 20.5 % (lab and page server), with the fly, the render, the replay and the page server split
   above, and 23.6 distinct pictures a second received while watched. *Proven on the server, once, at a load average of
   2 to 9.* The margin is 4.5 points.
2. **At rest nothing rendered, replayed or written; a film only off-line, once per new best, never twice, at most one
   start in five minutes, kept across restarts; two seconds on every arrival.** Rest: engine 0, picture unchanged, 0.6
   %. Once per best, never twice, kept across a restart: shown by the three renders above. Every try was 0.10 to
   0.22 s, including the three cases the DoD names. *Proven on the server, except:* the five-minute bound was not met
   live (no two new bests came within five minutes) and is proven only by unit checks and a mutation. The tries used
   the loopback page with the browser's requests, not a real browser through the public funnel. The funnel and the
   browser's own drawing are not in the figure.
3. **Measured on the server, in the record with the method; the check seen to fail first.** Methods and figures above.
   The new checks failed on the code before the change, and 20 of 21 mutations failed them. The before-figures of the
   first build (83.0 % at rest) stand as the failing run of item 1.

## Conditions answered

- Decider `11-plan-decision.md`: 1, cold, restart-during-fly and new-best tries above; 2, the unit and its timeout
  named, and the missed-deadline check (`test_a_missed_deadline_leaves_no_page_no_lab_and_no_unfinished_render`: exit
  1, `the first film is not made (deadline)`, no lab, no page, no `.part` folder); 3, the window's ends and the split;
  4, compliance records 07 and 10 came before this build; 5, `FRAME_TOLERANCE = 3`, calibrated at 1 and 2 frames short,
  4 short refused.
- Decider `08-plan-decision.md`: 2, the screen and the guard in ca684cd, with no remainder
  (`grep -rn "xvfb\|Xvfb\|x11-utils\|xwininfo\|x11grab\|DISPLAY\|start_screen\|Gate"` under `services/` finds only
  the guard's refusal of a display and the checks; `test_the_lab_has_no_screen` keeps it so); 3, the hook is two
  function arguments (`added`, `footer`) that only add an input. No environment variable or option reads them, and the
  lab calls `render` without them (`test_the_hook_is_given_by_nothing_in_the_lab`). The `-file` hook is refused; 4,
  the footer, above; 5, the page server's cost, 1.1 %; its 20 ms look is unchanged, so there is no before and after;
  6, the viewer counted frames through `/picture`, came and went (60 s on, 30 s off), and process samples are given.
- Compliance `07-compliance-plan.md`: 1 and 2 as above (pins read from the image; config read-only, checked by the
  stand-in engine; a changed byte of each file refused); 3, unfinished folders and the log are deleted by `stop`, at
  `show start` (which calls `stop`), on a refused or failed render and in `give_up`. Reasons are short codes; 4,
  `measure` and `show` print states, counts and short codes. `Server.handle_error` is unchanged and its check passes;
  5, the constants above. Compliance `10-compliance-plan.md`: `started` holds one time. `film.json` holds the three
  hashes and the engine version, the story facts that the page already gets (level, first step, order id, the path in
  map units, length) and the frame count.

## Decisions and open points

- The film's frame-count rule and `FRAME_TOLERANCE = 3` are from three renders (1, 2 and 1 frames short). A longer
  attempt might lose more. Nothing suggests it, and the refusal would show it as `frames` in the story.
- The test of the systemd timeout reads the comment in `show`, not the unit, which lives outside the repository.
  Whoever changes the unit must change the comment.
- The new-best tries used orders written straight into the lab's inbox (an order with no `against` is a best for the
  lab), not a thinking agent. No model was called. The agent's `best.json` was not changed.
- The first rebased commits do not pass AP-18's projector check on their own (see "What was done"). Only the branch
  head is claimed.
- Nothing for `admin/requests/`.

## Workflow observations

- Two of the new-best orders produced the same film as the stored one, because the attempt stopped before the changed
  order. The film's name caught it (no render), which is right, but it cost two rounds. A new-best probe should change
  an early order.
- Running the checks at nice 10, as the server's rule asks, broke a check that read the nice value. It was fixed in
  7a8ae69.

## Merge of AP-41

`main` at dea1a12 (AP-41: the public show runs only from the show's own checkout) was merged into this branch in
ed218f4, resolved as `runs/AP-41/04-build.md` asks:

- `services/web/live/serve.py`: AP-41's strict `page_port`.
- `services/runner/show`: the guard is kept for `start`, `think`, `stop` and `forget`. AP-22's `FIRST_FILM`, the film
  wait, `give_up` and the `stop` that keeps complete films are also kept. In `stop`, the guard's `lab` block takes the
  place of the bare `docker rm`. The help reads the header up to `set` (`sed -n '2,/^set /...'`).
- `services/runner/test_show.py`: both classes are kept. AP-22's input-guard class is renamed `InputGuard`, because
  AP-41's `Guard` has the same name and would have hidden it. AP-22's `Start` tests copy `guard` beside `show` and run
  as a test show (`LAB_NAME=agent-percent-lab-test`, `AGENT_PERCENT_PORT=8099`).
- Board: AP-22 stays only in `board/in-review/`, and the rest of `main`'s board is kept.

All suites ran with `nice -n 10` at ed218f4:

    python3 services/runner/test_show.py                                        Ran 100 tests ... OK
    python3 -m unittest discover -s tools/tests -p test_board.py                Ran 27 tests ... OK
    python3 -m unittest discover -s tools/tests -p test_check_private.py        Ran 31 tests ... OK
    python3 -m unittest discover -s tools/tests -p test_show_checkout_hook.py   Ran 10 tests ... OK
    python3 -m unittest discover -s tools/tests -p test_usage_guard.py          Ran 16 tests ... OK
    python3 infra/prod-server/test_show_checkout.py                             Ran 19 tests ... OK
    python3 tools/board.py --self-test; python3 tools/board.py validate         OK; board is valid: 42 tickets
    python3 tools/check_private.py --self-test; ... files                       OK; no refusal

The 100 checks include AP-41's strict `Guard` checks, which run against this resolution. From this development worktree,
with no test settings, both `services/runner/guard start` and `services/runner/show start` give `refused: this is a
development checkout ...` with exit 2, and `show think 1` is refused the same way. Nothing was started, and the live
service was not touched.
