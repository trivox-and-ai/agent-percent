---
ticket: AP-22
stage: test
role: tester
result: pass
commit: ea832e2ba0257d1fc1b177b991a2e3809e31d0a5
model: claude-sonnet-5-5
tokens_out: total 55548
started: 2026-12-15
ended: 2026-12-16
---

## Summary

Every item holds on the shared server. Ten minutes from `show start` with no film stored: 2.5% of one core (limit 25%); a viewer sees a moving picture within 0.06 to 0.24 s in every arrival case tried.
Guard and port cases added since the last pass (AP-41) all refused as they should. 30 cases listed, 29 run, 0 failed. Note: the page is not served until the first film exists (during that wait the port is closed).

## What was done

A test show beside the public one (own container name and port, nice 10, one engine at a time, no model, no `show think`). Measured with `measure`, cross-checked with the lab's process list, the results folder and the story. The guard and the page's port reading were driven with odd spellings; `show stop` and `show forget` were driven against a stand-in `docker` that only logs its calls, so the public lab was never at risk. Container, image and results removed at the end; nothing of mine runs.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | DoD 1: `measure load 600 --from-start` called just before `show start`, no film stored | at most 25% of one core, one render counted | lab 14.6 s in 600 s = 2.4%; page server 0.0%; together 2.5%. Split: start and fly 9.0 s, render 3.2 s (1 render), replay and rest 2.4 s. Pass |
| 2 | DoD 2, nobody watching, after those ten minutes | no engine, no encoder, no picture file, no replay | engine in 13 of 576 samples, encoder 6 of 576 (all inside the start); `live.jpg` never changed and was absent; no `watched` file; only the lab's python in the container. Pass |
| 3 | The measure can fail: `measure load 60 --watch` | shows a changing picture and a frame count | live.jpg changed: yes, 23.4 frames a second, 4.2% of a core. So "changed: no" in row 1 is a real reading. Pass |
| 4 | Arrival with the film made by the start, 3 tries | picture moves in 2 s | 0.10, 0.23, 0.24 s; 137 to 141 distinct frames in 6 s; afterwards engine 0, encoder 0, unfinished films 0. Pass |
| 5 | Arrival right after `show start` with no film stored (after `show forget`) | moves in 2 s | `show start` returned after 25 s with the film made; arrival at once: 0.08 s, 139 frames. The port opened 25 s in, shortly before start returned (about the same moment). Pass, note A |
| 6 | Arrival after a restart with the film kept (stop, damage, start) | page up, moves in 2 s, no second render | start took 21 s; arrivals 0.12 and 0.06 s, 140 and 142 frames. Pass |
| 7 | Arrival right after a new best (order file with a different route, viewer opens at once) | moves in 2 s, new film made once | 0.14 s, 342 distinct frames in 15 s while the engine rendered; one new film folder, `rendered` told once. Pass |
| 8 | A new order with a different route text but the same flown path | no second render for the same best | no new folder, no render event. Pass |
| 9 | Two new bests close together (orders 52, 53 given 90 s after the render of 51) | second render no sooner than 300 s after the last start | one render for the two, started at `started` + 300.04 s; one folder added, oldest evicted (two kept). Pass |
| 10 | Damaged store: garbage `film.json`, a folder with one stray frame and no `complete`; restart | start succeeds, damaged folders gone, picture moves | start ok in 21 s, both removed, kept film replayed. Pass |
| 11 | `show start` twice in a row | one lab, one page | return 0 both times, one test container, one listener on the port. Pass |
| 12 | `show forget` then start (empty store) | start waits for first film | as row 5. Pass |
| 13 | Guard `show check` in this development clone, no settings | refused (exit 2) | refused: development checkout. Pass |
| 14 | Port 8018 with a test lab name | refused | refused ("needs both"). Pass |
| 15 | Test port with the default lab name | refused | refused. Pass |
| 16 | Test port and test name | allowed (exit 0) | allowed. Pass |
| 17 | Port set empty with a test name; LAB_NAME set empty with a test port | empty counts as not set, so refused | both refused. Pass |
| 18 | Port spellings: 08097, " 8097", 8_097, +8097, 65536, 0, 8097x, -1, 0x1F, Arabic-Indic digits, 20 nines, trailing newline | each refused | all 12 refused. Pass |
| 19 | Lab names: "agent-percent-lab-", "-" then dash, upper case, underscore, dot, space, leading slash, "agent-percent-labx", suffix of capital X | each refused | all 9 refused; agent-percent-lab-1 allowed. Pass |
| 20 | Lab name of 63 and of 64 characters | 63 allowed, 64 refused | as expected. Pass |
| 21 | `show start` and `show think` in this clone with no settings | refused before anything starts | both exit 2, no docker call. Pass |
| 22 | `show stop` and `show forget` with no settings (stand-in docker) | the public lab is not removed | message "left running", no `rm` call, exit 0. Pass |
| 23 | `show stop` with the public name and a test port | lab left | left, no `rm`. Pass |
| 24 | `show stop` with a test name and the public port | removes only the test lab | `rm` of the test name only. Pass |
| 25 | `show stop` with test name and test port | removes the test lab | `rm --force` of the test name. Pass |
| 26 | `show stop` with name "/agent-percent-lab" (a spelling Docker would read as the public lab) | not removed | message "left running", no `rm`. Pass |
| 27 | Page server (`serve.py`) with AGENT_PERCENT_PORT of 08018, " 8018", 8_018, fullwidth digits, 65536, 0, -1 | each stops with the plain-port message, no bind | all 7 stopped with the message. Pass |
| 28 | Page server with the port empty or 8018 | binds 8018 (public port) | address already in use (the public page is running), nothing disturbed. Pass |
| 29 | Settings that point git elsewhere (variables whose names start with GIT_) | dropped by the guard | not run: the session's hook forbids commands that name such variables. By reading: `guard` unsets every GIT_ variable and sets the global and system config to nothing. Not proven by a command |
| 30 | Cleanup | no container, image, listener, process of mine; public lab untouched | container and image removed, port closed, `agent-percent-lab` still running, disk free unchanged at 4.8 GB. Pass |

Method for DoD 1 and 2: `measure` reads the lab container's control-group processor time from its creation (`--from-start` is called just before `show start`), and samples the process list and the picture file; no order was given during the ten minutes and no model was called. Method for arrival: `measure arrive` opens the page as a browser does and times the first new picture. DoD item 3 is met by this record; the check was seen to fail in row 3 (watched, the same measure reports a changing picture and 4.2%) and in rows 13 to 26 (refusals).

## Decisions and open points

- A (rows 5 and 12): the page is not served until the first film is stored, so "a viewer arrives right after `show start` with no film" is met because `show start` returns only once the film exists. A viewer who opens the port during that wait of about 25 s gets no answer. As in the last pass, accepted as meeting the item; the decider may read it otherwise.
- B: a best that is evicted from the two kept folders and later returns is rendered again.
- The new-best cases were driven with hand-written order files, since the agent's thinking was not to be run.
- The GIT_ variable case (29) could not be run here; it is the only case not run, and it is a guard hardening, not a Definition-of-Done item.

## Workflow observations

The shared computer's load average was about 5 to 7 throughout. A hook that blocks any command naming a git-settings variable stops a tester from checking the guard's own defence against them.
