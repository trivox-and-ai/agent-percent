---
ticket: AP-18
stage: test
role: tester
result: pass
commit: 566c7b953288a16a68fefdd113ce5e0506fadaae
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 35995
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Pass. The two items still open (one command to start, one to print the address, a real browser at that address, one to
stop; every attempt timed by the ADR-003 rule and recorded with versions) hold. 17 cases run, 0 failed. No evidence
files were needed. The public name was kept out of this record.

## What was done

The service `agent-percent-show` was stopped. The clone's `services/runner/show` was started with the service's
environment (not printed), orders were given to the lab by files, then everything was stopped and the service was
started again (active, page answers 200). No `show think`, no model.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | `show start` with the public name set | the show starts, the line names the public address | "The show is on: https://<name>" |
| 2 | `show open` with DISPLAY and WAYLAND_DISPLAY removed | prints the address, exit 0, no xdg-open failure | exit 0, `https://<name>` |
| 3 | headless Chrome opens the printed address | the live page | title "Agent% live", page elements (count, best, bar, picture, clock, mind, goals, map, past) in the DOM |
| 4 | headless Chrome, local address | the page | title "Agent% live" |
| 5 | curl the printed address `/` and `/etc/passwd` | 200 and refusal | 200 and 404 |
| 6 | request with an unknown Host header | refused | 403 |
| 7 | listeners | only 127.0.0.1:8018 for the show | one listener on 127.0.0.1:8018 |
| 8 | E1M1 route ordered twice (two orders) | same time by the engine | 18.89 s both, "the level is finished", died false |
| 9 | versions in both answers | route, engine, game data | route_version 9811051ca4eb, dsda-doom 0.29.0+dfsg-1, freedoom 0.13.0-2 |
| 10 | packages in the container against the Dockerfile pins | equal | equal |
| 11 | a route that does not finish (a short walk) | no time, an honest reason | time null, "the level was not left", versions recorded |
| 12 | a route with a number out of range | error answer, lab goes on | "line 3 of the route cannot be read"; the next order was answered |
| 13 | order of a wrong shape (key "kind" instead of "do") | error answer, lab goes on | `KeyError: 'do'` answered, lab went on |
| 14 | `python3 -m unittest services.runner.test_show` | pass | 53 tests OK |
| 15 | `show stop` twice | harmless | "stopped" twice |
| 16 | after stop: container, listener | none | 0 containers, 0 listeners on 8018 |
| 17 | service started again | active, page answers | active, 200 |

## Decisions and open points

- Nothing failed. A note: the orders' key is `do`, and an answer of an old order file stays in `results/out/` until
  removed, which can fool a script that waits for an answer by name.
- The printed address was reached by headless Chrome and curl from this server over the public-address service; a
  viewer on another device was not tried here.

## Workflow observations

None.
