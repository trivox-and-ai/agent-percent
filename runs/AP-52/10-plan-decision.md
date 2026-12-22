---
ticket: AP-52
stage: plan-decision
role: decider
result: changes
commit: 462255b034d6c01e58d663780a2e657af65d43fe
model: opus
tokens_out: total 152438
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Condition 9 is **open**. The guard-stopped runs are "not run" under condition 10, so they cannot count as the second run.
It closes at the test stage: the **tester**, holding the heavy slot, makes two full runs on the change. They must equal
each other and on2. The builder makes no further replay. Before the finish starts, the build makes three light changes:
`report` crashes on an idea of another shape, which I saw. The stand-in must tell the guard's question apart from other
calls. The fixture must not be called "runs 4 to 7".

## What was done

Read on the commit above:

- `.claude/rules/RULES.md`, `CLAUDE.md` and **`.claude/skills/finish/SKILL.md`**, plus its diff on `base` (main moved
  with AP-60's retro: scripts read the ref `base`; the base-name test search before a push);
- the ticket, `01-plan.md`, `03-plan-decision.md` (conditions 8 to 13), `05-plan-decision.md`, `08-plan-decision.md` and
  `09-build.md`;
- `.claude/agents/tester.md`, `docs/decisions/2026-12-16-one-heavy-build-light-beside.md` and
  `docs/templates/run-record.md`;
- `.claude/hooks/usage_guard.py` (`current`, `main`, `PROBE`) and `private_data.py`'s header. `git log 5c9d27b..base`
  shows no change to the hooks, `settings.json`, `tester.md` or the heavy-slot decision since 05;
- in the change: `services/runner/stand_in/claude`, `services/runner/replay_fixture.py`, `usage_left()` and the
  `away` start of `agent/agent.py`, `show think`, and `lab/film.py`'s refusal codes;
- the committed fixture `runs/AP-52/replay/ideas.jsonl` (ideas 60 to 119: end, place, `left`, `better`);
- the builder's kept result files of off1 and on1 to on4: `story.jsonl`, `ideas.jsonl` and the stand-in's counts. I
  read them and did not change them.

I ran one light check in a scratch folder outside the clone: `replay_fixture.py report` on a results folder with one
idea line `{"run": 1, "left": 5}`. I built nothing and started no container or show. I did not read the live show or
its results, and I called no outside service. `git status` of the clone was clean afterwards.

## Rulings

### 1. Condition 9: open

Condition 9 (03, as amended in 05) asks for two runs of the replay, each from freshly seeded results, that give the same
result. Condition 10 says a run the guard stops is "not run", never "passed". So on1 and on3 are not runs. The build has
one full run on the change (on2), and condition 9 is not met.

**Not met in another form either.** on1, on2 and on3 share idea 120 exactly (`again` 100, `left` 3538, better). That
is the idea DoD 5's "new best" rests on. It shows that the deciding step repeats. It does not show:

- that idea 121's new place repeats;
- that the run ends `rest` `done` with tokens 0 (row 5 of the plan and DoD 4 need the run's `rest`).

A part of a run that the guard cut is evidence of repeatability, not a second run. Counting it would loosen condition
10.

**What closes it: the tester's runs at the test stage.** 05 already sets them: "Do it twice on the change (condition 9)
and once on the broken version". I do not ask the builder for a further replay. The tester's two runs on a new commit
are independent of the builder, and with on2 they make three. A builder run would only repeat what the tester must do
anyway, and it would cost a heavy slot. This moves the work to another role; it does not loosen condition 9.

- **Who and with what.** The tester, when the coordinator's prompt says it holds the heavy slot (finish skill step 2;
  `tester.md` step 3: a show or test show runs only with that word). A replay is a test show, so it is heavy under the
  2026-12-16 decision. Without the word, the case is "not run" and the test is `fail` (`tester.md`, "Result").
- **What counts as a full run.** It started from `replay_fixture.py seed` in a fresh copy of the tester's clone and
  ended with `rest` `why` `done`. The stand-in's thoughts were more than 0, and it refused no call other than the
  guard's question (condition 24 below).
- **What "the same" means.** The two runs agree on every idea of the run: end, `again`, mode, stop kind and order,
  `left` and its band, `better`, distance from the wall to the unit, and the `rest` event's `ideas`, `better` and
  `tokens`. The tester also states whether they equal on2:
  - idea 120: `again` 100, better, `left` 3538 (`USED` band);
  - idea 121: the change of idea 62, died at order 115, 831 units from the wall, `left` 5303, not better;
  - ideas 122 to 135: given up as repeats;
  - `rest`: `ideas` 16, `better` 1, `tokens` 0.

  The tester compares the results files itself. Using the builder's `report` in place of that comparison is not
  running the step (`tester.md` step 1).
- **Stops.** A start that the guard stops, or whose first film the lab refuses, is "not run". The tester may start
  again from a fresh seed while it holds the slot, up to **four starts on the change** in all. If the tester gets fewer
  than two full runs, or two guard stops in a row, DoD 5 is "not run", the test is `fail`, and the ticket comes back to me.
- **Seen to fail.** The tester's own broken run (`seen_to_fail_stuck.py --rotation-off` on a copy of its clone) must
  give 15 ideas with no better attempt and no new place. That is the check seen to fail. Condition 9 is about
  repeating a result, not about a refusal, so it needs no broken version of its own.

If the build's changes below touch `agent/agent.py`, on2 no longer applies to the new code. Then the tester's two runs
must equal each other, and the comparison with on2 is only reported.

### 2. The fixture's range: it cannot be told, so the build must stop claiming it

The plan's records do not fix the run boundaries:

- `01-plan.md` gives the total (119 ideas, the last better one idea 40). It gives no run's first idea.
- The fixture's ideas carry no `run`.
- The story's `start` events were not read.

The builder's inference, "runs of 15, so the last four are 60 to 119", rests on two things no record shows. Every run
would have had 15 ideas, and idea 119 would have been the last idea of run 7. The arithmetic argues against it: seven
runs of 15 after the last better idea (40) would need ideas up to 145. The pm's comment also describes runs 4 to 7 as
"deaths around orders 105 to 114". Ideas 79 to 85, 95 and 98 to 100 of the fixture end at orders 124 to 134. The rule
finds its wall at order 133, not at the plan's 109.

**It does not change the replay's validity.** DoD 5 allows "a stand-in of the same shape". Ideas 60 to 119 are a
recorded stuck history:

- 60 ideas with no better attempt;
- a wall that the rule finds (2 keys, 11 ideas since idea 75);
- the best, idea 40, still dying at order 109.

Condition 13's best is unaffected: it is the last `better` idea up to the range, which is idea 40 for any range that
starts after 40.

**What the build must do (condition 25):** call the fixture what it is: "ideas 60 to 119, a recorded stuck history of
the same shape as the three runs of 2026-12-17 (DoD 5's second form)", with the shape listed above. It does not call
the fixture runs 4 to 7, in any record, file or test name. The builder does not read the show's checkout again to fix
the range. That read would cost another cross-checkout step and would change nothing that DoD 5 needs.

### 3. The guard's stops and the film refusal: the environment, as far as the evidence goes

**Guard stops (on1, on3).** The evidence points to condition 10's design meeting the guard's cache, not to the change:

- `usage_left()` and its single call site are not in the diff.
- The stand-in refused exactly one call in each stopped run (`refused: 1`). After it, the story says "Its share of
  tokens for now is used up", which is the guard's non-zero exit.
- The guard calls `claude` by name only when its cache is older than `MAX_AGE` (300 s), or when a window has reset
  since (`current()`). On the replay's `PATH` that is the stand-in, which refuses. 05 named this risk.
- on1 stopped at its **second** thought (1 thought answered, then 1 refused), 389 s after its `show start`. on3
  stopped at its first thought (0 answered), 325 s after. on2, which passed, did all its thinking in a stretch of about
  110 s.

`09-build.md` says on1 stopped "at the first thought". That is wrong for on1, and the next build record corrects it.

**What would tell them apart (condition 24):** the stand-in now counts only "refused". It should count two kinds:

- a refused call whose arguments equal the guard's question (`usage_guard.PROBE`, imported, never copied);
- any other refused call.

A stop whose only refusal is the guard's question is the cache window: environment, "not run". A refused call of any
other kind means that something in the change calls the model outside a thought. That is a fault, and the test fails.
The stand-in's two counts, together with the time of the stop, decide the cause without reading anything outside the clone.

**The film refusal (on4).** The evidence points to the environment:

- `show start` films the seeded best. That is the same input in all five starts, and four filmed it.
- The diff touches no file under `services/runner/lab/` and not `show`.
- `film.py` gives `exit` for any non-zero exit of the film's process, including its own kill on a time limit (`-9`).

A fault in the change would refuse every start from the same seed. What would tell them apart:

- the film process's exit status, if the test lab's log keeps it (`-9` is a timeout, the sign of a loaded machine);
- whether other heavy work ran on the machine at that moment;
- a repeat start from the same seed.

The 2026-12-16 decision says to revisit it when a check fails because another job ran beside it. A second film refusal
in the tester's runs is therefore reported with those three facts, and it comes back to me.

### 4. Other points in 09 that do not meet a condition

- **Condition 13, and the finish skill's rule on files read, are not met for the modes `answers` and `report`.** 09 says
  they "have no unit tests of their own". I fed `report` a results folder whose only idea line is `{"run": 1, "left":
  5}`. It crashed with `KeyError: 'number'`. A file of another shape must count as missing, never as a crash. The
  same kind of fault can occur elsewhere:
  - `report` indexes `idea['number']` and `idea['end']`, and uses `wall["at"]` when the fixture has no wall;
  - `fixture_ideas()` runs `json.loads` on `best.json` with no guard;
  - the stand-in opens `STAND_IN_ANSWERS` and `STAND_IN_COUNTS` with a plain `open`, which waits on a pipe and crashes
    on a folder.

  The fix is condition 23.
- **Condition 8 is met, with one note.** The selection run (off1) flew none of the five answers, because each repeats
  a recorded death and is refused. So the merged measure never judged them on the old best. That is acceptable: on the
  change they are refused on the old best in the same way, and they fly only on a new best, which only the rotation
  makes. The record should say this instead of "dropped none".
- **DoD 5's new best is a re-measure.** Idea 100 was recorded with `left` 99999 under the old measure, and AP-55's
  measure gives it 3538. Condition 11 allows this, and 09 says so. The reviewer should note that the "new best" comes from
  `again` together with the merged measure, and the "new place" (idea 121) from the stand-in's change on that new best.
- **The branch is behind `main`** (AP-60's retro, #74, changed the finish skill and `pm.md`). Finish step 1 merges
  `origin/main` before the push anyway. `seen_to_fail_stuck.py` reads no `main` ref, so the new "read `base`" line needs
  nothing from it.

## Conditions

Conditions 1 to 22 of `05-plan-decision.md`, with 15 as `08-plan-decision.md` words it, stand. Condition 9 stays open and goes to
the tester, as ruled above. New:

**23. Every file read by `replay_fixture.py` and the stand-in is fed the bad shapes.** This covers every mode (`live`,
`fixture`, `answers`, `report`, `seed`) and every file each reads, and the stand-in's two files. Each file gets:

- bytes that do not decode;
- valid JSON of another shape: a list, and an idea without `number`, `end` or `route`, or with them of another type;
- a folder, a pipe and a link to nowhere;
- for `report` and `answers`, a fixture with no wall.

Each case counts as missing or skipped and is said so in the output. None crashes or waits (under a 10 s limit, as
`StuckFiles` does). Each case gets a broken version in `seen_to_fail_stuck.py`: the check removed, so that it crashes
or waits. That version is seen to fail, and the build record lists it with the test that failed.

**24. The stand-in tells the guard's question from other calls.** It counts `refused_guard` for a call whose arguments
equal `usage_guard.PROBE` (imported from `.claude/hooks/usage_guard.py`, never a copy), and `refused_other` for any
other call. It still answers both with exit 1 and no output: condition 10 stands. Its text names neither switch variable
of the guard.

Tests:

- the guard's question gives `refused_guard`;
- a call without `--json-schema` gives `refused_other`.

Broken versions: every refusal counted as the guard's; the probe compared to a copy that differs.

In a replay, a `rest` with `why` `tokens` and only `refused_guard` means "not run". Any `refused_other` means `fail`.

**25. The fixture is named for what it is,** in the next build record and anywhere else, as ruled in 2: "ideas 60 to
119, a recorded stuck history of the same shape". It is not called runs 4 to 7.

**26. A new build record, `runs/AP-52/11-build.md`.** It does not rewrite 09. It records:

- conditions 23 to 25, with the broken versions of 23 and 24 and the tests that failed;
- on1's stop at its second thought;
- the note on condition 8 (ruling 4);
- on4 as "film refused (`exit`), environment suspected", with the film's exit status if the test lab's log kept it.

It says whether `agent/agent.py` changed, because that decides whether on2 stays the reference (ruling 1). The record
moves condition 9 to the tester, citing this decision. Then the finish skill starts as usual.

## Commands checked against the hooks and the agents' rules

| Command (who runs it) | `.claude/hooks/` | Agent's rules |
|---|---|---|
| `python3 -B services/runner/seen_to_fail_stuck.py` and `python3 -B services/runner/test_show.py` (builder, light) | `usage_guard.py`: neither switch named. `private_data.py`: not `gh`, no private list or token folder. `show_checkout.py`: Edit and Write on the show's checkout only; these run in the builder's own worktree | Light under the 2026-12-16 decision: no container, no show |
| `python3 -B services/runner/replay_fixture.py seed` in a fresh copy of the tester's clone (tester) | none applies | `tester.md` step 3: copies of its own clone |
| `LAB_NAME=agent-percent-lab-<suffix> AGENT_PERCENT_PORT=<port, not 8018> sh ./show start`, then `show think 15` with the stand-in first on `PATH` for `think` only, both started as `setsid bash -c 'echo $$ > <pid file>; exec ...'`; `show stop` from the same copy (tester) | no switch named; no `gh`; not the show's checkout | Heavy: only with the caller's word that the slot is free (`tester.md` step 3). Stopped by pid file and `show stop`, never `pkill -f`. No outside service: the stand-in answers the thoughts, and the guard's own question is refused (condition 10) |
| `python3 -B services/runner/seen_to_fail_stuck.py --rotation-off <copy>`, then the replay as above (tester) | none applies | Its own copy; heavy as above |
| `docker ps --all --filter name=<its LAB_NAME> --quiet`; `docker inspect --format '{{.Id}} {{.State.StartedAt}}' agent-percent-lab` (tester) | not hooked | A read-only look, which `tester.md` allows because the items concern the live agent; nothing started, stopped or written there |
| Reading its own copies' `results/ideas.jsonl`, `story.jsonl` and the stand-in's counts to compare the runs (tester) | none applies | Its own clone |

These are the commands of 05, unchanged, plus the comparison. The hooks have not changed since 05 was checked.

## Heavy slot

- **The next step does not need it.** Conditions 23 to 26 are code, unit tests, broken versions and a record. All of
  it is light and may run beside other work. The builder makes no further replay.
- **The test stage needs it.** The tester's replay runs need the slot: at most four starts on the change and one broken
  run. Each holds the slot from `show start` until the container check after `show stop`. The tester runs first and
  alone in the slot (finish skill step 2). If the reviewer repeats a run, it starts after the test record is in and
  then holds the slot.

## What would make me revisit

Every point of 05's and 08's lists stands. Whoever sees one of these brings it back before the line goes on, and the
reviewer treats one that came true without a later ruling as blocking:

- The tester's two full runs differ from each other, or, with `agent.py` unchanged since `09-build.md`, from on2.
- The tester gets fewer than two full runs in four starts, or two guard stops in a row.
- A replay shows any `refused_other` (condition 24).
- The lab refuses a first film again. The record brings its exit status and what else ran on the machine then.
- Condition 23's bad shapes need a change to `agent/agent.py`'s readers that its own tests (`StuckFiles`) did not
  already cover.
- Anything in the build would make the fixture something other than ideas 60 to 119 of the committed file.

## Evidence

- Stories of the kept results:
  - on1: `start` at 1797954493.01; `stuck` mode `again`; idea 120 (`again`, better); one `question`, then `rest`
    `tokens` at 1797954882.9. Counts `{"thoughts": 1, "refused": 1}`.
  - on3: `start` at 1797955892.37; idea 120 the same; `rest` `tokens` at 1797956217.37, with no `question` before it.
    Counts `{"refused": 1}`.
  - on2: `rest` `done`, `ideas` 16, `better` 1, `tokens` 0, `uncounted` 0. Counts `{"thoughts": 58, "ideas": 43}`.
    `ideas.jsonl`: 120 `again` 100, `left` 3538, better; 121 `left` 5303, not better.
  - off1: `rest` `done`, `ideas` 15, `better` 0, `tokens` 0.
  - on4: `start`, `attempt` better, `rest` `away`, then `stopped` "the film is refused (exit)" 15 s later. No stand-in
    counts.
- Every run's first `start` is `show start`'s own (limit 0, `rest` `away` "Nobody is connected."). `agent.py` line 788,
  and `show think` starts the second one. This is not a fault.
- `.claude/hooks/usage_guard.py` `current()`: it asks again when `now - asked >= MAX_AGE` (300) or a window has reset
  since. `ask()` runs `PROBE`, whose first element is `claude`, found by `PATH`.
- `services/runner/agent/agent.py`: `usage_left()` at lines 118 to 126, called once at line 177. `git diff base...HEAD`
  shows no changed line in it.
- `services/runner/lab/film.py`: `refused_result` returns `exit` for any non-zero code; the process is killed with
  `-9` on its time limit.
- The fixture's ends at orders 124 to 134 (ideas 79 to 85, 95, 98 to 100) against the pm's "orders 105 to 114".
  Exact repeat 116 of 110 is in it, matching `01-plan.md`.
- The `report` crash, run in a scratch folder outside the clone, with `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`:
  `KeyError: 'number'`, exit 1. The folder was removed afterwards.
- `git diff --stat base...HEAD`: 19 files, none under `services/runner/lab/`, `show` unchanged.
- `python3 tools/check_private.py files` in the clone after writing: exit 0, nothing refused. It warned that the
  private list is missing in this clone, so names were not checked; this record names no person.

## Decisions and open points

- Condition 9: open. The tester's two full runs close it at the test stage, in the heavy slot. No builder re-run.
- The fixture is ideas 60 to 119, "a stand-in of the same shape". "Runs 4 to 7" is not shown and is dropped.
- The stops and the film refusal point to the environment. Condition 24 makes the next stop tell its cause.
- Changes before the finish: conditions 23 to 26, all light.

## Workflow observations

- A condition that calls a cut run "not run" also needs to say how many starts a role may make and what then. 03 and 05
  said "twice in a row" only. Two stops out of three, not in a row, left the builder without a rule.
- The usage guard finds its question's program by `PATH`. Any stand-in or shadow on `PATH` changes the guard's input,
  in both directions: it can make the guard deny, or feed it. If the probe used a fixed path, that would be a
  tightening; it is for the retro to weigh. It would also make the replay call the real model for the guard's question,
  which `tester.md` ("never call an outside service") would then have to address.
- "No unit tests of their own; the replay runs are their use" is the shape of an untested reader. A build record that
  says this about a mode that reads files has found a gap in its own condition 13, not an exemption.
