---
ticket: AP-60
stage: build
role: developer
result: done
commit: 7df1c6ea0f0b4afa5826a27a5f4b65cc4f3138b4
model: opus
tokens_out: total 378586 (289863 build, 88723 after CI)
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Built as planned (`04-plan.md`), with conditions 1 to 3 and 7 to 13 of `06-plan-decision.md` and the amended conditions 5, 6, 12 and
14 to 19 of `09-plan-decision.md`. The Lab now has a "Backlog" view bar and a table with seven aligned columns. Types
are shown in colour and shape. A ticket in work gets a background, an edge and its status, stage and agent. The full
`test_show.py` (307 tests) and `test_devstate.py` (74) pass. All 31 light broken versions and all 6 browser broken
versions were caught. The browser run used the heavy slot once and left nothing running. On the live page a ticket is
marked in work, with its agent, only once AP-25's follow-up installs the exporter on the server (AP-47). Until then
the live list shows what the board says: since AP-61, each ticket's column from its pushed branch.

## What was done

Read `RULES.md`, `CLAUDE.md`, the ticket with its comments, and `runs/AP-60/04-plan.md` to `09-plan-decision.md`. Also
read AP-25's `tools/devstate.py` (`STAGES`, `state()`, `publish()`, `begin`), its `World` fixture, the page and its
harness, and AP-21's and AP-25's browser runs, as models. The build commit is named above.

- **`services/web/live/index.html`**
  - **Condition 2.** `<div id="lab-views"><h3 id="lab-view">Backlog</h3></div>` is the element directly before
    `#board`, after `#dev` and `#lab-agents`. It is not a `<nav>`, and its CSS is under `#lab-views`.
  - **Condition 3.** `section[data-screen="lab"]` is 64rem wide and `section[data-screen="cv"]` keeps 46rem, each in a
    rule of its own.
  - **Two tables.** Open tickets are in `#board-table`, and done and cancelled ones are in a frame that is hidden while
    it is empty. Both have the same `colgroup` and `thead`: #, Key, Type, Title, Priority, Side, Work.
  - **Rows.** Each ticket is a `tr.b-row` and a `tr.b-more[hidden]`.
    - The detail row has `colspan="7"`, a "Priority · side" line, the links and the texts.
    - The title is a `button` with `aria-expanded` and `aria-controls`. Its id is made only from a key of the right shape.
  - **Layout.** `table-layout: fixed`. At 760 px or less the Work column is 8.5rem. At 600 px or less, Priority and
    Side are dropped (`.b-wide`), the font is 14 px and titles wrap. `.b-frame` has `overflow-x: auto` as a safety net.
  - **Types.** `--t-story #5fcf6f`, `--t-task #5aa9ff`, `--t-bug #ff5f56` and `--t-epic #b98cff` are set on `#board`.
    - Each type has a mark of its own shape: square, circle, triangle, diamond. The mark is `aria-hidden` and sits
      beside the type word, which is in the same colour.
    - An unknown type gets an outlined mark in `--quiet`.
  - **Row in work.** Background `--work-row #2a2015`, an inset edge of 4 px in `--thought`, and the status in bold amber.
    The stage and agent lines follow.
  - **Script (condition 14).**
    - `LAB_DEV` names the fields: `agents`, `at_work`, `work`, `ticket`, `stage`, `name`.
    - `LAB_STAGES` maps AP-25's 15 stages to the two words (condition 16).
    - `labDevState()` keeps the answer only while `age + elapsed < 90`, on `performance.now()`, and only when it says
      `working` (conditions 5 and 14). `labWork(item, found)` reads the `work` items. The board's word wins (condition 15).
    - The closed table is never marked from the file.
    - At most 5 stages or agents are shown; any more read "and N more".
    - `labDev(answer)` is called from AP-25's `devRead()`, after its `updating` return and after `devRender`. It
      rebuilds rows only when `labDerived()` changes (conditions 5 and 19).
    - `labRead` calls `labRedraw()` on a failed read, so an expired answer stops marking rows at the next poll.
- **`services/runner/test_show.py`**
  - **Harness.** `LAB_NODE` loads the Lab block and AP-25's block. It walks `tr.b-row`/`tr.b-more`, and its `Part`
    gains `setAttribute`/`getAttribute`. New steps: `dev`, `devread`, `mono` (the fake monotonic clock) and `value`.
  - **New classes.** `LabTable` holds the static checks A, B, E and G and condition 3. `LabWork` holds the renderer
    checks B, F, G, H and I, conditions 5 and 16, and check C (condition 17) on AP-25's own `World` and `publish()`.
- **`services/runner/lab_table_browser.mjs`** (new). The browser checks A, B, D, E and G, on `/lab` only.
- **`runs/AP-60/`**
  - `seen_to_fail.py` and its output (light).
  - `browser_run.py` and its output (heavy).
  - The three screenshots.
- **Propagation (condition 13).**
  - `STATUS.md`: AP-60 built, and condition 10's sentence.
  - `services/web/README.md`: the table.
  - Comments on AP-31 (its view link goes into `#lab-views`) and on AP-32 (the shared reader `LAB_DEV`/`labWork`/`labDev`
    follows AP-25's contract: `work` items, and `working` only).

**Old and new walker lines (plan §6).**
- **Old walker:** `li > details > summary` spans in the order rank, key, title, type, side, priority, state.
- **New walker:** `tr.b-row` cells in the order rank, key, type, title, priority, side, work. A cell's text is its
  flattened, trimmed text. Opening a ticket is a click on its title button, where it was the `toggle` of `details`.
- **Assertions that changed only by index or tag, none removed:**
  - `test_a_title_with_markup_is_text...`: title `cells[2]` became `cells[3]`. The allowed tags became
    `{tr, td, button, li, span, div, p, a, h3, ul}` in place of `{li, details, summary, span, b, ...}`.
  - `test_the_list_is_shown_as_received...`: `cells[3:6] == [Task, no epic, P1]` became
    `[cells[2], cells[5], cells[4]] == [Task, no epic, P1]`.
- **Unchanged:** every other `LabPage` and `Screens` assertion, by text.

## Evidence

**Plan §5 diff against the names of condition 14**, on `tools/devstate.py` as merged (unchanged since `09`):

| Name | Writer | Page | Same |
|---|---|---|---|
| `agents` | a list of entries | `found.agents`, must be a list | yes |
| `at_work` | `bool(agent["work"])`, and for the speedrun agent `op_state == "thinking"` | `=== true` | yes |
| `work` | a list of `{ticket, title, stage, action, since, next, expected}` | `Array.isArray`, items must be objects | yes |
| `ticket` | `AP-[1-9][0-9]{0,4}` | equal to a row key that matches `LAB_KEY` | yes |
| `stage` | one of the 15 `STAGES` | in `LAB_STAGES`, otherwise "stage not known" | yes |
| `name` | role names, plus `speedrun-agent`; `AGENT_NAME` is `[a-z][a-z0-9-]{0,30}` | `^[a-z][a-z0-9-]{0,39}$` (wider, so safe) | yes |
| `state` | `working`, `resting`, `tokens` or `unknown` | marks work only on `working` | yes |
| `/dev-state` | `{age, state}`, with `age` by the server's clock | the same, with `-5 <= age` and `age + elapsed < 90` | yes |

Condition 16's set comparison, from the run of the second half of `test_show.py`:
`condition 16: page stages == devstate.STAGES as a set (15): True`.

**Tests**, run in two halves of alternating classes, at most two processes:
- `python3 -B services/runner/test_show.py <20 classes>`: `Ran 162 tests in 57.393s`, `OK`.
- The other 19 classes: `Ran 145 tests in 92.042s`, `OK`.
- 162 + 145 = 307, which is what `unittest` loads from the module.
- `python3 -B tools/tests/test_devstate.py`: `Ran 74 tests`, `OK`.
- `python3 tools/board.py validate`: `board is valid: 70 tickets`.

**Light broken versions.** Run with `python3 -B runs/AP-60/seen_to_fail.py 1/2` and `2/2`, side by side. The full
lines are in `runs/AP-60/seen_to_fail-output.txt`. Before the breaks, the unchanged copy passed: 15 named tests, then
18. The result was `16 broken versions, 0 not caught` and `15 broken versions, 0 not caught`. One line per row and
condition:

| Row / condition | Broken version | Failing test, assertion |
|---|---|---|
| A / c2 | bar removed; bar made a `<nav>`; bar put back inside `#board` | `test_a_...`: the regex did not match. With the nav, `test_every_screen_has_a_link_to_all_three` also fails: `2 != 1` |
| c3 | the shared selector widened for both | `test_c3_...`: `'64rem' != '46rem'` |
| B | `table-layout: auto`; header with Title before Type; a cell omitted for blocked tickets | `test_b_...`: `('auto', '100%') != ('fixed', '100%')`; the header list differs; six `td` where seven were expected |
| C / c17 | the ticket read from the agent entry | `test_c17a`: `'b-work' not found in 'b-row'`; `test_c17b`: `[''] != ['in review', ...]` |
| C / c17 | `at_work` ignored | the odd-entries test, case "not at work" (see the decisions below) |
| C / c17, H(9) / c18 | `tokens` treated like `working` | `test_c17d` and `test_h9`: the row in work shows stage and agent |
| E / c9 | Story and Task swapped; Story `#2e6b36`; the Story word set to `--line` | `'#5aa9ff' != '#5fcf6f'`; `'#2e6b36' != '#5fcf6f'`; `1.496... not greater than or equal to 4.5` |
| F | type word dropped | `(type='Story') '' != 'Story'` |
| G | in work by the board's column only; edge removed | `[True, False, False] != [True, True, False]`; the edge regex gives None |
| H / c18 | an agent invented when none is named | `(file='no file') ['in progress', 'agent: developer'] != ['in progress']` |
| H | freshness test removed; any string as a name; any stage shown | the 120 s file marks the row; `markup: the row's lines differ` (the kind only, never the value); `stage: deploying` |
| H(8) | hook removed; hook before the `updating` return | `[] != ['stage: build', 'agent: developer']` |
| c18 | cap removed; `Array.isArray` guard removed | `... reviewer, tester and 2 more` against `... compliance and 2 more`; `(case='work not a list') 1 != 0` (the node TypeError) |
| c5 | no expiry; an unconditional re-render | `[False, True, True, True] != [False, True, True, False]` (and the updating case); `61 != 40` elements |
| c6 / c16 | `close` removed; `decision` mapped to a third word; the file applied to the closed table | the sets differ; `['in decision', ...]` is not two words; `('AP-4', 'b-row b-work', ...)` |
| I | the file's re-render forgets open tickets; `innerHTML` for the Work cell | `(False, 'false', True) != (True, 'true', True)`; `'innerHTML' unexpectedly found` |

The passing output of every row is the unchanged copy's run and the full suite above.

**Browser (heavy), `python3 -B runs/AP-60/browser_run.py <empty folder> <scratch folder>`.** The full output is in
`runs/AP-60/browser_run-output.txt`.
- **Set-up.**
  - It used a copy of this worktree in the session's scratch folder, served by its own page server on a free loopback
    port. That server was given an empty folder for the board's columns, so it read no live state.
  - It used one headless Chrome on a second free loopback port, with its own profile.
  - Neither the show's port, its checkout, results or units, nor any live state folder was touched.
- **Timing.** The final pass took 93 s, for 59 lines of `pass`.
- **Clean-up.** The run ended with `processes of the run left: 0; its ports still taken: 0` and `0 wrong`.
- **The real board (condition 8).** Main's page is that of `8516277`. The change's lines below are under the change
  heading of the output file.
  - Main's page: `FAIL 1280 | B ... | header row missing, 38 rows, largest spread 235.2 px` and
    `FAIL 390 | B ... largest spread 147.6 px`.
  - The change: `pass 1280 | B ... header row shown, 38 rows, largest spread 0.0 px`, and the same at 390. D passes at
    390, 600 and 760 (page 0 px wider, nav centred, frame overflow 0 px).
- **The made-up board.** `board.py validate` gave `board is valid: 5 tickets`.
  - Main's page: B FAILs at 1280 (159.6 px) and at 390 (16.8 px).
  - The change: every check passes, including `E ... 10 pairs, lowest 5.34:1` and
    `G ... background 42,32,21 against 20,17,15, edge 4 px at 11.96:1`.
- **Browser broken versions,** all caught, with the change passing again after them:

| Broken version | Result |
|---|---|
| the bar removed | `FAIL 1280` and `FAIL 390`: A, no heading shown |
| `#board .b-row { display: flex }` | B spread 921.8 px at 1280 and 98.9 px at 390 |
| `.b-wide` kept on a phone with nowrap titles | D: frame overflow 992 px at 390 and 797 px at 600 |
| the same, with the frame's overflow removed | D: page 973 px wider at 390, 777 px wider at 600 |
| Story `#2e6b36` | E: lowest 2.49:1, Story rows |
| the edge removed | G: edge 0 px |

- **Screenshots.**
  - `lab-1280.png` and `lab-390.png` show the made-up board. Each type is there, one row is in review by the board, and
    AP-901 is "in progress / stage: build / agent: developer" by the made-up state file.
  - `lab-1280-board.png` shows the real board after the change. AP-60 is in progress there because the copy's board is
    this branch's.
  - I looked at all three. The type words are next to their marks, and the columns line up.
- **Earlier runs.** The browser run was made three times.
  - The first stopped itself: the made-up titles with a colon needed quotes for `board.py validate`. I interrupted it
    with SIGINT, its `finally` stopped Chrome and the server, and no process was left.
  - The second passed. The "PRIORITY" header was then seen to wrap at 1280, so the column went from 4.5rem to 6rem.
  - The third run, quoted above, took its screenshots from the page as committed.

**Privacy.** `python3 tools/check_private.py files` refused `lab-1280.png` once, as "an email address". The picture
shows none. The scan reads printable runs of 8 or more bytes in a binary file, and the compressed pixel data happened
to hold one with an `@`. The PNG's image data was compressed again with zlib, and the pixels are unchanged: the
decoded data is the full 1280×800 RGB size and every chunk's CRC holds. After that the scan exits 0. The made-up test
values of H(6) are built when the tests run. No home path is used, and failing messages name the kind of value, not
the value.

## Decisions and open points

- **Condition 10, in its words:** on the live page a ticket is marked in work, with its agent, only once AP-25's
  follow-up installs the exporter on the server (AP-47). Until then the live list shows what the board says: since
  AP-61, each ticket's column from its pushed branch. Nothing here is proven about the live server.
- **D was not seen to fail on main's page.** The plan expected it to fail there, at 390 px (756 px wide) and at 600 px
  (7.5 px off centre), after AP-21's findings. On today's `main` it passes at 390, 600 and 760, on the real and the
  made-up board, because AP-21's header cap and the Lab section's `min-width: 0` are now on `main`. D was seen to fail
  through its two broken versions instead. DoD item 3 asks for "seen to fail", not for failing on `main`. No revisit line
  names this, so it is recorded and not decided here.
- **The frame does not scroll at 390.** The plan expected this, and it is now a check (`D the table's frame does not
  scroll`, frame overflow 0 px). The revisit line of `06` about the 390 px fit did not come true.
- **`at_work` ignored is not visible through check C.** In the real writer, an agent not at work always has an empty
  `work` list, and the speedrun agent's list is always empty. So ignoring `at_work` changes nothing in a file the writer
  makes. The broken version is caught by the light case "not at work", a hand-made entry. This is stated plainly, not
  claimed as C.
- **One condition-1 diff check.** No revisit line of `06` or `09` came true:
  - `STAGES`, the shape of `work` and the setting of `at_work` are unchanged.
  - AP-31 and AP-32 are unbuilt.
  - The frame does not scroll.
- **For the tester (condition 12).**
  - Run `python3 -B services/runner/test_show.py`. It takes about 2.5 min whole, so split it by classes as above.
  - Run `python3 -B tools/tests/test_devstate.py`.
  - Run `python3 -B runs/AP-60/seen_to_fail.py 1/2` and `2/2`.
  - Read the three screenshots against the maintainer's four sentences.
  - A browser re-run of `runs/AP-60/browser_run.py` needs the heavy slot.
- **For the reviewer.** The build used a browser, so a reviewer who re-runs the browser needs the heavy slot, after the
  tester.
- Nothing goes to the admin dialogue.

## Workflow observations

- A screenshot can trip the commit's privacy scan by chance, because compressed pixels sometimes contain an `@` inside
  a printable run. The fix was to compress the data again, without changing a pixel. A note in the browser-run models
  (or a re-encode step in such scripts) would save the next builder the search.
- The plan's "seen to fail on `main`" for D rested on findings two tickets old. A plan whose failing state comes from
  another ticket's record could ask the build to re-measure it first, which this build did.

## After CI

CI on PR #73 failed two tests of `infra/prod-server/test_board_lag.py`, which AP-63 added and `main` brought into this
branch after the build (merge `1b73677`): `Output.test_a_state_cell_with_a_title_in_it_is_a_closed_word` (`0 != 1` on
`old.count(state)`) and `Timing.test_the_rendered_cell_counts_not_the_jsons_status` (`0 != 1` on `old.count(shown)`).

- **Kind of fault.** A test that patches the page's Lab script by exact text, written against the script as it was on
  `main`, met a change that rewrote that script. The guard `count == 1` did its job and failed loudly; nothing in
  `board-lag` itself was wrong. It was possible because this build was made and its full checks run before AP-63
  merged: the merge of `main` came after them, and only `test_show.py` and `test_devstate.py` were run in the branch.
- **Whether `board-lag` works with the new page.** It does. It renders the page through `LAB_NODE` of `test_show.py`
  (read by `ast`), which this build already moved to the table walker, and reads `cells[6]`. In the new table cell 6 is
  the Work cell, as the old cell 6 was the state cell. `board-lag` only calls `startLab()` and feeds `/board`, never a
  `/dev-state` answer, so the cell holds only `labState`: the board's column word, with " · blocked by ..." after it.
  The stage and agent lines are never drawn there, so `state_word` still sees `in review`, `in progress` or other. The
  39 other cases of `test_board_lag.py`, all run against the branch's own `index.html`, passed before the fix,
  including the in-review, in-progress, blocked and longer-key rows and `--look`. So the page dropped nothing the
  check needs, and the fix belongs in the tests.
- **Fix.** The two tests now patch the new text: `if (work) words.push(work.status);` (the cell's word, after
  `labWork` has read the board's column) and `function labState(item, work) {\n`. Each test is unchanged otherwise.
- **Seen to fail.** With the page patch dropped from both tests (a scratch copy, not committed), both fail:
  `AssertionError: 0 != 1 : timer: active, enabled`. Their broken versions of `board-lag` in
  `runs/AP-63/seen_to_fail.py` ("the JSON's status read instead of the rendered cell", "the state cell printed as
  found") are caught again; that script patches `board-lag`, not the page, so it needed no change.
- **Results.**
  - `python3 -B infra/prod-server/test_board_lag.py`: `Ran 41 tests`, `OK`.
  - `python3 -B runs/AP-63/seen_to_fail.py 1/2` and `2/2`: unchanged copy 17 and 17 tests OK, then `17 broken versions, 0 not caught` each.
  - `python3 -B services/runner/test_show.py`, in two halves of alternating classes: 143 and 164 tests, `OK` (307).
  - `python3 -B tools/check_ci_tests.py`: `every test file is run or listed: 14 run, 1 listed`.
- **Other members of the kind checked.** Every file outside the page that names `index.html`, `LAB_NODE` or the Lab
  functions was grepped for the old list's markup and script (`b-ticket`, `b-state`, `b-chip`, `<details`,
  `labState`, `labTicket`, `words.push`).
  - Only `test_board_lag.py` matched among tests and tools.
  - `services/runner/seen_to_fail_page.py` and `seen_to_fail_browser.py` patch the nav and the statement, not the
    Lab list.
  - `services/web/live/check.py` names `/lab` only as a path.
  - The `lab` of `infra/prod-server/deploy` is the speedrun lab's container.
  - `tools/tests/test_devstate.py` reads the writer, not the page.
  - `runs/AP-28/seen_to_fail_part_b.py` and `runs/AP-33/seen_to_fail.py` patch the old Lab text. They are the
    evidence of closed tickets at their own commits, run by no CI step, and are left as they are.
- **For the next builder.** After merging `main` into a built branch, run the tests that `main` brought too, not only
  the ticket's own: here `check_ci_tests.py`'s list of CI test files would have named `test_board_lag.py`.
