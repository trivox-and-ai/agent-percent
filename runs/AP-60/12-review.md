---
ticket: AP-60
stage: review
role: reviewer
result: merge
commit: de20963a33c34705730b319e9e665fb995eff42f
model: sonnet
tokens_out: total 47083
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The Lab's backlog is a table with a "Backlog" view bar, aligned columns, type colour and shape, and a marked row in work with
status, stage and agent. I ran the browser checks myself and every check passed where it had to pass and failed where it had to
fail. No blocking finding. CI on the commit: run 51078586543, workflow CI, `completed success`.

## What was done

Read the ticket, the diff against `base` (outside `runs/`), `10-build.md`, `13-test.md`, and "What would make me revisit" in
`06-plan-decision.md` and `09-plan-decision.md`. Ran `runs/AP-60/browser_run.py` in my clone with its own page server and
headless Chrome, on free loopback ports, one process at a time, and read the screenshots it made.

## Evidence

Definition of Done:
1. Header "Backlog": browser check A passed at 1280 and 390 and failed on main's page and on "the bar removed" (my run). Screenshot seen.
2. Table, aligned columns: check B spread 0.0 px at 1280 and 390 on the real board (38 rows) and on the made-up one; failed on main's page (header missing, spread 235 px) and on the flex-row break (my run).
3. 390 px fit and nav centring at 390, 600, 760: check D passed (page 0 px wider, nav centre equals window centre); the two nowrap breaks failed it (my run).
4. Type colours and contrast: check E, lowest 5.34:1; Story `#2e6b36` break fails at 2.49:1 (my run). Shape and word shown as well, seen in the screenshot.
5. Row in work: check G, own background and a 4 px edge at 11.96:1; the edge-removed break fails it. Status, stage and agent seen in `lab-1280.png`.
6. Agent from the state file, absent case: light tests (tester ran 307 tests OK, 31 broken versions all caught; CI green). I did not rerun the light suites; CI and the tester's run are on this commit, and the last commit only changed tests.
7. AP-28 still true: the `LabPage` class is inside the 307 tests; CI green.
8. Screenshots at 1280 and 390 in `runs/AP-60/`, and my own run's copies match what the ticket needs (one in work, one of each type).

Revisit lines: `tools/devstate.py` is not in the diff and the page-versus-`STAGES` set test is in the suite, so that line has not come true. AP-31 and AP-32 have not landed. The 390 px fit holds without the frame scrolling (frame overflow 0 px).

Step 3, what I tried: ran the browser run against main's page (it must fail B and A) and against six broken versions of the page (all caught). The run needed a local ref `main` in my clone, which I made in my own clone as setup. I did not mutate the page beyond the run's own breaks.

## Findings

- note, `runs/AP-60/browser_run.py` line 283-286: in my run, the teardown reported "processes of the run left: 2" and so "1 wrong" and exit 1, while the builder's run reported 0. A moment later `ps` showed no Chrome or page server alive, so it is a race: the process group is read right after the SIGTERM. Fix by a short wait before `left()`. All checks themselves were right.
- note, `board/backlog/*` renames, AP-67, AP-51, AP-32, AP-31, AP-52 edits and `STATUS.md`: board re-ranking and pm comments, no Definition-of-Done item of AP-60 needs them; the ticket itself and AP-31/AP-32 comments are named in the build record. Not harmful.
- note: the live page marks a ticket in work with its agent only once the exporter is installed (AP-47); nothing here proves the live server, and the record says so.
- note: at 390 px the Title column is narrow and wraps to one word per line (AP-903 rows are very tall). It meets the item, which allows dropped columns, but it reads poorly.
