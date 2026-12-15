---
ticket: AP-18
stage: test
role: tester
result: pass
commit: 59af298f35a30dc19c74acdc6d35424802258905
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 40388
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Pass for the two open items (start, open and stop; the time by the ADR-003 rule). 15 cases run, 0 failed.
A real browser (Chrome, headless) was used for `show open` this time.

## What was done

The service `agent-percent-show` was stopped. The clone's `services/runner/show` was started, orders were given to the
lab by files, then everything was stopped and the service started again (active, page answers 200). No `show think`, no model.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | `show start` | lab container and page up | 16.9 s, "The show is on" |
| 2 | `show status` | page and lab running, load shown | page running, agent not running (no ideas asked), lab 74 % processor, 97 MiB |
| 3 | listening ports | only 127.0.0.1:8018 | one listener |
| 4 | `/`, `/level`, `/story`, `/picture` | 200 | 200 each |
| 5 | `/etc/passwd`, `/../../etc/passwd`, `/results/`, `/show`, `/level.json` | refused | 404 each |
| 6 | unknown Host header | refused | 403 |
| 7 | POST | refused | 501 |
| 8 | `show open` with BROWSER set to headless Chrome | a real browser gets the page | Chrome printed the page's HTML (title "Agent% live"), exit 0 |
| 9 | `show open` with no browser method | clear failure | xdg-open "no method available", exit 3 (a person's desktop is not here) |
| 10 | E1M1 route ordered (order 101) | time by the engine | 18.89 s, "the level is finished", died false |
| 11 | same route again (102) | same time | 18.89 s, same route version 9811051ca4eb |
| 12 | versions recorded | route, engine, game data | route_version, dsda-doom 0.29.0+dfsg-1, freedoom 0.13.0-2; also in story.jsonl (3 lines) |
| 13 | installed packages against the Dockerfile pins | equal | dsda-doom and freedoom equal to the pins |
| 14 | order file that is not JSON | error answer, lab goes on | JSONDecodeError answer; lab still running |
| 15 | `show stop` twice | harmless; container, port and input files gone | "stopped" twice; no container, no listener, `results/in` empty |

## Decisions and open points

- Notes: an order whose file name is not a number is silently ignored by the lab (I lost two orders to it first); the
  documented form is `<n>.json`.
- Not run: the unrun item "time called a hand-stopped clock" cannot be made; the time is read only from the engine's file.
- The 18.89 s is against a bar of 7.83 s for E1M1; the item asks only for a time by the rule.

## Workflow observations

A curl to the picture address streams forever and hangs a tester's script; use a time limit.
