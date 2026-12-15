---
ticket: AP-18
stage: build
role: developer
result: done
model: claude-opus-5-5
tokens_in:
tokens_out:
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The third build of AP-18, after the live three-idea run (`evidence/live-run/summary.txt`). That run named one idea,
tried none to its end, and showed four kinds of fault. This build fixes the kinds, not the cases, and says for each
why it was possible and which other members were looked for. Every new unit check was run against the code before this
build and failed there, or was broken by a mutation and failed (`evidence/round-3-checks.txt`). No model was called and
`show think` was not run; a new live run is for the coordinator to arrange.

## What was done, by kind of fault

### 1. Time limits that hold only on an idle computer

- **The case.** The agent waited 400 s for the lab; on this computer (load 9 to 15 on 2 processors, the lab held to one
  processor) the lab answered after about 700 s. The agent stopped, and the idea with it.
- **Why it was possible.** The limits were numbers of seconds measured on an idle computer, and the agent could not see
  whether the lab was working or dead: it saw only whether an answer had come. A second cause sat inside the lab: the
  search was meant to stop after its own time (at most 90 s), but its flights checked the time only when one finished,
  and leaving the search waited for every running flight. On a loaded computer one flight takes minutes, so the search
  overran its own bound by as much.
- **Fix: the agent waits as long as the lab works, by the lab's own bounds.** The lab writes `results/beat.json` every
  2 s: which order it works on, the phase (`beginning`, `attempt`, `search`, `look`, `judging`, `waiting`), the engine
  runs so far, the most runs the route can need (`most`, from the route itself: orders times the steps one order may
  take, plus one second), and for a search its end time (`until`). The agent (`Agent.wait`) stops waiting only when:
  the lab is silent for `STALL` (90 s); in an attempt, no engine run finishes for `STALL` or the runs pass `most`; in a
  search, `STALL` has passed after the end that the order gave it; the lab is idle for `STALL` while the order waits.
  `STALL` is derived, not measured: one engine run is ended by the lab after 60 s (`engine.py`), and a beat comes
  every 2 s. A look and a judgement search the fixed map, so for those the beat alone counts.
- **Fix: the search keeps its own time.** `fly` takes `halt()`, asked before every look at the engine; the search
  passes `over(end, withdrawn)` to every flight, so a search ends at most one engine run after its time, however slow
  the computer is. A flight cut off this way is not counted as a result. The search no longer flies the first route a
  second time; it begins with the attempt the lab already has.
- **Other members looked for, each fixed time limit judged:**
  - lab start: the virtual screen was given 5 s (50 tries of 0.1 s) to come up. Now it is waited for while Xvfb runs,
    at most `SCREEN_START` (300 s), and given up at once if Xvfb ends. Fixed.
  - `show start` gave the lab 60 s to write `level.json`. Now it waits while the lab's container runs, at most 420 s
    (the screen's 300 s and a margin), and stops at once if the container ends. Fixed.
  - the model call (240 s, now `THINKING`) and the usage guard (120 s, now `GUARD`): the model runs elsewhere and the
    guard is a short local script, so the numbers stay; but their expiry raised an uncaught `TimeoutExpired` that ended
    the agent with a traceback. It is now a `Stop` with its own text, and the idea is recorded as given up (kind 2).
  - one engine run, 60 s (`engine.py`): kept; it is the lab's unit of work and `STALL` is derived from it.
  - the agent's pauses so that the viewer sees the end of the film (at most 60 s) and a lesson (4 s): pacing, not limits.
  - page server: `Page.timeout` (10 s) is about a client who sends or reads nothing, not about this computer's load;
    the page asks for news every 0.4 s and for the picture again after 3 s. Kept.
  - `services/web/live/check.py` gives a connection 2 s and an answer 5 s. It is a check run by hand; on a loaded
    computer it may report a false failure, never a false pass. Kept, noted here.
  - the film player (`film.py`: 5 s for the window list, 6 s for the game's window): not reworked, AP-22 replaces it.
    Made sure that a film failure cannot stop an idea or the agent: the projector runs in its own thread and the lab
    does not wait for it; the one way it could still end was a story that cannot be written (a full disk) inside its
    error handler, which ended the thread for good. That is now caught (`Projector.say`).
  - the scan's own self-test (`tools/check_private.py --self-test`) has a check that a slow data hook is denied; it runs
    out of time on this loaded computer, on the unchanged tree as well. The same kind, outside this ticket's code;
    reported to the coordinator, not changed here.

### 2. An idea that ends abnormally is half-recorded

- **The cases.** The tokens of an idea given up were lost; three runs that stopped told the page "idea 16" each; the
  heading said 16 while `ideas.jsonl` held 15; the lab's late answer to the abandoned order appeared under idea 16 as
  "Further than ever", though the agent never read it and `best.json` did not change.
- **Why it was possible.** An idea had only one moment of being recorded, the happy end: its number was the length of
  the notes plus one, its tokens were added up in local variables, and its line was written only after its attempt.
  The page, for its part, took the result of an idea from whichever attempt of the lab came next, and the lab judged
  "better" against its own memory of everything it had tried, including orders that the agent had abandoned.
- **Fix, the agent.** An idea gets its number, and a line in `ideas.jsonl` with `end: open`, before the first token is
  spent on it. Every thought adds its tokens to that line at once (also a thought that failed: `Stop.tokens`; a thought
  cut off with an unknown count is counted in `uncounted`). However the idea ends, it is closed as `done` or
  `abandoned` with `why`, saved, and told in a `result` event of the story with its number, end, tokens and outcome.
  A line still `open` when the agent starts (power cut, kill) is closed as cut off. Numbers come from the highest number
  in the notes; numbers that the story names and the notes lack (earlier versions) are added as given up, so that no
  number is used twice. On this server that adds one line, idea 16, and the next idea is 17.
- **Fix, a late answer.** An order the agent stops waiting for is withdrawn (`in/<n>.withdrawn`): the lab does not
  begin it, or stops it at its next engine run, and does not judge or film it; its `attempt` event says
  `withdrawn: true` and `better: false`. The lab keeps no best of its own: the agent sends the score of its best attempt
  with each order (`against`), and "better" means better than that.
- **Other members looked for:** the lesson about the last attempt went to the last line of the notes, which would now be
  the open idea: it goes to the idea whose attempt it was (`Agent.tried`). The prompt's list of past ideas now says how
  each one ended. The page: an idea's outcome comes only from the agent's `result` event; "Trying idea N" is shown only
  while idea N is open, not by counting the list; the heading counts the numbers used, from the agent; an idea given up
  before it had a name is listed as such; ideas cut off by earlier versions are marked "Cut off." instead of being
  dropped; a withdrawn attempt is not the best, not an end on the map and not anyone's result. The story's `lesson`
  event names the right idea number. An idea whose route could not be tried says so (`failed`).

### 3. Limits that live only in the caller's environment

- **The case.** The user service runs `show start` with its own environment; the safe limits of the lab (one processor,
  1 GB) were defaults of the person who typed them (`LAB_CPUS=1 LAB_MEMORY=1g`), while `show` itself defaulted to no
  processor limit (`--cpus 0`) and 4 GB.
- **Why it was possible.** The script took any value of the environment as it was, with an unsafe value as the default.
- **Fix.** `show limits` (also used by `show start`) gives one processor and 1 GB when nothing is set. A lower value is
  taken; a higher one only with `LAB_RAISE=yes` beside it; 0 (no limit), empty values and anything that is not a plain
  number with `m` or `g` are refused and the show does not start. The service's environment file sets values of the
  safe form (checked by pattern, counts only, not printed).
- **Other members looked for:** `AGENT_PERCENT_VIEWERS` could raise the page's 40 picture slots without bound: it may
  now only lower them (`serve.viewers`). The lab sized its search pool from the processors of the computer, not of its
  container (`os.cpu_count()` sees the host): on a larger host it would start many flights under a one-processor
  limit. It now reads the container's own limit (`/sys/fs/cgroup/cpu.max`). `--pids-limit`, the network, the
  capabilities and the read-only root are fixed in the script, not settable. `AGENT_PERCENT_HOST` widens the names the
  page answers to by design and is empty by default. `--ideas` is bounded (0 to 100) by the agent.

### 4. "A death further along counts as better"

The Definition of Done asks for an idea that "gets further or faster than the best attempt before it". The lab's score
is goals reached first, then the way still to go to the next goal (or the time, for a finished level). An attempt that
reaches the same goals and dies closer to the next one has got further, in those words; so it rightly counts as
better and becomes the base of the next idea. What was not honest was the wording: the page said "Further than ever."
for a death, and the agent's notes said "Better". Now the page and the notes say "Got further than ever, then died.",
"Got further than ever, without finishing.", "Died, no further than before.", "Got no further.", or "Finished in
X s" (", not faster than the best" when it is not). A time is only ever shown for a finish. Whether an idea of the agent
has met the item is for the next live run to show; nothing here claims it.

## Checks

- New unit checks in `services/runner/test_show.py`: classes `Waiting` (6), `Lab` (8), `Ideas` (6), `Page` (1, runs the
  page's own script in node with a stand-in document), `Limits` (5): 26 new. The timing check was adapted to a lab
  without a best of its own. 51 checks pass. The waiting checks replace only the agent's clock, and fail rather than
  loop when a wait would never end.
- Seen to fail: the new checks against the code of 3ed9ff5: 25 of the 26 fail or error
  (`evidence/round-3-checks.txt`, part 1). The one that passed there (`test_higher_or_unknown_limits_are_refused`,
  because the old script refused every unknown command) fails under two mutations of the script. Mutation run
  (`evidence/mutate.py`, part 2): the 22 mutations of round 2 and 26 new ones, one for each new rule; each makes at
  least one check fail, and the unchanged and the restored tree pass.
- What CI runs (part 3): board self-test, usage guard tests, show tests, board validation and export, the scan of the
  files: pass. The scan's self-test has one error, a timing check of the scan on this loaded computer, the same on the
  unchanged tree.
- Restart (part 4): `systemctl --user restart agent-percent-show` once at the end: active, page 200 under the local
  name and 403 under a foreign one, the lab at one processor and 1 GiB without any setting on the command line,
  `ideas.jsonl` with numbers 1 to 16 (16 recovered as given up).
- Withdrawal end to end (part 5), in the lab of the restart: an order with a 30 s search, withdrawn 25 s before the
  search's end, was answered at once, marked withdrawn, not judged and not filmed: the flights in the worker processes
  stopped at their next engine run.

## Decisions and open points

- The beat is a file the lab writes every 2 s; reading it costs the agent one small file read every 0.1 s while it
  waits, as the old loop did.
- A lab killed without its beat file being removed leaves a stale beat; the agent treats it as silence and stops after
  `STALL`. `show stop` removes the file.
- Not seen with a model: the whole loop with the beat and withdrawal under load needs the next live run.

## Workflow observations

- Every kind found here had the same root: a component inferred the state of another (alive, finished, best,
  counted) from what it could see at one moment, instead of being told. The fixes make each fact explicit at its
  source: the lab beats, the agent records the end of every idea, the script owns its limits.
