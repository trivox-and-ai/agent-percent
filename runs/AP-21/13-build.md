---
ticket: AP-21
stage: build
role: developer
result: done
commit:
model: opus
tokens_out: total 162521
started: 2026-12-17
ended: 2026-12-17
---

## Summary

The nav is one larger bar, centred at the top of all three screens, and the live screen opens with the lead and a
statement, "What is this site?", in the three parts and the words fixed by condition 4 of `06-plan-decision.md`. Only
the `<header>` markup and rules whose selector starts with `header`, `h1`, `nav` or `#statement` changed (one new media
query of such rules); everything from `<section data-screen="live">` to the end of the file, every
`section[data-screen…]`, `main`, `.stage` and `body` rule, `serve.py` and AP-28's `#board` block are byte-identical to
`8168601`.

Tests: `test_show.py` 162, all pass (13 new in `FirstScreen`). `seen_to_fail_page.py` applies 16 broken versions of
the static checks, each after asserting that its text occurs exactly once: 16 fail, and the unchanged copy passes. The
browser run (`page_layout_browser.mjs`, headless Chrome, 1440x780 and 390x660 mobile at scale 3, on `/`, `/lab` and
`/cv`): 37 rows, 0 failed. `seen_to_fail_browser.py` applies the 8 breaks of condition 6: 8 fail where expected, and
the unchanged page passes after them. Board tool self-test 38 pass, `tools/tests` 95 pass, board valid (53 tickets). `check_private.py files` exits 0
with its warning that the private list is missing on this server, so names and streets were not checked by it.

One finding outside this ticket: AP-28's Lab list makes the Lab screen 756 px wide in a 390 px window (it is the same on
`8168601`, measured before any edit). The text of the list runs off the right edge (`lab-390.png`). The header is
capped at the window width so the nav stays centred and inside the window there; the list itself is not touched
(condition 3 forbids it). It needs a ticket of its own.

## Before the edit (condition 2)

The build starts from `8168601` (`main` at `5a0a9d7` merged in: AP-24's deploy and AP-28's Lab list). The plan was
written and decided against `1feeb15`. `git diff 1feeb15 8168601 -- services/web/live/index.html` has five hunks:

| Lines now | What | From |
|---|---|---|
| 58-74 | seventeen `#board ...` rules inserted after `section[data-screen] a` | AP-28 |
| 118-129 | the Lab screen's heading and `<div id="board">` | AP-28 |
| 140-262 | the Lab's own `<script>` block | AP-28 |
| 404-430 | `updated()` and the `updating` branch in `listen()` | AP-24 |
| 459 | `if (name === "lab") startLab();` in `show()` | AP-28 |

Lines 1-57 and 75-92 (the `<style>` up to the `#board` rules, the two media queries, `</style>` and the whole
`<header>`) are byte-identical to `1feeb15` once the `#board` lines are left out (`diff` of the two ranges with
`grep -v '^  #board'` is empty). No `header`, `h1`, `nav` or `section[data-screen…]` rule and no line of `<header>`
moved, so no condition is affected and the build goes ahead.

Recorded before the edit: `<style>` is lines 6-77, the `nav` rules lines 50-53, `<header>` lines 79-92.

## What was done

Files: `services/web/live/index.html` (header markup and CSS), `services/runner/test_show.py` (class `Statement`, a
parser, and class `FirstScreen`, 13 tests), `services/runner/seen_to_fail_page.py` (new),
`services/runner/page_layout_browser.mjs` (new), `services/runner/seen_to_fail_browser.py` (new),
`board/in-progress/001-AP-21.md` (item 5's comment), six screenshots and this record in `runs/AP-21/`.

**Condition 1.** The split is done: `runs/AP-21/07-pm.md`, commit `e843d4e` ("AP-21's items that need a person move to
AP-50, blocked on a request"). AP-50 holds items 3, 6 and 7 word for word and is blocked by
`admin/requests/2026-12-16-announce-the-live-page.md`. AP-21 keeps items 1, 2, 4 and 5.

**Layout.** The header is a one-column grid, capped at `min(100%, 100vw - 40px)`, in markup order: nav (centred by
`justify-self: center`), lead (centred), statement. At 1361 px and wider the title sits at the top left and the numbers
at the top right, both `position: absolute`, so the nav is centred on the window whatever their widths. Up to 1360 px
they return to the flow: title centred above the nav, the numbers below the statement (`order: 1`, as question 4 of
the decision allows for the phone), and the statement's three blocks stack. The breakpoint is 1360 px, not 1100 px as
first written: at widths between 1100 and about 1330 px the numbers would have overlapped the nav. Probed at 1366,
1361, 1360, 1200 and 1000 px: nav centred to 0 px, no overlap, no horizontal overflow. Text in the statement is 15 px,
headings 16-17 px. The nav links are 17 px, 8 px by 18 px padding, white text with a visible border; the current one is
filled as before.

**Condition 3, the one command.** `diff <(git show 8168601:services/web/live/index.html | sed -n '/<section data-screen="live">/,$p') <(sed -n '/<section data-screen="live">/,$p' services/web/live/index.html)`
is empty; so is the same diff of the `section[data-screen`, `main`, `.stage` and `body` lines. `serve.py` has no diff.

**Condition 5, static checks** (`python3 services/runner/seen_to_fail_page.py`; each break in a copy of the tree, each
text asserted to occur once):

| Row | Break | Failing line |
|---|---|---|
| (a) three items | the third `li` deleted | `AssertionError: 2 != 3` |
| (b) item 1 | "A CV you can watch" | `'extended CV' not found in 'A CV you can watch. Its author builds ...'` |
| (c) item 2 | "replays" dropped | `'replays' not found in "Media made by AI. The game picture, ..."` |
| (d) item 3 | "speedrun fans" | `'speedrun communities' not found in 'A test of new formats. Would speedrun fans watch ...'` |
| (e) no link, no picture | `<a href="/lab">` in item 1 | `Lists differ: [{'href': '/lab'}] != []` |
| (f) no jargon | "An agentic kitchen" in item 1 | `Lists differ: ['agentic', 'kitchen'] != []` |
| (g) no claim | the plan's old lead "... a speedrun, live." | `Lists differ: ['live'] != []` |
| (h) 25 words | item 3 at 30 words | `30 not less than or equal to 25` |
| place: live only | `data-only` removed | `Tuples differ: ('div', None, True) != ('div', 'live', True)` |
| place: after nav and lead | statement moved above the nav | `Lists differ: ['statement', 'nav', 'lead'] != ['nav', 'lead', 'statement']` |

Then the same tests on the unchanged copy: `unchanged copy: pass (OK)`; `16 of 16 broken versions fail`.

**Condition 8, nothing new loaded or stored** (same script):

| Case | Break | Failing line |
|---|---|---|
| cookie | `document.cookie = "seen=1";` in `show()` | `Lists differ: ['document.cookie'] != []` |
| storage | `localStorage.setItem(...)` in `show()` | `Lists differ: ['localStorage'] != []` |
| script from a file | `<script src="/extra.js">` | `<re.Match object; ... match='<script src'> is not None` |
| style from a file | `<link rel="stylesheet" ...>` | `<re.Match object; ... match='<link'> is not None` |
| one picture | a second `<img>` after the title | `Lists differ: ['<img alt="" id="logo">', '<img id="picture" ...>'] != [...]` |
| no image file under `services/` | `services/web/live/extra.png` created | `Lists differ: ['.../services/web/live/extra.png'] != []` |

The fixture picture is generated (a gradient with the words "TEST PICTURE", made by the headless browser), written only
to the ignored `services/runner/results/` and removed at the end. No image is under `services/` in the diff.

**Condition 6, the browser run.** `node services/runner/page_layout_browser.mjs 9231 8031 <folder>` against the clone's
page server: 37 rows, `0 failed`. The main measures:

| | 1440x780 | 390x660 (mobile, scale 3) |
|---|---|---|
| nav centre / window centre | 712.5 / 712.5 on `/` and `/lab` (scrollbar), 720 / 720 on `/cv` | 195 / 195 on all three |
| nav top | 16 | 60.8 (title above it) |
| nav bottom / first content top | 58.6 / 107.8 (`/`), 58.6 / 72.6 (`/lab`, `/cv`) | 103.4 / 222.2 (`/`), 103.4 / 117.4 |
| marked | Live, Agentic Lab, CV, one each | the same |
| statement bottom | 265.9 of 780 | 626.0 of 660 |
| stage | top 279.9 (limit 468), 100 % inside | not measured (the ticket asks it at 1440 only) |
| statement on `/lab`, `/cv` | not shown | not shown |

The breaks (`python3 services/runner/seen_to_fail_browser.py 9231 8032 <copy>/index.html`, each applied to the page of
a copy served on 8032, text asserted once):

| Case | Break | Failing line (first) |
|---|---|---|
| nav centred | `justify-self: start` on `nav` | `FAIL 1440 / \| nav centred \| nav centre 171.7, window centre 712.5` |
| links inside | `@media (max-width: 500px)`: `nav a` nowrap, 120 px side padding | `FAIL 390 / \| all three links inside the window \| 3 links, outside: Live -263-20, CV 390-653` |
| nav at the top | the statement moved above the nav | `FAIL 1440 / \| nav at the top \| nav top 184.0` |
| nav above content | `nav { position: absolute; top: 40vh }` | `FAIL 1440 / \| nav above the content \| nav bottom 370.6, first content top 55.2` |
| current marked | `else link.removeAttribute("aria-current")` removed | `FAIL 1440 /lab \| the current screen marked \| marked: Live, Agentic Lab` |
| statement visible | `#statement { margin-top: 100vh }` | `FAIL 1440 / \| statement visible \| statement bottom 1045.9, window 780` (and 1286.0 of 660 at 390) |
| picture at 1440 | `<main style="padding-top: 700px">` | `FAIL 1440 / \| picture on the first screen at 1440 \| stage top 979.9 (limit 468), -41 % inside` |
| statement only live | `data-only` removed | `FAIL 1440 /lab \| statement only on the live screen \| statement shown` |

Then `unchanged page: 0 failed`; `8 of 8 breaks fail where expected`. The run was made twice, the second time after the
breakpoint moved to 1360 px; the numbers above are from the second. The six screenshots in `runs/AP-21/`
(`live-1440.png`, `lab-1440.png`, `cv-1440.png`, `live-390.png`, `lab-390.png`, `cv-390.png`) are from the second
pass run, of the page alone (headless, no browser frame). The CV shot shows no email (the copy has no server
configuration).

**How it ran (heavy slot).** The page server alone from the clone (`AGENT_PERCENT_PORT=8031`) and one from a copy of
`services/web/live` in the scratch folder (8032, for the breaks), one `google-chrome --headless` on 127.0.0.1:9231 with
its profile in the scratch folder, all started under `setsid`, pids read from `ss -ltnp` into pid files. Every `node`
and Python run under `timeout`. At the end Chrome's process group was ended by its pid file (`ps -o pid= -g` empty),
both servers stopped by their pid files, ports 8031, 8032 and 9231 free, the profile, the copy and the fixture removed.
No show, no container; port 8018, the show's checkout, results and service untouched. Before and after, both runs:
`agent-percent-show` user unit `active`, system unit `inactive`, port 8018 listening; `/` 4.2G free both times, `/tmp`
718M then 687M free; memory available 1652 then 1839 MB.

**Condition 9.** Comment of 2026-12-17 under the ticket's Comments, one line per point of the notes of 2026-12-16: the
nav, the statement with its three parts, the landing-screen reading (decided), the people's checks (moved to AP-50, not
done). Lines of the Comments section with `CV` / `media` / `new formats`: 3 / 1 / 1 before, 4 / 2 / 2 after.

**Condition 10.** AP-28 merged first (`5a0a9d7`), and `main` is merged into this branch. `test_show.py` as a whole:
`Ran 162 tests ... OK`. The nav rows on `/lab` at both sizes are in the browser run above:
`pass 1440 /lab | nav centred | nav centre 712.5, window centre 712.5` and
`pass 390 /lab | nav centred | nav centre 195.0, window centre 195`; last line `0 failed`.

**Condition 12.** This build proves items 1, 2, 4 and 5 only. The people's check of the words, the maintainer's look and
the two-minute watch are in AP-50 and are not done.

## Decisions and open points

- The header is capped at the window's width (`min(100%, 100vw - 40px)`) because AP-28's Lab list is wider than a
  390 px window (756 px, the same on `8168601`). Without the cap the nav was centred on the overflowing column, at 388 px,
  and two links were off the screen (`FAIL 390 /lab | nav centred | nav centre 388.0, window centre 195`). The list's
  overflow itself is AP-28's and outside condition 3; it should become a ticket for the `pm`.
- The browser scripts are committed with the tests so the reviewer and the tester can read what was measured; they are
  heavy and not in CI.
- Measured in one engine (Chrome) at the two sizes the decision names, plus the probe widths above. Other browsers and
  tablet widths are not measured.

## Workflow observations

- The scratch folder kept screenshots of an earlier session under the same names pattern; copying `*.png` from it
  brought ten foreign files into `runs/AP-21/` for a moment (removed before any commit). A browser run should write to a
  fresh, empty folder of its own.
