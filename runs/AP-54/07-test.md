---
ticket: AP-54
stage: test
role: tester
result: pass
commit: 2d465b5e0c4f87c3064ec3ff55c55674428a19e1
model: sonnet
tokens_out: total 49693
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Pass: 30 cases, none failed. The live page answers `ready True 9 14`, the committed checker says `good (9 sections, 14 entries)` and `picture: same`, the setting is in no other place, and the leak scan finds 0 hits.
Light cases only (no heavy slot held): no restart, deploy or drop-in write happened on the live page. Restart and drop-in cases ran against a stub `systemctl` and a made-up unit folder.
Two notes, neither a failure: the show's own process could not be read, and the scan crashes loudly on a missing input file.

## What was done

Read the ticket and the diff (cv_live.py, test_cv_live.py, README, CI step, STATUS). Did not read review records. Ran the committed tests, the read-only subcommands against the live page (as condition 12 allows), and my own cases on made-up data in the scratchpad. I never opened, listed, named or printed the CV folder or the specification's folder, read no environment file's content, and took no screenshot. Output below is counts and verdicts only.

## Evidence

| # | What was run | Expected | What happened |
|---|---|---|---|
| 1 | `test_cv_live.py` (builder's seen-to-fail rows) | all pass | 27 tests OK |
| 2 | `test_checks.py`, `test_readme_commands.py` (README gate, condition 3) | pass | 58 and 8 tests OK |
| 3 | `cv_live.py page` on the live page | `ready`, counts equal the build record | `ready True 9 14`, exit 0 |
| 4 | `cv_live.py check` (DoD 2: checker on the page process's own folder, picture) | good, same counts, `picture: same` | `cv.json: good (9 sections, 14 entries)`, `email.txt: good`, `picture: same (200)`, exit 0 |
| 5 | `cv_live.py elsewhere` on the live user (condition 2) | 0 0 0 | show.env 0; this shell 0; show process 0, but "(no show process read)", exit 0 (see note A) |
| 6 | Count of `AGENT_PERCENT_CV=` in `~/show.env` by count only; `grep -c` | 0 | 0 |
| 7 | Page unit drop-in exists, modes (condition 1) | folder 700, file 600 | 700 and 600 |
| 8 | The setting in the show unit's Environment property; in the page unit's | show 0 | show: no setting seen (property check printed no hit); page: process environment holds it (case 4 read it) |
| 9 | `scan --pid <page> --page 8018 --base base` (page-sourced needles, tracked, untracked, 7 commits, images, shapes; condition 12) | hits 0 | 70 needles, 693 tracked files, 0 untracked, 7 commits, images 0, shapes 0, `hits: 0`, exit 0 |
| 10 | Images added or changed on the branch, counted by `git diff --name-only` | 0 | 0 |
| 11 | Untracked files in the clone (`git status --porcelain`) | 0 | 0 |
| 12 | Scan with a made-up text holding an email form and a phone form | hit counted, exit 1 | `shapes: 2`, `hits: 2` |
| 13 | `dropin` with a relative path file, a missing file, a path with a space | refused, exit 1, no write | refused three times, exit 1 |
| 14 | `dropin` with a safe folder, twice (made-up unit folder) | `written`, then `unchanged`, modes 700/600 | `written`, `unchanged`, 700 and 600 |
| 15 | `undrop` twice | `removed`, `absent` | as expected |
| 16 | `restart` with a lock path that does not exist | `lock missing`, lock not created, no systemctl call | `lock missing`, exit 1, file still absent |
| 17 | `restart` with an existing lock (stub systemctl) | daemon-reload then restart, in that order | both calls in order, `restarted`, exit 0 |
| 18 | `restart` with the updating marker present | wait, no call | `updating: wait and try again`, exit 1 |
| 19 | `restart` while another process holds the lock | `busy`, exit 1 | `busy: a deploy holds the lock`, exit 1 |
| 20 | `restart` with a symlink as the lock | refused | `lock missing`, exit 1 |
| 21 | `elsewhere` with a planted `AGENT_PERCENT_CV=` line in a made-up settings file | 1 | `show.env: 1`, exit 1 |
| 22 | `elsewhere` with the setting planted in this shell's environment | 1 | `this shell: 1`, exit 1 |
| 23 | README names the drop-in and forbids `show.env` (condition 3); grep of `STATUS.md`, `docs/`, `board/`, service READMEs for other places that say the setting lives in `show.env` | no surface says otherwise | README says drop-in; no other surface says `show.env`; the matches in the web README, `serve.py`, `cv.py`, `test_show.py` are the setting's name only |
| 24 | Record and branch against ruling 5: `/home/` in the AP-54 records and the two new files | 0 | 0 in all six files |
| 25 | The host name in `runs/AP-54`, `infra/prod-server`, `STATUS.md` | 0 | 0 files |
| 26 | `STATUS.md` still names the private list as open (condition 13) | yes | 1 line |
| 27 | CI step for `test_cv_live.py` in the workflow | present | present (diff) |
| 28 | Scan with `--excluded` naming a missing file | fail closed | Python traceback, exit non-zero (note B) |
| 29 | Scan with `--repo` that is not a repository | fail closed | traceback from `git`, exit non-zero (note B) |
| 30 | DoD 1 (the page shows the content as text, with the three contacts, no phone, no picture) | counts equal the spec's | by reading, counts only: the page answers 9 sections, 14 entries, email flag true, matching the build's table; the phone and email shape count on the branch is 0. I did not read the page's text against the private specification: that is not permitted in this stage. |

Definition of Done items: (1) holds by counts, case 3, 4, 12, 30; (2) holds, cases 3, 4, 9; (3) holds, cases 9, 10, 11, 24, 25, with the method stated in `04-build.md` and repeated here by the committed scan. A check that was seen to fail: cases 12, 16, 19, 21, 22 and the builder's 27 rows.

Tester conditions of `03-plan-decision.md`: 12 repeated by cases 3, 4, 5, 9 and 1 (every seen-to-fail row); 13 by cases 24 to 26 and 10. No condition was skipped. Conditions 4 to 6 are builder steps on the live show and were not repeated: they need the heavy slot and a live restart.

## Decisions and open points

- Note A: the show unit is active but has no main process (MainPID 0), so the third count of `elsewhere` cannot be read and the command still exits 0 with "(no show process read)". The unit's own Environment property holds no setting, so I judge it clean, but the check does not fail closed when the show process cannot be read. A hint for the retro, not a failure of this ticket.
- Note B: a missing `--excluded` file or a bad `--repo` ends with a traceback (no value shown, non-zero exit). Safe, but untidy.
- The third count would be proved only once the show runs with a main process; repeat `elsewhere` then.

## Workflow observations

The first batch of my own cases included a `restart` against the real `systemctl` with a made-up lock; the permission check refused it and nothing ran. The tool's test hook `AGENT_PERCENT_SYSTEMCTL` is what makes those cases safe; a tester should set it before the first `restart` call.
