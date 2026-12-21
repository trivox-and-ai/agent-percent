---
ticket: AP-68
stage: review
role: reviewer
result: merge
commit: defeabf1fe64338dd14717631ba17be882ded7f3
model: sonnet
tokens_in:
tokens_out: total 30563
started: 2026-12-21
ended: 2026-12-21
---

## Summary

The four retro proposals are in the diff as written, and the ones I could run behave as the build record says. No
blocking finding. The open point left to the reviewer is answered below: acceptable as it is, with one note.

## What was done

Read the retro's four proposals, `git diff base...HEAD -- . ':!runs'` (six files), and `runs/AP-68/09-process-build.md`.
CI run 50852973211 on this commit: success (given in the task). The only changed file without a proposal behind it is
none: `reviewer.md`, `deploy`, `test_deploy.py`, `seen_to_fail_deploy.py`, `STATUS.md` and `board/backlog/029-AP-12.md`
are each named by a proposal.

## Definition of done: the four proposals

1. `reviewer.md` step 1 now reads the build record's summary and its "Decisions and open points" and says the record
   answers each point left to the reviewer. Matches the proposal; read, not run (a text change).
2. `deploy`: `"infra/worker/"` is in `NOTHING` after `"infra/monitor/"`; an unlisted path still restarts the show.
   `test_deploy.py` has the case (a file under `infra/worker/` restarts nothing) and `seen_to_fail_deploy.py` has the
   broken version that removes the entry. I ran `TheDeploy.test_only_what_changed_is_restarted` alone: OK. I ran the
   new broken version through the runner: the unchanged copy passes, the broken one FAILS, 1 mutation, 0 not caught.
   `grep` shows nothing that runs on this server reads `infra/worker/`: the folder holds `README.md`,
   `install-worker.sh`, `uninstall-worker.sh`; the other mentions are `check_private.py`'s one exception and its tests.
3. `--part <i>/<n>`: `pick()` takes `MUTATIONS[i-1::n]` after name filtering, refuses a part outside 1 to n, and prints
   `part i/n:` in the last line; the "Run:" text names it. Proven below.
4. `STATUS.md` says 4.5 of 12 minutes with the date, and AP-12 has a dated comment with 4 min 23 s and the run number.
   The figure comes from the retro's reading of run 50843359023; I did not re-read that run's jobs.

## Evidence

- The parts of 1, 2, 3 and 7, loaded in a clean interpreter (`python3 -I`): each split gives all 178 mutations
  exactly once, none twice.
- Senseless arguments, run for real: `--part 0/2`, `--part 3/2`, `--part x/2`, `--part 1/2 nomatchzz`, `nomatchzz` and a
  bare `--part` all print the refusal and exit 2.
- `python3 tools/check_ci_tests.py`: every test file is run or listed (13 run, 1 listed).
- I did not run `test_deploy.py` whole (told not to) and did not run the other 177 broken versions; CI run 50852973211
  (success) and the test stage of AP-68 cover the suite on code that this diff changes in one tuple entry.
- Nothing was written to live units or state; the runner works on a copy in a temporary folder inside my scratchpad.
- No private data, no secrets in the diff.

## Answer to the open point

A failed commit deployed again by hand that passes gets its new timer only at the next merge, and the run says nothing.
Acceptable as it is, not a bug to file: the approved plan chose it (U24 tests it), the README states it, the automatic
path never meets it, and the next merge repairs it. See the note.

## Findings

- Note, `infra/prod-server/deploy` (the manual-deploy path for a failed commit): the run could print one line saying
  that new timers are left for the next merge. Cheap, but it changes behaviour the plan fixed, so it belongs to a
  ticket, not to this branch.
- Note, `STATUS.md`: the "4.5 of 12 minutes" is one run's figure; the retro itself says the last four runs on `main` took
  about 3.3 minutes. AP-12 will measure it properly.
