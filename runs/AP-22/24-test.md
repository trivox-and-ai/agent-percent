---
ticket: AP-22
stage: test
role: tester
result: pass
commit: 66f66954fbd6f3fc32ca4cea34c97c24a0700543
model: claude-sonnet-5-5
tokens_out: total 41688
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Ten minutes from `show start` with no film stored: 2.4% of one core (limit 25%); a viewer sees a moving picture within 0.03 to 0.23 s in every arrival case tried. 12 cases run, 0 failed.
Not run: the guard cases of the earlier passes (unchanged files outside this commit's scope) and the start deadline (840 s) path; no cheap way to force it.

## What was done

A test show (LAB_NAME ending -t6, own port, nice 10, no model, no `show think`) from this clone. `measure` for the load and the arrivals; orders written by hand as files for new bests. The public lab was not touched. Container, image and results removed at the end.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | DoD 1: `measure load 600 --from-start` called just before `show start`, no film stored | at most 25% of one core with one render counted | lab 14.1 s in 600 s = 2.3%; page 0.0%; together 2.4%; 1 render (3.1 s). Pass |
| 2 | DoD 2: nobody watching during and after those ten minutes | no engine or encoder outside start and the one render, no picture written | engine 12 of 578 samples, encoder 6 of 578 (inside the start); `live.jpg changed: no`. Pass |
| 3 | The measure can fail: `measure load 30 --watch` | a changing picture is reported | changed: yes, 22.8 frames a second, 3.8% of a core. Pass |
| 4 | Idle after a viewer left: stat of `live.jpg` and `watched` 50 s apart; processes in the lab | files not touched, no engine | mtimes identical; only the lab's own process. Pass |
| 5 | Three arrivals with the start's film | picture moves in 2 s, nothing left behind | 0.23, 0.15, 0.20 s; about 110 distinct frames in 5 s; engine 0, encoder 0, unfinished 0 after. Pass |
| 6 | Restart with the film kept (`show start` again), arrival at once | page up, moves in 2 s | start 29 s; arrival 0.03 s. Pass |
| 7 | `show start` twice in a row | one test lab, one listener | rc 0, one test container, one listener on the port. Pass |
| 8 | New best (hand-written order 50, longer route), viewer opens at once | moves in 2 s, one new film | 0.14 s, 109 distinct frames; a second film folder, one more `rendered` event. Pass |
| 9 | Same flown path ordered again (51) | no second render | no new folder, `rendered` count unchanged. Pass |
| 10 | Damaged store: garbage `film.json`, folder with a stray frame and no `complete`; stop, start | start succeeds, damaged ones gone, picture moves | stray folder removed, the garbled film dropped and the intact one kept; arrival 0.04 s. Pass |
| 11 | `show forget` then `show start` (no film), arrival at once | start waits for the film, then the picture moves in 2 s | start returned after 31 s with a film; arrival 0.05 s. Pass |
| 12 | Cleanup | nothing of mine left | test container, image and results removed, port 8097 closed, public lab still running, disk free 4.7 GB. Pass |

Method: `measure` reads the lab container's control-group processor time from its creation and samples the process list and the picture file; no order was given during the ten minutes. `measure arrive` opens the page as a browser does and times the first new picture.

## Decisions and open points

- The page is not served until the first film exists (about 30 s here), so an arrival "right after `show start`" is met because start returns only then; as in earlier passes.
- The 840 s start deadline and the lab-gone exit were not run (a case that could not be run is not a pass, but it is not a Definition-of-Done item).

## Workflow observations

The shared computer's load average was about 5 throughout; the measured figures held anyway.
