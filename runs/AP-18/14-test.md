---
ticket: AP-18
stage: test
role: tester
result: pass
commit: 6824b479b0d1410bed4f184517e63e3944dba08d
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 86813
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Pass. The three kinds of fault of the first test record (a viewer slot held for a viewer who left; a test that cannot
fail without its guard; Definition-of-Done items out of date) are closed, and no new fault that matters to the ticket
showed. Two things were not run: a real browser (it hangs on the picture stream) and `show start` (it needs the port
and container name of the running service); both are marked below.

## What was done

Cases were written first and run in copies of the clone (page server on private ports, one lab container with one
core and 1 GB, no network, the lab code of this commit mounted read-only, removed afterwards). The service
`agent-percent-show` and its container were not touched; `show stop` was run only in a copy whose container name was
changed. A `claude` stand-in replaced the model, so no outside service was called. The earlier failed cases were run
first (rows 1 to 6 and 7 to 9).

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | Failed case A: 12 viewers connect to `/picture` and leave, no `live.jpg` (limit set to 5) | slots free again | next viewer gets 200 |
| 2 | Same with a picture that does not change | slots free | 200 |
| 3 | Eight clients connect and say nothing, then `/` | page answers | 200 |
| 4 | Five viewers who never read a 3 MB frame (small receive buffer), then a sixth | sixth refused, then slots return after the 10 s timeout | 503 at first, 200 after 13 s |
| 5 | 30 viewers read one frame and leave while the frame changes | slots free | 200; 3 threads left |
| 6 | Failed case B: remove `usage_left()` from `think`, run `test_show` | a test fails | 1 failure (was: all pass) |
| 7 | Mutations: guard return code ignored; unsafe-prompt check removed; host check removed; `gone()` removed; bind on 0.0.0.0 | each makes a test fail | 1, 1, 2, 1, 1 failures; unchanged tree 25 of 25 pass |
| 8 | Stand-in guard exit 2, 1: model called? | never, stop kind "tokens" | 0 calls, stop "tokens" for both |
| 9 | Guard exit 0, model prints garbage | model called once, stop with "no answer" | as expected |
| 10 | Guard file missing | fail closed | stop "tokens", no model call |
| 11 | Host header: 127.0.0.1, with port, localhost | 200 | 200 |
| 12 | Host header: evil.com, LOCALHOST, `localhost.evil.com`, `[::1]`, empty, tab suffix | 403 | all 403 |
| 13 | Host header with a leading space | 403 or harmless | 200 (note: the name is still 127.0.0.1) |
| 14 | Paths: `/agent.log`, `/%2e%2e/x`, `/../../etc/passwd`, `/story/`, `/index.html`, 70 KB path | 404 or 414 | 404, 404, 404, 404, 404, 414 |
| 15 | `/story` with one damaged line, a JSON array, NUL bytes, `after` = 0, 5 (inside a line), -5, huge, empty, repeated, `abc`, `%00` | answer with a count of damaged lines; 400 for non-numbers | 200 with 3 damaged counted for all numeric forms; 400 for `abc` and `%00` (was: dropped connection) |
| 16 | `/story` with a half-written last line; 16 MB story file | partial line kept for later; answer | next offset stops before the partial line; 200 in 0.4 s |
| 17 | `/level` with no file | `null` | `null` |
| 18 | `check.py` against a copy of the server: clean; host check removed; listening on 0.0.0.0; an extra route `/agent.log`; public name set | PASS; FAIL; FAIL; FAIL; PASS | PASS; FAIL ("an unknown host name gets in"); FAIL (18 other addresses, 16 answered); FAIL ("a path other than the four known ones answers"); PASS |
| 19 | `check.py` against the running service (read only) | PASS | PASS (one listening socket on loopback, 18 other addresses 0 answered, unknown host 4 of 4 refused with 403, 6 of 6 other paths 404) |
| 20 | Lab container, shipped options, E1M1 route given as an order | a time by ADR-003, versions, route version | time 18.89, "the level is finished", route version `9811051ca4eb`, `dsda-doom 0.29.0+dfsg-1`, `freedoom 0.13.0-2`; story `attempt` holds the same |
| 21 | Same route again | same time | 18.89 (length 18.91) |
| 22 | Damaged order, a route `run /bin/sh`, a file named `abc.json` | error answer; lab keeps going; odd name ignored | `JSONDecodeError`, `ValueError: line 1 of the route cannot be read`; lab answered the next order; `abc.json` left alone |
| 23 | Load of one attempt with film, one core and 1 GB | numbers | 32 % of a core, 165 MiB |
| 24 | A foreign window (`xmessage`) put on the virtual screen during a film | no frame with it; story says why | picture stood still for 7 s (identical frames), story `stopped` "something other than the game was on the screen", then frames resumed; the frame inspected shows only the game |
| 25 | Text for the page: ordinary sentence; path, `~/`, drive path, IPv4, IPv6, mail address, login of this computer's host name in four spellings (case, spaces, zero-width, underscores), token shapes, `<script>`, `${HOME}`, backticks, full-width letters, accents | plain sentence shown; the rest withheld | as expected; `the agent is stuck` shown (login is a published word) |
| 26 | Text of 5000 characters, newlines, tabs, empty, None, number | cut and flattened, no crash | cut to 240, one line, no crash |
| 27 | `coordinate()` with nan, inf, 1e999, True, None, "5", 40000, -40000, 12.5 | only finite numbers on the map | all refused except 12.5 (12) |
| 28 | Agent started with `ideas.jsonl` holding two damaged lines and a damaged `best.json`, stand-in model, SIGTERM while waiting for the lab | skip the lines, say so, rest with "away", no model call | story `damaged` (lines 2, 3), log names `best.json`, story `rest` why `away`, 0 model calls, process gone (was: traceback) |
| 29 | `show stop` twice, with pid files `1` (an unrelated live process) and `../x` | only matching processes killed, files removed, no error | process 1 not touched, files removed, "stopped" twice |
| 30 | `show think` before `start`; `show` with no argument; with an unknown one | message / usage | "the show is not on", exit 1; usage; exit 1 |
| 31 | Board tool: self-test; move to `cancelled` with no comment, with an empty `Cancelled:`, with a reason, again, back out; cancel a ticket that others wait for | refused / refused / moved / refused / moved / refused | 26 tests pass; as expected, including "AP-5, AP-19, AP-20 waits for AP-4" |
| 32 | Builder's `test_show.py` unchanged tree | pass | 25 of 25 |
| 33 | DoD: no text of "from this computer only" left outside the run records | none | none in README, docs, code or page |
| 34 | DoD: the page writes agent text into the DOM safely, by reading | text only | 0 uses of `innerHTML`, `eval(`, `document.write`; 15 uses of `textContent`. A headless Chrome run with hostile text was started and hit the 40 s limit with no output: NOT run |
| 35 | DoD: one command starts it on a virtual screen, one opens the page, one stops | all three work | `stop` run (row 29); `start` NOT run (it removes the running service's container and wants its port); `open` NOT run (no desktop). The lab on its virtual screen was run directly (rows 20 to 24). By reading: `show start`, `open`, `stop` exist and match the README |
| 36 | DoD: an idea of the agent got further than the one before | at least one such idea | by reading the service's own results (counts only): 15 ideas kept, 8 marked better, each with reason, versions and tokens; none finishes E1M2, so no idea has a time yet |
| 37 | DoD: viewer items (game, idea, map, clock, failures, thinking state) | present on the page | by reading `index.html` (events `thinking`, `searching`, `stopped`, `rest` each have a message); not seen in a browser |

Cases run: 37 rows. Executed and as expected: 33. Not run: the browser part of row 34, `start` and `open` of row 35.
Failed: 0.

## Decisions and open points

Notes, not failures:

- A leading space before the host name is accepted (row 13); the name is still 127.0.0.1, so nothing gets in.
- Time-like or ratio-like text with two colons between hex digits (`12:30:45`, `3:2:1`) is withheld by the address check;
  in a prompt it stops the agent as "unsafe". The real prompt held no such text in this run, so it is a risk of a
  wrong stop, not a leak.
- A viewer who disconnects while the server is sending a 503 or the page prints a long traceback to `page.log`
  (`ConnectionResetError`); the log can grow under a hostile client. Harmless to the page.
- No attempt on E1M2 has a time; the ADR-003 timing is shown on E1M1 through the lab (rows 20 and 21) and recorded with
  versions. The ticket's own text says an idea of the agent must reach further or be faster; further is shown (row 36).
- The two-minute viewer test belongs to AP-21 now; I did not run it.

## Workflow observations

A `pkill -f` with a pattern that also matched the tester's own shell ended the shell once; patterns for stopping
test processes should use the process number. The grep for the old wording searched the run records too and so
printed lines of other stages; testers should exclude `runs/` in the command.
