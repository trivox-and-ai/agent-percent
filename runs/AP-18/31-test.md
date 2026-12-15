---
ticket: AP-18
stage: test
role: tester
result: fail
commit: d6f317aa5af931b49d3a866ec2deee7958ceb13d
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 45867
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Fail, on one point only: the item "one command starts it ... and one stops everything" was not run (needs the show
service free, or a free port and container name: the service was inactive, another ticket's lab was up, and I was told
not to start or stop the show). 34 cases run, 0 failed; every other item holds, and the runner code is unchanged since
the last pass (27-test) except for the merge of main (guard, board tool, tests, docs).

## What was done

In a clone: the page server on a second local port, a lab container of its own (own name and image tag, no network,
same flags as `show start`), orders by files, headless Chrome, the unit tests, `show open` and `show limits`.
Everything was stopped and the container and image removed afterwards. No `show think`, no model.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | unit tests `services.runner.test_show` | pass | 53 OK |
| 2 | unit tests in `tools/tests` (board, private data, usage guard) | pass | 74 OK |
| 3 | `tools/board.py validate` | valid | 27 tickets valid |
| 4 | page `/`, `/level`, `/story`, `/picture` | 200 | 200 each |
| 5 | `/etc/passwd`, `../` path, `%2e%2e` path | refused | 404 each |
| 6 | `/level/`, `/story.json`, `/Level`, `/serve.py`, `/results/live.jpg`, `/results/page.pid`, `/.git/config` | refused | 404 each |
| 7 | POST, PUT, HEAD | refused | 501 each |
| 8 | 70000-character URL | refused | 414 |
| 9 | Host: unknown name, empty, upper-case public name, trailing dot, lookalike suffix, two Host headers (bad first) | refused | 403 each |
| 10 | Host: public name set in the environment, with and without port; localhost | page | 200 each |
| 11 | headless Chrome on the page | the live page | title "Agent% live", all elements (count, best, clock, bar, picture, mind, goals, map, past, end, label) in the DOM |
| 12 | `/picture` stream | JPEG parts | `--next` boundary, image/jpeg |
| 13 | listener of the page | local address only | the server binds 127.0.0.1 (code and listing) |
| 14 | E1M1 route ordered twice | same time by the engine | 18.89 s both, finished, died false |
| 15 | versions in the answers | route, engine, game data | route 9811051ca4eb, dsda-doom 0.29.0+dfsg-1, freedoom 0.13.0-2 |
| 16 | image built from the Dockerfile | fixed versions | built; versions in 15 equal the pins |
| 17 | route that does not leave the level | no time, honest reason | time null, "the level was not left", versions kept |
| 18 | route with a bad number | error answer, lab goes on | "line 3 of the route cannot be read" |
| 19 | order of the wrong shape | error answer, lab goes on | KeyError 'do' |
| 20 | order that is not JSON | error answer, lab goes on | JSONDecodeError; next order answered |
| 21 | look order with a missing field | error answer | KeyError 'what' |
| 22 | story after a run | events with the path | present, damaged 0 |
| 23 | `show open`, two names | first name, https | https://a.test, exit 0 |
| 24 | `show open`, empty names first (`,,b.test`) | first non-empty | https://b.test |
| 25 | `show open`, empty or unset or only commas | local address | http://127.0.0.1:8018 |
| 26 | `show open` with DISPLAY set and no xdg-open | prints, exit 0 | printed, exit 0 |
| 27 | `show open` with DISPLAY and WAYLAND_DISPLAY removed | prints, exit 0 | printed, exit 0 |
| 28 | `show limits` default | one processor, 1g | accepted |
| 29 | LAB_CPUS 0, -1, 1e3, `;ls` | refused | refused, exit 2 |
| 30 | LAB_CPUS 2 without and with LAB_RAISE | refused / accepted | refused / `--cpus 2` |
| 31 | LAB_MEMORY 2g without raise | refused | refused |
| 32 | LAB_MEMORY 0m, 63m, 1x, g, 99999999g | refused | refused |
| 33 | LAB_MEMORY 1024m, 4g with raise | accepted | accepted |
| 34 | `show` with no argument and a bad one | usage, exit 1 | usage, exit 1 |

## Decisions and open points

- NOT RUN (the reason for `fail`): the Definition-of-Done item on `show start` / `show stop`. Run needs: `show start`, `show stop` twice, `show status`, and the service restart, because the service was inactive,
  another ticket's lab container was up, and I was told not to start or stop the show. The earlier pass (27-test, 566c7b9)
  ran them; `services/runner/show` and the lab code are unchanged since (`git diff 566c7b9 HEAD` touches only guard,
  board tool, tests and docs). This is a gap in evidence, not a failure.
- The "seen to fail" checks and the load measurement are not re-run; the code is unchanged since the pass that did.
- A note: answers of old orders stay in `results/out/` until removed.

## Workflow observations

The service being inactive and shared with other tickets makes `show start` untestable in parallel with them.
