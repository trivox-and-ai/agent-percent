---
ticket: AP-27
stage: build
role: developer
result: done
commit:
model: sonnet
tokens_out: not measured by the harness for this stage
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Built to `02-plan.md` under the eight conditions of `04-plan-decision.md`. One `index.html` holds three screens
(`/`, `/lab`, `/cv`), `serve.py` answers them from one exact-match dict, and 10 new tests plus 18 temporary breaks show
each refusal and each CV assertion failing first. The browser run (conditions 3, 5, 6, 7 and the screenshots) is the
tester's and is not done here.

## What was done

Commits on `agent/AP-27-three-screens` (full hashes are in `git log`; short ones here):

| Commit | What |
|---|---|
| a6c2a58 | comment on AP-26 (condition 8b), alone |
| 3641904 | `serve.py` (`PAGES`), `check.py` (5 known paths, 13 other paths) |
| f8301c9 | `index.html` (three screens, `startLive`, nav, canvas guard) and the tests in `services/runner/test_show.py` |

### The change, item by item

- **Three screens, one file.** `<section data-screen="live|lab|cv">`; the live section only wraps the old `<main>`. A
  `<nav>` of three real links sits in the header. The header's description and numbers carry `data-only="live"` and are
  hidden on the other two screens (they say "0 ideas so far" there, which would be false).
- **Own address.** `serve.py`: `PAGES = {"/": "live", "/lab": "lab", "/cv": "cv"}`, `if address.path in PAGES`. Host check
  still first, match exact, query ignored. A click on a nav link does `history.pushState` + `show()`; `popstate` handles
  back and forward; without script the links are ordinary page loads.
- **Starts once, never stops.** `startLive()` (guarded by `started`) sets the picture's `src`, its `onerror` reconnect,
  and calls `listen()` and `draw()`. It is called from `show()` only when the live screen is shown, so a page opened at
  `/lab` or `/cv` makes no `/picture` or `/story` request until the live screen is shown. The `<img>` has no `src` in the
  markup. Switching screens only toggles `hidden`.
- **Canvas guard.** `draw()` returns early (and asks for the next frame) when the canvas has no size, i.e. while hidden.
- **Placeholders.** Lab: "The Agentic Lab is being built", empty `#lab-agents`, `#lab-backlog`. CV: "The CV is being
  built", the two README links, empty `#cv-body`. No email, phone, image, domain.
- **Live part unchanged.** The diff of `index.html` against 3f3299f removes only 6 lines: the `<p>` and `.numbers` opening
  tags (gain `data-only`), the `<img>` line (loses `src`), and the old `onerror` + `listen(); draw();` tail (moved into
  `startLive`). Everything else is additions.
- **Test harness** (`PAGE` in `test_show.py`) got stubs for `querySelectorAll`, `addEventListener` and `history`, so the
  existing idea-story page tests still run against the new script.
- Not added: `/state` (condition 8a), any change to the 400 ms polling (8b); the AP-26 comment records it.

### Tests added (all in `services/runner/test_show.py`)

- `Server.test_the_three_screens_have_an_address_each`: `/`, `/lab`, `/cv`, `/lab?x=1` give 200, the same bytes as
  `index.html`, `nosniff`, `no-store`, CSP.
- `Server.test_only_the_named_addresses_answer_with_the_page`: 404 for each of 11 paths, one `subTest` per path.
- `Server.test_the_new_addresses_are_not_answered_under_an_unknown_host`: 403 for `/`, `/lab`, `/cv`.
- `Server.test_the_page_alone_does_not_wake_the_lab`: server side only; condition 3 says it is not the proof.
- `Screens` (6 tests, reading the served file with an `html.parser` that cuts it into `live`, `lab`, `cv`, `nav` and
  `outside`, skipping `<style>` and `<script>`): nav hrefs are exactly `/`, `/lab`, `/cv` (one nav); the Lab and the CV
  headings say "is being built"; the CV `href`s equal the two links read from `README.md`; CV, nav and outside-the-
  screens have no `@`, `tel:`, `mailto:`, run of 7+ digits or `<img>`; hrefs outside the screens are only the Freedoom
  licence, and the live and Lab sections have none; `listen()`, `.src =`, `draw()` occur only inside `startLive()`, which
  has the `if (started) return;` guard, is called once from `show()`, and the markup's `<img>` has no `src`.

## Evidence

### Test runs (all under `nice`)

- `python3 services/runner/test_show.py`: `Ran 110 tests ... OK` (31 s). The 10 new tests bring it from 100 to 110.
  `Server`, `Screens` and `Page` classes also run alone: `Ran 23 tests ... OK`.
- `python3 tools/board.py validate`: `board is valid: 44 tickets`.
- `python3 tools/check_private.py files`: no finding; it warns that the maintainer's private list is missing, so names
  are not checked (same as the plan compliance).
- `check.py` against `serve.py` alone on port 8028 (started under `setsid`, pid in the scratchpad, stopped by that pid,
  port free afterwards): `PASS`, `known paths ... 5`, `requests under an unknown host name: 6, refused with 403: 6`,
  `other paths tried: 13, answered 404: 13`.

### Every new check seen to fail (condition 1, 2 and the plan's table)

Method: `breaks.py` copies `services/`, `tools/` and `README.md` into a scratch folder, applies one break to the copy
(the worktree was never broken), and runs the one test there. Output below is the unittest `FAIL` lines; each exit was 1.
In the build tree every one of these tests passes.

| Break (condition) | Command (in the copy) | Failing result |
|---|---|---|
| prefix: `address.path == "/" or address.path.startswith(("/lab", "/cv"))` | `test_show.py Server.test_only_the_named_addresses_answer_with_the_page` | fails for `/labs`, `/lab/x`, `/cv.html` (also `/lab/`, `/cv/`, `/lab/../serve.py`): `FAILED (failures=6)` |
| case and slash: `(address.path.lower().rstrip("/") or "/") in PAGES` | same | fails for `/LAB`, `/Cv`, `/lab/`, `/cv/`: `failures=4` |
| file next to the page: serve `HERE / posixpath.normpath(unquote(path)).lstrip("/")` when it is a file | same | fails for `/serve.py`, `/index.html`, `/lab/../serve.py`, `/%2e%2e/serve.py`: `failures=4` (condition 1: all four have a break that lets them through) |
| new paths before the host check | `test_show.py Server.test_the_new_addresses_are_not_answered_under_an_unknown_host` | fails for `/`, `/lab`, `/cv`: `failures=3` |
| `/cv` dropped from `PAGES` | `Server.test_the_three_screens_have_an_address_each` | `failures=1` |
| the page branch calls `presence.story()` | `Server.test_the_page_alone_does_not_wake_the_lab` | `failures=1` |
| email in the CV section | `Screens.test_nothing_personal_on_the_cv_or_outside_the_screens` | `FAIL (screen='cv')` |
| `tel:` link in the CV section | same | `FAIL (screen='cv')` |
| run of 7 digits in the CV section (extra) | same | `FAIL (screen='cv')` |
| `<img>` in the CV section (extra) | same | `FAIL (screen='cv')` |
| email in the footer (extra) | same | `FAIL (screen='outside')` |
| third link in the CV section | `Screens.test_the_cv_carries_only_the_two_public_links_of_the_readme` | `failures=1` |
| new link in the footer | `Screens.test_the_links_outside_the_screens_are_the_nav_and_the_known_licence` | `failures=1` |
| `listen()` called at load | `Screens.test_the_live_part_starts_only_in_start_live_and_only_once` | `failures=1` |
| `src="/picture"` in the markup | same | `failures=1` |
| the `if (started) return;` guard removed | same | `failures=1` |
| nav without the `/cv` link | `Screens.test_every_screen_has_a_link_to_all_three` | `failures=1` |
| "being built" removed from the Lab heading | `Screens.test_the_lab_and_the_cv_say_that_they_are_being_built` | first break passed (the paragraph also said "is being built"): the test was too weak, it now also requires the exact heading text and one `h2`; rerun: `FAIL (screen='lab')` |
| prefix break served by `serve.py` on 8028 | `python3 services/web/live/check.py <pid>` | `other paths tried: 13, answered 404: 8` then `FAIL: a path other than the five known ones answers` (exit 1); the real server gives `PASS` |

The first run of the break script found only `exit 1` and no `FAIL` lines, because the scratch copy lacked `tools/`
(`ModuleNotFoundError: check_private`); that was an import error, not a test failure, and the table above is from the
rerun after copying `tools/`. The raw rerun output is in the scratchpad, not kept in the repository.

### Condition by condition

1. Met: table above, one break per case; the old claim that the four cases of the file row fail under one break
   is true only with the `normpath(unquote(...))` break, which I used.
2. Met: the test is scoped by region (CV section, nav, outside the three sections), skips style and script, and each
   assertion has its own break (email, `tel:`, third link, new footer link, plus digits, `<img>`, footer email).
3. Test-side met: static test of `startLive` and the markup, shown failing under `listen()` at load and `src` in markup.
   **Browser proof not done: the tester's.**
4. Not applicable to the build, written for the tester below. The only server I started was `serve.py` on 8028, stopped
   by its pid. Port 8018, `~/show` and `agent-percent-show` were not touched. No show, container, browser or image.
5. Not applicable to the build (tester's). Nothing was started on 9228.
6. Tester's. The design makes the count 1 by construction; it is not measured here.
7. Tester's. The `/` section differs from `base` only by the nav and the `data-only` attributes (diff above).
8. (a) `PAGES` holds only addresses answered with `index.html`; no `/state`. (b) the 400 ms polling is unchanged; the
   comment is its own commit, a6c2a58.

## Decisions and open points

For the tester (conditions 3-7), with the build's facts:

- Serve with `AGENT_PERCENT_PORT=8028 python3 services/web/live/serve.py`, writing the pid from the shell that starts
  it (`setsid bash -c 'echo $$ > pid; exec python3 ...'`; `$!` after `setsid` gave a wrong pid for me). Write
  `services/runner/results/live.jpg` (changing at least once a second) and `story.jsonl` there; delete `watched` first.
- Page contract to check in Chrome: at `/lab` and `/cv` opened directly, no `/picture` and no `/story` request in 5 s
  and no `watched`; clicking "Live" makes both appear; live, Lab, CV, live, back, forward leaves exactly 1 `/picture`
  request; the story list before and after the round trip is identical in order; the map canvas is drawn after the
  return (the guard in `draw()`); header "ideas so far / best" are hidden on Lab and CV and back on live.
- Screenshots (laptop 1366x768, phone 390x844, three screens each, plus `/` from `base` and from this build) are still to
  be taken. The compliance notes on screenshots apply: no browser chrome, user name, path or private address.
- Risks I could not check without a browser: `link.pathname` and `e.target.closest` in Chrome (standard, but unrun);
  `document.title` per screen; the phone layout of the nav (flex-wrap, not seen).
- Not done: `STATUS.md`, the ticket's boxes and the move are not touched, as instructed. `services/web/README.md` already
  says the page has three screens.

## Workflow observations

- The plan said "the served page" for a check that needed one screen; the decider's scoping (condition 2) required a
  small HTML parser in the test. A reusable `Parts` helper now exists in `test_show.py` for AP-28, AP-32 and AP-33.
- A break script that copies only `services/` fails with an import error that looks like a failing test; copy
  `tools/` too, and look for the `FAIL` line, not only the exit code.
- A break must be shown to fail on the claim it targets: my first "being built" break passed because a second sentence
  carried the same words; the test was tightened.
