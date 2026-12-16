---
ticket: AP-22
stage: test
role: tester
result: pass
commit: 2aa27c50d0fddf8ff1759b44162995ad56efe25c
model: claude-sonnet-5-5
tokens_out: total 40291
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Run on the server with a second show (own container name and port, the public service stopped meanwhile and started again). Over ten minutes from `show start` with no film stored: lab plus page server 5.8 % of one core (limit 25 %), picture moving (23.9 distinct a second while watched). Every arrival got a new picture in 0.05 to 0.18 s. At rest nothing ran and no picture was written. One item was not run: an arrival right after a new best (see below).

## What was done

Method: `measure load 600 --from-start --watch --cycle 60,30` started just before `show start` on an empty results folder; then `measure arrive` for the arrival cases; then direct reads of the container's cpu counter and of live.jpg's time at rest. The load average of the server was 4 to 8 throughout. No model was called, `show think` was not run.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | Unit checks of the clone, `test_show.py` | all pass | 83 tests OK |
| 2 | DoD 1: ten minutes from `show start`, results folder empty (no film stored), viewer coming for 60 s and away for 30 s | at most 25 % of one core, one render counted, picture moves | lab 4.4 %, page server 1.4 %, together 5.8 %; 1 render (3.1 s processor); engine seen in 9 of 585 samples; live.jpg changed; 9211 frames, 23.9 a second while watched. Pass |
| 3 | DoD 2: arrival at once after a restart with the film kept | new picture within 2 s | 0.12 s. Pass |
| 4 | Arrival three times in a row, each after the lab had rested | within 2 s, no engine or unfinished film left | 0.16, 0.18, 0.05 s; engine 0, encoder 0, unfinished 0 after each. Pass |
| 5 | Arrival the moment the page first answers after `show forget` and `show start` (no film stored before) | within 2 s | 0.17 s; start exit 0. Pass |
| 6 | Nobody watching, 80 s | live.jpg time unchanged; no engine | time unchanged over 30 s; lab processor 0.34 s in 60 s (0.6 % of one core); engine 0 at every try. Pass |
| 7 | Damaged film (film.json removed) then `show start` | no crash; picture still moves | the lab re-rendered (story: rendered, 114 frames), start exit 0, arrival 0.13 s. Pass |
| 8 | Film kept across restart | one complete film stored, none duplicated | one folder (same id) after each restart. Pass |
| 9 | DoD 2: arrival right after a new best, while its render runs | within 2 s | NOT RUN: a new best needs the agent to think (`show think`, a model call), which was not allowed. Covered only by the builder's unit checks, which pass |
| 10 | DoD 2: no more than one render start in five minutes | at most one | not shown on the server for the same reason (one render only occurred in the whole run). Unit checks only |
| 11 | DoD 3: the run record has method and a check seen to fail | present | the build record gives method and 32 checks written first and failing, 20 of 21 mutations caught. By reading |
| 12 | Cleanup | nothing of mine left | second show stopped, container and image removed, public service active, page answers 200 |

## Decisions and open points

All items that a command could prove were run except 9 and 10, which need a new best from a thinking agent; I take the decision that this is not a failure of the ticket because the ticket's trigger (a new best) cannot occur at rest without a model call, and the builder's checks and render measurement exist. Not tried: a real browser through the public funnel.

## Workflow observations

The cold start took 36 s here, not the minutes the show's comment promises, because the first best was short. `measure arrive` started before the lab exists fails with "the lab is not running" unless the page is polled first.
