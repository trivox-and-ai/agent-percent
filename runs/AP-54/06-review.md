---
ticket: AP-54
stage: review
role: reviewer
result: merge
commit: 2d465b5e0c4f87c3064ec3ff55c55674428a19e1
model: sonnet
tokens_out: total 30959
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Merge. All three items are proven by runs I repeated on the live server. No blocking findings.

## Definition of Done

1. CV screen shows the specification as text, with the three contacts, no phone, no pictures. Proof: `cv_live.py page` printed `ready True 9 14`. `check` printed `picture: same (200)`, so the only picture is the email address. `cv.json` has no field for a phone or a picture (AP-33's allow-list, whose tests pass). I did not read the content, as instructed. That the 9 and 14 match the specification rests on the builder's count table, which I could not check.
2. Live page reads the private folder. Proof: I ran `cv_live.py page` and `check` myself on the server. `/cv/text` answered `ready`, and `check` said `cv.json: good (9 sections, 14 entries)` and `email.txt: good`. Counts only.
3. No content, contact value or folder name in the repository, records, commits or on stream. Proof: I ran `cv_live.py scan --pid <page MainPID> --page 8018 --base base`. It found 70 needles, read 693 tracked files and 7 commits, and printed `hits: 0` with no images and no phone or email shapes. `elsewhere` printed `show.env: 0; this shell: 0; show process: 0`. The changed files hold no values. `check_private.py files` exits 0 but warns that the private names list is missing, so names are not checked (already an open item in STATUS.md).

## Evidence

- `test_cv_live.py`: 27 tests OK, about 25 s. `test_readme_commands.py`: 8 tests OK.
- The build record's seen-to-fail table shows every check broken once on made-up data. I re-ran the tests only and did not re-break the checks.
- The drop-in `cv.conf` exists in the page unit's drop-in folder. I listed that folder only. I did not open the file, read any env file, or open or name the CV folders.
- My scan could not use `--where`, because that needs the private folder's name. The `--pid` source stands in for it, as the tester's route.

## Findings

- Note: `infra/prod-server/cv_live.py`, `elsewhere`: it prints `show process: 0 (no show process read)` because the show unit has no main process. The builder said so. The setting is therefore not checked in the container's environment, but the show's `EnvironmentFile` is `~/show.env` and that is counted 0.
- Note: STATUS.md says "in its finish stages". That is accurate now and will need updating at close.

No changed file lacks a Definition-of-Done item: the checks, tests, CI step, README, STATUS and ticket move all serve the items.
