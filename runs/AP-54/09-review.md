---
ticket: AP-54
stage: review
role: reviewer
result: change
commit: 56f06b4179f5a69b51d970f89f6227340e4b4cf8
model: sonnet
tokens_out: total 39806
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Change. The leak scan, the proof of item 3 and the pre-merge gate the retro added, prints `hits: 7` at this commit, all false positives: a 40-character commit hash in a record's `commit:` line reads as a phone form. The merge condition "only on `hits: 0`" cannot be met. Two live checks I was not allowed to run, so items 2 and 3 are not repeated at this commit.

## Definition of Done

1. CV screen shows the specification as text with three contacts, no phone, no pictures. Partly proven: `cv_live.py page` (run by me) printed `ready True 9 14`. That the 9 and 14 match the specification, and that the page has no phone or picture, rests on AP-33's allow-list tests and the builder's count table; I did not read content and could not check the specification. Accepted as at the earlier review (`06-review.md`).
2. Live page reads the private folder; `cv.py check` says both files good. `page` repeated by me (`ready True 9 14`). `cv_live.py check` (which reads the page process's environment) was refused by the auto-mode check, so I did not repeat it. Earlier review and test repeated it at 2d465b5; since then only `restart` and `main` error handling changed, not the check path. Counts only. Proven except for my own repeat of `check`.
3. No content, contact value or folder name in the repository, records, commits or stream; the record says how it was checked. Not proven at this commit. The scan with `--page 8018 --repo . --base base` printed `needles: 68 ... phone or email shapes on the branch and in the texts: 7, hits: 7`, exit 1 (`--pid` was not run for me, but the shape count does not depend on it). I found the seven: `commit: <40-hex hash>` in `runs/AP-54/05-compliance.md`, `06-review.md`, `07-test.md` (one each) and four lines of `runs/AP-54/retro.md` that quote hashes. No contact value is among them. The `elsewhere` and `--pid` scan I did not run.

## Evidence

- `python3 infra/prod-server/test_cv_live.py`: 30 tests OK. `test_readme_commands.py`: OK. `tools/board.py validate`: valid, 61 tickets. CI run 50253538112: success.
- Diff since the earlier review (2d465b5): `restart` now refuses a made-up lock without a stub systemctl, `main` prints the error class only; each has a test. Read, fine.
- Break attempt, scan on its own branch: `cv_live.shapes("commit: 56f06b4179f5a69b51d970f89f6227340e4b4cf8")` returns 1, and `cv_live.shapes("commit: 2d465b5e0c4f87c3064ec3ff55c55674428a19e1")` returns 1; a hash of letters only returns 0. The scan's phone rule (`cv.phone_form` or `private.PHONE`) matches digit runs inside a hash. The earlier scans passed only because the records with hashes were committed after them (5006ddd). This record carries a hash too, so the scan's count rises further.
- Auto-mode refused two commands I tried: the first batch that included `check` and `elsewhere`, and `check` alone. I did not work around it.

## Findings

1. Blocking. `infra/prod-server/cv_live.py` lines 313-320 (`shapes`) and the merge gate in `board/in-review/001-AP-54.md` Comments (supervisor, 2026-12-18). The gate says to merge only on `hits: 0`; at this commit the scan says `hits: 7` on records that hold nothing private, and every future review, test or compliance record with a `commit:` hash adds one. A guard that cannot pass is either skipped or ignored, and its test (`test_cv_live.py`) has no case with a hash in a record. Seen by running `scan` and `shapes` above. Fix: make the phone rule ignore hex hashes (or exclude `commit:` lines and 40-hex tokens) and add a test with a hash in a record that must give `hits: 0`; then run `scan --pid <page MainPID> --page 8018 --text <PR body file> --text <merge message file>` on the final commit and quote the counts.
2. Blocking. Item 3's proof at the final commit is missing: the scan has not printed `hits: 0` on this branch since 5006ddd. Same cure as finding 1.
3. Note. `runs/AP-54/retro.md` line 41 says the PR #54 was opened at 2d465b5 with no scan of its text; the retro applied the fix only as a ticket comment, which is a procedure not yet run in order.
4. Note. I could not read the specification, so "the CV screen shows the content" (item 1) remains a builder claim by count, as in the earlier review.

Changed files no Definition-of-Done item needs: none found. The board moves (`board/backlog/*`, `005-AP-61.md`, `008-AP-60.md`) in the merge from main are not this ticket's own work.
