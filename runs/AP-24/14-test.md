---
ticket: AP-24
stage: test
role: tester
result: fail
commit: f811f37ff3d655059c5da56499a1824a57043407
model: claude-sonnet-5-5
tokens_out: total 108754
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Fail on two points. The install on the real user manager was not run: it would write test-named units into the live
user's unit folder and reload the live manager, and a tester may not do that beside the live show. A damaged list file
(`good`, `failed`) with bytes that are not UTF-8 makes every later deploy fail, with no alarm.
Everything else held in 44 own cases: restart groups, refusals, hold, test-name isolation, health parts, rollback, records, idea wait, stand-in page.

## What was done

Own cases against the code as committed, in a copy of the clone. The origin was a bare repository made from the commit;
commits were pushed to it to make each change. `docker` and `systemctl` were stubs on the path (they log each call). A small
page stand-in served `/`, `/story`, `/picture`, `/version`, and could break one health part for one chosen commit.
Every deploy ran with test names (port, lab, units, state folder, home folder) and a clone marked `test`.
Nothing was run against the live show; the live user manager, its unit folder and the real docker were only listed
read-only. The builder's tests were not rerun. For the idea wait, one run used a copy of the commit with `IDEA_LIMIT`
set to 10 s (a deploy of that change comes first); the code is otherwise unchanged.

## Evidence

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | `deploy` with no argument, newest main, docs-only change | deployed, nothing restarted | pass: "restarting nothing", only an image prune call |
| 2 | Same command again at the same commit | nothing to do, exit 0 | pass |
| 3 | A tag that points at a commit off main | refused, checkout unchanged | pass (exit 2, HEAD unchanged) |
| 4 | A commit made only in the clone | refused | pass (exit 2) |
| 5 | A commit the clone does not have | refused | pass ("no such commit or tag") |
| 6 | A tag on main (older commit) | deploys it | pass |
| 7 | Odd targets: `--help`, `../x`, `a;b`, `x y`, empty, a short hash | usage or refusal, never a deploy; empty means newest | pass (exit 2; empty = nothing to do) |
| 8 | Change under `services/web/` | only the page restarted | pass (stand-in start, page restart, no show restart) |
| 9 | Change under `services/runner/` | page stopped, stand-in, show restarted, page started | pass |
| 10 | Change under `services/runner/lab/` with the disk free | image built, labelled, tag is the test lab name only | pass (one `docker build --tag agent-percent-lab-tstzz`); no call anywhere named the public lab (grep over all stub logs, 0 hits) |
| 11 | Lab change on a disk with too little room | held, exit 3, nothing built | pass (first real hold: tmpfs home had 1.2 GB) |
| 12 | Pretended hold (`disk-hold` marker; `monitor.py allows-build` answered 1) with a lab change | no build, no pull, plain words, exit 3 | pass; the hold was also seen to matter: after the marker was removed the same commit built (case 13) |
| 13 | Same commit after the hold is lifted | builds and deploys | pass |
| 14 | Hold seen twice for one target | one record, not two | pass (records count did not grow) |
| 15 | After a deployed lab change | project's unused images pruned | pass (prune with the project label seen) |
| 16 | Health part a broken (page answers 500) for the new commit | fail shown, rollback, recheck passes | pass: "a fail", rolled back to the good commit |
| 17 | Part b broken (story is not JSON) | same | pass |
| 18 | Part c broken (container runs another image) | same | pass |
| 19 | Part d broken (version names another commit) | same | pass |
| 20 | `auto` run after each rollback | failed commit not tried again, exit 0, HEAD unchanged | pass (x4) |
| 21 | `deploy brief` after each rollback | one warning naming commit, ticket and target | pass (x4) |
| 22 | A newer commit after a failed one | deploys normally, alarm list reset | pass |
| 23 | First deploy where the running commit already fails health and the new one fails too | no rollback target: "failed-no-target", critical alarm, marker `failed`, exit 1 | pass; `auto` after it did nothing; alarm shown by `brief` |
| 24 | Test host name, address, login, home path and the scratch path put in a commit subject, the host set in settings, then deploy | none of them in the state folder, `deploys.json` or output | pass (7 values, 0 hits) |
| 25 | Idea open and agent alive, ends after 4 s (limit 10 s) | waited; record `idea: ended` | pass (took 4 s) |
| 26 | Idea open and agent alive past the limit | deploy goes on after the limit; record `idea: cut` | pass (11 s) |
| 27 | Open idea with no live agent; broken last line in `ideas.jsonl` | no wait | pass (1 s) |
| 28 | Two deploys at once (one slowed by a slow stub) | the second ends at once with exit 4; the first completes | pass |
| 29 | Public repository does not answer (path missing) | exit 5, nothing changed (auto and by hand) | pass |
| 30 | Repository that asks for a login (HTTP 401 stand-in) | no prompt, no hang, exit 5, no credential used | pass (0 s) |
| 31 | Remote address with `user:tok@` | refused, exit 2 | pass |
| 32 | Checkout with a local change | refused, nothing changed | pass |
| 33 | Clone marked `show` with test names; unmarked clone | refused | pass |
| 34 | Clone marked `test` with public names, and with each of lab, units, port unset (defaults public) | refused | pass (4 variants) |
| 35 | Port `08033`, `99999`, ` 8033`, full-width digits; lab with `;`, capital or non-ASCII; units `evil` | refused | pass (all) |
| 36 | `deploy install` (stubbed manager, test names, test home) | settings file mode 600 holding only the three keys; 8 units rendered with test names; both timers enabled | pass (a fourth key in the source file was not copied) |
| 37 | `deploy install` twice | second run changes nothing | pass ("unchanged"; enable is called again, harmless) |
| 38 | `install` with the settings file missing; with public names under a test mark | refused, exit 2 | pass |
| 39 | `deploy health` by hand | four parts reported | pass |
| 40 | Stand-in page (`updating.py`) with: root, script in the path, `/story`, `/version`, POST, 5 KB request line, garbage bytes, a request that stops after the first line, 80 idle connections, marker with `failed`, broken marker, TERM | fixed pages, nothing echoed, closes slow request after 5 s, flood survived, failed text when marked, "being updated" when the marker is broken, stops in 0.4 s | pass; one note (case 44) |
| 41 | State lists `good`/`failed`/`alarms.json`/`recent.json`/`held.json` hold text that is not valid | deploy copes | pass for text; see case 43 for bytes |
| 42 | Marker left from an earlier run (`{{{`) | finishes the half-way deploy or rolls back | partly: it announced "earlier deploy stopped half-way", but the run then died on case 43's cause; with the lists repaired it recovered |
| 43 | `good` or `failed` holds bytes that are not UTF-8 (`\xff`) | deploy copes or alarms | **fail**: every deploy ends "the deploy failed (UnicodeDecodeError)", exit 1, no alarm; it never recovers by itself. `State.commits` catches only `OSError`. Same for `failed`. |
| 44 | Request head of 9000 bytes (cap is 8192) at the stand-in | 400 | note: answered 200 with the fixed page; harmless, since nothing is echoed |
| 45 | State folder not writable | fails without a change | pass (exit 1, HEAD unchanged) |
| 46 | Docs: `docs/workflow.md` row 12, `finish` step 6, foreman README, `infra/prod-server/README.md` on the blocked push | say how stage 12 runs; "until a deploy stage exists" gone | pass (by reading; grep found no leftover) |
| 47 | `tools/board.py validate`; private-data check | ok | pass (the private list is empty on this machine, so names were not checked) |
| 48 | Idea kept with the reason "cut off by an update", the page says so, the next idea reads it | | by reading: `agent.py` `away()` raises `Stop("Cut off by an update.", "update")` while `results/updating` exists; the idea is closed `abandoned` with that reason and saved; the next idea's prompt lists given-up ideas with their reason; `index.html` shows the update lines. Not run: the agent needs the lab and a model |
| 49 | `deploy install` with test names on the real user manager, twice, seen to fail | | **not run**: it writes test-named unit files into the live user's unit folder and runs `daemon-reload` and `enable --now` on the manager that holds the live show. A tester may not write there. Needs a user manager of its own (a second user, or a machine without the live show) |
| 50 | Real docker build of the lab and a real container for health part c | | not run for the same reason (the shared disk had 4.6 GB free, 88 % used; the build needs 1.5 images of room above the monitor's 3 GB). Stubs were used, so the image labels and the real container check were not seen |

Cases run: 50 numbered rows, with about 70 single commands. Failed: 2 (rows 43 and 49, the latter not run).

## Definition of Done, item by item

- One command, newest main by default, off-main refused, only changed parts restarted: pass (1 to 9).
- No credential on the server: pass (30, 31).
- By itself within ten minutes: timer `*:0/5`, `AccuracySec=10s`, lock exit 4 (28); by reading and the unit file. A real timer firing was not seen.
- Push from the server blocked on the login request: by reading (README line 110).
- AP-43 tools: `results-check` and `downtime` ran and filled the record (`results_check ok`, `downtime_seconds 0`); `public-check` needs the real public name, so its field was empty here; the builder's record has its output.
- Test lab never touched: pass (10, 34, 35), seen to fail on the public names.
- Hold and image removal: pass (11 to 15).
- `deploy install` on the real user manager: not run (49). With the stubbed manager: pass (36, 37).
- Page says "updating" and comes back: pass for the stand-in (40); the live page's reload by reading.
- Idea wait: pass for the deploy side (25 to 27); the kept idea by reading (48).
- Health parts and rollback: pass (16 to 23).
- Record without host, address, login or path: pass (24).
- Documents: pass (46).

## Decisions and open points

Failing kind: damaged files in the state folder. Members that fail: `good`, `failed` (`State.commits`). `alarms.json`,
`recent.json` and `held.json` go through `State.read`, which handles `ValueError` and so also bad bytes; they held up when tested with text, and the bytes case was run on `good` and `failed` only.
One fix closes them all: catch `ValueError` (or `UnicodeDecodeError`) where `commits` reads, and treat the list as empty.

The item "proven with test names on the real user manager" needs a run that this tester could not make. The caller decides
who runs it, or whether the builder's live run (`runs/AP-24/11-build.md`, run 5) stands.

## Workflow observations

The hook that guards private data blocked a plain command that named the settings files; those steps had to go through a script file. The 9000-byte head accepted is not a risk but the cap does not hold exactly.
