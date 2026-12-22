---
ticket: AP-60
stage: plan
role: planner
result: done
commit: ecfa0d4af935fa8b388a5b56e229095cac1fe2be
model: opus
tokens_out: total 140479
started: 2026-12-17
ended: 2026-12-17
---

## Summary

The Lab's backlog list (AP-28) is redrawn as a real `<table>` inside `#board`: a view bar headed "Backlog", one header row,
fixed column widths, one row per ticket, the ticket text in a detail row that opens under its ticket. Each type gets a
coloured mark of its own shape and a word in the same colour (Story green `#5fcf6f`, Task blue `#5aa9ff`, Bug red
`#ff5f56`, Epic purple `#b98cff`). Every colour is at least 5.3:1 against every row background, so it meets both the 3:1
and the 4.5:1 bar. A ticket in work gets a tinted background, a 4 px amber edge and a "Work" cell with its status in
words, its stage and its agent. It counts as in work when `main`'s board says so, or when AP-25's state file names it,
and only while that file is fresh. The page joins the two sources. It reads AP-25's `/dev-state` answer, which AP-25's
own block already polls, and adds no new server code or route. The agent's name is shown only when it is shaped like a
role name. Otherwise, or with no fresh file, the row shows its status and no agent.

The logic is checked by light checks: static checks, a computed-contrast check from the page's CSS, and `node` runs of
the renderer with the hand-made DOM AP-28 already uses. One more light test checks against the field names of AP-25's
real writer. The layout items (aligned columns, the 390/600/760 fit, centring) and the screenshots need a real browser,
so **that part of the build is heavy**. The build runs after AP-25 merges, because both change
`services/web/live/index.html`. Its light part needs no slot. The browser part waits for the heavy slot and should take
under ten minutes. Nothing goes to the maintainer.

## What was done

This is a plan only. Nothing was built, started or run beyond `git`, `grep`, `sed` and one Python contrast calculation.
Read: `CLAUDE.md`, `RULES.md`, the ticket `board/backlog/008-AP-60.md`, `admin/sessions/2026-12-17-lab-backlog-view.md`,
`runs/AP-60/01-03`, `runs/AP-28/04-plan.md` and `06-plan-decision.md`, the parts of `runs/AP-21/13-build.md` and
`16-test.md` that cover the browser run and the 600 px finding, `services/web/live/index.html` (style, Lab markup, Lab
script, `show()`), `services/web/live/check.py`, `services/runner/test_show.py` (classes `Screens` and `LabPage`, and
the fake DOM), and the header of `services/runner/page_layout_browser.mjs`. AP-25's branch is not on origin, so I read
its clone **read-only**: `runs/AP-25/01-plan.md` (the file's keys), `04-plan.md`, `06-plan-decision.md`, `07-build.md`,
and its uncommitted diff of `index.html` and `serve.py` (to see where its block sits).

## Facts the plan rests on

- **The list today** (`index.html` lines 67-83, 177-295). Each ticket is an `li > details > summary` holding seven spans
  in a wrapping flex row (`#board summary { display: flex; flex-wrap: wrap }`). That is why the columns do not line up.
  The in-work mark is already there (`.b-work`: an amber left border and the panel background), but it only fires for
  the board's `in-progress`/`in-review`, which `main` never holds (AP-28's decision, finding 3).
- **The width.** `section[data-screen="lab"]` is capped at `46rem` (736 px), shared with the CV. AP-21's build measured
  the Lab at 756 px wide in a 390 px window. Its tester found the nav 7.5 px off centre on `/lab` at 600 px
  (`runs/AP-21/16-test.md` row 8). This is the failing state that item 3 starts from.
- **AP-25's file, approved field names** (`runs/AP-25/01-plan.md`, carried unchanged by `04-plan.md`):
  - Top level: `version`, `written`, `state` (`working | resting | tokens | unknown`), `line`, `operational`, `agents`,
    `alarms`, `monitor`, `foreman`, `refused`.
  - Each `agents[]` entry has `name`, `role` (a sentence), `has_file` and `at_work`. An entry at work also has `ticket`
    (`AP-\d+`), `title`, `stage` (the ten record stages: `build`, `compliance`, `compliance-plan`, `deploy`, `plan`,
    `plan-decision`, `product-review`, `retro`, `review`, `test`), `action`, `since`, `next` and `expected`.
  - The route is `/dev-state` and answers `{"age": <s by the server's clock>, "state": <file> | null}`. The page treats
    `age >= 90`, `age < -5` or `null` as not known (06-plan-decision, the plan's page section).
- **AP-25's page block, as being built.**
  - It adds `<div id="dev">` above `#lab-agents` and `#board`, and a fourth `<script>` block with `startDev()`, polled
    every 10 s.
  - Its `devRead()` returns early on `updating` and then calls `devRender(answer)`.
  - This is the build in progress, not a merged fact. The plan is written so that only the hook line below depends on it.

## The change

### 1. Markup (`index.html`, inside `<div id="board">` only)

```
<div id="board">
  <div class="b-views"><h3 id="board-view">Backlog</h3></div>
  <p class="b-note">Open tickets, in the order they are taken: ...</p>      (kept)
  <label class="b-switch">...</label>  <p class="b-state" ...>              (kept)
  <div class="b-frame">
    <table class="b-table" id="board-table">
      <colgroup> 7 <col class="b-c-..."> </colgroup>
      <thead><tr><th scope="col">#</th><th>Key</th><th>Type</th><th>Title</th>
                 <th class="b-wide">Priority</th><th class="b-wide">Side</th><th>Work</th></tr></thead>
      <tbody id="board-list"></tbody>
    </table>
  </div>
  <h3 id="board-closed-title" hidden>Done and cancelled</h3>
  <div class="b-frame"><table class="b-table"> same thead <tbody id="board-closed"></tbody></table></div>
</div>
```

- **The view bar (DoD 1).** `.b-views` is a flex row with a bottom rule, and it holds one heading, "Backlog". When a
  second Lab view comes (AP-31, AP-32), the heading becomes the first of a row of view links in the same bar, and no
  layout around it changes. It is deliberately **not** a `<nav>`. `show()` and the click handler act on every `nav a`,
  and `Screens` asserts exactly one `<nav>`, so a second nav would be restyled as the page nav and steal its clicks.
  The bar stays inside `#board`, so AP-28's condition 3 (one element, CSS scoped under `#board`) holds. If the decider
  wants the bar at the Lab level, above AP-25's `#dev`, it moves out of `#board` and gets its own scope (open question 2).
- **Rows (DoD 2).** Each ticket is a `tr.b-row` with seven `td`s in the header's order, followed by a
  `tr.b-more[hidden]` with one `td colspan="7"` that holds what the `<details>` body holds today: the links, and the
  problem, DoD, related and comments read on demand.
  - The title cell holds a `<button class="b-open" aria-expanded="false" aria-controls="board-more-AP-n">` whose text
    is the title. It opens and closes the detail row and keeps `lab.open`, so an open ticket stays open across polls,
    as today.
  - The `id` is built only from a key that matches `LAB_KEY`.
  - The detail row also carries a line with the priority and side, because those cells drop on a phone.
- **Columns.**
  - `#`: the rank.
  - `Key`.
  - `Type`: the mark and the word.
  - `Title`.
  - `Priority`.
  - `Side`: product, support, or "no epic".
  - `Work`: the status in words, then "stage: ..." and "agent: ...", each on its own line and only when known. It also
    holds "blocked by ..." as today.
  - With Stage and Agent inside one Work cell, the table keeps one shape from 390 to 1280 px instead of folding columns
    on a phone (open question 3).

### 2. Styling (all rules under `#board`, plus one rule outside, see open question 1)

- `#board .b-table { width: 100%; table-layout: fixed; border-collapse: collapse; }`.
- Column widths, set by `col` classes:
  - `#`: 2.5rem.
  - Key: 4.5rem.
  - Type: 5.5rem.
  - Priority: 4.5rem.
  - Side: 5.5rem.
  - Work: 11rem.
  - Title: the rest.
- `th` and `td` share one padding and `vertical-align: top`.
- The header row is the quiet colour, 13 px uppercase, like AP-25's `#dev h3`.
- Rows are separated by a 1 px `--line` rule.
- `table-layout: fixed` with a `colgroup` makes every cell of a column start at the same x by construction. The check
  still measures it (below), because a later edit back to flex or grid would pass silently otherwise.
- The title is one line with an ellipsis above 600 px. The full text is in the button's text and in the open detail row.
- **The 1280 px width.** At the current 46rem cap the title column would be about 236 px. The plan splits the shared
  rule: `section[data-screen="lab"] { max-width: 64rem }` (1024 px; title about 450 px), and the CV keeps `46rem`. This
  is the one rule outside `#board`, and AP-25's `#dev` block widens with it (open question 1).
- **Up to 760 px:** the Work column narrows to 8.5rem.
- **Up to 600 px:**
  - `.b-wide` cells (Priority, Side) are `display: none` in both the header and the rows. These are the dropped
    columns the DoD lets the plan name.
  - The title wraps (`white-space: normal; overflow-wrap: anywhere`) instead of being cut.
  - Font 14 px.
  - At 390 px the content box is 350 px: # 28 + Key 60 + Type 72 + Work 96 + Title about 94 px. Rows grow taller and
    nothing spills.
- **Safety net:** `#board .b-frame { overflow-x: auto; max-width: 100%; }`. If something unbreakable ever appears, the
  table scrolls inside its frame and the page never scrolls sideways. The check asserts that the page does not, and the
  build record says whether the frame scrolled at 390 (expected: no).

### 3. Type colours, with computed contrast (DoD 4)

Variables on `#board`: `--t-story: #5fcf6f; --t-task: #5aa9ff; --t-bug: #ff5f56; --t-epic: #b98cff`. The mark is a
`span.b-mark` (0.7em, `aria-hidden="true"`) in front of the type word. Both are in the type's colour, and each type has
its own shape, so the marks differ for a colour-blind viewer too:

| Type | Shape |
|---|---|
| Story | square |
| Task | circle |
| Bug | triangle (`clip-path`) |
| Epic | diamond |

An unknown type gets `--quiet` and no shape class, and the word is still shown. WCAG ratios, computed now with the
relative-luminance formula:

| Colour | on `--ground` `#14110f` (row) | on `--panel` `#1d1916` | on work row `#2a2015` |
|---|---|---|---|
| Story `#5fcf6f` | 9.53 | 8.85 | 8.09 |
| Task `#5aa9ff` | 7.66 | 7.11 | 6.50 |
| Bug `#ff5f56` | 6.29 | 5.84 | 5.34 |
| Epic `#b98cff` | 7.39 | 6.87 | 6.28 |
| work edge `--thought` `#ffc46b` | 11.96 | 11.11 | 10.15 |
| `--quiet` (header, unknown type) | 6.45 | 5.99 | 5.47 |

All are above 4.5, so the word could also be in the type's colour. Bug red is kept apart from AP-25's alarm red
(`--bad`, `#ff7a66`) by hue. The two never share a row.

### 4. The ticket in work (DoD 5, 6)

**One pure function, `labWork(item, devAnswer)`**, in the Lab's script block, returns
`{inWork, status, stage, agents}` or `null`:

1. **Board.** If `item.status` is `in-progress` or `in-review`, the ticket is in work, with the status `in progress` or
   `in review`.
2. **File.** Only if `devAnswer` is fresh by AP-25's own rule (`state` an object, `age` a number with
   `-5 <= age < 90`) and its `state.state` is `working` or `tokens`. Then every entry of `state.agents` with
   `at_work === true` and `ticket === item.key` counts:
   - `ticket` must match `LAB_KEY`.
   - `stage` is shown only if it is one of the ten record stages, as a page-side constant; otherwise the line says
     "stage not known".
   - `name` is shown only if it fully matches `^[a-z][a-z0-9-]{0,39}$`, which is a role name such as `developer` or
     `reviewer`. Anything else is dropped and nothing is put in its place. This answers compliance's note on AP-60:
     only a role-shaped word can reach the row, even if AP-25's filter failed.
   - Several agents on one ticket (the finish skill runs three at once) show as "compliance, reviewer, tester", in the
     file's order.
3. **Status when only the file says so.** The stages `product-review`, `plan`, `compliance-plan`, `plan-decision` and
   `build` give `in progress`. The stages `compliance`, `review`, `test`, `deploy` and `retro` give `in review`. When
   both sources speak, the board's status wins and the file adds the stage and the agent.
4. **Nothing else** makes a row "in work". No agent, stage or status is invented. A file that names a ticket missing
   from the open list adds no row. The page never says that nothing is in work (AP-28 condition 13).

**Highlight.** `tr.b-row.b-work`:

- background `#2a2015`, a tint of `--thought` on `--ground`;
- the first cell gets `box-shadow: inset 4px 0 0 var(--thought)` as the edge mark;
- the Work cell's status is bold `--thought`.

The background ratio to an ordinary row is low (about 1.2:1), so the edge (11.96:1) and the words carry it, and the
background is only the second signal.

**One fetch, not two.** AP-25's `devRead()` gets one line after its `updating` early return: `labDev(answer);`.
`labDev` stores the answer in `lab.dev` and re-renders from the last `/board` answer (`lab.last`). The Lab block makes no
`/dev-state` request of its own. A change of stage or agent shows within AP-25's 20 s timer plus its 10 s poll, and a
board change within AP-28's 50 s. If AP-25's merged block has no such early return or a different shape, the build puts
the one call where `devRender` is called and records the line.

### 5. If AP-25's merged field names differ from the approved ones

The build begins after AP-25's merge. It first diffs AP-25's merged `tools/devstate.py` allow-list and `/dev-state`
against the names above and records the result.

- **A rename** (for example `ticket` to `key`) is applied in one place, the `LAB_DEV` constant object that names the
  fields the page reads. The contract test (check C below) proves it.
- **A change of meaning** goes back to a decider before the build goes on, as the `pm`'s comment says. That covers no
  per-agent ticket, no `at_work`, a stage outside the record enum, or a different freshness rule.
- **If AP-25 has not merged** when AP-60 is picked, the build does not start. Building the page logic against a
  hand-written fixture alone would leave check C unprovable.

### 6. AP-28's list stays true (DoD 7)

The order is still rendered as received, with no `.sort(`. Every string is set as text. The links are built only from
the checked `file` and `kitchen`. The 30 s poll, the stand-in or 404 case that keeps the list, and the hidden-at-first
closed tickets (now in their own table with the same header) are all unchanged. The `LabPage` harness walks `li >
details > summary` today. Its `rows()` helper changes to walk `tr.b-row` and `tr.b-more`, and the fake `Part` gains
`setAttribute`/`getAttribute`. **No assertion of an existing test is weakened or removed.** The build record lists
each `LabPage` and `Screens` test with its old and new walker line, and quotes the full suite's last line.

## The checks, each seen to fail

**L** = light: `services/runner/test_show.py`, which CI runs, with `node` and the hand-made DOM, or a static parse.
**H** = heavy: a real headless Chrome, in a new `services/runner/lab_table_browser.mjs`. It is shaped like AP-21's
`page_layout_browser.mjs`: it opens only `/lab`, finds things by `data-screen="lab"`, `#board` and `nav` only, and
prints pass or FAIL with the measure. Each broken version is an exact-text change applied by a script
(`runs/AP-60/seen_to_fail.py`) that asserts the text occurs once, as in AP-28's condition 11. The build record quotes the
failure, then the pass after the restore.

| # | DoD item | Check | Seen to fail with |
|---|---|---|---|
| A | 1, header | L: `#board` holds `.b-views` holding a heading whose text is "Backlog", and the page still has exactly one `<nav>`. H: the heading is shown at 1280 and 390 | the bar removed; the bar made a `<nav>` (fails the one-nav assertion) |
| B | 2, a table | L: `#board` has `table > thead` with the seven column names in order, and the renderer makes one `tr.b-row` per item with exactly seven cells in that order. H: at 1280x800 and 390x660, for every column, the left edges of all its shown cells (`th` and `td` of `tr.b-row`) differ by at most 1 px | **H on `main`'s page as it is** with the same fixture: fails, because the spans in AP-28's flex rows start at different x. Also: `#board tr.b-row { display: flex }` added; a cell omitted for blocked tickets |
| C | 5, 6, contract | L: a fixture `dev-state.json` written **by AP-25's own writer function** on a fixture repository (as AP-25's tests make one), with one stage open for a fixture ticket, is fed through `labWork` and the renderer. The row is in work and names the stage and agent | the page reads `ticket` under another name; `at_work` ignored, so a resting agent is shown |
| D | 3, fit | H: at 390, 600 and 760 px wide, on `/lab` with the fixture board (long titles included), `documentElement.scrollWidth <= clientWidth`, and the nav's centre is within 1 px of the window's centre | **H on `main`'s page**: fails at 390 (756 px wide, AP-21's finding) and at 600 (7.5 px off). Also `.b-wide` kept on a phone with nowrap titles; `.b-frame` overflow removed |
| E | 4, contrast | L: the test parses the `#board` variables, `--ground`, `--panel` and the work row background from the page's CSS, and computes WCAG ratios: each mark at least 3:1 and each type word at least 4.5:1, against each row background. H: the same ratios from `getComputedStyle` of the shown mark and word in a Story, Task and Bug row, ordinary and in work | Story set to `#2e6b36` (2.93:1 on `#14110f`, below 3), the type word set to `--line` |
| F | 4, never colour alone | L: every type cell's text holds the type word; the mark is `aria-hidden` and is a different element | the word dropped from the cell (mark only) |
| G | 5, highlight and status | L (renderer): a board `in-progress` item and a file-only item each get `b-work`, the status words and the stage; ordinary items do not. H: the work row's computed background differs from an ordinary row's, and its first cell's inset edge is at least 3 px with at least 3:1 against `--ground` | `b-work` applied by board status only (fails the file-only case); the edge removed |
| H | 6, agent with and without the file | L, cases with a test state file: (1) fresh file names AP-x at `build` by `developer`, board says backlog: in work, "in progress", "build", "developer"; (2) no file (`{"age": null, "state": null}`): a board in-progress row shows the status, no agent line, and no name anywhere in the row; (3) file 120 s old: as (2); (4) `state: resting`: no file-based work; (5) three agents on one ticket: all three; (6) hostile names (`<img src=x onerror=alert(1)>`, an email, a dotted host name, a path with `/`, a 41-letter word): none shown, no element made; (7) a stage outside the enum: "stage not known"; (8) an `updating` answer leaves the last state shown | the row shows "developer" when no agent is named (invented fallback); the freshness test removed; the name regex replaced by "any string" |
| I | 7, AP-28 stays true | L: every existing `LabPage`, `Screens`, `BoardList` and `BoardPath` test passes. The new block keeps no `.sort(`, no `location.reload` and no HTML sink. `lab.open` survives a re-render caused by `labDev` | `labDev` rebuilds rows and forgets the open ones; `innerHTML` used for the Work cell (existing sink test fails) |
| J | 8, screenshots | H: `lab-1280.png` and `lab-390.png` from the run that passed, in `runs/AP-60/` | not a check; an eye check in the record |

The **H** checks B and D are run first against `main`'s unchanged page, then against the change. Both runs are quoted
in the build record. That first run is the "seen to fail on the current list" that items 2 and 3 ask for.

## Screenshots with made-up data

- **Where it runs.** A scratch local clone of the branch in the session's scratch folder. Its `board/` is replaced by a
  fixture board of made-up tickets. They all have invented titles, such as "Example story: the map shows the route
  taken", and no real key text or name. The fixture has:
  - two Stories, two Tasks and one Bug;
  - one ticket blocked by another;
  - one ticket in `in-review` (the board source);
  - a 140-character title.

  `tools/board.py validate` passes on the fixture.
- **The state file.** The clone's `services/runner/results/dev-state.json` names a backlog fixture ticket at `build` by
  `developer`. This is the file source. It is touched just before each capture so that `age < 90`.
- **The server.** `serve.py` runs from the clone on a free port, with that clone's own `AGENT_PERCENT_PORT`, never the
  show's port. Chrome is headless on a loopback DevTools port. Only `/lab` is opened, so the speedrun lab is never woken.
  Both are ended by their pid files at the end, and the record shows the process group is empty.
- **Epic.** It is not a ticket in `/board` answers, so it appears only in checks E and F, through a fixture item fed
  to the renderer. The screenshots show Story, Task and Bug.
- **Before the commit.** The fixture texts are scanned with `tools/check_private.py`. The screenshots are written to an
  empty folder first and copied by name, because AP-21's build met foreign `.png` files when it used `*.png`.

## Heavy or light

| Step | Weight |
|---|---|
| Markup, CSS, `labWork`, hook line, harness walker | light |
| `test_show.py` with checks A, B (static part), C, E (static), F, G (renderer), H, I; `node` hand-made DOM | light (no browser, no server program; AP-28's decision) |
| `seen_to_fail.py` for the light checks | light |
| `lab_table_browser.mjs` on `main`'s page, then on the change, plus its breaks: checks B, D, E, G (browser part) and A (shown) | **heavy** (a browser, and `serve.py` run as a program) |
| Screenshots | **heavy** (same run) |

The build is therefore in two parts. **Part 1 is light.** It starts when AP-25 is on `main`, needs no slot, and can run
beside any heavy job that does not touch `index.html`. **Part 2 is heavy** and takes the slot for one run of under ten
minutes, with the browser and the page server started and stopped by pid. This plan ran nothing heavy.

## Files the build touches

- `services/web/live/index.html`: the Lab markup inside `#board`, the `#board` CSS, one lab-section width rule, the Lab
  script block, and one line in AP-25's block.
- `services/runner/test_show.py`: the `LabPage` harness, and new cases in `Screens` and `LabPage`.
- `services/runner/lab_table_browser.mjs` (new), `runs/AP-60/seen_to_fail.py` (new), the screenshots, and
  `runs/AP-60/NN-build.md`.
- Not touched: `serve.py`, `board.py`, `check.py` (no new path), `tools/board.py`.
- Propagation (`RULES.md` §7): `services/web/README.md` if it describes the list, the `STATUS.md` line "the live page
  shows the list as a table once AP-60 merges", and a comment on AP-32 that the agent field reader is `labWork`/`LAB_DEV`
  and can be shared.

## What this plan cannot prove

- That the live list shows a ticket in work on the real server. That needs AP-25's exporter installed and running there,
  which is AP-25's follow-up ticket. Until then the live row shows only what `main`'s board says, which today is nothing
  in work. The build record says so and claims no more.
- Rendering in engines other than Chrome.
- That a role name in the state file names the right agent: the page trusts AP-25 for the mapping and only checks the form.

## For the decider (open choices, with the one taken)

1. **The Lab section's width.** The plan widens `section[data-screen="lab"]` from 46rem to 64rem, and the CV stays at
   46rem. This is one rule outside `#board`, which AP-28's condition 3 kept away from shared rules. The alternative is to
   keep 46rem, which leaves the title column at about 236 px at 1280. A third option is a `#board`-only width that
   overflows the section, which is fragile. Taken: widen.
2. **Where the "Backlog" bar sits.** The plan puts it inside `#board`, scoped and small. At the Lab level, above AP-25's
   `#dev`, it would read more like a page header and would have to move when AP-31 or AP-32 adds a view. Taken: inside
   `#board`.
3. **Stage and agent in one Work cell, or as columns of their own.** Separate columns read better at 1280 but have to
   fold or scroll at 390. Taken: one Work cell with labelled lines, and Priority and Side dropped at 600 px or less
   (repeated in the detail row).
4. **A file-only ticket's status by stage.** `compliance`, `review`, `test`, `deploy` and `retro` give "in review", and
   the earlier stages give "in progress". `retro` comes after the close, so "in review" is the nearest word, not an exact
   one. Taken: as listed.
5. **`state: tokens`.** The plan still shows the work of the agents marked `at_work` while development waits for tokens.
   AP-25's line above the table says it waits. The alternative is to show work only for `working`. Taken: `working` and
   `tokens`.
6. **The hook into AP-25's block.** One line (`labDev(answer)`) in another ticket's script block instead of a second
   `/dev-state` poll. It couples the two blocks by one call, but avoids two reads and two freshness clocks. Taken: the
   hook.
7. **Build order.** Part 1 waits for AP-25's merge (the same file, and check C needs its writer). Part 2 needs the heavy
   slot. If AP-25's merge is delayed, AP-60 waits rather than building on a hand-written fixture.

## Blockers

None for the maintainer: no money, account, credential, licence doubt, deletion or loosened guard. The only dependency
is AP-25's merge, which comes before the build and is not a `blocked_by`.
