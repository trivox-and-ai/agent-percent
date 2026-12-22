---
ticket: AP-60
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 4935b42a82335987d36f475f9a70f72c7280743c
model: opus
tokens_out: total 106786
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Approved again, with amended conditions 14 to 19. These replace the parts of conditions 4, 5, 6 and 12 and plan §4 that rest
on AP-25's approved plan rather than its merged code. All three differences the build found are changes of meaning. All
three can be settled here without a new plan, because they touch only how `labWork` reads the file, and the table,
colours, layout, heavy run and checks A to J stay as decided. The rulings: (1) a ticket is in work when any `work` item of
an agent at work names it; (2) the page knows AP-25's 15 stages, and maps each to "in progress" or "in review"; (3) the
file marks work only when `state` is `working`, so the decision of 2026-12-17 on `tokens` (question 5, condition 4) is
reversed. Compliance need not look at the plan again.

## What was done

Read `.claude/rules/RULES.md`, `CLAUDE.md` and `.claude/skills/finish/SKILL.md` (read in full). Read the ticket
`board/in-progress/001-AP-60.md` with its comments and `runs/AP-60/04-plan.md` to `08-build.md`. Read AP-25's merged
`tools/devstate.py`: the constants, `state()`, `begin`/`end`, `usage()` and the default folders. Read the `World` fixture
and the `tokens` cases of `tools/tests/test_devstate.py`, and `runs/AP-25/07-build.md` ("The file's keys, for AP-32 and
AP-60"). Read the `#dev` block of `services/web/live/index.html` (`devRender`, `devRead`), the CI steps in
`.github/workflows/ci.yml`, the four hooks in `.claude/hooks/` and `.claude/agents/tester.md`. I checked each of the
build record's three claims against the code. Nothing was built, started or run beyond `git`, `grep` and `sed`.

## Evidence

- **`work` list.** `state()` builds `work_of.setdefault(marker["role"], []).append({"ticket", "title", "stage",
  "action", "since", "next", "expected"})`. It then sets `agent["work"] = work_of.get(agent["name"], [])` and
  `agent["at_work"] = bool(agent["work"])`. The speedrun agent's entry has `at_work` from the operational state and
  `"work": []`. One role can hold items on several tickets, and one ticket can be held by several roles. The build record is right.
- **Stages.** `STAGES` has 15: `product-review, architecture, design, test-intent, plan, compliance-plan,
  plan-decision, decision, build, compliance, review, test, retro, close, deploy`. `begin` and `markers()` accept every
  one of them. `DECIDED` puts `decision` under the Plan row. In the `finish` skill, `close` runs inside the pull request,
  after the retro and before the merge (steps 3 to 6). The build record is right.
- **`tokens`.** `state()` computes `working` before and apart from the token test, so `work` and `at_work` are kept
  when `state` is `tokens` (`test_tokens_win_over_working`). AP-25's build record states the consumer reading: "with
  the file missing, stale ... or `state` not `working`, no agent is named". This contradicts condition 4. The build record is right.
- **The hook.** `devRead()` ends with `if (answer && answer.updating) return; devRender(answer);`, as the plan assumed.
  The one-line hook of plan §4 and condition 5's expiry still fit.
- **AP-61.** The plan's board rule reads `item.status` for `in-progress`/`in-review`. This still holds with AP-61's columns
  from pushed branches. One fact in the plan is out of date: "`main` never holds" a ticket in progress. It changes no rule.
- **Commands set below**, checked against the hooks and `tester.md`:
  - The commands are `python3 -B services/runner/test_show.py`, `python3 -B tools/tests/test_devstate.py` and
    `python3 -B runs/AP-60/seen_to_fail.py`.
  - None of them is a `git`/`gh`/shell-wrapper call that `private_data.py` inspects. None writes in the show's checkout
    (`show_checkout.py`). None merges (`merge_email.py`), and none names a usage switch (`usage_guard.py`).
  - The fixture of condition 17 calls `devstate.state()` with every folder given, as `World.given()` does, so the
    default markers' and cache folders are never read. `usage()` only reads a `usage.json` that the fixture writes, and
    makes no model call.
  - No case calls an outside service or pushes, which the tester's rule 3 forbids.

## Rulings on the three questions

1. **The `work` list.** The reading is the one AP-25 documented for AP-60. For each entry of `agents` with `at_work ===
   true` and an array `work`, each object item whose `ticket` matches `LAB_KEY` names that ticket as in work, at that
   item's `stage`, by the entry's `name`.
   - Several items on one ticket show all their stages and all their agents. Showing one stage would hide what the
     `finish` skill really runs: compliance, review and test at once. Showing "the latest" would need an order the file
     does not give.
   - The speedrun agent (at work, empty `work`) marks nothing.
   - This is a change of shape, not a rename, so it goes into `labWork` itself and not only into `LAB_DEV`.
2. **The five extra stages.** The page's stage constant holds AP-25's 15, no more and no fewer, and check C proves
   that against the writer's own `STAGES`.
   - `architecture`, `design`, `test-intent` and `decision` come before the build. They read "in progress", like the
     plan's other early stages.
   - `close` comes after the retro and before the merge, inside the pull request. It reads "in review", like `retro`,
     for the reason question 4 of `06` gave.
3. **`tokens`.** Condition 4 is withdrawn. The file marks work, a stage or an agent only when `state` is `working`.
   - With `tokens`, a row is marked only by the board, and it shows its status with no stage and no agent.
   - Reasons:
     - AP-25 merged with this reading written down as the contract for AP-60 and AP-32. Two Lab views that read one
       file must not disagree about who works.
     - `#dev`, directly above the table, already says "Development waits for some tokens until HH:MM UTC.". A row that
       names an agent in that state claims a running agent that is not running. The words "waiting for tokens" next to
       the agent were a patch on that claim, not a fix.
     - Since AP-61, the board's own column (from the pushed branch) still marks the ticket in progress or in review,
       so the row does not lose its highlight. It loses only the stage and the agent for the wait.

## Amended conditions

Conditions 1 to 3 and 7 to 13 of `06-plan-decision.md` stand. Condition 1's order is met: AP-25 is on `main`. The
conditions below replace condition 4 entirely, and the named parts of plan §4 and §5 and of conditions 5, 6 and 12. Where
plan text and these differ, these win.

14. **Reading the file (replaces plan §4 step 2).** `labWork` uses the file only if it is fresh by condition 5 and
    `state.state === "working"`. For each entry of `state.agents` that is an object with `at_work === true` and
    `Array.isArray(work)`, each item of `work` that is an object and whose `ticket` fully matches `LAB_KEY` counts for
    that ticket. Items whose `ticket` does not match are skipped, and an entry whose `work` is not a list adds nothing.
    - `stage` is shown if it is in the page's stage constant (condition 16). Otherwise the line says "stage not known".
    - `name` is shown only under the plan's role-name rule (`^[a-z][a-z0-9-]{0,39}$`). Otherwise it is dropped and
      nothing replaces it.
    - Stages and agents are each shown once, in the file's order, joined by ", ". There are at most 5 of each, and any
      more give the fixed words "and N more".
    - `LAB_DEV` names the fields `agents`, `at_work`, `work`, `ticket`, `stage` and `name`.
15. **Status from the file (replaces plan §4 step 3).** When the board says `in-progress` or `in-review`, its word wins,
    and the file adds stages and agents. Otherwise a ticket named by the file reads "in review" if any of its stages
    maps to "in review", else "in progress". Rows of the closed table are never marked from the file (condition 6).
16. **Stages (replaces the "ten record stages" in plan §4, §5 and condition 6).** One page constant maps each of the 15 stages of
    `tools/devstate.py` to one word:
    - `product-review`, `architecture`, `design`, `test-intent`, `plan`, `compliance-plan`, `plan-decision`, `decision`
      and `build` map to "in progress";
    - `compliance`, `review`, `test`, `deploy`, `retro` and `close` map to "in review".

    A light test asserts that the constant's keys equal `devstate.STAGES` as a set, imported from the real module, and
    that every value is one of the two words. Broken versions: `close` removed from the constant; `decision` mapped to a
    third word.
17. **Check C, on the merged writer (replaces check C's fixture).** In `test_show.py`, a fixture made the way
    `tools/tests/test_devstate.py`'s `World` makes one calls `devstate.state()` with every folder argument given:
    repository, work, proc, markers, cache, monitor and results. No default folder is touched and no outside service is called.
    The result is written with `devstate.publish()` into the fixture's results folder, then fed to `labWork` and the
    renderer as `{"age": 0, "state": <file>}`. Cases:
    - (a) a session, `begin AP-900 build developer`: the row is in work, "in progress", "build", "developer";
    - (b) `begin` of `compliance`/`compliance`, `review`/`reviewer` and `test`/`tester` on one ticket: "in review",
      three stages, three agents, in the file's order;
    - (c) one role on two tickets: both rows are marked, and that agent is named on each;
    - (d) usage over the limit with a marker open (`state: tokens`): no file-based mark, no stage and no agent; a board
      `in-progress` row shows its status only;
    - (e) no session (`resting`): no file-based mark.

    Broken versions: the page reads `ticket` from the agent entry instead of from `work` items; `at_work` ignored;
    `tokens` treated like `working`.
18. **The H cases, rewritten for the merged shape (replace H(1), H(4), H(5) and H(9)).**
    - H(1), H(4) and H(5) are restated on `work` items.
    - H(9) becomes: `tokens` with an agent at work, so no agent line and no stage line; its broken version is
      `tokens` rendered like `working`.
    - New light cases:
      - the speedrun agent at work with an empty `work`: nothing marked;
      - `work` not a list, and an item that is not an object: skipped, no error;
      - an item's `ticket` not matching `LAB_KEY`: skipped;
      - seven agents on one ticket: 5 names and "and 2 more".

    Broken versions: the cap removed; the `Array.isArray` guard removed (the test sees a thrown error).
19. **Condition 5's derived value** is `{key: status, stages, agents}` (the `waiting` field is gone). Condition 12's list
    of broken versions reads "2, 3, 5, 6, 9, 16, 17 and 18" in place of "2, 3, 4, 5, 6 and 9". The build record repeats
    the plan §5 diff against these names, and quotes condition 16's set comparison passing.

Commands the tester runs for these, in its own clone:
- `python3 -B services/runner/test_show.py`
- `python3 -B tools/tests/test_devstate.py`, to show that the writer the fixture uses is unchanged and green
- `python3 -B runs/AP-60/seen_to_fail.py`

All three are light. None is refused by a hook, and none needs an outside service.

## Decisions and open points

- **Decision: approved-with-conditions.** Conditions 1 to 3 and 7 to 13 of `06` stand, and 14 to 19 are added. Condition
  4 and question 5's ruling of `06` are superseded by ruling 3 above.
- **Compliance.** It need not look at the plan again. The page shows the same data as the cleared plan, read from the
  same `/dev-state`, and shows less of it: no agent while waiting for tokens. The extra stage names are fixed workflow
  words already in the public records. Compliance's look at the change covers the build as usual.
- **Not a rewrite.** The developer builds on `04-plan.md` with these conditions. The changes are confined to
  `labWork`, its constants and its cases, and no layout, colour, file list or heavy step changes.
- **The heavy part** is unchanged (condition 11). This record used no slot.
- **Propagation (condition 13), one addition.** AP-32's comment says that the shared reader follows AP-25's contract:
  `work` items, and `working` only.
- **What would make me revisit:**
  - `tools/devstate.py` changes its `STAGES`, the shape of `work`, or when `at_work` is set, before AP-60 merges.
    Condition 16's test then fails, and the change of meaning comes back here rather than being edited in the page.
  - AP-25's contract for consumers is superseded so that agents are named while waiting for tokens.
  - The board's column under AP-61 stops marking a ticket in progress during a token wait, so that ruling 3 leaves a
    ticket in work with no mark at all.
  - The revisit lines of `06` that have not come true: AP-31 or AP-32 placing its view elsewhere, and the 390 px fit
    needing the frame to scroll.

## Workflow observations

- The plan was decided against AP-25's approved plan, two days before AP-25's build changed three meanings and wrote
  them down for AP-60. The build record's suggestion is sound: when a plan names a dependency's field contract, its
  decision should name the dependency's build record as the place to recheck, not only its plan.
- The writer's `STAGES` is the source the page has to follow. Comparing the two as sets in a test turns the next drift
  into a failing check instead of a blocked build.
