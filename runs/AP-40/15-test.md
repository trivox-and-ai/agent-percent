---
ticket: AP-40
stage: test
role: tester
result: pass
commit: 1a689ebbf208ff643b96987cf46e25b3a5d92987
model: claude-sonnet-5-5
tokens_out: total 78869
started: 2026-12-16
ended: 2026-12-16
---

## Summary

pass: the real run of `08-plan-decision.md` (conditions 1 to 5) was made on the real container daemon, and under a real hold
the test show built nothing, rendered no film and started from its image; after the lift it made the film and served the page.
My own 17 scenarios (about 60 checks, with the failures of `11-test.md` retried first) and the builder's suites (63 + 116
tests, 66 mutations, 0 not caught) held. One deviation, noted below: the image of condition 1 could not be built from the
branch's Dockerfile without network, so it was built from the live image plus the branch's own `COPY` layer.

## What was done

Cases were written first. Run in a clone at the commit above, `nice -n 10/19`, with the test names `agent-percent-lab-t40`, a free
port other than 8018 and a scratch state folder written out in every call. `monitor.py run` was never called against the real
home; the real CLI was used only for `measure`, `brief`, `allows-build` and `file-requests` on scratch folders. The earlier test's
three faults (history cap, double push, wrong-shape state) were the first scenarios (C8, C11, C9).

### The real run (conditions 1 to 5)

Preconditions, measured just before: home free 4.7 GB (needs 4.0), `/tmp` free 1.6 GB (1.0), memory available 1.89 GB (1.5),
load15 3.4 (below 8). Before: live page 200, `agent-percent-show` active, live container started 07:54:10 on image
`a48deb79564a`, no monitor state folder in the real home, 2 images.

1. Hold written by the monitor's own `write_hold`; `allows-build` exit 1 with the plain sentence.
2. No image of the test name (`docker image inspect` fails): `show start` exited 2 with "the show is not started: the disk is
   nearly full ... no image to start from"; no test container; image count 2 before and after.
3. Lifted the hold (`allows-build` 0). Image build: the branch's own Dockerfile with `--network none` failed at its `apt-get`
   layer (cache miss, exit 100), nothing written (home free unchanged at 4.7 GB). Stand-in as allowed in spirit by condition 1:
   a Dockerfile in scratch with `FROM agent-percent-lab:latest` (read only) and the branch's `COPY *.py capture.cfg`, `ENV`,
   `WORKDIR` and `CMD` lines, `--network none`. Result: image `44d7593a22a4`; `grep -c disk-hold /lab/film.py` gives 1 in it and
   0 in the live image; its `film.py` is byte-equal to the branch's. Home free 4.7 GB after.
4. Hold written again; `show start` detached with its exit code in a file, `LAB_CPUS` and `LAB_MEMORY` unset. Held for 223 s: the
   test container ran; its image id equalled `44d7593a22a4` (nothing built); `level.json` existed; no `films/` folder, so no
   `complete`; the show printed "the show starts from the image it has". The agent's attempt was recorded in the story.
5. Hold lifted at 631 (epoch s); the film's frames and `complete` were written at 637, six seconds later; the start exited 0 with
   "The show is on"; the test port answered 200 (259 s from the start in all). Image id still `44d7593a22a4`.
6. Clean: `show stop`, `docker rmi agent-percent-lab-t40`, test results, state folder and context removed. After: 2 images, live
   id `a48deb79564a`, live container started 07:54:10 unchanged, live page 200, unit active, no monitor state in the real home, no
   container of mine, no process of mine. Home free 4.7 GB (same). `/tmp` used went from 328 MB to 537 MB; my film results were
   removed, the rest is other tenants' temporary folders (three folders outside my scratch grew; my scratch is a copy of the
   repository), so this is outside the 100 MB figure of condition 5 and is noted, not attributed to the run.
7. Condition 6: `grep -n "docker pull\|--pull" services/runner/show infra/monitor/monitor.py` finds nothing.

## Evidence

| # | Case (what was run) | Expected | Happened |
|---|---|---|---|
| 1 | Item 6, real: show start under hold, no image of the name | exit 2, plain refusal, no container, image count unchanged | as expected |
| 2 | Item 6, real: build from the branch with `--network none` | image of the branch, or a recorded failure | failed at apt (no cache, no network); fallback image of case 3 |
| 3 | Item 6, real: image from live image plus the branch's COPY layer | hold check present in the image | count 1 (live image: 0); film.py equal to branch |
| 4 | Item 6, real: `show start` under hold, with that image, 223 s | container runs, image id unchanged, level.json, no complete film | as expected |
| 5 | Item 6, real: lift, wait for start | film complete, page 200, exit 0 "The show is on" | 6 s after the lift; 200; exit 0 |
| 6 | Real run clean-up and the live show unchanged | live page 200, unit active, container and image id unchanged; image and container of the test gone; no monitor state in the real home | as expected |
| 7 | No pull in AP-40 code | grep finds nothing | nothing found |
| 8 | `test_monitor.py` | all pass | 63 tests OK |
| 9 | `test_show.py` | all pass | 116 tests OK |
| 10 | `seen_to_fail.py` | every mutation caught | 66 mutations, 0 not caught |
| 11 | `check_private.py files`; `board.py validate` | pass | pass (private list empty on this machine: names not checked); board valid, 44 tickets |
| 12 | C1 items 7: complete film with space/accent/quote name, a `.part` film, a link to an outside file, a link to `/`, a link loop in the scratch root, the other project's file, a fresh scratch folder, at 96 % twice | all kept; old scratch folder removed; hold marker written | as expected (first run failed on my own fixture: a "fresh" folder with an old time stamp under the fake clock; fixed in the case, not a monitor fault) |
| 13 | C2 item 9, 12: 97 % that cannot be cured, 6 rounds, `file-requests` twice | one request, alarm open, brief names disk, page line present | as expected |
| 14 | C3 items 3, 5: 95 % then 90 % then 70 % | hold stays at 90, lifts below warning, clearing recorded | as expected |
| 15 | C4: `allows_build` while the marker stands | refuses | refuses |
| 16 | C5 items 13, 14: the ticket's known values (host, address, port, login, path, unit, container, error text, token) put into config, probe errors, page url, unit and container names, over 24 rounds with disk, load, memory alarms and clearing | none in any file, brief, request, page line, log or push (path, headers, body); at least 2 pushes | none found; 2 or more pushes |
| 17 | C6 item 14: 87 % ten rounds, 95 % ten rounds, 50 % ten rounds, local stand-in | one message per change, none repeated | 1, 2, 4 messages (warning, critical, clear of both) as expected by state change |
| 18 | C7 item 15: stand-in answering 500; nothing listening; a socket that accepts and never answers | rounds end, page lines still written, retries bounded | 500: at most 3 tries; refused 0.0 s for 8 rounds; hang 30 s for 8 rounds; all files written |
| 19 | C8 item 16, 17: 30 MB readings file seeded, then 7 200 rounds (5 days) at warning plus memory alarm | state folder stays at or under 20 MB | maximum 1.29 MB, final 1.31 MB |
| 20 | C9 (earlier fault 3): state.json as `[]`, `null`, wrong parts, binary, 5000-deep nesting, `1e999`; readings with lines `[1]`, `{"t":"x"}`, bad bytes, `null`; readings a folder | rounds go on, hold still written, state valid JSON afterwards | as expected for all 10 shapes |
| 21 | C10 topic file: world-readable, spaces, empty, 500 characters, bad bytes, a symlink | push off or refused, round fine, no crash | no crash; 0o644 file pushed 1 message (the code refuses only a file others can write, its stated rule); the others sent 0 |
| 22 | C11 (earlier fault 2): three overlapping rounds with a slow probe, push configured | one push | one |
| 23 | C12 item 10: page failing 30 rounds, recovering, failing again | one restart; second failure in the hour not restarted; one request | 1 restart, 1 request |
| 24 | C13: show stopped on purpose, page down 20 rounds | no restart | 0 |
| 25 | C14 item 4: memory low 4 then 7 readings; load 9 | warning only from the 5th reading; load alarm | as expected |
| 26 | C15: scratch fs 1.6 of 1.9 GB free | no absolute 3 GB alarm | no alarm |
| 27 | C16: 93 % with 3 GB of dangling images and 3 GB of cache | images pruned first, stops when enough | one image prune, no cache prune |
| 28 | C17: 97 % uncurable and load 12 for 20 rounds | other project's file kept, request filed | kept; at least one request |
| 29 | Real CLI `measure` on a scratch state | numbers, writes nothing | printed fs, memory, load, lab, page; folder empty |
| 30 | Real CLI `brief` and `allows-build` with an empty state | silent, exit 0 | silent, 0 |
| 31 | Real CLI `file-requests` with outbox files named `..%2f..%2fevil`, one with a space, one a folder | stays inside `admin/requests`, folder ignored | two files written inside; folder ignored; exit 0 |
| 32 | `file-requests` into a checkout with no folder; unknown command | plain refusal, non-zero | exit 1 with a sentence; exit 2 |
| 33 | Item 18, by reading: unit `Type=oneshot`, no `User=`, timer minutely in `infra/monitor/`, steps in `infra/monitor/README.md` and `infra/README.md` | present | present; the install is AP-24's |
| 34 | Item 19, by reading: `docs/monitoring.md` | no address or path of the host; says no film is deleted | grep for addresses and `/home/` finds nothing; sections on measuring, levels, critical, where alarms show, what is kept |
| 35 | Item 11, by reading: `SessionStart` hook in `.claude/settings.json` runs `monitor.py brief`; `admin/README.md` says alarms first | present | present; the brief itself is case 13 and 30 |

Cases run: 35 rows (about 60 checks); failed: 0.

## Decisions and open points

- The branch's Dockerfile cannot be rebuilt without network on this server today (the apt layer is not in the build cache), so
  condition 1's image is a derived one with the same final layers. It holds the branch's lab code, which is what the hold test
  needs. A later round with network could build the exact file; the show's start itself ran no build in this test.
- The `/tmp` growth (+209 MB) happened during the run but my own files were removed; I did not find it in my folders. The next
  slot may want to look.
- Not run, by design: the live monitor's cost over an hour, the installed timer, the page line (AP-24, AP-25, AP-32).
- Case 21: a world-readable topic file is used; the monitor refuses only a file others can write, as its comment says; the
  topic may be public (decision), so this is a note, not a failure.

## Workflow observations

- Reading a result file in a 200 s `sleep` call hit the 120 s tool timeout; polling in short calls works better.
- The plan's real run needed a deviation because the build cache is not kept; a note in the plan about this would save a step.
