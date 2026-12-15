---
ticket: AP-1
stage: test
role: tester
result: pass
commit: 57097d359f4af321438204735b2cf7894e947a9c
model: sonnet
tokens_in:
tokens_out: total 32233
started: 2026-12-14
ended: 2026-12-14
---

## Summary

The proof plays E1M1 of Freedoom by script in a locked-down container: 12.37 s, 433 steps, the same time on every replay. Broken routes, a short input and a damaged game file all fail loudly. Outside pages (popularity figures, the two published runs) were not opened, because no outside call is allowed; those items are marked by reading.

## What was done

Built the proof image as `ap1-test` and ran the proof in copies of the clone, with and without extra restrictions. I also changed the proof script in a copy to see whether it fails when it should. All containers started with `--rm`, and none are left.

## Evidence

| # | Case (DoD item) | Expected | Result |
|---|---|---|---|
| 1 | Run proof as `prove` does: no network, caps dropped, no-new-privileges, 1 GB, folder read-only (proof item) | Level left, a time printed, exit 0 | 12.37 s, 433 steps, 20 replays all 12.37, half the inputs gives no time; exit 0 |
| 2 | Run it twice (same command twice) | Identical output | Identical both times |
| 3 | Shipped `prove` script, image tag swapped to `ap1-test` | Same as case 1 | Same output |
| 4 | Root filesystem read-only with only /tmp writable | Still works | Works, 12.37 s |
| 5 | User and write test inside the image | Ordinary user, no writes to / | uid 1000; touch / denied |
| 6 | Network from inside the container | None | "Network is unreachable" |
| 7 | Versions installed (versions in ADR) | dsda-doom 0.29.0, freedoom 0.13.0 | 0.29.0+dfsg-1 and 0.13.0-2 |
| 8 | Licence file in image (licence, obligation, music/art item) | Copyright line and BSD-3 as in ADR; GPL for some files | "2001-2024 Contributors to the Freedoom project", BSD-3-clause; GPL-2+ entries present (colour-table entries seen) |
| 9 | Proof run with the final switch removed from the route (should fail) | Not finished, nonzero exit | "the level was not left after 462 steps", exit 1 |
| 10 | Proof with step limit cut to 10 (very short input) | Not finished, nonzero exit | "not left after 45 steps", exit 1 |
| 11 | Game file damaged (first 1000 bytes of the WAD) | Error, not a false time | RuntimeError, engine code 255; no time printed |
| 12 | Recorded evidence file against my run | Same numbers | `runs/AP-1/evidence/proof.txt` shows 12.37 s, 433 steps, 20 replays, half-input no time, exit code 0 |
| 13 | Sound is off (music item) | `-nosound` in the engine call | Present; ADR says no sound until the sound font is checked |
| 14 | ADR-003 status accepted; ticket lists the category, timing rule, bar (E1M2 55.49 s), obligations, 5 candidates (DoD items on candidates, category, ADR) | Present | Present, by reading |
| 15 | Popularity figures, both published runs and videos, licence links | Pages say what the ADR says | Not run: outside calls are not allowed. By reading, the ADR gives sources and dates |
| 16 | Other changed files (STATUS, CHANGELOG, workflow, reviewer agent, board moves) | Consistent with ADR | By reading, consistent; the ticket moved to in-review |

Failed cases: 0. Cases not run: 15 (outside pages).

## Decisions and open points

- Note: the proof plays E1M1 (practice level), while the category is E1M2. The ADR says so. Playing the category level itself is AP-18.
- Note: the ADR says the pages of the two runs do not state the game version the bar used. The item "game version" is therefore met only with our own versions and a stated gap. AP-18 is to close it.
- The proof takes about 25 s a run, mostly because the script replays the whole demo for every step.

## Workflow observations

Commands that quote guarded commands had to go through script files. A shell alias made `cp` ask before overwriting, which stopped one of my steps. `command cp -f` avoids that.
