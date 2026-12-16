---
ticket: AP-48
stage: test
role: tester
result: pass
commit: a58287d2527385cbb91a7367e5874d312627a0a5
model: sonnet
tokens_out: total 42703
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Both Definition-of-Done items hold: `alarms-public.json` (and `state.json`, the request texts, the filed requests) are written through `<name>.tmp` and a rename. A reader loop met 6341 torn reads on `base` and 0 on the commit. 15 cases run, 0 failed. Two notes, no failure.

## What was done

Own scripts in a scratch folder (not committed), fake probes through the test `Box`, the state folder in a scratch folder, no real probe, no push, nothing restarted, the real home folder and the live show untouched. `infra/monitor/seen_to_fail.py` ran under `nice` in the background; it has ended and nothing of mine is running.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | DoD 1: 3 reader threads parse `alarms-public.json` in a loop while 600 rounds flip the alarm on and off, on the commit | 0 torn, 0 missing | 272953 reads, torn 0, missing 0 |
| 2 | Same loop on `base` (should fail) | torn reads | 278023 reads, 6341 torn: the loop sees the bug |
| 3 | DoD 1: `seen_to_fail.py`, 76 mutations including alarm file written in place | every mutation caught | "76 mutations, 0 not caught"; the AP-48 mutations fail the named `Whole` tests |
| 4 | Monitor tests, whole suite | green | 72 tests OK |
| 5 | DoD 2: grep every write in `monitor.py` | each other file is whole-written, or the build record says why | `state.json`, outbox text, filed request go through `write_whole`; hold markers, appends, trimmed readings (already tmp + replace), lock: reasons in the build table, which agrees with the code |
| 6 | `write_whole` with 1 MB-class text of odd characters (accents, NUL, quotes, newlines) | exact content, no `.tmp` left | content equal, no `.tmp` |
| 7 | `write_whole` with empty text | empty file | empty file |
| 8 | `write_whole` twice, same name | one file, same content | folder holds only the final file |
| 9 | A stale `.tmp` of a killed write is beside the file | overwritten, then renamed away | final is new, no `.tmp` |
| 10 | `.tmp` name is a directory | raises, previous file kept | `IsADirectoryError`, old content kept |
| 11 | Folder read-only, folder missing, final name is a directory | raises, previous file kept, no `.tmp` left | all three as expected |
| 12 | Final name is a symlink | the link is replaced, its target is not written | target unchanged |
| 13 | Outbox: fresh `x.md.tmp`, stale (mtime 1970) `y.md.tmp`, `keep.txt`; run `file_requests` | stale deleted, fresh and other names kept, no half text filed | outbox left `keep.txt`, `x.md.tmp`; one whole request filed |
| 14 | `file_requests` twice; a leftover `<request>.md.tmp` in `admin/requests` | one request, no duplicate | one file, the leftover was overwritten by the rename |
| 15 | Corrupt `state.json` (`{half`), then a round | the monitor recovers, a whole file is written | recovered; valid JSON |

## Decisions and open points

Notes, not failures:

- If `<name>.tmp` is a symlink put there by someone with write access to the state folder, `write_text` writes through it (a victim file was overwritten in case "symlink at the temporary name"; it is not in the table above as a pass). Only the monitor's own user can plant it; the old `state.tmp` had the same property. Not a way around any guard.
- A killed filing leaves `admin/requests/<name>.md.tmp`; it is overwritten by the next filing of the same name but is not removed otherwise, and a person running a broad `git add` on that folder could commit it. Rare; the builder deletes outbox leftovers only.
- Merging beside AP-24 (condition 7) is not tested here; whoever merges second must merge `main` in and run both scripts again.

## Workflow observations

The builder's reader-loop script was not committed, so it was rewritten; a small committed script would save the next tester time.
