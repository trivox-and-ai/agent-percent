---
ticket: AP-52
stage: plan
role: planner
result: done
commit: 809853428a99f5042f678e7c74468390c5a43026
model: opus
tokens_out: total 130620
started: 2026-12-17
ended: 2026-12-17
---

## Summary

The wall at the red key is half a measuring fault. Since idea 40 took the red key, the lab's judge cannot find a way on
the map from anywhere to the yellow key with the switches it assumes (`USED = [3, 17, 34]`), so every attempt with both
keys is scored `[2, -99999]`: 79 ideas in a row, none could be "better", and attempts that got far past the red door
(idea 57 died at order 140, 3341 units from the yellow key by a corrected measure, against 6024 for the best) were thrown
away while every new idea was built on the best route that dies at order 109. The plan has three parts, all code, no new
model call: **(A)** the judge measures the way after the red key (switch group 32, measured as the one
missing, added to `USED`; a fall-back for no way); **(B)** a stuck rule in code (10 finished ideas in a row with no better attempt, 5 of them ending within 256 units
of one place), and when it holds the agent changes how it searches by a fixed rotation (re-fly the furthest recent
attempts without a model, step back before the wall, a way around from the map), refuses a route that repeats a known
death before it is flown, and never begins a run in a search that already gave only known failures; **(C)** the page
says in one plain line under the goals where the agent is stuck and what it tries now, and the map rings the place. The
cost per run stays about 500k tokens (measured: 500,017 to 549,484 for the last five runs of 15); the stuck block adds
at most 1,500 characters to a prompt. Proof: unit tests with a stand-in model and lab (light), a walker check in a
throwaway lab container (light-heavy, minutes of CPU), and one replay test show with the real lab, a stand-in model and
the recorded history of runs 4 to 7 (heavy, 0 model tokens).

## Stages before the plan

- **Product review.** Accepted by the `pm` (ticket comments of 2026-12-17). No `NN-pm.md` record in `runs/AP-52/` yet;
  the decider may want one before approving.
- **Architecture.** Not needed: no new service, file, port or process. One field of the lab's answer changes meaning
  (`left` after the red key); `best.json` keeps its shape.
- **Design (something is seen).** One line and one ring on the live screen; proposal below, for the decider.
- **Test intent.** Below, per DoD item, with the broken version of each check.

## What was measured (read only, before planning)

All from the show's own results (read only, nothing written there; **marked: another checkout**), and one walker run in
a throwaway container of the lab image (`docker run --rm --network none`, the clone's `lab/` mounted read-only; the
public lab container was not touched).

| Figure | Value | How |
|---|---|---|
| Ideas recorded | 119; 117 ended `done` | `ideas.jsonl` |
| Last better idea | 40 (took the red key); none of ideas 41 to 119 | `better` field |
| `left` of every attempt with both keys | 99999 (no way found) | `left` field, ideas 40 to 119 |
| Walker, keys blue+red, switches 3,17,34, from (654,-2928), (944,-1648), (1104,-1200) to the yellow key | no way (10,602 cells reachable) | throwaway lab container |
| Same with every switch group of the level opened | 6024, 4547, 3341 units | same |
| Switch groups that alone, added to 3,17,34, open the way | only 32 | same, each of the 21 other groups tried |
| Time of one way search in the lab image, this machine | 14.7 s when no way is found, 18.1 s for a way of 6024 units; parsing the level and building a walker under 0.2 s | same, timed |
| Longest run of finished ideas with no better one, ideas 1 to 40 | 7 (ideas 26 to 32) | `better` field |
| 10 in a row with no better first reached | at idea 51 | same |
| Ideas after 40 ending within 256 units of the best's death (654,-2928) | 20 | `result` text |
| Exact repeats (same orders up to the order where it stopped) | 1: idea 116 repeats idea 110 and died at the same spot | `route` and `result` |
| Ends with the same fingerprint (keys, died or stood, order kind, 128-unit cell) as an earlier idea | 46 | same |
| Tokens per finished idea | mean 30,081, range 9,486 to 39,601; recent ideas 33k to 39k | `tokens` field |
| Tokens per run of 15 (story `result` events between `start`s) | 549,484; 528,241; 525,954; 501,296; 500,017 | `story.jsonl` |
| `result` texts that do not parse as "It ended: ..." | 20 of 117 (ideas 1 to 15 in an older wording, and "the level was not left") | regex |

## The stuck rule (DoD 1)

Computed in code from `ideas.jsonl` at the start of every idea; written with its numbers in `services/runner/README.md`.

- **Stop of an idea:** for a finished idea, `{keys: number reached, how: "died" | "stood" | "plan ended" | "finished",
  order: N, kind: go | use | wait | shoot, at: [x, y]}`. New ideas store it from the lab's answer (`end`, `done`,
  `place`, `reached`); older ideas get it from their `result` text by one regex, and an idea whose text does not parse
  has no stop (never counts as at the wall, never as a repeat).
- **Stuck** when both hold: the last **10** finished ideas have no better attempt (`STUCK_IDEAS = 10`: above the 7 seen
  in normal progress, reached at idea 51 on the wall), and at least **5** of them have a stop with the most keys of the
  ten within **256** units of one another (`WALL_RADIUS = 256`, `WALL_IDEAS = 5`). **The wall** is the median of those
  stops; its name is plain words from a fixed table of the four goals and the start ("near the red key, on the way to the
  yellow key").
- **Not stuck any more** on a better attempt, or on a stop with more keys, or one that is more than 256 units from the
  wall and further along by the judge (a new place of death).
- Abandoned ideas (cut off, no tokens left) do not count either way.

## What the agent does when stuck (DoD 2, 3, 4)

The inner loop stays code; the model still has the same two thoughts per idea and chooses inside the search that the
code sets (RULES 6, `docs/token-budget.md` rule 2).

**A. The measure (lab, `lab.py`).** The judge takes the way with the switches the route needs. Group 32 is the one
missing (measured: it alone, added to 3, 17, 34, gives a way; the build repeats that script in the throwaway container
and puts its output in the build record), so `USED = [3, 17, 32, 34]`. When there is still no way, the judge measures
with every group of the level opened, and only then gives 99999. The fall-back costs a second way search (about 18 s,
measured) only for an attempt with no way, which today already costs 14.7 s of judging; with 32 added the measured
stops above need one search. `left` stays a number of units, `score` keeps its shape, so
`best.json` and the page are unchanged; the best is flown again at every start, so its score is recomputed.

**B. The rotation (agent, `agent.py`).** While stuck, each idea has a `mode`, set by code from the history, never by
the model. Each mode gets **3** ideas; a mode ends early when an idea ends with a stop fingerprint already seen in the
current stuck spell; then the next mode starts:

1. `far`: before any thought, the code flies again (0 tokens, lab only) the routes of up to **3** recent finished ideas
   whose stops have the most keys and the highest order, and keeps any that the judge now finds better. Then the
   model's idea is based on the attempt that got furthest. (With A fixed, this is how idea 57 comes back.)
2. `back`: the base is the best route cut **10** orders before the wall's order; the model must replace from there
   (`replace_from` is set by code). The second time round, 20 orders.
3. `around`: the code asks the lab for a `way` from the last order before the wall to the next goal, with the keys
   reached and every group opened (a lab look, 0 tokens), and puts the way's corners into the prompt; the model plans a
   route along it or names another order of the goals.

Then 1 again with the next step-back depth (10, 20, 30, up to the order of the last key taken). The prompt gets a short
`STUCK` block (at most 600 characters): the wall in words, how many ideas stopped there, the mode and its instruction,
and the numbers of the ideas that died there in the same way.

**C. No repeats (DoD 3).** The lab is deterministic for a route (the same orders give the same attempt), so a route
whose orders up to the stop order of an earlier finished idea are exactly that idea's orders will stop there again.
Before flying, the code compares the new route's prefix with every recorded stop (of the whole history); a match is not
flown: the model is asked again inside `invent`'s three tries ("This route is the same as idea N up to where it died").
If all three tries repeat, the idea ends `abandoned` with that reason and no attempt. After flying, a stop fingerprint
already seen in the current stuck spell ends the mode (B).

**D. The cost of a run (DoD 4).** Each idea gets `run` (the time of its run's `start`); the `rest` event at the end of a
run carries `{tokens, uncounted, ideas, better, new_places, stuck, modes}` for that run, so the run's tokens are in its
record; the README says where. A run never begins in a search that already gave only known failures: the rotation is
derived from the whole history, not from the run, so a run after a stuck run starts in the next mode or the next
step-back depth. When every depth up to the last key is used, the rotation begins again from `far` at depth 10 with the
known failures forbidden by C; whether the agent should then stop thinking is the admin dialogue's (out of scope).

## What the viewer sees (DoD 2), proposal for the decider

- Story events: `stuck` `{text, place: [x, y], ideas: n, mode}` when the rule first holds and at each change of mode;
  `unstuck` `{text}` when it ends. Texts are made from fixed words by code and still go through `shown()`.
  Examples: "I am stuck near the red key: 12 ideas in a row died there. Now I go back to an earlier point.";
  "I am stuck near the red key. Now I try my attempts that got furthest again."; "Out of the wall: I got further."
- Live screen: one line `<p class="stuck" id="stuck" role="status" hidden>` directly under the goals list (`#goals`),
  above the map, in the "bad" colour; written with `textContent` only. The map draws a ring at `place` while stuck. The
  `mind` panel is unchanged (the idea's own reason still shows there).
- Not chosen: the line in the `mind` panel (it is overwritten by every thought within seconds) or a banner over the
  picture (it hides the game).

## Every file the code reads, and its bad shapes

| File | Read by | Bad shapes the tests feed | Behaviour |
|---|---|---|---|
| `results/ideas.jsonl` (written by the agent itself, older versions too) | `Agent.__init__`, the stuck rule | bytes that do not decode; a line that is not an object; `result` in the old wording or "the level was not left"; `route` missing or not a string; `reached` not a list; `left` 99999, None or a string; `number` a bool; a folder, a pipe, a link to nowhere | undecodable or damaged lines skipped and reported (as today); an unparseable stop means no stop; a path that is not a regular file counts as no history (not stuck), never a crash or a wait. Today a folder crashes `lines()` and a pipe blocks it: `lines()` reads only `is_file()` paths |
| `results/story.jsonl` | `Agent.recover` | same shapes | same as above |
| `results/best.json` | `Agent.run` | bytes that do not decode, another shape (`route` a number, a list), a folder, a pipe, a link to nowhere | the first route, as for damage today; today a folder crashes (`IsADirectoryError` is not caught) and a pipe blocks: read only an `is_file()` path, catch `OSError` |
| `results/out/<n>.json` (the lab's answers) | `Agent.lab`, the stop | `end` that does not parse, `place` missing or not a pair, `done` missing, `left` None (withdrawn) | no stop for that idea; withdrawn answers stay as today |
| `results/level.json` | `Agent.__init__` | unchanged by this ticket; not read by the new code | as today |
| The WAD (in the image) | the judge | fixed by the image's pinned package | unchanged |
| Story events on the page | `take()` in `index.html` | `stuck` without `text`, `place` not a pair of numbers, unknown `mode`, an `unstuck` before any `stuck`, text with markup | no line or no ring for the bad part; text only through `textContent` (the existing no-HTML-sink test covers the page) |
| `runs/AP-52/replay/` fixture | the replay check only | checked by its own test: each line an object with `route`, `result`, `reached`, `left`, `better` | a fixture of another shape fails the test, it is not repaired |

## Test intent: each DoD item, its check, the broken version it is seen to fail on

Light checks go into `services/runner/test_show.py` (classes `Ideas`, `Lab`, `Page`, and a new `Stuck`), which CI
already runs. The build shows each broken version failing, then restores it; one break per row.

| # | Check (light unless marked) | Broken version it must fail on |
|---|---|---|
| 1a | Stand-in history of 10 finished non-better ideas, 5 within 256 of one place: `stuck()` holds and names the wall | `STUCK_IDEAS = 11` (or the rule counts abandoned ideas): fails |
| 1b | 9 non-better ideas, or 10 spread more than 256 apart: not stuck | the place test dropped (count alone): fails |
| 1c | A better idea, or a stop with more keys, or a new place further along, after 10: not stuck any more | only `better` ends the spell: the new-place case fails |
| 1d | README has `STUCK_IDEAS`, `WALL_IDEAS`, `WALL_RADIUS` with the values the code uses (test reads both) | README says 8: fails |
| 2a | Stuck history, stand-in model and lab: the modes go `far` x3, `back` x3, `around` x3; `back` sets `replace_from` = wall order - 10; `far` flies the 3 furthest routes before the first thought (the lab stand-in counts the `try` orders) | rotation driven by the model's `base`: the mode test fails |
| 2b | A `far` re-fly that the stand-in lab judges better becomes the best and ends the spell; an `unstuck` event follows | the re-fly result not kept: fails |
| 2c | Story gets `stuck` with text, place, ideas and mode; page fed through the existing node harness shows the line under the goals with that text, hides it on `unstuck`, ignores a `stuck` without text | line written with `innerHTML`, or not hidden on `unstuck`: fails (the first also by the existing sink test) |
| 2d | Judge (lab): a stand-in walker with no way under `USED` and a way with all groups returns that way's length, not 99999; two attempts at 6024 and 3341 compare so that the second is better | the fall-back removed: fails |
| 2e | **Walker check (throwaway lab container, minutes of CPU):** from (654,-2928), (944,-1648), (1104,-1200) with keys blue and red the judge's walker finds a way to the yellow key, and the lengths decrease in that order | the old `USED = [3, 17, 34]` and no fall-back: no way, fails (seen before planning) |
| 3a | Stand-in model answers the same change twice; the second route matches idea N up to its stop: it is not flown (the lab stand-in gets one `try` order), the model is asked again with the reason, and the idea's tokens include the extra thought | compare whole routes instead of the prefix: a change after the death point is flown, fails |
| 3b | Three repeating answers: the idea ends `abandoned` with the reason, no attempt, its tokens kept | the third repeat flown: fails |
| 3c | A route that differs before the stop order is flown | prefix taken one order too long (stop order + 1): a real new idea is refused, fails |
| 3d | After a flight, a stop fingerprint already seen in the spell ends the mode at once | the post-flight check removed: the second same death stays in mode, fails |
| 4a | The `rest` event of a run carries the sum of that run's idea tokens and uncounted; each idea has `run` | sum taken over the whole history: fails |
| 4b | History whose last run was 15 known failures in `back` depth 10: the next run's first idea is in another mode or depth | rotation reset at every run start: the new run starts in `back` 10, fails |
| 4c | Prompt size: on the fixture, a stuck idea's two prompts are at most 1,500 characters longer than the same idea's prompts with the rule off | the `STUCK` block made of all wall ideas' texts: fails |
| 5 | **Replay (heavy):** a test show of the tester's own (`LAB_NAME=agent-percent-lab-ap52`, its own port, never 8018), results seeded from `runs/AP-52/replay/` (ideas and best of runs 4 to 7), a stand-in `claude` first on `PATH` that returns fixed answers (0 model tokens), `show think 15`: within the 15 ideas the record shows a better attempt or a stop more than 256 units from the wall, and which; the run's `rest` event and tokens (0) are in the record | the measure fix reverted (old `USED`, no fall-back) and the rotation off: the 15 ideas end at the wall with no better attempt, fails. Seen to fail once with the old code, as the stand-in's fixed answers make it repeatable |
| files | Each bad shape of the table above, fed to the reader that reads it (`lines()`, `Agent.run`, the stop parser, `take()`): skipped, counted as missing or ignored, never a crash; a pipe never blocks (the test runs under a 10 s timeout) | `lines()` without the `is_file()` test: the folder case crashes and the pipe case times out, fails |

Existing tests (`Ideas`, `Lab`, `Page`, `Waiting`, `Records`) run unchanged. `tools/check_private.py` runs on the diff,
the fixture and the records.

## Heavy and light

- **Light:** every unit test above (stand-in model and lab, no container), the page through node, `check_private.py`,
  the board validation.
- **Medium (CPU, no model):** the walker check 2e in a throwaway container of the lab image, `--network none`, `--rm`,
  the clone's `lab/` mounted read-only; three way searches of 15 to 18 s each (measured), about one minute with the
  image start. The build also runs the per-group script once (21 searches, about 6 minutes, measured as one run).
- **Heavy:** the replay test show (5): the lab container of its own, the engine flying up to 3 re-flights and 15
  attempts. Its own `LAB_NAME` and port; the public show and its checkout are not touched. 0 model tokens (stand-in);
  time an estimate (15 attempts of about 100 to 140 orders), measured by the build and given to the tester. It takes the
  heavy slot.
- No real-model run is in the pass. Whether the model's own ideas get out of the wall is seen on the live page after the
  deploy; the plan does not claim it.

## Cost

| | Before (measured) | After |
|---|---|---|
| Thoughts per idea | 2 (wonder, invent), plus up to 2 retries for a bad route | the same, plus one retry per refused repeat (about 17k tokens, an estimate from half an idea's mean) |
| Tokens per idea | mean 30,081; recent 33k to 39k | at most + 1,500 characters of prompt per thought (check 4c), about + 800 tokens per idea (estimate at 4 characters per token) |
| Tokens per run of 15 | 500,017 to 549,484 (last five runs) | about the same, at most + 12k; the measured figure comes from the first live run after the deploy (not part of the pass) |
| Code-only work | none | `far` re-flights (up to 3 per spell) and one `way` look per `around` idea: lab time, 0 tokens |
| The replay proof | n/a | 0 tokens |

The cheapest way out of the wall is part A, and it costs no tokens: 79 ideas (about 2.5 million tokens) were spent on a
flat measure.

## Order of the build

1. Throwaway container: confirm group 32 and the timings above; record both.
2. Lab: `USED`, the fall-back, check 2d and 2e.
3. Agent: `lines()` and `best.json` reading by `is_file()`; the stop; the rule; the rotation; the repeat refusal; the
   run totals; checks 1, 3, 4 and the file shapes.
4. Page: the line and the ring; check 2c. README: the rule and its numbers, where a run's tokens are.
5. The fixture from the show's results (**marked: reads another checkout**, read only) into `runs/AP-52/replay/`, only the
   fields the replay needs (`number`, `end`, `result`, `route`, `reached`, `left`, `better`, `died`, `tokens`, `idea`)
   and `best.json`; the replay (5), seen to fail on the old code first.

## What the plan does not do

- It does not decide whether the background agent keeps running `show think 15` while the maintainer is connected, or
  rests when stuck: the maintainer's standing direction (admin session 2026-12-16) stays as it is; any change is the
  admin dialogue's. When every search is used the agent starts the rotation again rather than stopping.
- It does not change the model, the two-thought shape of an idea, the `RULES` prompt text, the search script
  (`search.py`) or the usage guard.
- It does not bring ideas from published guides (AP-39).
- It does not prove that the model's own ideas leave the wall; only that the code changes the search, refuses repeats,
  and that the replay reaches a new best or a new place.
- It does not touch the public show, its checkout or its lab container; the deploy brings the change.

## Open questions for the decider

1. Part A changes what "better" means after the red key (the lab's measure). It is the main cause of the wall; is it in
   this ticket (proposed), or a Bug of its own merged first?
2. Is the replay with a stand-in model enough proof for DoD 5 (proposed: the item says "the agent", and the search
   change is code), or is a real-model test run of 15 ideas (about 525k tokens, heavy) wanted?
3. The numbers 10, 5, 256, 3 ideas per mode and depths of 10 orders: proposed from the history above; the first two are
   measured, the rest are choices.
4. The fixture of runs 4 to 7 holds the agent's own texts and routes, already shown on the public page; compliance's
   first look decides whether it may be committed under `runs/AP-52/replay/`.
5. No `NN-pm.md` product-review record exists in `runs/AP-52/`; is the pm's ticket comment enough?
