---
ticket: AP-18
stage: test
role: tester
result: pass
commit: 3b721e20d1013c88b18f3d9dab2f1328e28e255e
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 28378
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Pass. The one item not run in 31-test (one command starts the show, one stops everything) was run here with the
show service stopped for the run and started again after. 11 cases run, 0 failed. Everything else was proven in
31-test (34 cases, 0 failed) on code that has not changed since.

## What was done

Stopped the user service, ran the clone's own `services/runner/show` start, status, stop commands against the real
lab container and page, checked the page with curl and headless Chrome, then started the service again.
No `show think`, no model. The public name of the page was printed to the terminal and is not written here.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | `show status` with nothing running | all three parts not running | page, agent, lab: not running |
| 2 | `show start` | lab container, page, "The show is on: <address>" | done in 13 s; address is the https public name |
| 3 | `show status` after start | page running, lab running with load | page running; lab 83 % processor, 90 MiB of 1 GiB; agent idle |
| 4 | listener | local address only | 127.0.0.1:8018 only |
| 5 | `/`, `/level`, `/story`, `/picture` | 200 | 200 each |
| 6 | Host header of an unknown name | refused | 403 |
| 7 | headless Chrome on the page | the live page | title "Agent% live"; best, clock, map, mind present in the DOM |
| 8 | `show start` run a second time | no second container, no error | one container, address printed again |
| 9 | `show stop` twice | stops everything, second is harmless | "stopped" both times; status all not running, no container, port closed, page refuses |
| 10 | `show start` then `show stop` again after a stop | works again | started, stopped |
| 11 | service restarted afterwards | active, page answers, one lab container | active, page 200, one container |

## Decisions and open points

- The start/stop item holds. The other items are as proven in 31-test; the runner code is unchanged since.
- Leftover in the clone's `results/in` is the clone's own; nothing of mine is running.

## Workflow observations

Starting the service by the foreman's host while another ticket's lab is up blocks this test; it needs the show free.
