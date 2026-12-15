---
ticket: AP-18
stage: build
role: developer
result: done
model: claude-opus-5-5
tokens_in:
tokens_out: total 203864
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The second build of AP-18, after compliance `clear` (`07-compliance.md`), review `change` (`08-review.md`), test `fail`
(`09-test.md`) and the pm's new Definition of Done (`10-pm.md`). It fixes four kinds of fault rather than the cases
that were found, and brings the proofs the Definition of Done asks for: the host, route and picture checks seen to fail,
a check of the page server on this server seen to fail, and the first time by the rule of ADR-003. That time comes from
the practice level E1M1 through the lab with a scripted route, 18.89 s, not from the agent: **no idea of the agent has
left E1M2 yet**, and the agent was not run (no model call in this build). Every new unit check was seen to fail before
its fix or under a mutation; the whole set is in `evidence/round-2-checks.txt`.

## What was done, by kind of fault

### 1. A resource is held for a client who has left, because leaving is noticed only on a write

- **The case** (test rows 10 and 11): `/picture` found out that a viewer had gone only when it wrote the next frame.
  While the picture did not change, every viewer who left kept one of the 40 slots and a thread, and then nobody got
  the picture.
- **Why it was possible.** The stream loop spoke to the socket only when it had something to send, and the server had
  no time limit on a connection. The design took for granted that a frame comes soon; but frames stop exactly when the
  show rests or a stranger is on the virtual screen. The standard server gives every connection a thread and waits
  forever by default.
- **Fix.** `serve.py` looks at the socket every 0.2 s without writing (`gone()`: readable and nothing to read means
  closed) and lets the viewer go. `Page.timeout = 10`: a client that sends nothing, or a viewer who stops reading so that
  a write blocks, is let go after 10 s, and the slot goes back. The page asks for the picture again 3 s after it
  breaks (`index.html`); this last part was not seen in a browser.
- **Other members looked for.** In `serve.py`: a client that connects and says nothing (held a thread for ever: fixed
  by the timeout); a viewer who stays but does not read (a write blocked for ever and kept the slot: fixed by the same
  timeout); a slot given back to another semaphore than the one it was taken from, found by the new test (fixed: the
  handler keeps the one it took); `/story` and `/level` answer and close, so they hold nothing. In the show: the agent
  waits for the lab at most 400 s and stops at once on a hang-up, and `subprocess.run` kills the model call when the
  stop is raised; the projector kills the game and the camera in `finally`; `show stop` kills by pid file only a process
  with the right command. One member is left as it is: the lab finishes an order whose agent has gone. It is bounded
  (one attempt and at most 90 s of search), and the next agent numbers its orders past it.

### 2. A test that cannot fail because it mocks below the thing it protects

- **The case** (test row 14): `test_at_the_limit_nothing_is_sent` patched `subprocess.run`, which both the guard and
  the model go through, and counted one call. With the guard removed, the one call was the model's, and the test passed.
- **Why it was possible.** The test counted calls of a shared door instead of asking which program came through it,
  and nobody broke the guard to see the test fail.
- **Fix.** The test now records which program each call starts and asserts the order: at the limit only the guard
  (`["guard", "tokens"]`); below it the guard first, then the model (`["guard", "claude"]`). With `usage_left()` removed
  from `think` it fails (mutation run).
- **Other members looked for.** `test_an_unsafe_prompt_is_never_sent` passed only because the mocked guard's return
  code was a `Mock`, which counts as true: now it asserts that nothing at all is started. `test_this_computer_only`
  asserted the constant `serve.ADDRESS`, not the address that is bound: `serve.py` now builds its server in `server()`,
  `main()` uses it, and the renamed `test_it_listens_on_the_loopback_address_only` asserts the bound address of the
  server under test and of the one `main()` makes. The new `test_a_viewer_who_does_not_read_is_let_go` passes on the
  old code too, because the test page shortens the timeout; what fails on the old code is the assertion in
  `test_a_client_that_says_nothing_is_let_go` that the page has a timeout at all. The picture tests patch only
  `film.windows` (the call to `xwininfo`) and test the decision above it; mutations of that decision fail them. The check
  for strangers before the camera starts in `film.play` has no test of its own (the check of every frame has). The
  usage guard's own tests (`tools/tests/test_usage_guard.py`) run the guard without mocks. **Every check of
  `test_show.py` is now broken once in the mutation run**, 22 mutations, and each makes a test fail.

### 3. Text checks that treat ordinary words as private, and miss what is not on their list

- **The case** (test rows 18, 20, 22): the agent's text was checked against a list of what is bad: four patterns, and the
  login and host name as words. The login on the server is `agent`, so an idea that says "the agent" would have
  stopped every later thought for good. The other way round, `/etc/passwd`, `/var/...`, `/root`-style paths, IPv6, a
  host name with spaces, or with a zero-width character inside, were shown on the page.
- **Why it was possible.** A list of what is bad is never complete, and the prompt and the page had two different
  checks, so a text that the page had shown could later lock the prompt.
- **Decision: allow what is known.** The page shows a text of the agent only when it is a plain sentence: letters,
  digits, space and `.,;:!?'"()%+-`, nothing else. With these characters no path, address of a page, mail address,
  markup or command can be written. What is left to deny is short and exact: the names of this computer (login, host
  name, the public name of the page), also compared with spaces and punctuation taken out, and numbers in the shape of
  an IPv4 or IPv6 address. A name that is a word the rules publish anyway is not private: `agent` is in every prompt
  already, so saying it gives nothing away. One function (`leaks`) serves the prompt and the page, so what the page
  showed can always go back into a prompt; ideas stored by an earlier version are checked again when they are loaded.
  `tools/check_private.py` is not changed; its scan still runs after the plain-sentence check.
- **Checked against the real data:** the state prompt built from the results on this server has no finding, and none of
  the 60 texts stored by the first run is withheld under the new check (counts only; nothing printed).
- **Other members looked for.** The prompt check (`unsafe`), now the same function; stored ideas (checked again on
  load); the question, which goes into the next prompt only after `shown()`; the lab's own answers in the prompt (no
  finding on the real prompt). Left: `Scan()` warns on every call that the private list is missing, which repeats in
  `agent.log`; that is the missing list, which compliance already brought to the maintainer.

### 4. One bad input breaks a whole stream

- **The cases** (test rows 8, 24, 30): one damaged line of `story.jsonl`, or an offset inside a line, made `/story`
  drop the connection for every viewer; a damaged `ideas.jsonl` ended the agent with a traceback; `go 1 2 -5` was
  accepted and could never be done.
- **Why it was possible.** Every reader took for granted that its file was whole because our own program wrote it, and
  read it in one piece, so that one bad line cost everything. Numbers were read with `float()`, which accepts more than
  the route language: `1e3`, `1_0`, digits of other scripts, and a closeness of zero or less.
- **Fix, readers.** `/story` skips and counts a damaged line (`"damaged": n` in the answer, and a line in the page's
  log) and moves an offset inside a line to the start of the next one. The agent skips damaged lines of `ideas.jsonl`,
  names them in its log and in a `damaged` event of the story, and begins with the first route when `best.json` is
  damaged. The lab answers a damaged order with an error instead of stopping; before, the order stayed in `in/` and
  stopped the lab again after every restart. The lab ignores order files whose names are not numbers.
- **Fix, writers.** `level.json` (lab) and `best.json` (agent) are written whole, by a rename, so a reader never sees a
  part; the answers and the orders were already written that way.
- **Fix, numbers at the boundary.** The route reader accepts only plain ASCII digits with at most three decimals, at most
  32768 in size, a closeness above 0 and at most 1024, and levels 1 to 9. Numbers of the model's answer for look-ups
  and for the place of an idea must be finite and on the map (`coordinate`). `--ideas` takes 0 to 100. Every route kept
  on this server (17) still reads.

### 5. Proofs for the Definition of Done

- **(a) Host, route and picture checks seen to fail.** `evidence/mutate.py` copies the tree, breaks one check, runs
  `test_show.py`, and throws the copy away; the unchanged tree and the restored tree pass. Result in
  `evidence/round-2-checks.txt`: host check removed, a fifth route, listening on every address, a frame with a stranger
  published, a window that only names the game counted as the game: each makes its test fail. So do the 17 other
  mutations.
- **(b) The page server on this server.** `services/web/live/check.py` looks at a running page server and prints only
  counts: it must listen on exactly one port, on 127.0.0.1; that port must not answer on any other address of this
  computer; the page, the level and the story answer under the two local names and under each public name set for the
  process; the picture answers; an unknown host name gets 403 on all four paths; six other paths get 404. Against the
  live page server: PASS (1 listening socket, on 127.0.0.1; 18 other addresses tried, 0 answered; 1 public name set;
  4 of 4 refused under an unknown name; 6 of 6 other paths 404). Seen to fail (`evidence/page_check.py`): a process
  that listens on every address (and serves nothing) fails on both counts; a copy of `serve.py` without the host check
  fails with "an unknown host name gets in"; a copy with a fifth route fails with "a path other than the four known ones
  answers"; an unchanged copy passes. The copies listened on 127.0.0.1 only. What this does not prove: that the VPN's
  public-address service is the only way in from outside, which is a setting of the VPN and not of this server.
- **(c) A time by the rule of ADR-003.** The lab now records with every attempt its level, its time, the route version
  (the first 12 hex digits of the SHA-256 of the route as the lab reads it) and the versions of engine and game data
  (`test_an_attempt_is_recorded_with_its_time_and_versions`, seen to fail first). Proof through the lab, without the
  agent and without a model: the lab image built from this code, run as its own container with one core, 1 GB, no
  network and its own results folder; the route `services/runner/lab/routes/e1m1.txt` (the points of the AP-1 proof,
  with three corners from the lab's map reader) given as an order file. Answer: `time 18.89`, "the level is finished",
  route version `9811051ca4eb`, versions `dsda-doom 0.29.0+dfsg-1`, `freedoom 0.13.0-2`; the story's `attempt` event
  holds the same. The same order again gave 18.89 s. The container and its image tag were removed afterwards. **No idea
  of the agent has left E1M2 yet**: the first time on the category level still needs a `show think` run.
- **(d)** `services/runner/README.md` and the head of `serve.py` no longer say "from this computer only".

## Definition of Done, item by item

Not ticked here; the finish skill ticks what the next review and test prove. Changed since `06-build.md`:

- *Reached only through the VPN's public-address service, no port but the local one, known names and paths only,
  by a check seen to fail:* proven on this server as far as this server can show it (5b). The VPN side is not.
- *Nothing but this screen in the picture, by a check seen to fail; text of the agent checked:* the picture checks were
  seen to fail (5a); the agent's text now passes an allow-list (kind 3).
- *Every attempt timed by the rule of ADR-003, recorded with the versions of route, engine and game data:* every attempt
  of the lab now carries them, and a timed attempt exists on the practice level (5c). No attempt on E1M2 has a time.
- *Load:* one attempt with its film on E1M1, one core allowed: 38 % of a processor and 110 MiB. Still no reading while
  the agent thinks.

## Evidence

- `evidence/round-2-checks.txt`: the unit checks before the fixes, the mutation run, the page check, the lab proof, and
  what CI runs.
- `evidence/mutate.py`, `evidence/page_check.py`: the scripts of the two runs, to repeat them.

## Decisions and open points

- The service `agent-percent-show` was restarted once at the end of this build to load the new `serve.py`, and the page
  check was run against it again (in the evidence).
- Not seen in a browser: the page asking for the picture again after an error.
- A time on E1M2 by an idea of the agent needs a `show think` run, which only the maintainer starts.
- `/story` still reads the whole file when a page opens (test row 9): load, for AP-26 and AP-22.

## Workflow observations

- The first test round found its faults as cases; naming each as a kind turned up seven more members, three of them in
  tests. A mutation run of every check, kept with the evidence, makes "seen to fail" cheap to repeat; the finish skill
  could ask for one with every guard.
