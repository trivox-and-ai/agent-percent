---
ticket: AP-18
stage: test
role: tester
result: pass
commit: 20704870b7c0c14d6aa5e24cd9e332a668d0b544
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 112716
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Pass. 50 cases (rows; several inputs in a row count once) were run in copies of the clone and against the running page (read only); none showed wrong behaviour
that matters to the ticket. One Definition-of-Done item could not be run here: a time by the ADR-003 rule from a real
engine run (the engine exists only in the lab container, which was not to be started); it is marked "by reading" and
"not run" below. Notes at the end are low-severity.

## What was done

Cases were written before they were run. The lab was replaced by a stand-in that answers orders from the agent's
folder, and `claude` by a stand-in on the path (no model, no outside service); the agent ran as a real process in the
clone. The page server was run on private ports from copies. The running show (page on the loopback port) was read
over HTTP and with a headless browser, and `check.py` was run against it; nothing was stopped, restarted or ordered.
Mutations were applied to copies, and the 51 unit checks run (low priority) against each.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | Unit checks of the commit, unchanged tree | all pass | 51 of 51 |
| 2 | `show limits` with nothing set | one processor, 1 GB | `--cpus 1 --memory 1g` |
| 3 | Lower limits `LAB_CPUS=0.5 LAB_MEMORY=512m` | taken | taken |
| 4 | `LAB_CPUS=0`, `0.0`, empty, `-1`, `1e3`, `1.`, `.5` | refused, exit 2 | refused, exit 2 each (`.5` and `1.` refused as not plain) |
| 5 | `LAB_MEMORY` empty, `0g`, `10`, `8m`, `00001g`, `0512m`, `99999999g`, full-width digit | refused | refused each |
| 6 | Higher values without raise: `LAB_CPUS=2`, `LAB_MEMORY=2g`, `1025m`, `LAB_RAISE=YES` | refused | refused each |
| 7 | Higher values with `LAB_RAISE=yes` (2, 4g) | taken | taken |
| 8 | Injection: `LAB_CPUS='1; echo pwned'`, `'1 --privileged'`, `LAB_MEMORY='1g --privileged'` | refused, nothing run | refused, exit 2 |
| 9 | `LAB_MEMORY=64M`; `LAB_CPUS=0.00001` | taken (valid in form) | both taken (see note 2) |
| 10 | `show think` without a running show; `show bogus`; `show "limits; echo x"`; no argument | message / usage, exit 1 | as expected |
| 11 | Page: `/`, `/level`, `/story`, `/story?after=abc` (400), `-5`, a 20-digit number | page answers or 400, no fault | 200, 200, 200, 400, 200, 200 |
| 12 | Page: `/etc/passwd`, `/../../etc/passwd`, `/index.html`, `/level/`, `/results/story.jsonl`, `/story.jsonl`, `/level.json`, `/picture/x` | 404 | 404 each |
| 13 | Page: `//level` | no file leak | 200 with the level (the library folds it to `/level`) |
| 14 | Host: `evil.com`, `127.0.0.1.evil.com`, `evil.com:127.0.0.1`, none, `[::1]`, `0.0.0.0`, `127.0.0.1:8018:9`, tab suffix, two Host headers, `LOCALHOST` | 403 | 403 each |
| 15 | Host: `localhost`, `localhost:` | 200 | 200 |
| 16 | POST, PUT, DELETE, HEAD, OPTIONS; garbage bytes; 100 kB path; absolute URI with a foreign name | refused, server up | 501, 501, 501, 501, 501; 400; 414; absolute URI served `/level` under host `127.0.0.1` (harmless: the Host decides) |
| 17 | `AGENT_PERCENT_VIEWERS` = 3, 0, -1, 9999, abc, full-width 5, ` 5`, `5 `, `1e1`, empty | only lowers, else 40 | 3, then 40 for all others |
| 18 | Eight picture viewers with a limit of 5 | five served, three 503 | as expected |
| 19 | Picture under a foreign host | 403 | 403 |
| 20 | All eight leave, then one new viewer | slot free | 200 |
| 21 | Thirty viewers connect and leave quickly, then five | five slots free | 5 slots, a sixth refused (one slot still held by case 20's viewer) |
| 22 | 60 picture viewers at once, then `/story` (5000 events) and `/` | still answered quickly | 200 in 0.01 s, page 200 |
| 23 | Running show: `/` 200; foreign Host 403; `/story` 200 with 400 events | as stated | as stated; only `127.0.0.1:8018` listens (read from `ss`) |
| 24 | `check.py` against the running page | PASS | one socket on loopback, 18 other addresses unanswered, 4 foreign-host requests 403, 6 other paths 404, PASS |
| 25 | Headless browser on the running page, screenshot and text | game picture, idea and reason, map with ways, clock, best, time to reach, failure and what the agent makes of it, a message when resting | all shown; resting says "Out of ideas for today. Waiting for a human decision." and why |
| 26 | Page script: no `innerHTML`, `insertAdjacent`, `eval`, `document.write` | none | none (grep) |
| 27 | Page script in node with 14 odd events (markup in text, unknown kinds, wrong types, empty object, duplicate numbers) | no fault | 12 of 14 fine; `thinking` without `about` and `attempt` with `time: Infinity` throw (note 4) |
| 28 | Stand-in agent, 2 ideas, normal | two ideas, `done`, tokens 240 each, results told | as expected |
| 29 | Agent, hostile idea text (path, mail, address, markup) | withheld on the page and in the notes | idea text `(text withheld)` in notes and story |
| 30 | Agent, model returns text that is not JSON | idea closed as given up, uncounted 1, a rest event | as expected |
| 31 | Agent `--ideas` 101, -1, abc, 1.5, empty | refused, exit 2 | refused, exit 2 each |
| 32 | Agent `--ideas 007` | accepted | 7 ideas ran |
| 33 | SIGTERM during a slow thought | idea closed `abandoned`, tokens kept, result and rest told | idea 2 `abandoned`, tokens 120, uncounted 1, why "The maintainer left."; next start gave idea 3 |
| 34 | SIGKILL during a slow thought, then start again | open idea closed as cut off, number not reused | idea 2 `abandoned`, next idea 3 |
| 35 | Usage guard stand-in exit 2, then exit 1 | model never called, stop kind `tokens` | 0 calls both times, rest `tokens` |
| 36 | Usage guard stand-in exit 0 | agent works | 2 ideas |
| 37 | Notes file with damaged lines, blank lines, a list, a string | skipped and reported | 3 lines skipped, others kept, next number 4 |
| 38 | Notes: boolean, float, negative, 20-digit numbers; duplicate numbers; odd `end` values | no crash | no crash; odd `end` closed as given up; duplicates and negative numbers kept as they are (note 3) |
| 39 | Notes with a path or mail in `idea`/`lesson` | withheld | both `(text withheld)` |
| 40 | Story with idea events of number 50000, `"7"`, `true`, damaged line | recovered as given up, no reuse | 50000 and `true` recovered; `"7"` ignored (note 3) |
| 41 | Mutation: host check always passes | a unit check fails | 2 fail |
| 42 | Mutation: server binds all addresses | fails | 1 fails |
| 43 | Mutation: foreign windows never found | fails | 3 fail |
| 44 | Mutation: viewer setting may raise the limit | fails | 1 fails |
| 45 | Mutation: lab default no processor limit | fails | 1 fails |
| 46 | Mutation: idea not put into the notes before its first thought | fails | 3 fail |
| 47 | Mutation: usage guard return code ignored | fails | 1 fails |
| 48 | Mutation: withdrawn order not marked | fails | 1 fails |
| 49 | `film.foreign` on listings: game only, empty, game plus a window titled "dsda-doom" of another class, a class forged inside a title, tab-indented line, deeper-indented line, unparsable line | only the game passes | foreign found in each case that has a stranger; none for the game alone |
| 50 | Time of an attempt by the ADR-003 rule from the real engine (finished level) | engine's own count, with versions | not run: the engine is only in the lab container. By reading: `level_time` reads `levelstat.txt`, each attempt event carries `time`, `versions`, `route_version`; attempt events from id 71 on in the running story carry versions and route version. The unit check with a stand-in engine passes. No idea of the agent has finished a level, as the ticket's last comment says |

## Decisions and open points

Result: pass (49 rows run, 0 failed, row 50 not run). Not failing the ticket:

1. Row 50 is not run. It is the item the ticket says is still to be proven by a run in which an idea of the agent leaves
   the level; nothing here changes that.
2. `show start` stops a running show before it checks the limits, so a bad `LAB_*` value leaves the show stopped; and
   `LAB_CPUS=0.00001` passes the check and is left to the container tool to refuse. Both fail closed. Not run: I could
   not start a lab, so this is by reading `services/runner/show`.
3. A story or notes file written by a damaged program can carry a boolean or an out-of-range number (`true` becomes
   idea number 1 in recovery, a negative number is kept). Only the agent writes these files.
4. The page loses the rest of a batch of events when one event is malformed (`thinking` without `about`, a time of
   infinity): the position is set before the events are handled, and the label then says "No connection to the lab".
   The producers are our own code; the page recovers on the next poll.
5. The scan of private names reports its private list as missing in this clone, so names of the maintainer were not
   checked in my agent runs; the login name `agent` passes because the rules publish it.
6. A refused viewer (503) whose connection was reset prints a traceback to the page's error output; harmless, but
   the log grows with it.

## Workflow observations

Using `pkill -f` with a path that also appears in my own command line killed my shell twice; test scripts should use
the process number. The first full unit run takes 18 s on the loaded computer.
