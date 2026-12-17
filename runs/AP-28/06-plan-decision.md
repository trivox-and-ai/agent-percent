---
ticket: AP-28
stage: plan-decision
role: decider
result: approved-with-conditions
commit: e5b81cab295ff69b3925eeb47f627810a1b13edc
model: opus
tokens_out: total 95099
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Approved, with thirteen conditions. The plan has a change, a check and a broken version for every Definition of Done
item. It keeps "the order" in one place, `Board.queue()`. It treats titles and the `key` query as hostile and says what
it cannot prove. The build is light. Five things are wrong or missing, and the conditions fix them:

- Two of the plan's static checks fail on `main` as it is today, because the page already calls `location.reload()`.
- The plan has the build start after AP-24 merges, which would stop it running beside AP-24, the reason it was picked
  now. Only the files AP-24 also changes need to wait.
- The plan does not say that the "in work" mark will almost never show on the live site. A ticket moves to
  `in-progress` on its own branch and reaches `main` only as `done`, so `main` holds no ticket in work even while AP-24
  is being built.
- The plan does not say what the page does while AP-24's stand-in is answering, which gives 404 for `/board`.
- The plan does not say how the list survives the layout rework the maintainer has just asked for.

## What was done

I read `CLAUDE.md`, `RULES.md`, `docs/workflow.md`, the first paragraph of the finish skill, the ticket and its comments,
`runs/AP-28/04-plan.md`, `runs/AP-28/05-compliance-plan.md`,
`docs/decisions/2026-12-16-one-heavy-build-light-beside.md` and `docs/decisions/2026-12-14-half-product-half-support.md`.
I also read the epics, `services/web/live/index.html` (searched), `services/runner/test_show.py` (class `Server` and the
`node` page check), `tools/board.py` (`open_blockers`, `git`, `--self-test`), the CI workflow, and the diff of
`agent/AP-24-deploy` against `main` for `services/web/live/` (including its stand-in, `updating.py`). I did not write the
proposal. I ran only `git`, `grep`, `sed` and `ls`, and I built and started nothing.

## Evidence

- **Every DoD item has a change, a check and a broken version.** I checked the plan's table row by row. Rows 2, 5 and 6
  have broken versions that really make their checks fail: `queue()` with backlog before todo against a hand-written
  list; `innerHTML` against both the static check and the fake-DOM check; a 60 s cache against the injected clock at
  21 s. Row 2's check "on the real `board/` the order equals `Board.queue()`" only shows that the server passes the
  order through unchanged. The independent proof is the hand-written list on the fixture (condition 8).
- **Two static checks fail on `main` before anything is built.** `index.html` line 266 has
  `if (news.next < next) location.reload();`, and AP-24 adds a second `location.reload()` in `updated()`. A check that
  "nothing calls `location.reload`" across the whole page fails on `main` today, so it cannot be seen to fail because
  of the broken version. The page has no `.sort(` and no `innerHTML` today, so a page-wide ban on HTML sinks is sound.
- **Heavy or light.** The decision's heavy list is: a container or an image, a show or a test show, a deploy, a
  browser, the speedrun agent's thinking on the live show. Class `Server` in `test_show.py` makes `serve.server(page, 0)`
  in a thread of the test process, on a port the system picks. CI has run it in every build so far and it starts no
  `show` program. The `node` page check (class `Page`, line 1190) runs a script without a browser. I agree with the
  planner: "a page server started" means the page as a program (`show start`, or `serve.py` run as a process), not the
  loopback server inside a unit test. **The build is light.**
- **AP-24 and the "same files" rule.** On `agent/AP-24-deploy`, AP-24 changes `serve.py` (`CHECKOUT = HERE.parents[2]`,
  `/version`, `/deploys`, `server()`, `serve_until_stopped`), `index.html` (`updated()`, the `listen()` branch for the
  update state) and adds `updating.py`. It does not touch `tools/board.py`, `check.py`, `test_show.py` or the epics. The
  decision says two builds that change the same files do not run at the same time. That rule covers `serve.py` and
  `index.html` only. The rest of AP-28 can be built now.
- **What the stand-in answers.** During an update, `updating.py` answers `/`, `/lab`, `/cv`, `/story` and `/level`, and
  gives a fixed 404 for every other path, `/board` included. The plan's "failed or stale" line covers a 503 from the
  page server but does not name this 404.
- **The "in work" mark has nothing to mark on `main`.** `board/in-progress/` and `board/in-review/` are empty on `main`.
  On its own branch, AP-24 stands in `board/in-progress/001-AP-24.md`. Only one first-parent commit of `main` has ever
  touched `board/in-progress/`, and that was during the bootstrap. Tickets move to `in-progress` on their branch and
  reach `main` as `done`. The server's checkout follows `main`, so the live list will mark nothing, and AP-24 shows as
  an unmarked backlog ticket at the top. The plan calls this "correct". It is correct for the code but not for the
  visitor, and the plan has to say so.
- **The board tool reads request files.** `open_blockers` reads `admin/requests/<name>.md` to find out whether a
  request was answered. Compliance said the tool does not read `admin/`. The tool reads only the request's `status`, so
  nothing leaks today. The export still must not carry a request's name or text to the page (condition 5).
- **`side` and the 2026-12-14 decision.** That decision lists the lab, the stream, the videos and the website as
  product, and the workflow, tools, operations and debt as support. It does not name the Agentic Lab (EPIC-07). The
  `pm` has counted AP-27 as product, and the Lab is a screen of the website.

## Decision

**Light build: decided.** The loopback server inside a unit test and `node` with a hand-made DOM are light. The page
run as a program, a `show` command that starts a process, a container and a browser are heavy.

### The planner's six open questions

1. **Where `side` lives: on the epic files**, as the plan says. A table inside `board.py` would hide a rule that the
   decision file states in prose, and a new epic without a side would pass unnoticed. With the field, `validate`
   refuses it. The values are: EPIC-01 support, EPIC-02 to EPIC-05 product, EPIC-06 support, and EPIC-07 product,
   because it is a screen of the website and that is how the `pm` has counted it. If the maintainer reads EPIC-07
   otherwise, only one line changes.
2. **Who refreshes the export: the page server**, at most once every 20 s and only while asked, by running the board
   tool on the checkout it runs from. AP-24's page reloads only when the commit it started from changes, "so that a
   merge of documents reloads nobody". That means a board-only merge updates the checkout and leaves the page server
   running. A server that reads the checkout sees the change with no new deploy step. A file written by AP-24's deploy
   would tie this ticket to code that is not merged and would add a second writer. If AP-24 turns out to have no step
   that updates the checkout after a merge of documents only, the build record says so and the claim "within a minute"
   stays unproven on the live server (the plan already lists this).
3. **No "next" mark.** The problem asks "which comes next", and a "next" mark computed from `main` would be wrong
   today. The first unblocked ticket on `main` is AP-24, which is already in work on its branch, so the mark would point
   at the wrong ticket. A visible claim that is wrong is worse than no claim. The list's own order and its rank numbers
   answer "what comes after". Revisit once the work in progress reaches `main` (note to the `pm`, below).
4. **The tester's browser run is wanted, not required, and never waits.** If the heavy slot is free when the test stage
   runs, the tester takes one short run there (condition 12). If not, the record says it was skipped, and the
   real-browser proof goes into the test of the layout-rework ticket, which rewrites `index.html` and has to run a
   browser anyway. DoD items 5 and 6 are proven by the checks that were seen to fail, not by this run.
5. **Comments in full: yes**, as plain text, with no Markdown rendered. The board is public by rule, and a comment that
   held a private value would already have leaked on GitHub. The text is shown exactly as written. It is never turned
   into links or markup.
6. **Tickets with no epic: the build leaves them alone.** The line shows a dash for `side`, with the text "no epic", and
   never guesses. AP-43 and AP-44 are done and hidden at first. Giving AP-45 an epic is the `pm`'s job (note below).

### Conditions that bind the build and the tester

1. **Light, and it stays light.** The build adds no case that starts `serve.py` or `show` as a program, a container or
   a browser. It runs `test_show.py`, `tools/tests/test_board.py` and the mutation runner exactly as CI does. If any
   step turns out to need something on the heavy list, the build stops, the build record says why, and the step waits
   for the heavy slot.
2. **Two parts, so the build runs beside AP-24.**
   - **Part A, now, on `agent/AP-28-lab-backlog`:** `tools/board.py`, the seven epic files,
     `tools/tests/test_board.py`, the new `services/web/live/board.py` (`board_answer`), and its tests in
     `test_show.py`. These tests call `board_answer` and the line renderer directly, and their new classes do not
     need `serve.py`'s new branch.
   - Class `Screens` (line 810) checks for the Lab heading "The Agentic Lab is being built". That check is changed in
     Part B, together with the heading, and not before.
   - **Part B, only after AP-24 is on `main`:** merge `main` in first. Then add the import and the one `/board` branch
     to `serve.py`, using AP-24's `CHECKOUT` constant rather than a second constant for the repository root. Then
     change `index.html` and `check.py`, and add the server cases to class `Server`.
   - If Part A is done before AP-24 merges, the build record says so, the branch waits, and the line takes other light
     work. Part B starts by recording which lines of `serve.py` and `index.html` moved since `895f81a`.
3. **Compatible with the layout rework.** The maintainer has asked for centred top navigation and a first screen that
   says what the site is. The Lab list is built so that the rework can move it without touching it:
   - All its markup sits in one element, `<div id="board">`, inside `section[data-screen="lab"]`.
   - Every CSS rule is scoped under `#board`. The nav, the other sections and the shared rules are not changed.
   - The script is a `<script>` block of its own. Its only entry point is `startLab()`, and the change to `show()` is a
     single line that calls it.
   - The tests find the list by `data-screen="lab"` and `#board`. They never find it by its position among the
     sections, the nav, the order of the screens or a heading's text.
   - Whichever of AP-28 and the rework merges second merges `main` in first, runs `test_show.py` and the mutation
     runner again, and quotes their last lines in its record.
4. **Static checks are scoped so that they can fail.**
   - The checks "no `location.reload`" and "no `.sort(`" apply only to the Lab's script block, and each is seen to fail
     with that call inserted into the block. They would fail on `main` today if they read the whole page.
   - The ban on `innerHTML`, `outerHTML`, `insertAdjacentHTML` and `document.write` applies to the whole page.
5. **The request is hostile.**
   - `key` must fully match `AP-\d{1,6}` (`fullmatch`, not `$`), and there must be exactly one `key` value. Otherwise
     the answer is 400.
   - `done` counts only when it is `1`; any other value counts as absent. Other query parameters are ignored.
   - No part of the request is echoed back.
   - Texts are looked up by key in the cached export only.
   - The board tool runs with `sys.executable` and a fixed argument list, with no shell and a 10 s timeout. Its root
     and working folder come from module attributes and never from the request. Its stderr is discarded, and the log
     says only "board export failed" with the exit code (compliance note 1).
   - A `request/...` blocker is shown as "a request". The request's name and text never leave the server.
   - Each refusal has a case that is seen to fail with its broken version: `$` in place of `fullmatch`, the last `key`
     taken, and the stderr passed on.
6. **The board's text is hostile on the page.**
   - Every string is set as text.
   - A link is built only when `file` fully matches
     `board/(backlog|todo|in-progress|in-review|done|cancelled)/\d{3}-AP-\d+\.md` and `kitchen` fully matches
     `runs/AP-\d+`. Otherwise there is no link.
   - A blocker is shown as a key only when it matches `AP-\d+`.
   - The fake-DOM case renders these titles: `<img src=x onerror=alert(1)>` and `</details><script>x</script>`. It also
     renders a comment `[x](javascript:alert(1))`, which must stay text and create no link.
   - These cases are seen to fail with `innerHTML` and with a link built from an unchecked `file`.
7. **The stand-in and a stale answer.** A non-200 answer, an answer that is not JSON, or an answer with
   `"updating": true` keeps the list already shown and adds the "could not be read" line with the list's age. The page
   never clears the list on a failure and never reloads for `/board`. A renderer case feeds a 404 and then a 200 and
   checks that the list survives the 404. It is seen to fail when the list is cleared on an error.
8. **The order is checked against the rule, not only against itself.**
   - The test of `Board.queue()` uses a hand-written expected list on a fixture whose name order, key order and
     priority order all differ from the rank.
   - One more test reads the column order from the sentence in `docs/workflow.md` ("in-review before in-progress before
     todo before backlog") and compares it with the order `queue()` uses. It is seen to fail with two columns swapped.
   - The build record says that the comparison on the real board only proves the order is passed through unchanged.
9. **`side` is validated.** `validate` refuses an epic with no `side` and an epic with an unknown `side`. Each refusal
   is seen to fail. The values are those of question 1. No ticket file is edited.
10. **The export is read-only and runs no git.** A test runs the export with `Board.git` patched to raise, and counts
    the files under the fixture root before and after (equal). It does not rely on a read-only folder alone, because a
    run as root writes anyway. It is seen to fail when the export is written into `dist/`.
11. **Broken versions are scripted.** Each broken version in the plan's table, and each one these conditions add, is an
    exact-text change applied by a script that asserts the text occurs exactly once. The tester can run that script
    again. The build record quotes, for each one: the failure, then the pass after the restore. A test that needs
    `node` fails when `node` is missing; it is not skipped.
12. **What the tester runs.**
    - At least these cases of their own:
      - a fixture title holding markup, through the loopback `/board` answer and the renderer;
      - `?key=AP-1%0A`, `?key=ap-1`, `?key=AP-1&key=AP-2` and `?key=AP-1234567`, each 400;
      - the 404-then-200 case of condition 7.
    - The private-value scan of compliance note 3 over `/board` and three `?key=` answers on the real board.
    - If the heavy slot is free, one browser run of under five minutes: the markup title shown as text, a board change
      seen within 60 s, and screenshots at 1366 and 390 wide, scanned like the answers. If the slot is not free, the
      record says the run was skipped (question 4).
13. **The build record says what the plan left out.**
    - On `main` today the "in work" mark shows nothing, although AP-24 is being built. A ticket moves to `in-progress`
      only on its own branch.
    - A deploy that changes the page's code reloads the page, so "without a reload" holds for changes to the board
      only.
    - The page never claims that nothing is in work: there is no text like "nothing is being worked on".

### Notes to the `pm` (not conditions of this build)

- File a ticket so that the board on `main` shows the ticket in build. Either the move to `in-progress` reaches `main`
  when a build starts, or the foreman publishes what it is building. Until then, the most visible promise of this
  screen ("which ticket is being worked") is empty on the live site. A "next" mark waits for the same ticket.
- Give AP-45 an epic. It is about deploy checks, so EPIC-06 (support) looks right.
- The layout-rework ticket takes over the real-browser proof of the Lab list if the tester skips it here.

## What this decision cannot see

- Whether AP-24's deploy updates the checkout after a merge of documents only. I read this from its comment and its
  `/version` design, not from a run.
- Whether the layout rework, which has no ticket text yet, will keep `section[data-screen="lab"]`. If it renames the
  screens, condition 3 limits the work to one selector, but there will still be work.
- How the list looks. Nothing in this decision or the plan's checks sees the layout.

**Revisit when:** AP-24 merges with a `serve.py` structure that condition 2 does not fit; the rework's plan removes
`data-screen`; or the in-work ticket proposed to the `pm` lands, which brings question 3 back.
