---
ticket: AP-21
stage: test
role: tester
result: pass
commit: e212920e5da1175bcc1d566535d5d01fa326d654
model: sonnet
tokens_out: total 67632
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Items 1, 2, 4 and 5 hold at e212920. 41 cases run, 0 failed; every break I made was caught by the check meant for it.
The heavy slot was free and given by the caller: one page server per run on loopback ports 28431 and 28433, one headless
Chrome on 28432, all ended by pid file; port 8018 and the show were not touched. Items 3, 6 and 7 are in AP-50, not done
here; this record does not say the page can be announced.

## What was done

Read the ticket, the diff and `06-plan-decision.md` (conditions 3, 4, 5, 6, 9, 12). Ran my own cases in the clone and in a
copy of it, with my own CDP script for widths the builder did not use. Nothing was edited in the clone.

## Evidence

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | Condition 3: `diff` of `sed -n '/<section data-screen="live">/,$p'` of `index.html` on main vs the build | identical | identical; `serve.py` not in the diff |
| 2 | Diff of CSS rules | only `header`, `h1`, `nav`, `#statement` selectors and media of such rules | holds |
| 3 | No image files under `services/`; the 6 PNGs are in `runs/AP-21/` | none under services | holds; the only `<img>` is the game picture, which was there before |
| 4 | `test_show.py` whole (twice) | pass | 162 ran, OK, both times |
| 5 | Browser run `page_layout_browser.mjs` at 1440x780 and 390x660 on `/`, `/lab`, `/cv` | all rows pass | 37 rows, 0 failed (nav centre within 0 px; statement bottom 265.9 of 780, and 626.0 of 660; stage top 279.9 at 1440, 100 % inside) |
| 6 | Item 1 by eye: `live-1440.png`, `live-390.png` taken in my run | nav centred, three links visible, current marked | holds; at 390 the numbers sit below the statement as the decision allows |
| 7 | Item 2: statement words and its three parts | verbatim condition 4 | holds (static test and the screenshots) |
| 8 | My widths 320, 360, 600, 900, 901, 1024, 1360, 1361, 1920, 2560 on all three screens: nav centre vs window centre, links inside | centred, inside | centred on all, except `/lab` at 600 (7.5 px off, see note 1); links inside everywhere |
| 9 | Break: nav `justify-self: start` | "nav centred" fails | 6 FAIL at both sizes, all screens |
| 10 | Break: `#statement { margin-top: 100vh }` | "statement visible" and "picture" fail | 3 FAIL |
| 11 | Break: `data-only` removed from the statement | "statement only on the live screen" fails | 4 FAIL on `/lab` and `/cv` |
| 12 | Break: `aria-current` never removed | "current screen marked" fails | 4 FAIL ("marked: Live, Agentic Lab") |
| 13 | Break: nowrap and 120 px padding on `nav a` at 390 | "links inside" fails | 3 FAIL at 390 |
| 14 | Restored page after breaks | 0 failed | 0 failed |
| 15-23 | Static breaks: "A CV you can watch"; "clips" for "replays"; "fans" for "communities"; a link in an item; "ticket" in item 1; "live" in item 3; the old live lead; an `<img>` in the statement; a `<script src>` | each named check fails | each failed in its own test (`FirstScreen`), 1 or 2 failures each |
| 24 | Break: phone number and email inside item 1 | a check fails | 25-word test, `Screens` "nothing personal outside the screens" and `check_private.py files` (exit 1) all fail |
| 25 | Clean `FirstScreen` after all static breaks | OK | 13 tests OK |
| 26 | `/`, `/lab`, `/cv` served directly | 200 | 200 |
| 27 | `check_private.py files` on the real build | exit 0 | exit 0, with its warning that the private list is missing on this server, so names and streets were not checked |
| 28 | `tools/board.py validate` | valid | board is valid: 53 tickets |
| 29 | Item 4: the ticket's Comments list the notes point by point with the date 2026-12-16 | present | holds (nav, statement with three parts, landing-screen reading, people's checks moved to AP-50), each done or ticketed |
| 30-41 | Wide and tall windows (1920x1080, 2560x1300) and the 1360/1361 boundary of the media query | nav centred at the top, statement above the picture, no overlap | holds; at 1361 the title is at the left and the numbers at the right of the centred nav |

## Decisions and open points

Result `pass`. Notes, none a failure of this ticket's items:

1. On `/lab` the page is 756 px wide at any window under about 760 px (AP-28's list; the builder found it before editing). It
   makes the document scroll sideways, and at 600 px wide the nav is 7.5 px off the window's centre there. At 390x660
   the check passes because the header is capped to the window. The ticket's widths are fine; AP-28's list needs its own
   ticket, as the build record says.
2. At 320x568 and 360x640 the statement's bottom is 712 and 647, below the window. The ticket names only 390x660, which
   holds with 34 px to spare.
3. A full `test_show.py` run that I started while my second page server was running gave 14 errors; the same suite run
   alone, on the clone and on the copy, passes 162 of 162. I took this for port use and did not look further.
4. The people's checks (words read by a stranger, the maintainer's look, the two-minute watch) are in AP-50 and not done.

## Workflow observations

The builder's browser driver ran as written against a server I started myself, so the run is repeatable by a tester.
