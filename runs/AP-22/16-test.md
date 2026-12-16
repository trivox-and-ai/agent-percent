---
ticket: AP-22
stage: test
role: tester
result: pass
commit: 2aa27c50d0fddf8ff1759b44162995ad56efe25c
model: claude-sonnet-5-5
tokens_out: total 54041
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Every item holds on the shared server. Ten minutes from `show start` with no film stored: 2.5% of one core (limit 25%); a viewer sees a moving picture within 0.13 to 0.27 s in every arrival case tried.
12 cases run, 0 failed. Notes: the page is not served until the first film exists; a best that is evicted and comes back is rendered again.

## What was done

A second show beside the public one (own container name and port, nice 10, one engine at a time). Measured with `measure` and cross-checked by listing the lab's processes and files. Image and container removed at the end; nothing left running.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | DoD 1: `measure load 600 --from-start` called just before `show start`, no film stored, host load average about 7 | at most 25% of one core, the render counted | lab 14.7 s of processor in 600 s = 2.5%; split: start and fly 9.3 s, render 3.1 s (1 render), replay and rest 2.3 s; page server 0.0%. Pass |
| 2 | DoD 2, nobody watching: lab processes and results folder after the ten minutes | no engine, no encoder, no picture file | only the lab's python and shells; no `live.jpg` or `watched` file; engine running in 13 of 576 samples (all during the start); `live.jpg` unchanged. Pass |
| 3 | Arrival with the film made by the start, 3 tries (`measure arrive`) | picture moves in 2 s | first new picture after 0.21, 0.13, 0.17 s; 134 to 142 distinct frames in 6 s; after leaving engine 0, encoder 0, unfinished films 0. Pass |
| 4 | Arrival right after a restart with the film kept (stop, start, poll the page at once) | page up and moving in 2 s | page answered 5 s after the call; first picture after 0.27 s; no second render for the same best (one folder). Pass |
| 5 | Arrival right after a new best (order file with a new route, viewer opens at once) | moves in 2 s; new film made once | first picture after 0.23 s, 445 distinct frames in 20 s; new film folder complete and `rendered` told once. Pass |
| 6 | Arrival right after `show start` with no film stored | moves in 2 s | `show start` returns only once a film exists and the page is served then (about 47 s here); in that window the port is closed, so a viewer then gets no answer rather than a late picture. After it: 0.13 to 0.27 s. Pass with note A |
| 7 | New bests close together (53, then 54 at once) | second render starts no sooner than 300 s after the first | render of 54 started at exactly the first start plus 300 s (`films/started`). Pass |
| 8 | A best equal to one stored (order 52 repeats route of 50) | no second render | none made. Pass |
| 9 | Damaged store: garbage `film.json`, an empty first frame, an unfinished folder; restart | start succeeds, picture moves, unfinished folder removed | start took 27 s, folder without `complete` removed, garbage-json film folder gone, kept film replayed 138 distinct frames in 6 s. Pass |
| 10 | `show start` run twice in a row | one lab, one page | return code 0, one container, page running. Pass |
| 11 | Start with the lab killed after the level is written, after `show forget` | start fails and leaves nothing | "the first film is not made (lab)", return code 1, no container run, port closed, no page. Pass |
| 12 | Guard functions of `film.py` run directly: DISPLAY set, WAYLAND_DISPLAY set, X socket file, extra `-file` option, a different first step, missing pinned files | each refused with a short code | `screen` ×4, `input` ×2, `pin` ×2; the right command line accepted. Also page: wrong Host gave 403, bad `after` gave 400. Pass |

Method for DoD 1 and 2: `measure` reads the container's control-group processor time from creation, and samples the process list and the picture file; no orders were given, no model called. Item 3 of the DoD (written with the method): this record. The check was seen to fail earlier in the build's own failing-first record (not re-run here); here the cases of rows 11 and 12 were seen to refuse.

## Decisions and open points

- A (row 6): the page is down until the first film is stored, so "a viewer arrives right after `show start` with no film" is met by `show start` holding back until the film exists, not by a picture within 2 s of an open port. The README says so. If a caller opens the port during that wait, nothing answers. Accepted as meeting the item; the decider may read it otherwise.
- B: a best that was evicted from the two kept folders and later comes back is rendered again (it was a new best at that time). Not a breach of "once for each new best".
- The "new best arrives while a viewer is present" case was driven with a hand-written order file, since the agent's thinking was not to be run.
- `show start` prints the public address; it is not copied here.

## Workflow observations

The load average on the shared computer was about 7 during the ten minutes, so the 2.5% is not helped by an idle machine.
