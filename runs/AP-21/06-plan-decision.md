---
ticket: AP-21
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 1feeb15f4d08eac1e9020d890c6fbdf6cbd5e980
model: opus
tokens_out: total 98970
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Approved with twelve conditions. The design is right: one centred nav for every screen, and a short statement above the
picture on the live screen, with no script, server or file change. Five things have to change before the build.

- The proposed words make claims that are not true at every moment ("live", "you are watching") and promise videos that
  do not exist yet. They are replaced below.
- "Without scrolling" is measured against screen sizes, not against what a browser shows. It is measured at 1440x780
  and 390x660 instead.
- One assertion has no broken version: the statement being visible.
- The three items that only a person can check would hold the ticket open, because `tools/board.py` refuses to close
  a ticket with an unticked item. They move to a ticket of their own.
- The plan says the statement is both "in the header" and "in the live screen". It goes in the header, outside the
  three screens, and nothing inside them changes. That also keeps the work clear of AP-24 and AP-28.

## What was done

I read `CLAUDE.md`, `.claude/rules/RULES.md`, `docs/workflow.md`, the first part of `.claude/skills/finish/SKILL.md`,
the ticket, `01-pm.md`, `04-plan.md`, `05-compliance-plan.md`, `docs/decisions/2026-12-16-one-heavy-build-light-beside.md`,
`runs/AP-27/04-plan-decision.md`, `services/web/live/index.html` at 1feeb15, and the `Parts` parser and `Screens` tests in
`services/runner/test_show.py`. To check that the work stays compatible, I also read the diff of `agent/AP-24-deploy`
to `index.html` and condition 3 of `runs/AP-28/06-plan-decision.md` on `agent/AP-28-lab-backlog` in the main working
copy. I did not write the proposal. I ran nothing but `git`, `grep` and `sed`.

**Options considered.** (a) Approve as written. (b) Approve with conditions. (c) Reject. (a) is out because of the
faults below. (c) is not needed: every fault can be fixed inside the plan's design.

## Evidence

- **Where the statement sits.** The plan puts a `<section class="what">` "in the header" and then says "the statement
  sits in the live screen". In `index.html`, `<header>` is outside the three `<section data-screen>` blocks. So the
  statement is in the `outside` part of `Parts`, where `test_nothing_personal_on_the_cv_or_outside_the_screens` and
  `test_the_links_outside_the_screens_are_the_nav_and_the_known_licence` already cover it. That is good. The extra
  `<section>` element is the part to avoid. Today every `<section>` on the page is a screen or sits inside one, and
  `Parts` uses `<section>` depth to tell the screens apart. A `<div id="statement">` gives the same result without that
  risk.
- **The plan's ids.** The plan relies on "ids `statement` and `stage` already or newly". `.stage` is a class inside
  `section[data-screen="live"]`. Adding an id there would edit a screen, which the compatibility rule below forbids. The
  browser can find it as `section[data-screen="live"] .stage`.
- **Claims that change.** AP-24 makes the page say "The show is being updated; it comes back by itself" while the show
  is down (`agent/AP-24-deploy`, the `listen()` change). So "inventing a speedrun, live", "on air" and "You are watching
  the experiment" are false at those moments. `services/studio/` holds only a README, so "videos of the best runs"
  promises something that does not exist. The page does show replays of better attempts: these are the `film` events in
  the script.
- **The lead line.** The plan says "today's sentence, kept", but it proposes a different sentence that adds "live".
  Today's sentence stays.
- **Closing with people's items open.** `tools/board.py`, around line 303, refuses to close a ticket with any unticked
  Definition-of-Done item, and `docs/workflow.md` (stage 11) passes a test only with every item ticked with evidence.
  If items 3, 6 and 7 stay in AP-21, the ticket cannot merge until people have answered. During that wait the shared
  `index.html` work stays open beside AP-28 and AP-25. That is the blocked line that `RULES.md` §4 and the escalation
  rule forbid.
- **Window heights.** 1440x900 and 390x844 are screen sizes. A desktop browser on a 1440x900 screen shows about 780 to
  790 px of page below its tabs and address bar. Safari on a 390x844 phone shows about 660 px between its bars. A
  statement measured at 844 can sit below the fold on the phone the ticket names.
- **Centre measure.** On the live screen the page is taller than the window, so a vertical scrollbar can take width.
  Comparing against `innerWidth / 2` would put the centre off by up to half the scrollbar's width. The measure uses
  `document.documentElement.clientWidth / 2`.
- **AP-24 and AP-28.** AP-24 changes only the script of `index.html` (it adds `updated()` and an `updating` branch in
  `listen()`) and `serve.py`. AP-28's part B puts all its markup in `<div id="board">` inside
  `section[data-screen="lab"]`, scopes its CSS under `#board` and adds a `<script>` block of its own. AP-21 as
  conditioned touches neither. The three changes meet only in the file, not in the same lines.
- **Heavy and light.** The build's tests need a browser, which is on the heavy list. So under the decision of
  2026-12-16 the build as a whole is heavy, not only its browser run. AP-24 changes the same file, so AP-21's build
  starts after AP-24 merges, as the plan says. The tester's browser run is heavy too. Plans, compliance, review and the
  static tests are light.

## Decisions on the six open questions

1. **Statement above the picture, on the live screen. No separate landing screen.** AP-27 keeps the live search as the
   screen that opens first. A screen in front of it would cost every visitor a click before the show, and the project
   ranks spectacle first. Above the picture is better than beside it, for the plan's reason: beside it would narrow the
   picture and the thinking at 1440 px. *Revisit* if the stranger's test in the new ticket shows that people miss the
   statement.
2. **Words: replaced, see condition 4.** "A CV you can watch" is a riddle to a stranger and says "watch", which implies
   live. "An extended CV" is the maintainer's own phrase and plain English. "Its author" stays and no name is added:
   `CLAUDE.md` allows only the GitHub and LinkedIn links as personal facts, and the CV screen carries those.
3. **People's items move to their own ticket. AP-21 closes on the build.** Items 6 and 7 and the person's check of
   item 3 are not dropped. Announcing the page stays gated by them, in a ticket that a request to the maintainer blocks.
   The `pm` makes the split (condition 1). Splitting is its role, not the decider's.
4. **Heights: 1440x780 and 390x660** (viewport sizes, see Evidence). This is stricter than the plan. If the statement
   does not fit at 390x660, the build may move the phone's numbers below the statement. It may not make the text
   smaller than 15 px or the heights larger.
5. **Evidence screenshots in `runs/AP-21/` are not "new image files"** in the sense of item 4. That item is about what
   the page ships and shows, as in AP-27. Nothing under `services/` gains an image, and the fixture picture is not
   committed.
6. **The same larger, centred nav on all three screens.** Item 1 says "at the top of every screen", and there is one
   `<nav>` for all of them. Only the statement and the numbers are live-only.

## Conditions

These bind the build, the reviewer and the tester, together with the plan and the four compliance conditions of
`05-compliance-plan.md`. Compliance condition 1, on the records of people's tests, travels with the moved items to the
new ticket.

1. **The split comes first.** Before the build's first commit, the `pm`, in a clone of `main`, takes AP-21's items 3, 6
   and 7 word for word into a new Task, "Announce the live page". It files the request for the maintainer's look and
   for finding a watcher who does not know the project in `admin/requests/`, and sets `blocked_by` on the new ticket.
   The new ticket also carries compliance condition 1 of this ticket. AP-21 keeps items 1, 2, 4 and 5 unchanged and
   gets a dated comment that names this decision. If the `pm` changes the words of any item that stays, the plan comes
   back to the decider. The build record names the `pm` record and its commit.
2. **The build starts from `main` with AP-24 merged, in the heavy slot.** It records the `index.html` lines of
   `<header>` and `<style>` before it edits them. If AP-24's merge changed `<header>`, the `nav` CSS or a
   `section[data-screen]` rule, the plan comes back here before any edit.
3. **What may change.** In `services/web/live/index.html`, only the `<header>` markup and, in `<style>`, rules whose
   selector starts with `header`, `h1`, `nav` or `#statement`, plus media queries made of such rules. These stay
   byte-identical to the `main` the build started from:
   - everything from `<section data-screen="live">` to the end of the file (the three screens, the footer, every
     script);
   - every `section[data-screen…]`, `main`, `.stage` and `body` rule;
   - `serve.py`.

   The statement is a `<div id="statement" data-only="live">` inside `<header>`, after the nav and the lead. It is not a
   `<section>`. The reviewer checks this with one command and quotes its output: `diff` of the
   `sed -n '/<section data-screen="live">/,$p'` output between the build's merge base and the build.
4. **The words, used verbatim.**
   - Lead, unchanged: "An AI agent invents a speedrun. It has an idea, a script tries it in the game, and it learns
     from what happens."
   - Heading: "What is this site?"
   - 1: "**An extended CV.** Its author builds software with a team of AI agents. This site and its speedrun agent were
     built that way."
   - 2: "**Media made by AI.** The game picture, the agent's commentary and the replays of its best attempts are made by
     AI agents and their code."
   - 3: "**A test of new formats.** Would speedrun communities watch an AI that learns and improves itself in public?
     This page is that experiment."

   Any change of words after the build goes through the new ticket of condition 1, with a new look by the decider.
5. **Static checks of the statement, each with its own broken version shown failing and then restored:**
   - (a) exactly three `li` in `#statement`. Break: delete the third.
   - (b) item 1 contains "extended CV" and "AI agents". Break: "A CV you can watch".
   - (c) item 2 contains "Media" and "replays". Break: drop the word "replays".
   - (d) item 3 contains "new formats" and "speedrun communities". Break: "speedrun fans".
   - (e) no `href` and no `img` in `#statement`. Break: a link to `/lab` inside it.
   - (f) none of `agentic`, `kitchen`, `foreman`, `decider`, `backlog`, `ticket`, `token`, `LLM` or `Doom` in the
     statement, case ignored, as whole words. Break: "an agentic kitchen" in item 1.
   - (g) none of `live`, `on air`, `right now`, `you are watching` or `no human` in the statement or the lead, case
     ignored, as whole words. Break: the plan's old lead "An AI agent is inventing a speedrun, live."
   - (h) each `li` has at most 25 words. Break: a 30-word item.

   The tests find things by `#statement`, `nav`, `data-only` and `data-screen`. They never find them by line numbers,
   by counting `<section>` or `<script>` elements, or by heading text outside `#statement`.
6. **The browser run, one row per case, each case with its own break shown failing.** Run at 1440x780 (desktop) and at
   390x660 (mobile emulation, scale 3) on `/`, `/lab` and `/cv`.

   | Case | Pass | Break that must make it fail |
   |---|---|---|
   | nav centred | nav's centre within 2 px of `clientWidth / 2` | `justify-self: start` on the nav |
   | all three links inside the window | every link's rectangle inside the window, at both sizes | at 390 px, `white-space: nowrap` and 120 px side padding on `nav a` |
   | nav at the top | nav's top under 120 px | the statement moved above the nav in the markup |
   | nav above the content | nav's bottom above the top of the first visible content (the statement on `/`, the screen's `h2` on `/lab` and `/cv`) | `position: absolute; top: 40vh` on the nav |
   | the current screen marked | exactly one link with `aria-current`, and it is the screen's own | the break of the plan, `aria-current` kept on the Live link (in the browser run's copy only, never committed) |
   | statement visible | statement's bottom ≤ `clientHeight` on `/`, at both sizes | `margin-top: 100vh` on `#statement` |
   | picture on the first screen at 1440 | `section[data-screen="live"] .stage` top under 60 % of the window height and at least 40 % of the stage inside the window | 700 px padding above `main` |
   | statement only on the live screen | `#statement` not shown on `/lab` and `/cv` | `data-only` removed from it |

   The six screenshots are taken at these two sizes. The run follows conditions 4 and 5 of
   `runs/AP-27/04-plan-decision.md`: the page server alone from the clone on a literal free port, a fixture picture in
   the clone's ignored results folder, one headless browser found and ended by its pid file under `timeout`, no show,
   no container, port 8018 and the show's service untouched, and the service's state recorded before and after. Breaks
   that need a page change are made in a copy served for that run and never committed.
7. **Each break counts its own failure.** The build record lists every row of conditions 5 and 6 with its break and the
   failing line of output. A row whose break cannot be made to fail is taken out of the claim, not kept as a test that
   only passes.
8. **Fixture and screenshots.** The fixture picture is a neutral generated image (compliance condition 3). It is
   written to the ignored results folder and never committed. The screenshots follow compliance condition 2. The diff
   has no image under `services/`. The page has no new `<img>`, `<link>`, `<script src>`, cookie or storage. Each of
   these is a static test with its break, as in the plan's row 4.
9. **Item 5's comment** lists, with the date 2026-12-16, every point of the maintainer's notes:
   - the nav;
   - the statement, with its three parts (extended CV, media, new formats);
   - the landing-screen reading, decided here;
   - the move of the people's items, with this decision named.

   Each point says whether it is done or ticketed. The plan's grep for `CV`, `media` and `new formats` is run before and
   after the comment is written. The comment follows compliance condition 4.
10. **Compatible with AP-24 and AP-28.**
    - AP-21 touches no script, no `serve.py`, nothing inside `section[data-screen="lab"]` and no rule scoped under
      `#board`.
    - The browser run finds the Lab by `data-screen="lab"` only and measures only the nav there, so AP-28's list under
      `#board` cannot break it.
    - Whichever of AP-21 and AP-28 part B merges second first merges `main` into its branch, then:
      - runs `test_show.py` as a whole;
      - re-runs the browser run's nav rows on `/lab` at both sizes;
      - quotes the last lines of both in its record.
    - If AP-28's part B is in build when AP-21's slot opens, the two do not run at the same time: both are heavy, and
      only one heavy job runs at a time.
11. **Heavy and light.**
    - Heavy: the whole build, because its tests need a browser, and the tester's browser run.
    - Light: compliance, review, the static tests and the retro.
    - The build does not run its static tests beside another heavy job on the grounds that they are light. They are
      part of a heavy build.
12. **What the record must not claim.**
    - The test ticks items 1, 2, 4 and 5 only.
    - The build and test records say plainly that the people's check of the words, the maintainer's look and the
      two-minute watch are in the new ticket and not done.
    - No record says the page "can be announced".

## Decisions and open points

- Decision: approved with the twelve conditions above. The build record shows each one met. The reviewer and the
  tester judge against the plan together with these conditions.
- Revisit if:
  - the statement cannot fit at 390x660 without text under 15 px;
  - AP-24's merge changes `<header>` or the shared CSS;
  - the stranger's test in the new ticket shows that the words are not understood. In that case the words, and
    perhaps the landing-screen question, come back to a decider through that ticket.

## Workflow observations

- A Definition of Done that mixes items a machine can tick with items only a person can tick cannot close under
  `tools/board.py`. The `pm` could split such items at product review, or the plan template could ask.
- "Without scrolling" needs a viewport size, not a screen size. A line in the design notes of `docs/workflow.md` or the
  plan template would save the next ticket the same question.
