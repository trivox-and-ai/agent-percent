---
ticket: AP-33
stage: test
role: tester
result: pass
commit: b7714952cf9b449f8ae4c918c8cf5681b25014ed
model: sonnet
tokens_out: total 36028
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Round 3, after the merge of `main`. No code of the CV screen changed since `05302c7`, so the screenshots of `09-test.md` (`cv-1366.png`, `cv-390.png`) stand.
The 199 unit tests pass, 48 of 48 broken versions fail, the private-data scans exit 0, and my light cases on my own page server behave as the Definition of Done asks.
No heavy slot was held: no browser, container or show was run.

## What was done

`git diff 05302c7 HEAD -- services tools .github` is empty: the merge brought only board, admin, `STATUS.md`, `CHANGELOG.md`, agent texts and `infra/prod-server/` (deploy, its tests, README).
`infra/prod-server/README.md` holds the merged text: no conflict markers, both sides' changes present (the results-copy and `not_copied` text of one side, the `results-check` row of the other).
I ran the suites, then my own page server (own port, `AGENT_PERCENT_CV` naming a scratch folder outside the clone, stopped by its process number). Made-up values were joined at run time and are not quoted here; after the run the clone has no changed file and `runs/AP-33/` holds none of them (grep).
The earlier record (09) says pass, so there were no failed cases to run first. Plan condition 7 (history scan with the extra list) is still NOT RUN: see row 6.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | `python3 -m unittest services/runner/test_show.py` | all pass | 199 tests OK |
| 2 | `runs/AP-33/seen_to_fail.py` | every broken version fails | "48 of 48 broken versions fail" |
| 3 | `check_private.py files`, `commits base..HEAD` | exit 0 | both 0 (warning that the private list is empty) |
| 4 | Diff of services, tools, .github between 05302c7 and HEAD | none, so screenshots stand | empty |
| 5 | Merged `infra/prod-server/README.md`: conflict markers, both sides present | none, both | none, both present |
| 6 | Condition 7 (made-up values in the extra-list setting) | refusal | NOT RUN, as in 09 row T4: the shell hook refuses commands that name that setting. Proven only by unit test `CvCommits` and the scratch commits of 09 |
| 7 | Good folder: `/cv/text`, `/cv/email.png`, `/cv` | 200, state ready | all 200, ready |
| 8 | `Set-Cookie` on `/cv` | none | none |
| 9 | `@` in the markup of `/` | no email as text | 4 hits, all CSS (`@keyframes`, `@media`) |
| 10 | Alt text | "email address, shown as an image" | present |
| 11 | Unknown Host on `/cv/text` | 403 | 403 |
| 12 | Phone number put in a field of `cv.json` | whole CV hidden | `{"state":"none","email":false}`; `cv.py check` names "phone form at sections[0].entries[0].what", no value |
| 13 | `email.txt` removed | no image, CV still shown | `/cv/email.png` 404, `/cv/text` ready |
| 14 | `cv.py check` on that folder | exit 1, names `email.txt: missing` | as expected |
| 15 | Date "2021 - 2026" in an entry (plan condition 3) | accepted | ready |

All Definition-of-Done items except the one moved to AP-54 are covered by rows 1 to 15 and by 09 (heavy cases of round 2, whose code is unchanged).

## Decisions and open points

1. Condition 7 is still not runnable by a tester because of the shell hook; unchanged from 09. Not a failure of the code.
2. The notes of 09 stand (spelled-out `[at]` form is shown as text; the image answers 200 when `email.txt` is good even if `cv.json` is bad).

## Workflow observations

- A merge that touches only other areas needs no new heavy slot; the diff of the screen's own paths decides, and it was empty.
