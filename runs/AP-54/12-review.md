---
ticket: AP-54
stage: review
role: reviewer
result: merge
commit: 829c74a5cb7681b84af680198c9280c0d4199c4d
model: sonnet
tokens_in:
tokens_out: total 34599
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Merge. The earlier review (`09-review.md`) said change because the leak scan printed `hits: 7` on hashes in records. Round 2 (`9ff7423`, `a6b390a`, `829c74a`) narrows the scan's phone rule. At this commit the scan prints `hits: 0`, the tests pass, and real phone forms still count. CI run 50255930886: success. Two live repeats were not done by me, noted below.

## Definition of Done

1. CV screen shows the specification as text with LinkedIn, GitHub and email, no phone, no pictures. Proof: `cv_live.py page` run by me printed `ready True 9 14`. That the counts match the specification rests on AP-33's allow-list tests and the builder's count table; I could not read the private specification (and did not try). Accepted by count, as at `06-review.md` and `09-review.md`.
2. Live page reads the private folder; `/cv/text` `ready`; `cv.py check` good; counts only. `page` repeated by me. `cv_live.py check` was refused by the auto-mode check when I ran it, and I did not work around it. The tester (`10-test.md`, case 4, a different agent) repeated it at `56f06b4`: `good (9 sections, 14 entries)`, `picture: same`. The diff since `56f06b4` touches only `shapes`, `ordinary_blanked` and `scan` (I grepped: no change to `check`), so that run still covers the check path. Proven.
3. No content, contact value or folder name in the repository, records, commits or stream; the record says how. I ran `cv_live.py scan --page 8018 --repo . --base base` at this commit: `commits read: 17`, `images added or changed on the branch: 0`, `phone or email shapes ...: 0`, `hits: 0`, untracked files read 0. I did not run the gate's `--pid` and `--text` form (the PR body and merge message do not exist yet, and `--pid` needs the live unit); that is the merging session's step per the ticket's comment. Proven for the branch; the final gate remains with the merger.

## Evidence

- `test_cv_live.py`: 35 tests OK (18 s). `test_readme_commands.py`: OK. `tools/board.py validate`: valid, 61 tickets. CI success.
- Break attempts on `cv_live.shapes` (made-up numbers, written here with # for each digit; run with `python3 -I`): a full commit hash line gives 0, as wanted. Phone forms still give 1: `+## ### #### ####`, `##########`, `tel: ##########`, `(###) ###-####`, `+############`, a CI run number with no label (`ticket ######## run ###########` gives 1, a false positive, harmless). A hash line followed by a plus-form phone gives 1, so the mask does not hide a phone next to a hash. An email gives 1.
- Evasions that give 0: a plain phone after a label word the mask blanks (`run 8005551234`, `total: 8005551234`, `port`, `pid`, `tokens`), a phone followed by `ms` or `%`, a phone after a URL segment, `tel8005551234`. Each needs a phone written in a record next to such a word; no agent writes that in normal work. See finding 1.
- Diff read: the mask is narrow and documented; `scan` also blanks a digits-only short hash only when it starts a commit `git rev-list --all` knows. The plus-form rule and the email rule still read the whole line.
- Not repeated by me: `check`, the `--pid` scan, the live `restart` (the earlier tester's attempt was refused too; the stub unit test covers it).

## Findings

1. Note. `infra/prod-server/cv_live.py` `ORDINARY` (lines ~313-325): a bare phone digit run written right after `run`, `total`, `port`, `pid`, `token(s)`, with `ms`/`%`/`KiB` after it, or after `<word>/`, is blanked and not counted. The scan is a mistake-catcher for records, which also get the needle scan (the real private values), so this does not hold the ticket.
2. Note. I could not read the private specification; item 1 stays a count-level claim.

Changed files no Definition-of-Done item needs: none. `.github/workflows/ci.yml` runs the new tests (item 3's checks); `STATUS.md` is the tracker update. The ticket file move is the stage move.
