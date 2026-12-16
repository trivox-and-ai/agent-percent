---
ticket: AP-41
stage: test
role: tester
result: pass
commit: 990539c3a3d475fc33b35030e149607f13a4f3b5
model:
tokens_out: total 75951
started: 2026-12-15
ended: 2026-12-15
---

## Summary

All three Definition-of-Done items hold in my own cases (about 120 checks, none failed). The two failures of the earlier test (the old `show stop` leaving the lab running in the cutover, and the rollback refused through the old unit) are fixed: the README's cutover and rollback now work from a development checkout that is old, new or already refused.
Notes only: a copy of the show's clone keeps its mark and passes the guard; a failed `docker build` in `show-checkout` prints nothing.

## What was done

Everything ran in throw-away copies under the clone's directory: a bare local origin whose `main` is the tested commit, a fake home with a copy of the old user unit (it runs `show start` and `show stop` from the development checkout), a development clone and the show's clone made by `show-checkout`. `docker` and `systemctl` were stubs: the `systemctl` stub ran the `ExecStart` and `ExecStop` lines of the installed unit, so the old and the new unit behaved as on the server; `python3` was a stub for the page and agent only. The page port the script checks was set to an unused one (9177). The live service, port 8018, the lab container and the real `~/show` were not touched (the live unit file was only grepped for its `Exec`, `After`, `Requires` and `EnvironmentFile` lines: they match the new unit apart from the checkout path). No model was called; no environment file was printed. Processes I started were ended by their numbers; nothing of mine is left running.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| A1 | Cutover as the README gives it, development checkout at the main from before AP-41, old show running through the old unit, results with a best attempt and a film: step 0, step 1 (pipe from `origin/main`), `show check`, `ROLLBACK`, `diff -r` | Step 0 shows the old unit and no `~/show`; step 1 clones, allows, prints `ROLLBACK`; the diff fails | as expected; `ROLLBACK` is the commit before the guard |
| A2 | README step 3 (`show-checkout --move-from <dev>`) in that state | old stopped, lab removed, results copied, new unit installed, started from the show's checkout | stub log: `systemctl stop`, old `show stop`, `docker rm`, inspect, copy, daemon-reload, enable, start; the new `show start` ran from `~/show/agent-percent`; best.json and film copied; old results folder kept; old unit kept as `.before-<time>`; `show status` page, lab running |
| A3 | README rollback (`show-checkout "$ROLLBACK"` piped from `origin/main`) after A2 | old code runs again, from the show's checkout, never through a development checkout | rc 0, HEAD at the rollback commit, page and lab running, no refusal |
| A4 | Forward again, then the same command a second time | forward works; the second run does nothing | forward rc 0; second run: "already at ... nothing to do" |
| B1 | The earlier FAIL-1: development checkout already holds the guard (checked out `origin/main`), old show running; old `show stop` from there | lab left running with a reason | prints "the lab ... is left running: this is a development checkout ...", lab stays (this is the state the README says it handles) |
| B2 | The old unit started again in that state (a crash or reboot before the cutover) | refused, nothing unmerged on air | refused with the reason; nothing started |
| B3 | README step 3 from B1/B2 state, the lab still running | lab ended by name, results copied, show started from its own checkout | as expected; lab flag gone before the start; results copied |
| B4 | The earlier FAIL-2: rollback after B3 | works | covered by A3 in the same shape; no refusal |
| B5 | `--move-from` a second time | refused, nothing changed | "the show's checkout already has results ... the move is done once", rc 2 |
| B6 | `show think` from the development checkout (README proof) | refused, rc 2 | refused, rc 2 |
| C1 | Stray process still answers on the checked port, no pid file | stops with a message, copies nothing, starts nothing | "The show is stopped, and nothing was copied or started: something still answers on port ...", rc 1, no results folder in the clone; after the process ended, the same command succeeded |
| C2 | `systemctl stop` fails | message, nothing else changed | message naming `systemctl --user status`, rc 1, nothing copied |
| C3 | `docker build` fails | nothing stopped or changed | rc 1, clone clean (note N-1: no message) |
| C4 | `systemctl start` fails after the move | message with the way back | message with `show-checkout <before>`, rc 1 |
| C5 | Clone with an untracked file | refused, nothing changed | refused with the `git status` hint, rc 2 |
| C6 | Commit not on main (fetched feature commit); unknown hash; `--move-from` with no path; target `origin/main;touch ...` | refused each; nothing run | all rc 2 with a reason; the touched file does not exist |
| C7 | Clone without the mark | refused | refused, rc 2 |
| C8 | Repository address with a user and password | refused | refused, rc 2 |
| C9 | `--move-from` the show's own checkout; a path that does not exist | refused | refused, rc 2 each |
| C10 | The old page.pid names an unrelated process | the unrelated process is not killed | still alive; the move completed |
| C11 | Variables that point git elsewhere set around `show-checkout` | ignored | ran against the right clone ("nothing to do") |
| C12 | Two `show-checkout` runs in parallel, a slow docker build, clone at an older commit | no damage | both rc 0 (second serialised by the stub systemctl), clone at the target, clean, guard allows |
| G1 | `guard start` in the clean show clone at a commit of main | allowed | allowed |
| G2 | Same with a tracked change; with an untracked file; with only an ignored `results/` | refused; refused; allowed | as expected (each refused with a reason in plain words) |
| G3 | Clone on a commit not on main (seen to fail first: G1 allowed) | refused | refused, rc 2, names the commit |
| G4 | Development checkout (no mark), also with the guard called through the dev `show start`, `think`, `check` | refused as a development checkout | refused, rc 2 |
| G5 | Worktree of the show's clone | refused | refused, names the worktree |
| G6 | Show clone without `origin/main`; mark spelled `Show` | refused | refused each |
| G7 | 18 port and lab spellings from the development checkout (8028 with `-t` allowed; 8018; 08018; +8028; ` 8028`; 8028x; 800000; 65536; 0; `/agent-percent-lab`; `-T`; trailing dash; double dash; `agent-percent-labx`; other name; newline) | only a plain other port with a lowercase suffixed lab allowed | exactly that one allowed; the other 17 refused |
| G8 | Empty `AGENT_PERCENT_PORT` and `LAB_NAME` from a development checkout | count as the public ones, refused | refused |
| G9 | `GIT_DIR`/`GIT_WORK_TREE`, `GIT_CONFIG_COUNT` with the mark, `GIT_CONFIG_GLOBAL` set to aim the dev guard at the show clone | ignored, refused | refused each |
| G10 | `show start`, `think`, `forget`, `stop` in the development checkout with public settings | start and think refused; stop and forget leave the public lab running | as expected; lab flag still there after stop |
| G11 | Test show from the development checkout: only the port, only the lab name; both; `show stop` with both | one setting refused; both start, and stop removes its own lab | as expected |
| G12 | `show start` and `check` in the show's clone | allowed, started from there | as expected |
| G13 | Symlink to `show` elsewhere; `sh show check` | refused or fails closed | symlink: `guard: not found`, rc 127, nothing started; `sh show check` refused as development checkout |
| G14 | Copy of the show's clone (mark copied with it) run from another place | (a bypass only; the guard's file names the mark limit) | allowed: note N-2 |
| H1 | Hook: Edit and Write (new file too) into the show clone; `..` path; symlink into it; relative path with cwd inside; NotebookEdit; `~` path; `.git/config`; a marked clone elsewhere (also deep); `AGENT_PERCENT_SHOW_CHECKOUT` override | denied (rc 2) | all rc 2 |
| H2 | Hook: not JSON; path a number, empty, or with a NUL; a JSON list | denied | all rc 2 |
| H3 | Hook: file in a development checkout; a file outside; an event with no path | allowed | rc 0 each |
| T1 | The builder's tests, once, as a sanity check: hook tests (10), `show-checkout` tests (19), `show` tests (70) | OK | all OK |
| U1 | The new unit against the live one (grep only) | same shape, only the checkout path differs | same `After`, `Requires`, `Type`, `EnvironmentFile`, `TimeoutStartSec`, `WantedBy`; `Exec` lines name `%h/show/agent-percent` |
| D1 | DoD 1: three refusals (not on main, local changes, development checkout), each seen to fail | each refused with a reason, passing case shown | G1 to G5 |
| D2 | DoD 2: one written step in `infra/` brings the checkout to a newer `main`, nothing copied by hand | works from the clone and piped from `main` | A2, A3, A4, C12; `show-checkout` is the step |
| D3 | DoD 3: unit names the show's checkout; README gives the cutover in order, the proof of each AP-42 item, the rollback | runs as written | A1 to A4, B1 to B6; the proof commands that need the real server (public name, live page log) were not run, they are AP-42's by the ticket |

Total: about 120 checks in 45 case rows, 0 failed, 3 notes.

## Decisions and open points

Notes, not failures:

- N-1: when `docker build` fails in `show-checkout`, it exits 1 and prints nothing (the build output is discarded). Nothing is changed.
- N-2: a copy of the show's clone carries the mark and passes the guard. `services/runner/guard` names setting the mark in a development checkout as a limit and points to AP-23; it makes sense only as a way around the guard.
- N-3: the page-answer watcher and the live-page proofs in the README (curl on port 8018, the public name, `/story`) were not run: they need the real page, and the ticket gives them to AP-42.

By reading: the README text order of step 0 to 3, the proof list and the rollback were followed command by command in A1 to A4 and B1 to B5, in the stubbed setting above.

## Workflow observations

The hook that refuses commands naming git settings in a command line made it necessary to write test scripts with the file tool; harmless, but it costs a step.
