---
ticket: AP-60
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 08c626d767f3f68273cbd2d9f5a9cebcfef21a9b
model: opus
tokens_out: total 111407
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Approved, with thirteen conditions. The plan in `04-plan.md` covers all eight Definition-of-Done items. Every check
has a broken version. Its facts hold against the code at the commit, and its contrast table recomputes exactly. Five of
its seven open choices stand as taken. One is overruled: the "Backlog" bar moves out of `#board` to the Lab level,
directly above the table. One is kept with a limit: work is still shown while development waits for tokens, but the
row says it waits. The hook into AP-25's block is kept, and the stored answer gets an expiry, because as written a
`/dev-state` that stops answering would leave a row marked as in work for ever.

The checks prove three of the maintainer's four points as the maintainer would see them on the live page: the header,
the table and the colours. The fourth (highlight, status and agent) is proven with a test state file only. On the live
page it appears only after AP-25's follow-up installs the exporter, and the records must say so (condition 10). The
build waits for AP-25's merge. Its light part needs no slot. Its browser part is heavy, takes one run in the heavy
slot, and was not run here.

## What was done

Read `CLAUDE.md`, `.claude/rules/RULES.md`, `docs/workflow.md`, the four files in `.claude/hooks/`, the settings that
wire them, `admin/sessions/2026-12-17-lab-backlog-view.md`, `admin/sessions/2026-12-17-cv-lab-and-rolling-release.md`,
the ticket `board/backlog/008-AP-60.md`, `runs/AP-60/01-pm.md` to `04-plan.md`, and AP-25's plans and decisions in the
reference copy (`01-plan.md`, `04-plan.md`, `06-plan-decision.md`). I checked the plan's claims against the commit:

- `services/web/live/index.html`: the shared `46rem` rule, the flex `#board summary`, `.b-work`, the colour
  variables, `nav` and `LAB_KEY`;
- the Lab markup: `#lab-agents` then `#board`;
- `serve.py`'s routes;
- AP-31's comment that its matrix "becomes the Lab's second view under AP-60's header";
- whether `tools/check_private.py` runs as the pre-commit hook.

I recomputed the WCAG ratios with one Python line. Nothing heavy was run.

## Rulings on the seven open questions

1. **Lab width 64rem, outside `#board`: approved.** At 46rem the title column would be about 236 px at 1280 px, which
   is the cramped look the maintainer called "very messy". A `#board`-only overflow is fragile, as the plan says.
   AP-28's condition 3 was about leaking rules into shared selectors. Splitting the shared selector so that the CV keeps
   `46rem` respects that, if a check pins the CV's width (condition 3). AP-25's `#dev` widens with the Lab, and check D
   covers it, because it measures the whole page.
2. **The "Backlog" bar: overruled. It sits at the Lab level, directly above `#board`, not inside it.** The plan's
   reason points the wrong way. The maintainer asked for the header because "there will be other navigation pages
   within the lab screen", and AP-31's comment already plans its matrix as "the Lab's second view under AP-60's
   header". A bar inside `#board` is hidden with the board when another view is shown, so it is the placement that
   would have to move. A bar of its own, right before `#board`, takes view links later without moving. It goes below
   `#lab-agents` and AP-25's `#dev` because those describe the whole Lab, not a view. It stays a heading in a `div`,
   not a `<nav>`, for the plan's reason (`show()` and `Screens`). Its CSS is scoped under its own id, so AP-28's
   condition 3 still holds (condition 2).
3. **Stage and agent in one Work cell: approved.** It keeps one table shape from 390 to 1280 px. It also keeps the
   maintainer's "status and current agent" together in one place. Priority and Side drop at 600 px or less and are
   repeated in the detail row, which the DoD lets the plan name.
4. **Status from stage, when only the file speaks: approved.** The DoD allows two words only, "in progress" and "in
   review". The stage line next to them says exactly where the ticket is. `deploy` and `retro` mapped to "in review" is
   the nearest of the two words: the `finish` skill runs the retro inside the pull request, before `main`'s board says
   done. The mapping must cover every record stage, and the closed table is never marked from the file
   (condition 6).
5. **Work shown while waiting for tokens: approved with a limit.** An open stage is still the ticket in work, so
   hiding it would make the row say less than is true. But "agent: developer" with nothing else claims that the agent
   runs, and in `tokens` it does not. The row adds the fixed words "waiting for tokens" (condition 4). This is the
   DoD's "invents none" applied to the agent's activity, not only to its name.
6. **One line hooked into AP-25's block: approved, with an expiry and a quieter re-render.** One fetch and one
   freshness rule are better than two. But `labDev` only runs when AP-25's block gets an answer. If `/dev-state` stops
   answering (an error, a restart, a long run of `updating`), the stored answer stays "fresh" for ever, because its
   `age` was measured once by the server. The stored answer therefore expires on the page's monotonic clock. Rows are
   also rebuilt only when the derived work changes, not every 10 s, so that an open row or a focused button is not
   replaced for nothing (condition 5).
7. **Waiting for AP-25's merge: approved.** Both tickets change `services/web/live/index.html`, and check C needs
   AP-25's real writer. A build against a hand-written fixture would leave the contract unproven, and it would meet a
   merge conflict in the same script block. This is ordering, not a `blocked_by`: no person is needed. The foreman
   takes other tickets meanwhile, so the line does not idle (condition 1).

## Do the checks prove the maintainer's four points as the maintainer would see them?

| The maintainer's words | Proof in the plan | Ruling |
|---|---|---|
| "missing backlog header (there will be other navigation pages within the lab screen)" | A: the heading is in the markup and shown at 1280 and 390 | Proven, once moved to the Lab level (condition 2) |
| "columns are not aligned well, looks not as a table, very messy" | B: left edges within 1 px at 1280 and 390, seen to fail on `main`'s page; D: the fit at 390, 600 and 760; screenshots | Proven on made-up data only. The maintainer looks at the real board, so B and D also run on the real board, and one screenshot shows it (condition 8) |
| "stories should have green marking, blue for tasks, red for bugs" | E: computed contrast; F: never colour alone | Contrast proven. Nothing stops a later edit from swapping the hues, so E also pins the four named values (condition 9) |
| "Tasks in progress should be visually highlighted and it's status and current agent ... visible" | G, H, C: with a test state file and AP-25's real writer | Proven in the page's logic. **Not visible on the live page** until AP-25's follow-up installs the exporter, because `main`'s board never holds a ticket in progress. The records must say this plainly (condition 10) |

## The heavy part

The plan's split is right. The markup, CSS, `labWork`, harness and `node` checks are light, as AP-28's decision ruled
for the same harness. The browser runs of B, D, E, G and A, and the screenshots, start Chrome and run `serve.py` as a
program, so they are heavy (`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`). The run happens once, in a
scratch clone, on its own port and its own results folder, so it touches neither the show nor its checkout (the
`show_checkout.py` hook refuses edits there in any case). The rules for it are condition 11.

## Stages recorded as folded

AP-60 is `ui: yes`, so the workflow lists a design stage and a test intent stage before the plan. There is no designer
agent yet. The plan carries the design choices (markup, widths, colours, shapes, the in-work look) and a test intent
row for every DoD item, as AP-28's plan did. This record rules both stages as **folded into the plan and decided
here**, so neither is skipped silently (`RULES.md` §3).

## Conditions

These bind the build, the tester and the `pm`. The plan's check table (A to J), its §5 rules on AP-25's field names
and its file list are the build's checklist, changed only where a condition below says so.

1. **Order.** Part 1 starts only once AP-25 is merged into `main`. AP-60 gets no `blocked_by`; the `pm` and the
   foreman skip it until then. The build's first step is the field-name diff of plan §5, recorded. A change of meaning
   comes back to a decider. If AP-25 is parked or cancelled, this decision is revisited before anything is built.
2. **The bar at the Lab level.**
   - `<div id="lab-views">`, holding an `h3` "Backlog", is the element directly before `#board`, after
     `#lab-agents` and AP-25's `#dev`.
   - It is not a `<nav>`, and its CSS is scoped under `#lab-views`.
   - Check A becomes: `#lab-views` holds a heading with the text "Backlog"; its next element sibling is `#board`; the
     page has exactly one `<nav>`. In the browser, the heading is shown at 1280 and 390.
   - Broken versions: the bar removed; the bar made a `<nav>`; the bar put back inside `#board`.
3. **Width.** Only `section[data-screen="lab"]` gets `64rem`. A static check asserts that the CV's `max-width` is
   still `46rem` and the Lab's is `64rem`. Broken version: the shared selector widened for both. The existing CV tests
   of AP-21 and AP-33 still pass.
4. **Tokens.** When `state.state` is `tokens`, the Work cell shows the status, then the fixed words "waiting for
   tokens", then the stage and agent. New case H(9). Broken version: `tokens` rendered like `working`.
5. **The hook's answer expires, and rows are rebuilt only on change.**
   - `labDev` stores the answer with `performance.now()` at receipt. `labWork` treats it as not known once
     `age + elapsed` is 90 s or more. The wall clock is never used, as AP-25 rules.
   - The Lab's own poll re-renders, so an expired answer stops marking rows within that poll.
   - `labDev` rebuilds rows only when the derived `{key: status, stage, agents, waiting}` differs from the last one.
   - Cases, in the `node` harness with a fake clock:
     - a fresh answer, then 90 s with no further call: no file-based work;
     - `updating` repeated past 90 s: the same;
     - the same answer twice: no row element created the second time.
   - Broken versions: no expiry; an unconditional re-render.
6. **Status mapping.** The stage-to-status table is one page constant. A light test asserts that each of the ten
   record stages maps to exactly one of the two words, and check C asserts the same against the stages AP-25's writer
   accepts. Rows of the closed table are never marked from the file (a new H case, a ticket in `done` named by the
   file). Broken versions: one stage removed from the table; the file applied to the closed table.
7. **Test values never trip the commit hook or the records.**
   - The hostile names of case H(6) are assembled at run time: the email, the path and the host name. The
     pre-commit `check_private.py` would refuse them as literals.
   - The path case uses no home path.
   - Failing messages name the kind of value, never the value.
   - The build record names the scratch clone, its port and the browser by role, never by path or host name.
8. **The real board too.** In the same browser run, before the fixture board replaces it, B and D also run against
   the clone's unchanged `main` board, on `main`'s page and on the change. One more capture, `lab-1280-board.png`, shows
   the real board after the change. The real board is public, but compliance's second look covers the screenshot like
   the others.
9. **The named colours are pinned.** Check E also asserts that `--t-story`, `--t-task`, `--t-bug` and `--t-epic` are
   `#5fcf6f`, `#5aa9ff`, `#ff5f56` and `#b98cff`. Broken version: the Story and Task values swapped.
10. **Say where point 4 is not yet true.** The build record, the test record and `STATUS.md` state it in the same
    words: on the live page a ticket is marked in work, with its agent, only once AP-25's follow-up installs the
    exporter on the server. Until then the live list shows what `main`'s board says. No record ticks or calls proven
    anything about the live server.
11. **The heavy run.**
    - Part 2 starts only when whoever started the build agent has said it holds the heavy slot. Part 1 runs beside
      any heavy job that does not touch `index.html`.
    - It is one run in a scratch clone. `serve.py` runs on a free port with the clone's own `AGENT_PERCENT_PORT` and
      results folder, never the show's port or checkout. Chrome is headless on loopback. There is no container and no
      `show` command.
    - It covers B and D on `main`'s page, then the change and its breaks, condition 8 and the screenshots, aiming at
      under ten minutes.
    - Both processes are stopped by their pid, and the record shows that nothing of theirs is left.
    - If the run needs more than this, it stops, the record says why, and it waits for the slot again.
12. **The tester's condition.**
    - The tester runs the full `test_show.py` and `runs/AP-60/seen_to_fail.py`. Every row A to I has a failing and a
      passing output in the build record, and so does every broken version of conditions 2, 3, 4, 5, 6 and 9.
    - The tester reads the screenshots against the maintainer's four sentences and writes one line for each: seen,
      or not seen and why. Point 4 is judged on the fixture screenshots, with condition 10's wording.
    - A browser re-run is wanted, not required, and never waits. It happens only if the heavy slot is given at the
      test stage, and only on a port of its own, never against the public show.
13. **Propagation.**
    - Everything the plan lists.
    - The `STATUS.md` line of condition 10.
    - A comment on AP-31 that its view link goes into `#lab-views`.
    - A comment on AP-32 that `labWork` and `LAB_DEV` are the shared reader.

## Evidence

- `index.html` line 63: `section[data-screen="lab"], section[data-screen="cv"] { max-width: 46rem; }`.
- Line 72: `#board summary { display: flex; flex-wrap: wrap; ...}`, which is the cause of the misalignment.
- Line 71: `.b-work` already exists.
- Lines 148-159: `#lab-agents` comes before `#board`, and there is one `<nav>` (line 101).
- WCAG ratios recomputed:
  - Story 9.53/8.85/8.09, Task 7.66/7.11/6.50, Bug 6.29/5.84/5.34 and Epic 7.39/6.87/6.28 on `#14110f`/`#1d1916`/`#2a2015`;
  - `--thought` 11.96, and the broken Story `#2e6b36` 2.93 on `--ground`;
  - the work row's background against an ordinary row 1.18.

  All agree with the plan.
- `board/backlog/012-AP-31.md`, the 2026-12-17 comment: "It becomes the Lab's second view under AP-60's header".
- `tools/check_private.py` registers itself as the `pre-commit` hook and finds email addresses, home paths and IP
  addresses. Hence condition 7.
- AP-25's `04-plan.md`: `/dev-state` gives `age` by the server's clock at the time of the answer, and
  `state` ∈ `working | resting | tokens | unknown`. `tokens` takes precedence over `working`, so markers can still be
  open while development waits. Hence conditions 4 and 5.
- `serve.py`: `/board` "reads, never wakes the lab". The scratch clone's own results folder keeps any `watched` touch
  away from the real lab.

## Decisions and open points

- Decision: **approved-with-conditions**, conditions 1 to 13. Question 2 is overruled; questions 5 and 6 are kept with
  limits; questions 1, 3, 4 and 7 stand as taken.
- Design and test intent are folded into the plan and decided here.
- For the `pm`, a note and not a condition: the maintainer's point 4 becomes visible live only with AP-25's follow-up
  (AP-25's condition 1(a)). Ranking it right after AP-60 would close the gap the maintainer asked about. The `pm`'s
  own observation, moving a ticket to in-progress on `main` when it is picked, would close it too.
- Revisit if any of these happens:
  - AP-25 merges with a different field meaning, or is parked;
  - AP-31 or AP-32 lands first and places its view elsewhere;
  - the heavy run cannot hold the fixture board's fit at 390 without the frame scrolling.
- Nothing goes to the admin dialogue: no money, account, credential, licence doubt, deletion or loosened gate.

## Workflow observations

- A `ui: yes` ticket meets a design stage that has no designer agent, and the plans fold it in without saying so.
  The plan rule could ask the plan to state the fold, so that the decider records it rather than finding it.
- A page block that depends on another block's poll needs an expiry of its own. The plan's limit rows covered stale
  data on arrival but not an answer that stops coming. This is worth adding to the examples of the limit sentence in
  the `finish` skill.
