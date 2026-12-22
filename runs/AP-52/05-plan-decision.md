---
ticket: AP-52
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 5c9d27b11d47ff46d02169df9c4e9ec378da18e2
model: opus
tokens_out: total 168072
started: 2026-12-22
ended: 2026-12-22
---

## Summary

I rechecked the approval in `03-plan-decision.md` against `main` as merged now (AP-55, AP-25, AP-60, AP-63). It stands,
with conditions 1 to 14 amended where the merges changed things, and 8 new ones (15 to 22). The plan needs an addendum,
not a rewrite. Before the addendum and before any code, the developer reads the live results for any attempt with `left`
99999 since AP-55's deploy. That read is condition 15. If it finds one, the build waits for AP-55's decider.

This record is numbered 05 because `04-pm.md` already exists. It is the latest `*plan-decision.md` of the ticket, and it
replaces 03 wherever the two differ.

## What was done

Read on the commit above:

- the ticket with all its comments, including the pm's note of 2026-12-22 that the planner first checks the live results
  for `left` 99999 past the red door;
- `01-plan.md`, `02-compliance-plan.md`, `03-plan-decision.md` and `04-pm.md`;
- from `runs/AP-55/`: `13-plan-decision.md`, `15-close.md` and `16-deploy.md`;
- `.claude/rules/RULES.md`, `CLAUDE.md` and **`.claude/skills/finish/SKILL.md`**, the first paragraph checked
  point by point (below);
- `docs/workflow.md` (its diff since the plan), `docs/decisions/2026-12-16-one-heavy-build-light-beside.md`, and
  `.claude/agents/tester.md` and `reviewer.md`;
- the four hooks in `.claude/hooks/` and `.claude/settings.json`;
- in `services/runner/`: `agent/agent.py` (whole), `lab/lab.py` (whole), `README.md`, `show` (start and think), the
  header and test-show rule of `guard`, the `Page` class of `test_show.py`, and the header of `page_layout_browser.mjs`;
- in `services/web/live/index.html`: the live screen's markup and `take()`.

`git diff --stat` from the plan's commit (8098534) to this one shows these files unchanged: `agent/agent.py`,
`lab/pilot.py`, `lab/search.py`, `lab/level.py`, `show` and `guard`. Since the plan, `lab/lab.py` changed (AP-55), and
`ways.py`, `seen_to_fail_judge.py` and the README's measure paragraph are new. The page has grown the Lab and CV screens.
Its live screen still has `#goals` above the map, `#mind`, and `take()` with the same events.

I did not read the live results, started nothing, and called no outside service.

## What the merges changed for this plan

| Change on `main` | Effect on the plan |
|---|---|
| AP-55: `USED = [3, 17, 32, 34]`. With no way under `USED`, `left` is every group's way plus `CLOSED = 50000`. With no way at all, `NO_WAY = 99999` | As the Definition of Done that 03 wrote, so condition 2 needs no addendum on the measure. `left` now has three bands, so the rule's "further along" must compare by the judge's score (condition 17) |
| AP-55 `13`: opening every group can cut a way (start to blue key) | The plan's `around` mode asks for a way "with every group opened". That can find no way where `USED` finds one (condition 16) |
| AP-55: the measure is `Lab.far` | The plan's first mode is also called `far`. One word for two things in the README and the code: the mode is renamed (condition 4) |
| AP-55 deployed 2026-12-22 10:42:57 UTC; the pm asks the next lab planner to look for `left` 99999 | The live read comes first (condition 15) |
| The merged measure judges some recorded wall ideas better | Condition 8's stand-in, built from changes of wall ideas, can now leave the wall by itself, so the broken replay could pass (condition 8) |
| `docs/workflow.md` stage 6: the plan and the decision name the finish skill as read | `01-plan.md` does not, so an addendum is needed (condition 18) |
| The finish skill now says: broken versions applied by a committed script; a stop that is faked counts that it fired; a limit lists what grows against it; a list of what is bad needs a reason | Conditions 19 to 21 |
| The page is `services/web/live/index.html`; `Page` in `test_show.py` is skipped without `node`, while `LabPage` and `CvPage` fail without it | Condition 22 |
| AP-25, AP-60, AP-63 | No overlap with this plan's files beyond the page, which they change only on the Lab and CV screens |

**Two problems in 03's conditions themselves:**

- **Condition 10 cannot hold as written.** A stand-in `claude` first on `PATH` is also what the usage guard runs when its
  cache is older than five minutes (`usage_guard.py`, `ask()` runs `claude` by name, and the agent's `usage_left()`
  inherits the agent's `PATH`). A stand-in that answers the guard's question poisons the guard's shared cache for every
  session, which loosens the guard. A stand-in that answers nothing makes the guard deny.
- **Condition 14 cannot happen.** The retro runs before the merge (finish skill, step 3), so it cannot read a live run
  after the deploy.

## The plan against the first paragraph of the finish skill

| Point of the paragraph | Plan, with this decision |
|---|---|
| `move in-progress` only after a compliance clearance | `02` clears 01. The addendum needs a new light look (condition 18), because `board.py check_plan` refuses a plan newer than its clearance |
| A gate allows the good and denies the rest; a list of bad needs a reason | The repeat refusal is a list of known deaths. Its reason is recorded (condition 21) |
| One row per case, each with its broken version | Plan table, plus conditions 5, 6, 7, 16, 17 and 20 |
| Broken versions by a committed script: `python3 -B`, `PYTHONDONTWRITEBYTECODE=1`, exact text that occurs once | Not in the plan: condition 19 |
| A faked step counts that it fired | Not in the plan: conditions 10 and 19 |
| Each limit lists what grows against it | The `STUCK` cap and the prompt cap (condition 7). The re-flies are at most 3 (constant). The history and its idea numbers grow (condition 7's many-wall-ideas row). A clock step is condition 20. Two `show think` runs at once are already refused by `agent.pid`, which this plan does not change |
| Every file read is fed undecodable bytes, another shape, a folder, a pipe and a dangling link | Plan's table; the new script's reads are condition 13 |
| Each item's check runs in the tester's clone with its own permissions; commands checked against the hooks and the agent's rules | Below, under "Commands checked" |
| No item that only a deploy can prove | None. Condition 14 is not an item and gates nothing |
| Figures the pass rests on are measured | 10 and 5 were measured on this machine (01). 256, 3 per mode, 3 re-flies and depth 10 are definitions, not thresholds of a pass. The replay's time is an estimate, and no pass rests on it |
| Steps that touch another checkout are marked | The live read and the fixture read the show's checkout, read-only (conditions 13 and 15) |

## Conditions

Conditions 1 to 14 replace those of `03-plan-decision.md`. A condition whose text is not repeated here stands as written in
03.

| # | Status now |
|---|---|
| 1 | **Met.** `04-pm.md` exists; AP-55 was filed, merged as a0e387e and deployed (`16-deploy.md`) |
| 2 | **Holds, amended** (below) |
| 3 | **Holds, amended** (below) |
| 4 | **Must change** (below) |
| 5 | **Holds.** `pilot.py`'s stop texts are unchanged since the plan |
| 6 | **Holds.** `search.py` is unchanged and still unseeded |
| 7 | **Holds** |
| 8 | **Must change** (below) |
| 9 | **Holds, amended** (below) |
| 10 | **Must change** (below) |
| 11 | **Holds, amended** (below) |
| 12 | **Holds, amended** (below) |
| 13 | **Holds, amended** (below) |
| 14 | **Must change** (below) |

**2. (amended)** Part A stays out of this ticket's diff. The diff does not touch these:

- in `lab/lab.py`: `judge`, `far`, `USED`, `CLOSED`, `NO_WAY` and `look`;
- `ways.py` and `seen_to_fail_judge.py`;
- the README's paragraph "How far an attempt got (AP-55)".

The merged measure is the one 03 wrote, so no addendum is needed on its account. If the build finds it must change any
of these files, it stops and comes back to me.

**3. (amended)** Condition 3 of 03, plus two things:

- check 1d also reads the constants of the renamed mode (condition 4);
- the page checks of this ticket run in a class that fails when `node` is missing, as `LabPage` does (condition 22).

**4. (changed)** The re-fly mode is not called `far`, because `Lab.far` is now the measure. Call it `again`, or another
word that is not a name in `lab.py`. The README, the story's `mode` and the page use that word. Otherwise condition 4 of
03 stands:

- a re-fly that is judged better is written to `best.json` and recorded;
- check 2b asserts the write;
- broken version: the file is not written.

**8. (changed)** The stand-in model must be unable to leave the wall by itself **under the merged measure**.

- Its answers are fixed and committed. Each is the change of a recorded fixture idea that ended within `WALL_RADIUS` of
  the wall, with `search_seconds` 0. When the code sets `replace_from`, the orders are taken as given. The stand-in
  never reads the map.
- The builder selects the answers with the broken version of condition 11 (rotation off), run on the merged measure.
  Any answer that this run judges better, or that ends more than `WALL_RADIUS` from the wall, is dropped. The run is
  then repeated until 15 ideas give no better attempt and no new place.
- The build record lists the dropped answers by fixture idea number.
- If fewer than 5 answers are left, this comes back to me before the replay is used as proof.

**9. (amended)** Condition 9 of 03, plus: each run of the replay starts from results freshly seeded from the committed
fixture. No run starts from what an earlier run left behind.

**10. (changed)** The usage guard is neither bypassed nor fed by the stand-in.

- The stand-in answers only calls that carry `--json-schema` (the agent's thoughts). It answers any other call,
  including the guard's question, with exit code 1 and no output. It never prints a rate-limit event.
- It counts the thoughts it answered and the calls it refused, in a file of the run. The replay record asserts that
  the thoughts were more than 0, and states the refused calls.
- The stand-in's `PATH` is set only in the environment of the replay's own `show think` command, never exported in
  the session's shell. `XDG_CACHE_HOME` is not changed.
- The guard reads the shared usage cache that the session's own hook keeps fresh. Whoever runs the replay makes a tool
  call at least every 4 minutes while waiting.
- If the guard stops the replay (a `rest` event with `why` `tokens`), the result is "not run", never "passed".
- The commands of the replay do not name either of the guard's switch variables. The usage hook denies such a command.

**11. (amended)** Condition 11 of 03, plus: the record gives the `left` of the result and which band it is in
(`USED`, the fall-back from 50000, or 99999).

**12. (amended)** The heavy checks are the replay runs only. The walker check went to AP-55 and is done. The section
"Heavy slot" below lists them. Each test show:

- is stopped with `show stop`, from the same clone and with the same `LAB_NAME` and port;
- is then checked with `docker ps --all --filter name=<its LAB_NAME> --quiet`, which must print nothing;
- leaves the public lab container `agent-percent-lab` unchanged: its id and start time are read with `docker inspect`
  before and after, and are the same, or a deploy explains the difference.

**13. (amended)** Compliance's five fixture conditions and condition 13 of 03 stand. In addition:

- **The fixture's `best.json`** is `{"route": ...}` with the route of the last idea with `better: true` within runs 1 to
  7. It is never the show's present `best.json`, which may have moved since AP-55's deploy.
- **The script** (named here `services/runner/replay_fixture.py`; another name is fine if the record says so) is
  committed. It opens a file only when it is a regular file, without following a link, and only for reading. It never
  writes outside the clone.
- **Its tests** feed each file it reads the shapes of the finish skill: undecodable bytes, another shape, a folder, a
  pipe and a dangling link. A file that cannot be read counts as missing. It never crashes and never waits.
- **Marking:** every run of it against the show's checkout is marked in the build record as "reads another checkout".

**14. (changed)** This is not part of the pass and not a Definition-of-Done item.

- AP-52's deploy record (the coordinator's, as AP-55's `16-deploy.md`) names under "Next" the first live run of 15 ideas
  after the deploy.
- After that run, the coordinator runs the script of condition 13 against the show's `story.jsonl`, read-only, in a mode
  that prints counts only:
  - whether a `stuck` event came, and which modes ran;
  - the run's tokens from its `rest` event, against the 500,017 to 549,484 measured before.
- It adds the output to the deploy record.
- A run above 561,484 tokens (549,484 plus the plan's +12k), or a stuck spell in which no mode changed, is input for the
  `pm`'s next pick.

**15. (new) The live read, first.** It comes before the addendum and before any code. The **developer** of AP-52 runs
it, as light work.

- **What is read:** only `~/show/agent-percent/services/runner/results/story.jsonl`, the public show's story, opened
  read-only as condition 13 says. Nothing in that checkout is written. The step is marked "reads another checkout".
- **What is counted:** events with `kind` `attempt` and `at` at or after 1797936177 (2026-12-22T10:42:57Z, the end of
  AP-55's deploy in `16-deploy.md`), and `withdrawn` not true.
- **What is printed:** counts only, with no routes, texts or places:
  - the number of such attempts;
  - their count by keys held (0, 1, 2, finished) and `left` band (up to 49999, 50000 to 99998, 99999);
  - how many had `better` true;
  - the `id` of each attempt with `left` 99999.
- **The command,** run alone from the developer's clone (the script of condition 13 in a `live` mode):
  `python3 services/runner/replay_fixture.py live ~/show/agent-percent/services/runner/results/story.jsonl`
- **Result:** the addendum quotes the output.
  - Any attempt with `left` 99999 goes to AP-55's decider first. This applies with two keys (past the red door, as
    the pm asks), and also with fewer keys, as `13` of AP-55 asks.
  - AP-52's build does not start until that ruling.
  - If the ruling changes the measure, the addendum follows it, as condition 2 says.
- **Who checks it:** the reviewer checks by reading that the script reads only that file, in that way. It does not need
  to run the command again; the read proves no Definition-of-Done item. The tester does not run it.

**16. (new) The `around` look follows the measure's order.** It asks for a way with the groups of `USED` first, and with
every group only when there is no way with `USED`, as `Lab.far` does.

- The agent takes the numbers from `lab.USED`, imported or read from that one place, never from a second copy.
- A light check covers two cases:
  - with a stand-in walker that has a way under `USED` and none with every group, the prompt gets the `USED` way;
  - the agent's list equals `lab.USED`.
- Broken versions, one row each: every group is asked first; the list is a copy that differs.

**17. (new) "Further along" is the judge's order.** A stop ends the stuck spell as "further along" only when the lab's
score order (`[keys, -left]`) puts it above the wall's stops, and it lies more than `WALL_RADIUS` away.

- A `left` of 99999 is never "further along" than a measured `left`.
- The README says that ideas recorded before AP-55's deploy carry the old measure's `left`.
- One row in check 1c: a stop more than 256 units away whose `left` is in the fall-back band, while the wall's stops
  are under `USED`, does not end the spell. Broken version: compare by distance alone.

**18. (new) A plan addendum before the build.**

- The developer writes `runs/AP-52/06-plan.md`. It names `.claude/skills/finish/SKILL.md` as read, quotes the output of
  condition 15, and takes over the conditions of this record. It is a short addendum, not a new plan.
- Compliance makes a light look at it in `07-compliance-plan.md` (`board.py move in-progress` needs a clearance newer
  than the latest plan).
- An addendum that departs from these conditions comes back to me. One that only adopts them and quotes the read needs
  no new decision.

**19. (new) Broken versions and fakes, as the finish skill says.**

- Each broken version of the plan's table, and of conditions 4 to 8, 16, 17 and 20, is applied by a script committed
  with the change. Each is an exact text replacement asserted to occur once, run with `python3 -B` and
  `PYTHONDONTWRITEBYTECODE=1`. The build record lists each with the test that failed.
- The stand-in model and the stand-in lab of the unit tests count how often they answered, and each test asserts the
  count.

**20. (new) A run is a number, not a clock.** Each idea's `run` is a whole number, one more than the largest in the
history at each `start`. Check 4a includes a clock that steps back between two runs, and the sums stay per run.
Broken version: `run` is the start time, and the two runs merge.

**21. (new) The reason for a list of known deaths.** The README states why the repeat refusal is a list of what is bad:

- it is a cost filter, not a safety gate;
- a missed repeat costs one idea and no harm;
- a repeat it refuses wrongly is prevented by conditions 5 and 6.

**22. (new) The page.** The line and the ring are in `services/web/live/index.html`, on the live screen under `#goals`.

- They are written only with `textContent`.
- No browser run is required. The `Page` harness through `node` proves DoD 2's line, and AP-21's layout check measures
  only the nav and the statement.
- The new page checks fail, and do not skip, when `node` is missing.

## Commands checked against the hooks and the agents' rules

| Command (who runs it) | `.claude/hooks/` | Agent's rules |
|---|---|---|
| Condition 15's `python3 services/runner/replay_fixture.py live ~/show/...` (developer) | `usage_guard.py`: names no switch. `private_data.py`: no `gh`, and neither the private list nor the token folder. `show_checkout.py`: governs Edit and Write only, and this is a read. `merge_email.py`: not a merge | The developer has no agent file. The finish skill requires a step that touches another checkout to be marked, and it is |
| Tester: `git rev-parse HEAD:services/runner/lab`, then `docker images --filter label=agent-percent.lab-tree=<that tree> --quiet` must print an id. If it prints nothing, the replay is "not run", because the image build could download packages (AP-59) | `rev-parse` is in `private_data.py`'s git list; docker is not hooked | `tester.md` allows it in its own clone. A download would call an outside service, which is why it is "not run" |
| Tester: the committed seeding command (fixture into the clone's own `results/`) | none applies | Its own clone only |
| Tester: `show start`, then `show think 15` with `LAB_NAME=agent-percent-lab-<suffix>` and a port other than 8018, both detached as `setsid bash -c 'echo $$ > <pid file>; exec ...'`, the stand-in on `PATH` for `think` only | No switch named; no `gh` | Heavy, so only when told the slot is free. `guard` allows a test show from any checkout with both variables. It is stopped by `show stop` and the pid file, never `pkill -f`. No outside service (conditions 10 and the image check) |
| Tester: the committed broken-version script (condition 19), then the restore | none applies | `tester.md` step 3: copies of its own clone |
| Tester: `docker ps --all --filter name=<its LAB_NAME> --quiet` and `docker inspect --format '{{.Id}} {{.State.StartedAt}}' agent-percent-lab` | not hooked | A read-only look at the live service, which `tester.md` allows because the items concern the live agent |

## Conditions for the tester (replace those of 03)

- **8 to 12:** run the replay with search off, from freshly seeded results, using the commands above. Do it twice on the
  change (condition 9) and once on the broken version "rotation off" with the committed script (condition 11).
  - State the guard's answers, the stand-in's counts, the band of the result and what gave it.
  - Needs the heavy slot. An image that is not in the cache, or a guard stop, means "not run".
- **4 to 7, 16, 17, 20:** the light checks and their broken versions in `test_show.py`.
- **3 and 22:** check 1d. Run the page checks with `node` present, and state its version.
- **13:** the fixture script's bad-shape checks, in its own clone. Do not run it against the show's checkout.

## Heavy slot

The build needs the heavy slot only for the replay runs:

- the builder's selection runs of condition 8 (rotation off, possibly several);
- the builder's two runs on the change (condition 9);
- the tester's runs (two, plus the broken one);
- the reviewer's, if it repeats one.

Each holds the slot from `show start` until the container check after `show stop`. That covers the image build from the
cache, the lab container, the first film and 15 ideas.

Everything else is light and may run beside other work:

- the live read and the fixture read (file reads);
- the addendum and compliance's look;
- all code, the unit tests and the `node` page checks.

No browser, no walker container and no real model run is part of the pass.

## What would make me revisit

Whoever sees one of these brings it back before the build goes on. The reviewer treats one that came true without a
later ruling as blocking.

- Condition 15 finds an attempt with `left` 99999 after the deploy, and AP-55's decider changes the measure.
- The build needs to change a file that condition 2 keeps out.
- After condition 8's selection, fewer than 5 stand-in answers stay at the wall. Then the replay needs a stand-in history
  of the same shape, which DoD 5 allows, and I decide its shape.
- The broken replay (rotation off) cannot be made to fail. Then DoD 5 has no check that was seen to fail.
- The lab image for the test show is not in the cache, or the usage guard stops the replay twice in a row.
- The two replay runs of condition 9 differ.
- The first live run after the deploy shows a stuck spell in which no mode changed, or tokens above 561,484
  (condition 14). This goes to the `pm` first.

## Evidence

- Measure constants: `services/runner/lab/lab.py` lines 25 to 28. `Lab.far`: lines 129 to 139. `look`'s way with the
  caller's `opened`: line 221.
- The agent's guard call: `agent/agent.py` lines 92 to 100. The guard's question runs `claude` by name:
  `.claude/hooks/usage_guard.py`, `PROBE` and `ask()`.
- `lines()` still tests `path.exists()` (line 184). `run()` still does not catch `IsADirectoryError` (lines 427 to
  434). The plan's file fixes still apply.
- `show start` builds the image tagged with `LAB_NAME` and the lab-tree label (lines 195 to 199), and `think` runs the
  agent from the clone (lines 235 to 241).
- AP-55's deploy ended at 2026-12-22T10:42:57Z (`runs/AP-55/16-deploy.md`). `date -u -d 2026-12-22T10:42:57Z +%s` gives
  1797936177.
- `python3 tools/check_private.py files` in the clone, after writing: exit 0, nothing refused. It warned that the private
  list is missing in this clone, so names were not checked; this record names no person.

## Workflow observations

- A decider's condition that names a later stage (the retro) must be checked against the order of the finish skill. 03's
  condition 14 was not.
- A stand-in program placed first on `PATH` replaces every program of that name that the code under test runs, the
  guard's included. Conditions with a stand-in should name every caller of the program it replaces.
