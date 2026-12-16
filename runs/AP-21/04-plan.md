---
ticket: AP-21
stage: plan
role: developer
result: done
commit:
model: sonnet
tokens_out: total 81062
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Two edits to `services/web/live/index.html`, nothing else on the page. (1) The header becomes a centred bar: the three
nav links sit in the middle of the top row, larger, with the wordmark beside them on a wide screen and above them on a
phone. (2) The live screen gets a short statement under the header, "What is this site?", in three plain sentences: a
CV you can watch, a media studio, an experiment in new formats. The live picture stays on the first screen at 1440 px.
No server change, no new file on the page, no new request. The proof is mostly light (static tests and a word check);
one heavy run, a headless browser at two widths, proves what a static test cannot: where things are on the screen.
Three of the seven DoD items need a person and cannot be ticked by the build (see the end).

## Stages before the plan

**Product review (done, `01-pm.md`).** Accepted. The maintainer's notes of 2026-12-16 are the fixes. Read as: the
statement goes onto the live screen that opens first; a separate landing screen in front of it is not taken (AP-27 keeps
the live search first). Outcome: nothing to add; the other reading goes to the decider as an open question.

**Design (something is seen: the header and the first screen at 1440 and 390 px).** Proposal for the decider:

- *Header.* One grid row: wordmark `Agent%` left, nav centred, numbers (ideas so far, best, best human) right, at 1440 px.
  At 390 px the row stacks: wordmark, then nav centred, then numbers. The nav is the same single `<nav>` (the tests
  demand one), links 16 px with 8 px by 18 px padding (44 px tall target), current screen filled yellow as now plus
  `aria-current`. Three links of that size are about 330 px wide, so they fit 390 px without a menu. No sticky bar, no
  script change.
- *First screen, live only* (`data-only="live"`, so the Lab and the CV show the nav alone). Order: nav bar, one lead
  line (today's sentence, kept), then the statement as three short blocks side by side at 1440 px and stacked at
  390 px, then the picture and the thinking. The statement has no links and no pictures.
- *Height budget at 1440x900.* Header row about 64 px, lead 24 px, statement about 96 px (three blocks, two lines
  each), gaps; the stage then starts near y = 230 px and is 62vh high at most, so it is on the first screen. At 390x844
  the statement ends near y = 520 px; the picture may start below the fold on a phone (the DoD asks it only at 1440).
- *The words (proposal, English, no project jargon):*
  - Lead: "An AI agent is inventing a speedrun, live. It has an idea, a script tries it in the game, and it learns from
    what happens."
  - Heading: "What is this site?"
  - 1. "A CV you can watch. Its author builds software with a team of AI agents, and this site shows that way of working,
    live."
  - 2. "A media studio. The same agents make the content you see here: this live stream, and videos of the best runs."
  - 3. "A test of new formats. Does an AI that learns and improves itself on air interest speedrun communities? You are
    watching the experiment."
  Reasons: it names all three points of the maintainer's notes in his order; it says "AI agents", not "agentic";
  "the author" instead of a name; it does not say "kitchen", "ticket", "Freedoom" or "Doom" (ADR-003); the claim "no
  human" is left out because it needs to be true at every moment.
- *Another option, for the decider:* put the statement beside the picture instead of above it. Rejected: at 1440 px it
  would narrow the picture and the thinking panel, and on a phone it ends up in the same place as above.

**Test intent.** Per item, what must be proven and how: item 1 where the nav is (browser, measured, not looked at);
item 2 what the statement says (static: three blocks, each with its keyword) and where it is (browser: bottom of the
statement and top of the picture against the window height); item 3 a stranger's own words (a person, two minutes, no
agent counts); item 4 absence (static scan and the repository scan); item 5 the ticket's Comments (reading); items 6
and 7 a person. The build exposes nothing new for this: ids `statement` and `stage` already or newly on the elements
are enough for the browser run to measure.

## What was done

Plan only; no code, no server, no browser. Read: the ticket and `01-pm.md`, `index.html` (308 lines), the CV decision,
`docs/workflow.md`, AP-27's plan, decision and retro, the page tests of `services/runner/test_show.py` (class around
line 800: one nav, three screens, `outside` text has no `@`, `live` and `lab` hrefs are empty, the live part starts only
in `startLive()`).

### Per Definition of Done item: change, check, a broken version the check is seen to fail on

| # | Change | Check | Broken version it must fail on |
|---|---|---|---|
| 1 Nav centred, three links visible, current marked, screenshots | CSS of `header` and `nav` only (grid, `justify-self: center`, larger links); markup unchanged | **Static (light):** one `<nav>`, before the first `<section data-screen>`, three hrefs, header CSS keeps the centre rule. **Browser (heavy):** at 1440x900 and 390x844, on `/`, `/lab`, `/cv`: nav centre within 2 px of the window centre; every link's rectangle inside the window; exactly one link with `aria-current` and it is the screen's own; nav bottom above the first content. Six screenshots into `runs/AP-21/` | Nav moved back to the left (`justify-self: start`): the centre test fails at once. A second break: at 390 px links wrap to a second row outside the window (`white-space: nowrap` plus 120 px padding): the inside-the-window test fails |
| 2 Statement names all three; visible without scrolling; picture on the first screen at 1440 | A `<section class="what">` in the header with `data-only="live"`: heading and an `<ol>` of three `<li>` | **Static:** exactly three `li`; the first holds "CV" and "work", the second "media" and "videos", the third "new formats" and "speedrun communities"; no `href`, no `img`. **Browser:** statement bottom is at most the window height at both widths; at 1440 the stage's top is under 60 % of the window height and at least 40 % of the stage is in the window | Delete the third `li`: the three-points test fails. Put a 700 px padding above `main`: the picture-in-the-first-screen test fails at 1440 while the statement test still passes |
| 3 A stranger can say what it is for | The words above, after the decider; a short word check as a light first filter | **Static:** none of `agentic`, `kitchen`, `foreman`, `decider`, `backlog`, `ticket`, `token`, `LLM`, `Doom` in the statement; each `li` is at most 25 words. **The real check is a person:** two minutes, one question ("what is this site for?"), the answer written into `runs/AP-21/` with who, when and what they said. A fresh agent does not count (ticket comment of 2026-12-15) | The sentence "An agentic kitchen of tickets" in the first `li`: the jargon test fails. The person test is seen to fail only if the person cannot say it; the plan does not pretend to know in advance |
| 4 Nothing private added | None. No new file under `services/`; no script source other than the page's own; nothing drawn from configuration | **Static:** page has no `document.cookie`, `localStorage`, `sessionStorage`, no `<script src>`, no `<link>`, no `<img>` except the existing `#picture`, no `tel:`, `mailto:`, `@` in text outside the CV (the existing tests, kept). **Diff:** `python3 tools/check_private.py` on the diff and the record texts; list of changed files has no `.png` or `.jpg` under `services/` (the six evidence screenshots in `runs/` are the exception, as in AP-27) | Add `document.cookie = "seen=1"` to the script: the cookie test fails. Add `<a href="mailto:x@example.org">` to the statement: the existing `mailto`, `@` and hrefs-are-empty tests fail |
| 5 Every point of the feedback is listed with its date and done or ticketed | A closing comment on the ticket, dated, with one line per point: (a) nav, (b) statement, (b1) CV, (b2) media, (b3) new formats, and the landing-screen reading with its reason | **Reading by the reviewer** against the verbatim quote already in the ticket (2026-12-16); `python3 tools/board.py` validation in CI | Comment missing one point (no line for "new formats"): the reviewer's checklist is seen to fail; the plan adds a three-line grep (`new formats`, `media`, `CV` in the comment) the build runs before and after writing the comment |
| 6 The maintainer has looked and says it can be announced | None | A person, in the admin dialogue; recorded in `runs/AP-21/` with the date | Not testable by a machine |
| 7 A stranger watches two minutes and says what the agent is trying and whether it goes well | None | A person who does not know the project, on the real page; who, when and what they said in `runs/AP-21/` | Not testable by a machine |

Existing tests are kept as they are and run again; the statement sits in the live screen but carries no link, so
`parts["live"]["hrefs"] == []` still holds. Tests for items 1 to 4 are added to the same page class in
`services/runner/test_show.py` (the CI step already runs that file). The build shows each broken version failing
and restores it; one break per case, as the finish skill asks.

### Heavy and light

- **Heavy:** the browser run: headless `google-chrome` driven by a short script (node built-in `WebSocket`, loopback),
  two sizes (1440x900, 390x844 with mobile emulation), three addresses, six screenshots, the measures above. As in AP-27
  (decision conditions 4 and 5): the page server alone from the clone on its own port, with a fixture picture in the
  clone's own results folder; no show, no game container, no agent; the browser found by its own pid file and closed by
  the script, under `timeout`. The run takes the heavy slot; the build's unit tests and word checks are light.
- **Light:** every static test, the word check, `check_private.py`, the board validation, reading the diff.

### The shared file

`services/web/live/index.html` is also changed by AP-24 (in build, not on `main`) and AP-28 (planned). This ticket
touches the CSS of `header` and `nav`, the markup of `<header>`, and nothing in the three `<section data-screen>` blocks
or in the script. The Lab screen stays AP-28's; this plan does not edit it. The build starts from a `main` with AP-24
merged, re-reads `index.html` (the line numbers above are today's) and re-plans only if AP-24 moved the header.

### Cost and the stream

No model call, no request, no timer is added; the statement is static text. Screenshots show only the page: no browser
chrome, no user name, no path, no private address (AP-27's notes). Nothing goes to the maintainer.

## What this plan cannot prove

- That the words are understood: only a person does (items 3 and 7). The word check catches jargon, not confusion.
- That the page looks good: measures prove position and fit, not taste; the maintainer's look (item 6) does.
- Other sizes and browsers: two widths, one engine (Chrome). Tablet widths between 390 and 900 px, Safari and Firefox
  are not measured.
- The live picture itself: the run uses a fixture image; the layout box is proven, not the stream.
- That AP-24 and AP-28 merge cleanly with this change: found at the build's start by re-reading, not before.

## Open questions for the decider

1. Statement above the picture (proposed) or a separate landing screen in front of the live one (not taken, since AP-27
   keeps the live search first)?
2. The three words as proposed, or different? In particular "A CV you can watch" and "the author" (no name on the page).
3. Items 3, 6 and 7 need a person and cannot be ticked by the build. Close AP-21 on the build and put "announce the page"
   into its own ticket, or keep AP-21 open until the people have answered? (The finish skill merges when three agents
   agree; it does not wait for a person.)
4. Window heights: 900 px at 1440 and 844 px at 390 are assumed for "without scrolling"; is that the standard?
5. "No new image files": are the six evidence screenshots in `runs/AP-21/` fine? (Read as: yes, as in AP-27; none is
   shipped by the page.)
6. A larger nav on the Lab and the CV is the same bar; is that wanted, or the live screen only?
