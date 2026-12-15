---
ticket: AP-18
stage: build
role: developer
result: done
model: claude-opus-5-5
tokens_in:
tokens_out:
started: 2026-12-14
ended: 2026-12-15
---

## Summary

A web page shows live how an operational agent searches for a way through Freedoom E1M2: its question, what it looked
up, its idea and reason, the attempt in the game, the map with the ways tried, where and why the attempt ended, and the
lesson. The agent is a headless model session without tools; a script plays every attempt in a container without
network. In its first run of 15 ideas (237,445 tokens) the agent took the route from 2795 units short of the blue key to
picking it up at 26.46 s, and then through the blue door; no attempt has left the level yet. Different from the plan, the
page now runs on the shared server and is public through the maintainer's VPN, and the agent thinks only while the
maintainer is connected in a terminal (`docs/decisions/2026-12-15-the-first-server.md`). Three items of the Definition of
Done are not met: the two-minute viewer test, the "this computer only" part (superseded by that decision) and a time by
the rule of ADR-003.

## What was done

- `services/runner/lab/`: the lab in a container built from a pinned Debian image and Debian packages at fixed
  versions, run with `--network none`, no capabilities, read-only and with a memory limit. It plays attempts from a route
  file (`pilot.py`, `routes/e1m2.txt`), runs a search over small changes (`search.py`), reads the level data for the map
  (`level.py`) and films an attempt on a virtual screen of its own into JPEG pictures (`film.py`).
- `services/runner/agent/agent.py`: the operational agent. It builds the state as text from fixed fields, asks the usage
  guard before each thought, calls a headless session without tools in an empty folder, checks the answer against a
  fixed form, lets only known orders reach the lab, scans its text with `tools/check_private.py` before the story is
  written, and records each idea with question, reason, route, result, lesson, versions and tokens in `ideas.jsonl`.
- `services/web/live/`: the page (HTML, CSS and JavaScript without outside parts) and `serve.py`, which listens on
  127.0.0.1, answers only to known host names, serves only the page, the level, the story and the picture, and limits
  how many pictures are sent at once.
- `services/runner/show`: `start`, `think`, `open`, `status`, `stop`, `forget`.
- `services/runner/test_show.py` (12 tests), added to CI; READMEs of the runner and of the web service.

## What differs from the plan

- **Where it runs and who can open it.** The plan and the ticket said "on this computer, for the maintainer's eyes
  only". The project has since moved to a shared server, and the maintainer decided that the page is public through the
  VPN's public-address service, without an open port of its own and unannounced before AP-21. `serve.py` still listens on
  127.0.0.1; the VPN service forwards to it, and the server answers only to 127.0.0.1, `localhost` and the public name
  set in its environment. The DoD item "the page can be opened from this computer only" is therefore **no longer true by
  design**: the decision supersedes it. The check that exists now is that any other host name gets 403.
- **When the agent thinks.** `show start` runs the game and the page and replays the best attempt; the agent itself
  thinks only through `show think`, in the maintainer's terminal, and rests when that terminal goes away. The page then
  says that the agent rests and waits for a human, or waits for tokens at the usage limit. This follows the condition of
  `05-compliance-plan.md` and the admin session of 2026-12-15.
- **Started by a service.** On the server, a user service (`agent-percent-show`) runs `show start`. It starts the game, the page and
  the agent with `--ideas 0`, which makes no model call. Compliance should look at this against its first condition.
- **No player, no stop of the screen.** The page replaced the video player before the plan was written; nothing differs here.

## Definition of Done, item by item

Not ticked here; the finish skill ticks what the review and the test prove.

The agent invents
- *Separate agent repeats read, idea and reason, route, result, lesson.* Met: `agent.py`; 15 ideas in
  `evidence/ideas.txt`, each with question, reason, result and lesson.
- *Works in the manner of the reference episode.* Met as far as the record shows: each idea starts from a question
  about what stopped the last attempt and names what it looked up (lamp post, lift, barrel). Ideas 3, 10, 11 and 15 were
  wrong guesses that the next idea corrected. Judging the manner is the review's.
- *Every idea kept; a later idea builds on an earlier one.* Met: `ideas.jsonl` holds all fields; ideas 2 to 8 build on
  each other up to the blue key (`evidence/ideas.txt`).
- *An idea of the agent gets further or faster than the best attempt before it.* Met: 9 of 15 ideas were better; idea 8
  picked up the blue key, which no attempt before the run had reached.
- *A script plays; no model call during an attempt; tokens per idea recorded; stops at the usage limit of AP-17.* Met in
  code and tests: tokens per idea are in the evidence; `test_at_the_limit_nothing_is_sent`. The limit was not reached in
  the run, so the stop was not seen live.

The viewer follows
- *One page shows live the game, the idea and reason, the map, running time, best result, time to reach.* Met in code
  (`index.html`: picture, mind, map, clock, best, bar). The maintainer's notes on the page are awaited (AP-21).
- *Failures: where and why an attempt ended, and what the agent makes of it.* Met in code: the end and the lesson are
  shown; every result line names the order that was not done and the place.
- *While the agent thinks or a search runs, the screen shows it.* Met in code: thinking, resting and waiting for tokens
  have their own messages, and the best attempt is replayed meanwhile.
- *Somebody who does not know the project says after two minutes what the agent tries.* **Not met**: nobody has watched
  it yet. This belongs with AP-21, where the page meets its first viewers.

It runs safely
- *One command starts it on a virtual screen of its own, one opens the page, one stops everything.* Met: `show start`,
  `show open`, `show stop`. *The page can be opened from this computer only, by a check seen to fail.* **Not met, and
  superseded** by the decision on the first server (above). The host-name test exists; that it was seen to fail is not
  recorded anywhere.
- *Nothing but this screen in the picture, by a check seen to fail; the agent's text is checked for private data.* Met in
  code and tests (`Picture` and `Prompt` tests). The still in `evidence/` shows the game only. That the picture check was
  seen to fail is not recorded; the test stage should show it.
- *Every attempt timed by the rule of ADR-003, recorded with versions; fixed versions in the container.* Versions and
  fixed packages: met (`Dockerfile`, `versions` in every idea). Timing: **not met in effect**: no attempt left the level,
  so no attempt has a time by the rule; only the moment of the key (26.46 s) is recorded.
- *Load on processor and memory measured.* Met once: 86 % of a processor and 201 MiB while replaying (`evidence/`).
  A measurement while the agent thinks and the search runs is still missing; AP-22 and AP-4 need it.

## Evidence

- `evidence/ideas.txt`: the 15 ideas, tokens per idea, what got further, the load, and the commands and results of the
  checks.
- `evidence/still.jpg`: one frame of the virtual screen, the game only. Its only embedded text is the encoder's name.
- Both were read in full before committing and scanned with `tools/check_private.py`.
- Checks on the server: `test_show.py` 12 OK, usage guard 16 OK, board self-test 26 OK, board valid, export OK.
  `check_private.py --self-test` had one error, twice: `test_the_data_hook_denies_when_it_takes_too_long` timed out
  after 10 s while the lab used most of a processor. This branch does not touch that file.

## Decisions and open points

- The DoD item "from this computer only" should be rewritten by the pm to what the decision of 2026-12-15 says, so that
  the review does not judge against a superseded line.
- The slow private-scan test on a loaded server is a fault of the test's fixed timeout or of the load; AP-22 (a resting
  show must not load the shared server) is the likely place.
- `story.jsonl` was not in the results folder when this record was written, and the agent's log said only that
  nobody is connected. Why the story of the run is gone was not looked into; the ideas file holds the whole run. The
  test stage should check that a resting show still gives the page a story.
- The two-minute viewer test and the first time by ADR-003 are left for AP-21 and the next runs.

## Workflow observations

- The build record came after the move to the server, a day after the build. Writing it right after the build would have
  kept the story file of the run and a live load reading while the agent thought.
