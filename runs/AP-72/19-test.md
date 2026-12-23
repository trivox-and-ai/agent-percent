---
ticket: AP-72
stage: test
role: tester
result: fail
commit: 557132fd4ac3b4c89a107f80439ec7de2138cbbb
model: sonnet
tokens_out: total 131217
started: 2026-12-23
ended: 2026-12-23
---

## Summary

Fail, on one point of text: the new decision on visitor counting contradicts an earlier decided one that says "No
analytics", and neither links it nor supersedes it (G1). The three failures of `15-test.md` are fixed, AP-72's own items
still hold, the tester's steps of plan decision conditions 4 and 7 were run, and CI is green on this commit.

## What was done

Read the ticket and the diff, reran the failed cases of `15-test.md` first (A10, A12, A11), wrote the other cases, then
ran them in scratch copies of my clone. The heavy slot was not held; no case needed it. The branch changes no file under
`tools/` or `services/`, and under `infra/` only `infra/worker/POOL.md`.

Plan decision `03-plan-decision.md`, the conditions that name the tester:

- **Condition 4** (times): run, case D7.
- **Condition 7** (the tester by its own hand): version 0 and K cases D1, broken versions D2, modes D3, P1 to P8 D4,
  timings D7. `base` now holds the change, so "version 0 of `base`" refuses (run as written, shown in D1); the check
  from before AP-72 is the parent of the first fix commit (399ffe0). Inputs are joined from pieces by scripts written
  with the file tool. No `install` was run.

Conditions 1, 2, 3, 5 and 6 name the pm, the builder or the reviewer.

## Failures

**G1 (case A15), a decided position that the new decision contradicts and does not name.** The kind is the one of
`15-test.md`: a surface of the repository says something another decision does not allow.

- `docs/decisions/2026-12-15-cv-no-phone-no-images.md`, status `decided`, item 5: "**No analytics.** The CV screen sets
  no cookies and loads no tracker, like the rest of the page."
- `docs/decisions/2026-12-23-visitor-counting-with-consent.md` and AP-86 count visits and clicks on every screen, the CV
  screen included (its screen loads and its link clicks), and after consent keep an identifier in the browser.
- Neither the new decision, the request, the session record, AP-86 nor `STATUS.md` names the earlier one. The request the
  maintainer answered does not mention it. `docs/decisions/README.md` and `CLAUDE.md` require a new entry that links the
  old one; `RULES.md` section 7 requires every surface updated or the deferral recorded in `STATUS.md`.

The maintainer's new words plainly ask for metrics, so the fix is wording: the new decision says which part of the
2026-12-15 item it supersedes (analytics) and which stays (no cookie, no third-party tracker).

Members of the kind looked for, with what was found:

- The other two new decisions against earlier ones: the worker one links 2026-12-16; the push one has no earlier dated
  decision (the rule was in the finish skill, which it changes). No further member.
- `STATUS.md` does not mention visitor counting, its decision or AP-86 to AP-88 at all. Same fix run.
- The rule of 2026-12-15 is enforced by a test today (`services/runner/test_show.py`,
  `test_the_page_keeps_no_cookie_and_no_storage`, and a banned list that names the browser's storage and the call a page
  uses to send events). AP-86 needs both and names neither; its build would have to change a guard test with no decision
  that says so.

## Notes (not counted as failures)

- AP-88 item 1 asks for the same numbers as AP-86's report, and item 4 hides hosts and click names under 5, which AP-86's
  report is not asked to do. Read here as item 4 being the exception; the plan should say it.
- AP-86's report items do not say what "different people" means over a week or a month; AP-88 does (a sum of days).
- The finish skill's sentence before the new one still says "A failure is the build's to fix before the push" without
  the exception the next sentence makes.
- The privacy hook (unchanged by this branch) denies a `gh` command whose body file is named by an absolute path into
  this session's scratch folder, with a plain body: the path reads as a home directory path. With a relative path it
  passes (D3). It denies more, not less.

## Evidence

CI, `gh pr checks 86`, head 557132f: board pass, deploy pass, private pass, show pass, worker-pool pass (run
51318756755).

| # | Case | Expected | Happened |
|---|---|---|---|
| A10 | (failed before) consent and storage: AP-86 against the decision, request and session; search for a remembered "no" | agree | pass: AP-86 now stores nothing for a visitor who declines, in the Problem and in the items |
| A12 | (failed before) AP-88's numbers against what AP-86 keeps | all can be computed | pass: week and month are a sum of daily counts, said in AP-88; see notes |
| A11 | (failed before) every surface that names the heavy slot | agree or deferral recorded | pass: POOL.md, AP-85's list, a new AP-65 comment, `RULES.md` 6, `docs/workflow.md`, `STATUS.md` |
| A1 | `board.py validate` twice in a copy | valid both times | valid, 86 tickets, both |
| A2 | in a copy: a second file with key AP-88; a priority outside the list; an emptied ticket file | each refused | each refused with a line naming the file |
| A3 | move AP-88 to `todo` in a copy | refused while blocked | refused, "blocked by AP-86, AP-87" |
| A4 | paths and links in the 33 changed files; a planted broken link and path | resolve; planted found | planted found; two misses: a `STATUS.md` link to a request file that is not there (older), and a pm record naming AP-86's first file name |
| A5 | frontmatter of new and changed decisions and requests | present | present |
| A6 | open requests against the STATUS open items | the three answered ones gone | gone |
| A8 | finish step 1 against the push decision | same rule | same, with the P1 condition; see notes |
| A9 | priority of AP-71, AP-80, AP-81 | P1 | all P1 |
| A13 | `check_private.py files` and `commits base..HEAD` | exit 0 | exit 0 both; both warn that the private list is missing, so names are not checked |
| A14 | `test_board.py`, then `test_devstate.py`, each alone at `nice -n 10`, `AGENT_PERCENT_DEV_STATE` set to a scratch folder, load 3.3 | OK | 42 OK; 92 OK |
| A15 | new decisions and tickets against earlier decided ones | superseded by a link | **fail, G1** |
| D1 | K1, K2, K5a, K9a, K13 through `files`: `base`, the check before AP-72, the built check twice | refused by `base` and the built check, passed before AP-72 | exactly that, all five |
| D2 | three broken versions: key's second alternative removed; hex-key look-ahead removed; `(?!:(?!:))` to `(?!:)` | K5a through; nine-group row refused; K13 through | exactly that; K1 stays refused in each |
| D3 | K1 in `staged`, `message`, `commits HEAD~1..HEAD`, `pre-push` fed a line from a file; the privacy hook fed a `gh` comment with a body file; the same with plain text | refused as an address; plain passes | each names "an IP address"; hook exit 2 with K1, exit 0 with plain text. The first `staged` run refused with "git var failed" (my scratch clone had no identity); rerun with one |
| D4 | P1 to P8, before AP-72 and now | pass both | exit 0 both |
| D5 | empty file; NUL bytes; non-UTF-8; invisible character before the address; non-Latin key; 300 000 lines twice; missing message file; unknown range; tracked file deleted; the three documented forms not found | refusal or documented limit, no traceback or hang | non-UTF-8, invisible, non-Latin and large refused; NUL file not scanned for addresses (documented); missing file and unknown range exit 1 with one line; deleted file skipped, exit 0; documented forms pass |
| D6 | the old "What it does not find" sentence under `tools/` | absent | absent |
| D7 | T1 to T6, three pairs each, before and after interleaved, one process at a time | median ratio at most 2.0 | T1 1.43, T2 1.19, T3 1.09, T4 1.17, T5 1.29, T6 1.02; highest single pair 1.54 |

D7 pairs, seconds before / after at the one-minute load (short read-only searches of mine ran beside them; the live
show was thinking):

| Input | Pair 1 | Pair 2 | Pair 3 |
|---|---|---|---|
| T1 | 3.46 / 5.33 at 5.31 | 4.86 / 4.99 at 5.51 | 3.27 / 4.67 at 5.19 |
| T2 | 4.24 / 4.56 at 5.83 | 3.01 / 3.58 at 5.40 | 2.85 / 4.32 at 5.12 |
| T3 | 32.32 / 35.33 at 4.49 | 34.58 / 32.50 at 4.63 | 31.86 / 38.11 at 4.27 |
| T4 | 4.52 / 4.89 at 3.30 | 4.10 / 4.78 at 3.70 | 3.70 / 4.33 at 3.57 |
| T5 | 2.41 / 3.10 at 3.65 | 2.63 / 3.24 at 3.67 | 2.81 / 3.86 at 4.22 |
| T6 | 19.63 / 20.00 at 4.36 | 21.39 / 22.09 at 3.76 | 20.80 / 18.93 at 4.73 |

Not run: the other test files (the branch changes no code; CI above), and the private-name part of the privacy check (no
private list in this clone).

## Decisions and open points

- G1: a line in the 2026-12-23 decision that names what it supersedes of 2026-12-15, a mention in `STATUS.md`, and in
  AP-86 the guard test it has to change.
- The items about the Lab, the counting and the pool are tickets filed by this branch, not built; nothing of them was
  tested.

## Workflow observations

- The same kind of fault has now come up in three rounds. A search for the terms of a new decision (here "analytics",
  "cookie") over `docs/decisions/` before the decision is written would have found G1.
