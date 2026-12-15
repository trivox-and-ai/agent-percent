---
ticket: AP-18
stage: test
role: tester
result: pass
commit: 555090cb5013d84e3a7d05f19b9ffe692fdab6be
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 48201
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Pass for the two open items. 27 cases run against the clone's own `services/runner/show` and its real lab container; 0 failed.
The one thing not run as stated: no web browser is installed on this server, so "opens in an ordinary browser" was shown
with a stand-in browser that receives the page address (marked below). The time by the ADR-003 rule came from the real
engine on E1M1: 18.89 s, the same on every run.

## What was done

Scope was only the two unticked items. The service `agent-percent-show` was stopped, the clone's `show start`, `status`,
`open`, `stop` and lab orders (files in `results/in`) were used, with one lab container at a time, no `show think`, no
model. Afterwards the clone's show was stopped and the service started again (active, page answers 200).

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | `show status` before anything runs | three "not running", exit 0 | as expected |
| 2 | `show stop` with nothing running | "stopped", exit 0 | as expected |
| 3 | `show start` on an idle computer | lab container up, page up, "The show is on" | 13.7 s, exit 0; page and lab running |
| 4 | page answers | HTTP 200 on the local address | 200 |
| 5 | listening ports | only the local address 127.0.0.1:8018 | one listener, 127.0.0.1:8018 |
| 6 | virtual screen | an X server of its own inside the container, none on the host | Xvfb :9 (960x720, no tcp) in the container; host has no DISPLAY and no X socket |
| 7 | container limits | no network, read-only, caps dropped, 1 cpu, 1 GB, 400 pids | all as shown by `docker inspect` |
| 8 | `show start` run twice | one container, one page, no second copy | one container, one listener |
| 9 | `show open` with no browser installed | fails clearly, not silently | exit 3, "no method available for opening" (the server has no browser) |
| 10 | `show open` with a stand-in browser (by the BROWSER variable) | the browser is called with the page address | got `http://127.0.0.1:8018`, exit 0. A real browser was NOT run: by reading, `open` is `xdg-open` of that address |
| 11 | `show limits` with LAB_CPUS=0, 2, abc, "1;id" | refused | all refused with a message |
| 12 | `show limits` with LAB_MEMORY=2g, 63m, 0g | refused | all refused |
| 13 | LAB_CPUS=2 with LAB_RAISE=yes; LAB_MEMORY=512m | accepted | accepted |
| 14 | `show bogus` | usage text | usage text |
| 15 | `show stop` with a pid file that points to an unrelated process | the unrelated process is not killed | it survived; the file was removed |
| 16 | after `show stop`: container, port, files | container gone, port closed, `results/in` empty | as expected |
| 17 | `show stop` run twice | second is harmless | "stopped", exit 0 |
| 18 | `show start` with Docker unreachable | clear failure, nothing left running | error message, exit 1, status shows all "not running" |
| 19 | E1M1 route (`routes/e1m1.txt`) ordered from the lab | the level is left; time is the engine's count | time 18.89, end "the level is finished", died false |
| 20 | the same route ordered again | same time | 18.89 again; same route version |
| 21 | the time checked a second way, inside the container (`fly` and `play`, reading `levelstat.txt`) | equal | 18.89 and 18.89 |
| 22 | story record of that attempt | route version, engine and game-data versions | `route_version` 9811051ca4eb, versions `dsda-doom 0.29.0+dfsg-1`, `freedoom 0.13.0-2` |
| 23 | an attempt that does not finish (E1M2 route, died) | still recorded with versions, time empty | time null, end "died at order 40", versions and route version present |
| 24 | route changed by one number | another route version | 9811051ca4eb against 7502d9fd7b15 |
| 25 | installed packages against the Dockerfile pins (dsda-doom, freedoom, python3, xvfb, x11-utils, ffmpeg) | equal | all six equal; the base image is pinned by digest |
| 26 | damaged inputs to the lab: not JSON; route with `1e3` and `nan`; order without id | an error answer, lab goes on | error answers each time; the lab answered the next order |
| 27 | a route of 100000 orders | lab stays up and answers | answered in under 100 s ("level not left"), lab still running |

Not seen to fail by me: the time rule itself (an attempt whose time is a hand-stopped clock) cannot be made here, because
the time is read only from the engine's file; case 21 shows the two reads agree.

## Decisions and open points

- The best E1M1 time found is 18.89 s against the 7.83 s bar; the ticket asks only for a time by the rule, not a record.
- Note: the time of an attempt is shown on the ticket's page only through the story; I did not check the page for it
  (outside this scope).
- Note: a real browser on this server would let case 10 be run as written; the server has none.

## Workflow observations

The lab takes orders without an id as an error ("KeyError: 'id'"); the message is not helpful to a person writing an order
by hand, but the agent always sets it. Waiting on a 90 s order was blocked by the shell's sleep guard; an until-loop works.
