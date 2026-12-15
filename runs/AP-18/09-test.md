---
ticket: AP-18
stage: test
role: tester
result: fail
commit: fa2d9f93f54762ee02df475fc43e04197d63707d
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 82154
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Fail. The gates that were tried hold (host check, only-the-game picture check, usage guard, route reader, container
isolation), but the test that is meant to show the usage-limit stop passes with the guard removed, the picture slots of
the page leak, and three Definition-of-Done items are not met (two-minute viewer test, ADR-003 timing, the
"this computer only" wording that the 2026-12-15 decision superseded but the ticket still carries).

## What was done

Cases were written first and run in copies of the clone (page server on private ports, the lab image run once as a
separate container with one core and 1 GB, network none, the lab code of this commit mounted read-only). The running
service was not touched. `show start`, `show stop` and `show forget` were run only in a copy whose container name was
changed, because the real ones remove the service's container. A `claude` stand-in on the path replaced the model, so no
outside service was called.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | Host header: 127.0.0.1, with port, localhost | 200 | 200 |
| 2 | Host header: other name, upper-case LOCALHOST, `localhost.evil.com`, `127.0.0.1.evil.com`, `evil.com:127.0.0.1`, `[::1]`, empty, missing, 0.0.0.0, tab suffix, LAN address, host name | 403 | all 403 |
| 3 | Host header with a leading space | 403 (no reason to accept) | 200 (harmless; the name is still 127.0.0.1) |
| 4 | Real service from outside loopback: every address of this computer, v4 and v6, port 8018 | refused | refused; loopback 200; wrong Host 403 |
| 5 | Paths: `/agent.log`, `/%2e%2e/agent.log`, `/../../etc/passwd`, `/index.html`, `/story/`, `/%00`, 70 KB path | 404 or 414, no inner file | as expected, no leak |
| 6 | Methods POST, PUT, DELETE, OPTIONS, HEAD | refused | 501 |
| 7 | `/story?after=abc`, `%00` | 400 | 400 |
| 8 | `/story?after=5` (inside a line), `after=`, `after=-5`, huge number, duplicate `after` | an answer | connection dropped (uncaught JSON error in the handler) for a client-chosen offset inside a line, and for any `/story` when one complete line of the file is damaged; the page then gets no story at all (note, see Open points) |
| 9 | Story file of 91 MB, `/story` | answers | 200 in 0.9 s, 260 MB resident (reads the whole file on every opening; note) |
| 10 | 40 viewers of `/picture` connect and leave while no `live.jpg` exists | slots free again | all 40 slots stay taken; the 41st and every new viewer get 503 until a frame is written (FAIL, see kind A) |
| 11 | Same with a picture that does not change | slots free | same, 503 until the picture changes (FAIL, kind A) |
| 12 | `/picture` with a foreign Host | 403 | 403 |
| 13 | Gate seen to fail: Host check disabled, listen address set to 0.0.0.0, "only the game" check disabled, prompt scan disabled | the builder's 12 tests fail | each mutation made 1 to 3 tests fail; unmodified tree: 12 pass |
| 14 | Gate seen to fail: usage guard call removed from `think` | a test fails | all 12 tests PASS (FAIL, kind B): `test_at_the_limit_nothing_is_sent` counts one call of the patched `subprocess.run` and cannot tell the guard from the model call |
| 15 | Real wiring of the guard with a stand-in `claude`: guard exit 2, 1, 3 | model never called, stop of kind "tokens" | 0 model calls, "Its share of tokens for now is used up." |
| 16 | Guard exit 0 with good answer | answer and token count | answer, 115 tokens (input+output+cache) |
| 17 | Guard exit 0, model prints garbage / no structured output | stop, no crash | stop "got no answer" for both |
| 18 | Private data in a prompt: home path, /root, IPv4, e-mail, host name, user name | refused | refused. Not refused: `/etc/passwd`, `/var/...`, IPv6, spaced host name `pattern ai dev`, zero-width inside the host name |
| 19 | Private data in text for the page (`shown`): home path, IPv4, IPv6, e-mail, API tokens, `token = ...`, Windows path | withheld | withheld |
| 20 | Same, `/root/z`, `/tmp/claude-1001/x`, host name, `/etc/passwd` | withheld | shown as written (the model has no tool and sees only the checked prompt, so no way in was found; note) |
| 21 | Text of 10 000 characters, newlines and tabs | cut and flattened | 240 characters, one line |
| 22 | Real user name is `agent`; a prompt that holds the word "agent" | not a private fact | judged unsafe, so a stored idea that says "the agent" stops every later thought for good (note: unlikely, since the model speaks as "I") |
| 23 | Route reader, 28 hostile orders (`run /bin/sh`, `1e999`, `-inf`, `0x10`, NUL, `;`, `$(id)`, second `start`, `level 9`, huge numbers) | rejected | all rejected |
| 24 | Route reader: `go 1 2 -5` and `go 1 2 0` (negative or zero closeness), `go` with full-width digits or `1_0`, 100 000 orders | rejected or capped | accepted. A negative closeness cannot be met, so the order never finishes (note); 100 000 orders accepted, but `agent.py` cuts the route to 200 orders |
| 25 | Lab container run with the shipped options | no network, read-only | connect to an outside address: "Network is unreachable"; writes to `/lab` and `/etc` refused; versions inside: dsda-doom 0.29.0+dfsg-1, freedoom 0.13.0-2, xvfb, ffmpeg, python3 as pinned in the Dockerfile |
| 26 | Lab: one try-order for the first route | answer, pictures, story | answer after about 5 s, `live.jpg` renewed every 1.5 s, story events `attempt` and `film`; load 31 % of a core, 85 MiB |
| 27 | Foreign window (title "notes - editor", red background, 300x200) placed on the virtual screen for 7 s while 31 frames of `live.jpg` were copied | no frame with the window; the story says why | no frame shows red at the window position; picture paused about 11 s (frames resume 14.5 s); story has 7 `stopped` events "something other than the game was on the screen" |
| 28 | Window imitating the game by title only | foreign | foreign by the pattern in the builder's test; a window that sets its own class to `dsda-doom` can still imitate, but only code inside the container can open a window (by reading) |
| 29 | Agent receives SIGTERM, SIGHUP, SIGINT while waiting for the lab | rests with "away", exit 0 | story `rest` with why `away`, exit 0, for all three |
| 30 | `ideas.jsonl` damaged | a message on the page | Python traceback, no `rest` event, the page is not told (note) |
| 31 | `show` without argument, with an unknown argument | usage, exit 1 | usage, exit 1 |
| 32 | `show think` before `start` | "the show is not on" | message, exit 1 |
| 33 | `show stop` with pid files: an unrelated live process, garbage, empty, `../self`, `1 2`; and a process whose command holds `agent/agent.py` | only the matching process is killed; pid files removed | unrelated process alive, matching process killed, all pid files removed, exit 0; `stop` run twice, no error |
| 34 | The page writes agent text into the DOM | as text only | by reading: every place uses `textContent`; no `innerHTML`, `eval` or `document.write`. A browser run with hostile text was started but did not finish (the picture stream keeps the headless browser open), so it is NOT run |
| 35 | DoD: two minutes of watching by someone who does not know the project | a person says what it tries | NOT run: no person available; the build record also says it is not met |
| 36 | DoD: every attempt timed by the rule of ADR-003 | a time by the rule | not shown: the level has not been finished, `time` is null in every attempt; the build record says it is not met |
| 37 | DoD: the page can be opened from this computer only | true, or the ticket changed | true in fact (case 4), but the ticket text still says so while the build record says it is superseded by `docs/decisions/2026-12-15-the-first-server.md`; the DoD was not rewritten |
| 38 | DoD: load on processor and memory measured | numbers | numbers in the build record; my own reading: 31 % of a core and 85 MiB for one replay |

Cases run: 38 (rows), of which 35 were executed and 3 not (rows 34 browser part, 35, 36). Failed: 3 (rows 10 and 11
as one kind, 14, and the unmet DoD items 35 to 37).

## Decisions and open points

Failures by kind, so one fix can close them:

- **Kind A, a viewer slot is released only when a frame is written.** `serve.py` `stream()` notices a closed
  connection only when it writes; while the picture does not change (no `live.jpg`, or the picture paused after a
  stranger was seen) every viewer that left keeps its slot and a polling thread, and after 40 such viewers nobody gets
  the picture. Members: rows 10 and 11. Fix: detect the closed peer (read or poll the socket) or time out the loop.
- **Kind B, a check that does not fail when the guard is gone.** `test_at_the_limit_nothing_is_sent` passes with
  `usage_left()` removed from `think`. The code itself is right (row 15). The test must tell the guard call from the
  model call (for example, assert the first call is the guard's script and the model's command never appears).
- **Kind C, Definition of Done items not met**: the two-minute viewer test, ADR-003 timing, and the wording "this
  computer only" that no longer matches the decision. Needs a viewer test by a person, a finished level or a recorded
  waiver by the decider, and a rewrite of the item.

Notes, not failures: a damaged line in `story.jsonl` or an offset inside a line breaks `/story` for everyone (row 8);
the story is read whole on every opening of the page (row 9); text shown on the page is not scanned for host name or
`/root`-style paths (row 20); the word "agent" locks the thinking because it is the login name (row 22); a damaged
`ideas.jsonl` leaves the page silent (row 30); negative closeness in `go` is accepted (row 24).

## Workflow observations

The hook that blocks commands naming the private list also blocked a test script that only mentioned its folder; the
script had to be rewritten without the name. Running `show stop` in a clone removes the service's container because the
container name is fixed; testers need a copy with another name, and the script could take the name from the environment.
