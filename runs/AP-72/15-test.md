---
ticket: AP-72
stage: test
role: tester
result: fail
commit: b9c44eff58b356608c1df48543c20d59b77826c6
model: sonnet
tokens_out: total 119531
started: 2026-12-23
ended: 2026-12-23
---

## Summary

Fail, on three places where the branch's text disagrees with itself or with the decisions it records (F1 to F3; F1
matters most: what may be stored in the browser of a visitor who declines). AP-72's own items still hold on this commit,
including the tester's steps of plan decision conditions 4 and 7. The board is valid and the two suites that read it pass.

## What was done

Read the ticket and the diff, wrote the cases, then ran them in scratch copies of my clone, one process at a time. The
branch changes no code (`git diff base HEAD --stat -- tools services infra` is empty). The latest earlier test record
(`12-test.md`) is a pass, so no failed case carries over. The heavy slot was not held; no case needed it.

Plan decision `03-plan-decision.md`, the conditions that name the tester:

- **Condition 4** (times, three interleaved pairs per input, median at most 2.0): run, case D7. The check before AP-72 is
  taken from the parent of the first fix commit (399ffe0), not from `base`, because `base` now holds the change.
- **Condition 7** (the tester by its own hand): version 0 is case D1 (same remark on the ref), the three broken versions
  D2, the modes D3, P1 to P8 D4, the timings D7. Inputs are joined from pieces by a script written with the file tool; no
  `install` was run.

Conditions 1, 2, 3, 5 and 6 name the pm, the builder or the reviewer.

## Failures

The kind: **a surface of this branch says something that another surface of it, or the decision it records, does not
allow.** All members found:

- **F1 (case A10), a declining visitor's browser storage.** The decision, the answered request and the session record say
  that declining or not answering means nothing is stored in the browser ("with nothing stored in the browser",
  `docs/decisions/2026-12-23-visitor-counting-with-consent.md`). AP-86 allows one stored word that remembers "no", in its
  Problem and in a Definition-of-Done item ("beyond the one remembered \"no\", if the plan keeps it"). AP-86's own list of
  what is never stored also names "for a visitor who has not agreed, anything in the browser's storage", a few lines above
  the exception. A plan that follows the ticket would break the decision. The pm record says the word is left to the plan;
  neither the decision nor the maintainer's quoted words allow it.
- **F2 (case A12), different people over a week or a month.** AP-86 counts different people per hour and per day and keeps
  no identifier after the day. AP-88's first item asks for "different people" for the last day, week and month, equal to
  AP-86's report. A week's or a month's count of different people cannot be made from daily numbers, and no text says that
  a sum of days is meant.
- **F3 (case A11), the heavy-slot answer is not carried through** (`RULES.md` §7). `infra/worker/POOL.md`, "The heavy
  slot", still calls it the maintainer's open question and says "until it is answered the pool does not assume it". AP-85's
  Definition of Done names `infra/worker/README.md` and `docs/workflow.md`, not POOL.md, so no item will fix that text.
  AP-65's last comment on the slot says a container job waits "until" the request is answered, which it now is, while the
  pool still refuses without the slot; no new comment says so. `RULES.md` §6 still states one heavy job at a time without
  the worker exception (the decision supersedes 2026-12-16 only in part).

## Evidence

CI, `gh pr checks 86` at the time of the test: board pass, deploy pass, private pass, show pass, worker-pool pass (run
51307137134). I did not check which commit that run was on.

| # | Case | Expected | Happened |
|---|---|---|---|
| A1 | `board.py validate` twice; duplicate keys and ranks; `key:` against file name; next free key | valid, none, AP-89 | valid (86 tickets) both times; none; highest AP-88, next AP-89 |
| A2 | a second file with key AP-88 in a copy | refused | refused, "same key as" |
| A3 | move AP-88 on in a copy; then AP-86 and AP-87 placed in `done` | refused while blocked, free after | refused "blocked by AP-86, AP-87"; after AP-86 only AP-87; after both none; AP-86 itself can move |
| A4 | every path and link in the 27 changed files; planted broken link | resolve; planted found | planted found; misses are folders of runs not yet made, one older STATUS link to a request file that is not there (also on `base`), and a pm record naming AP-86's first file name, which its coordinator note explains |
| A5 | frontmatter of new and changed documents and requests | fields present | present |
| A6 | open requests against STATUS open items | the three answered ones gone, none newly missing | gone; one older open request (test-intent stage) is not listed, on `base` too |
| A7 | the quoted words across request, session, decision | same | same, except that the heavy-slot decision silently spells the last quoted word of one sentence correctly ("flexible") where request and session keep the original spelling; a note |
| A8 | finish step 1 against the push decision and request option (b) | same rule | same, with the P1 condition |
| A9 | AP-71, AP-80, AP-81 priority; other flaky-test Bugs below P1 | P1; none | all P1; AP-84 (P2) is about a deploy, not a test failure |
| A10 | consent and storage across decision, request, session, AP-86 | agree | **fail, F1** |
| A11 | other surfaces on the heavy slot | agree or deferral recorded | **fail, F3**; STATUS records AP-85 for the pool's behaviour only |
| A12 | AP-88's numbers against what AP-86 keeps | all can be computed | **fail, F2** |
| A13 | `check_private.py files` and `commits base..HEAD` (the latter twice) | exit 0 | exit 0; both warn that the private list is missing, so names are not checked |
| A14 | `test_board.py`, `test_devstate.py`, each alone at `nice -n 10`, dev-state variable set to a scratch folder; load 3.6 to 3.8 | OK | 42 OK; 92 OK |
| D1 | K1 (two colons), K2 (three or more), K5a (quoted key), K9a (text starts with the colon), K13 (address starting with two colons) through `files`; the built check twice | pass before AP-72, refused now | before: exit 0; now: all five refused, both times |
| D2 | three broken versions: key's second alternative removed; hex-key look-ahead removed; `(?!:(?!:))` to `(?!:)` | K5a through; nine-group row refused; K13 through | exactly that; K1 stays refused in each |
| D3 | K1 in `staged`, `message`, `commits HEAD~1..HEAD`, `pre-push` with the line read from a file; the privacy hook fed a `gh` comment with a body file; the same with plain text | each refused as an address; plain passes | each names "an IP address"; hook exit 2 with K1, exit 0 with plain text |
| D4 | P1 to P8 (times, slices, nine hex groups after `mac:`, `::`, documentation range, hex-letter namespace names, turbofish path, log prefixes and URN) | pass before and now | exit 0 both |
| D5 | wrong, odd and large input: empty file; NUL byte; non-UTF-8; invisible character before the address; non-Latin key; 300 000 lines; missing message file; unknown range; tracked file deleted; the three documented forms not found | refusals or documented limits, no traceback, no hang, same twice | refused: invisible, non-Latin, large, non-UTF-8; NUL file not scanned for addresses (documented); missing file and unknown range exit 1 with one line, no traceback; deleted file skipped, exit 0; documented forms pass as documented |
| D6 | the old "What it does not find" sentence in the check and `tools/README.md` | absent | absent; both describe the form (items 1 to 3) |
| D7 | T1 to T6, three pairs each, before and after interleaved | median ratio at most 2.0 | T1 1.17, T2 1.30, T3 1.06, T4 1.38, T5 1.27, T6 0.89; highest single pair 1.55 |

D7 pairs, seconds before / after at the one-minute load:

| Input | Pair 1 | Pair 2 | Pair 3 |
|---|---|---|---|
| T1 | 4.4 / 5.0 at 5.03 | 3.2 / 3.8 at 4.79 | 3.1 / 3.6 at 4.35 |
| T2 | 3.4 / 5.2 at 4.24 | 3.5 / 4.5 at 3.98 | 3.6 / 3.6 at 3.82 |
| T3 | 30.4 / 32.9 at 3.71 | 33.3 / 31.0 at 3.73 | 31.5 / 33.3 at 4.17 |
| T4 | 3.0 / 4.7 at 4.96 | 4.3 / 5.9 at 4.99 | 4.5 / 5.6 at 4.98 |
| T5 | 3.8 / 4.6 at 5.71 | 3.8 / 5.0 at 6.00 | 2.5 / 3.2 at 5.68 |
| T6 | 25.3 / 22.5 at 6.54 | 26.1 / 23.0 at 5.05 | 22.1 / 23.0 at 4.73 |

Not run: the other test files (the branch changes no code; CI above), and the private-name part of the privacy check (no
private list in this clone).

## Decisions and open points

- F1 needs a choice: AP-86 drops the remembered "no", or a new dated decision allows it. The second is the maintainer's if
  it widens what the answer meant.
- F2 and F3 are wording changes to AP-88, AP-85, AP-65 (a new comment) and POOL.md; whether `RULES.md` §6 points to the new
  decision is the supervisor's.
- Items about the Lab, the counting and the pool are tickets filed by this branch, not built; nothing of them was tested.

## Workflow observations

- The timings took about nine minutes of one core for a branch that changes no code; a plan decision's tester conditions
  stay with the ticket after its code is merged, and nothing says when they stop applying.
