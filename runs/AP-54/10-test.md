---
ticket: AP-54
stage: test
role: tester
result: fail
commit: 56f06b4179f5a69b51d970f89f6227340e4b4cf8
model: sonnet
tokens_in:
tokens_out: total 40727
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Fail: 14 cases run, 1 failed. The ticket's three Definition-of-Done items still hold by counts (page `ready True 9 14`, checker `good (9 sections, 14 entries)`, `picture: same`, setting nowhere else, no image, nothing untracked). But the merge gate the retro added to the ticket (`scan ... --text ... ` and merge only on `hits: 0`) cannot pass on this branch: it reports `hits: 7`, all false positives in the branch's own run records.

Light, read-only cases only; the heavy slot was not held. No restart, drop-in write or deploy touched the live page. The one live restart case was not run (the permission check refused a `restart --lock` call against the real tool; the stub-based unit test covers that refusal). I opened, listed and named no CV folder, read no environment file and printed no CV value.

## What was done

Read the ticket and the diff. The earlier test (on 2d465b5) passed; the changes since are the error-class-only `main`, the refusal of a made-up lock without a stub systemctl, three tests, and the new records (compliance, review, test, retro) plus the retro's ticket comment. I repeated the live read-only checks on the new commit and then ran the retro's gate command as written.

## Evidence

| # | What was run | Expected | What happened |
|---|---|---|---|
| 1 | `test_cv_live.py` | all pass | 30 tests OK |
| 2 | `test_readme_commands.py` | pass | 8 tests OK |
| 3 | `cv_live.py page` (live) | `ready`, counts as before | `ready True 9 14`, exit 0 |
| 4 | `cv_live.py check` (live, DoD 2) | good, `picture: same` | `good (9 sections, 14 entries)`, `email.txt: good`, `picture: same (200)`, exit 0 |
| 5 | `cv_live.py elsewhere` (live, condition 2) | 0 0 0 | `show.env: 0; this shell: 0; show process: 0 (no show process read)`, exit 0 |
| 6 | `scan --pid <page> --page 8018 --base base` plus the retro's `--text` files (a made-up PR body and merge message, no CV text) (retro gate, condition 12) | `hits: 0` | 70 needles, 702 tracked files, 0 untracked, 13 commits, images 0, shapes 7, `hits: 7`, exit 1. **FAIL** (see below) |
| 7 | Same scan with no extra text and no page needles, `--repo . --base base` | 0 | shapes 7, `hits: 7`: the 7 come from the branch's own records, not from the extra texts |
| 8 | Which added lines count as shapes (shape function run per added line of the branch diff, file and first words only) | none | 7 lines in `runs/AP-54/05-compliance.md`, `06-review.md`, `07-test.md` (the `commit:` line, a full 40-character hash) and `runs/AP-54/retro.md` (4 lines with token counts such as `183143 (34 %)`) |
| 9 | Shape function on made-up lines: a hash with a long digit run, a hash with no digit run, token counts | 0 for all, they are not phones | `commit: 2d465b5...` 1, `commit: 56f06b4...` 1, `183143 (34 %), ... 117726 (22 %)` 1; a hash without digit runs 0; `tokens 543000 and 117726` 0, `tokens_out: total 96400` 0 |
| 10 | `scan --excluded <missing file>` | a word, exit non-zero | `failed: FileNotFoundError`, exit 2 |
| 11 | `scan --repo <not a repository>` | a word, exit non-zero | `failed: CalledProcessError`, exit 2 |
| 12 | Images added or changed on the branch; untracked files in the clone | 0, 0 | 0, 0 |
| 13 | `/home/` in `runs/AP-54/*.md`, `cv_live.py`, `test_cv_live.py` | 0 | 1 match, in `07-test.md` (the earlier tester's table names the string `/home/` as a thing it searched for; no path) |
| 14 | DoD 1 (content as text, three contacts, no phone, no picture) | counts as the spec | by reading, counts only: 9 sections, 14 entries, the email flag true, same as the build; not compared with the private specification |

## Failure and its kind

**Kind: the leak scan's phone shape fires on text that ordinary run records contain.** The shape rule (`cv.phone_form` / the private-list phone pattern) counts a full commit hash with a digit run, and token totals with a bracketed percentage, as a phone. Every run record has a `commit:` line with the 40-character hash (the template requires it), so any branch with a stage record is likely to read `hits >= 1`, and the supervisor's rule in the ticket ("merges only on `hits: 0`") then blocks the merge or forces a person to override it. Members that fail: the `commit:` line of `05-compliance.md`, `06-review.md`, `07-test.md` (3), and four `retro.md` lines with token or percentage figures (4). My own record's `commit:` line carries a hash with digit runs and will count too. The earlier test passed this scan only because those records did not exist yet at 2d465b5. A fix that closes the kind: ignore a run of 40 or 7 to 40 hex characters and number-with-`%` forms in `shapes()` (or scan only `+` lines outside `runs/*/` front matter), with a test row on a record's `commit:` line and a token-count line.

## Conditions

Condition 12 (tester repeats): cases 1, 3, 4, 5, 6 (page-sourced needles run; fails on shapes only, no needle hit appears: `hits` equals the shape count of 7 in case 7). Condition 13: cases 12, 13 and, from the earlier record, ruling-5 checks stand (no host name or private value added since). Conditions 4 to 6 are builder steps on the live show; not repeated (heavy slot, live restart).

## Not run

The live `restart` refusal against the real tool (the permission check refused it); it is covered by the new unit test (`test_refused_without_a_stub_systemctl`), which passed in case 1.
