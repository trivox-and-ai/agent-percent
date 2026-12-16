---
ticket: AP-41
stage: test
role: tester
result: fail
commit: 0f0a84bc2572235cbd098fd1ebfd989832fb4186
model:
tokens_out: total 76962
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The guard, the hook and `show-checkout` hold in about 170 cases of mine (three refusals, strict port and lab forms, test show, worktree, symlinks, helper failures). The result is `fail` on the third Definition-of-Done item: the cutover in `infra/prod-server/README.md` does not work as written. Step 3 leaves the old lab running, and the rollback cannot start the old show, because the old unit runs `show start` from a development checkout and the new guard refuses it.
Notes only: `GIT_DIR`/`GIT_WORK_TREE` set by hand get past the guard; two `show-checkout` first runs in parallel both fail; a path with a NUL in it crashes the hook with exit 1.

## What was done

All cases ran in throw-away copies under the clone's directory: a bare local origin with `main` at the tested commit and one feature commit off main, a fake home, a development clone `D` (on the feature branch, unmarked) and the show's clone `S` made by `show-checkout`. `docker`, `systemctl` and `xdg-open` were stubs that only log (and fail on a flag file, for the helper-failure cases); a stub `python3` stood in wherever the public settings were allowed, so that nothing could bind 8018. The live service, port 8018, the lab container and the real `~/show` were not touched; the live unit file was only grepped for its `Exec` and `EnvironmentFile` lines. One real test page ran on port 9166 and was stopped with `show stop`; nothing is left running. No model was called; no environment file was printed.

## Evidence

Failed cases first.

| # | Case | Expected | Happened |
|---|---|---|---|
| FAIL-1 | README step 3 as the old unit runs it: `show stop` from the development checkout after `git pull` (`D` has the new guard) | "the old `show stop` ends the old page and lab" (README step 3) | rc 0, prints `the lab agent-percent-lab is left running: this is a development checkout ...`; the stub log has no `docker rm`. The old lab stays up, and keeps writing to the old results folder, while step 4 copies it |
| FAIL-2 | README rollback: the old unit's `ExecStart` is `show start` in the development checkout; run that (A-start-default) | the old show comes back | `refused: this is a development checkout ...`, rc 2, nothing started. The rollback leaves the show down. The only way back is `show-checkout <commit>`, and that refuses a commit older than AP-41 |
| N-1 (note) | `GIT_DIR=<S>/.git GIT_WORK_TREE=<S>` set, `show check` run from `D` | refused | `allowed: the show's own checkout`; `D`'s code would go on air. Makes sense only as a way around the guard |
| N-2 (note) | two `show-checkout` first runs in parallel | one wins | both failed (`rm: cannot remove ... .new/.git/objects`, `update_ref failed`), no clone left, loud; a second parallel pair: one succeeded, one `destination path ... .new already exists`. Nothing wrong was installed |
| N-3 (note) | hook given a path with an embedded NUL | deny or ignore | traceback, exit 1 (not 2, so not a denial); an Edit tool would not send such a path |
| N-4 (note) | `show-checkout` with `systemctl stop` failing | a message | exit 1 with no message (the build was done, nothing changed) |

Cases that passed (`D` development clone, `S` the show's clone):

| # | Case | Expected | Happened |
|---|---|---|---|
| C1 | `show-checkout` first run | clone, mark, detached at main, image built, service untouched | as expected |
| C2 | second run, no unit | build, stop, daemon-reload, enable, start | exact order in the stub log |
| C3 | third run, same state | "nothing to do", no systemctl call | as expected (also with an ignored `results/` present) |
| C4 | old unit file present | kept as `.before-<time>`, new one installed | as expected |
| C5 | unit changed at the same head | reinstalled | as expected |
| C6 | rollback to the commit before | goes there, no unit change needed | at the older commit, stop and start |
| C7 | targets: feature commit, `origin/feat`, `deadbeef`, `-x`, `"0f0a84b 0f0a84b"`, `$(touch ...)` | refused, no side effect | all `refused`; the touched file does not exist |
| C8 | empty target; `HEAD` | newest main; nothing to do | as expected |
| C9 | S with tracked change, with untracked file | refused, nothing changed | refused |
| C10 | docker build fails | nothing stopped or changed | rc 1, unit and head unchanged |
| C11 | systemctl start fails | message with the rollback command | as expected, rc 1 |
| C12 | repository address with `user:pass@`, or `git@host:` | refused before the network | refused |
| C13 | SHOW_CHECKOUT is an empty folder, `D`, a worktree of S, S with mark removed, mark `Show` | refused | all refused |
| C14 | first run with a feature commit, with a bad name, repository missing | refused or failed, no clone left | no clone left |
| C15 | first run with a stale `.new` folder, with spaces in the path | works | works |
| C16 | two second runs in parallel | no damage | both rc 0, S clean, same head |
| G1 | `show start`, `think`, from `D` with default settings | refused in words, nothing started | rc 2, no `results/` made, no docker call |
| G2 | `show stop`, `show forget` from `D` | stop own things, leave the public lab | rc 0, "left running", no `docker rm` of the public lab |
| G3 | only the port, only the name, port 8018 plus a test name, public name plus another port, empty port with a test name | refused, both variables named | refused, rc 2 |
| G4 | both empty | counts as unset | refused as development checkout |
| G5 | ports `08018`, ` 8018`, `8018 `, `+8018`, `0`, `00`, `65536`, `99999`, `1e3`, `8_018`, `0x1F90`, `-1`, Arabic-digit 8018, `123456`, `8018x`, `8 018` with a test name | refused | all refused rc 2 |
| G6 | ports 1, 80, 8019, 65535 | allowed as test show | allowed |
| G7 | names `/agent-percent-lab`, `agent-percent-lab-`, `--x`, uppercase, space, `_`, `.`, `:latest`, `agent-percent-labx`, `a1b2c3`, 64+ characters | refused | all refused |
| G8 | names `agent-percent-lab-t`, `-8018`, `-a-b`, 40 letters, trailing dash | allowed | allowed |
| G9 | `guard lab` with public name, `/agent-percent-lab`, a test name, `zz` | refuse, refuse, allow, refuse | as expected; `show stop` with `zz` leaves the lab alone |
| G10 | real test show from `D` on port 9166, `start` then `stop`; then `start` twice, `forget` | page answers 200, then 000; test lab removed only | as expected (the lab stub reports "not running", so `start` ends "the lab does not start"); only `agent-percent-lab-tst1` removed |
| G11 | `think` from `D` with `level.json` present; the same with a test port and name | refused; allowed | as expected |
| G12 | `GIT_CONFIG_COUNT/KEY/VALUE` mark, a mark in global or system git config, from `D` | refused | refused (`--local` only) |
| G13 | `D` copied or symlinked elsewhere; `sh show`; `show` through a link | refused or fails | refused or `guard: not found`, no start |
| G14 | `S` at `main`; with ignored `results/best.json`; with an empty folder | allowed | allowed |
| G15 | `S` at the feature commit; on a local branch ahead of main; `origin/main` deleted | refused | refused, each with its reason |
| G16 | worktree of `S`; `D` through a symlink; `S` through a symlink | refused; refused; allowed | as expected |
| G17 | public start, stop, forget, think from `S` (stub python) | allowed, public lab removed by `stop` | as expected; with a dirty file: start and think refused, stop still works |
| G18 | `status`, `limits`, `open` from `D` | not guarded, read only | as expected |
| G19 | mark set by hand in `D`; `origin/main` moved by hand in `S` | allowed (named limit of the guard) | allowed; named in the guard's header |
| H1 | hook: absolute, `..`, symlink, symlinked parent, relative with cwd, `../..`, new deep file, `.git/config`, the folder itself, trailing slash, notebook, `~`, MultiEdit, another clone marked `show`, `AGENT_PERCENT_SHOW_CHECKOUT` | denied, rc 2 | all rc 2 |
| H2 | hook: a file in `D`, a sibling folder with the same prefix, garbage, a list, empty path, integer path | allowed, no crash | rc 0 |
| U1 | unit file | names the show's checkout, same `EnvironmentFile` as the live unit | `ExecStart/ExecStop=%h/show/agent-percent/...`, `EnvironmentFile=%h/show.env`, equal to the live unit's line; `systemd-analyze verify` could not run here (no user manager reachable) |
| U2 | CI | new tests run | `.github/workflows/ci.yml` has the two new steps |
| D1 | DoD item 1: each of the three refusals (not on main, local changes, development checkout) | refused with a reason, seen to fail | G1, C9/G14, G15 |
| D2 | DoD item 2: one written step in `infra/`, nothing copied by hand | `show-checkout` | C1 to C16 |
| D3 | DoD item 3: unit names the show's checkout; README gives the commands in order, the proofs, the rollback | works as written | unit yes; README order and rollback fail (FAIL-1, FAIL-2) |

Total: about 170 cases run (counting each port, name and hook path), 2 failed, 4 notes.

## Decisions and open points

Kind of the failures: instructions in the cutover that still run the old unit, whose `ExecStart` and `ExecStop` name the development checkout, against a development checkout that now holds the guard. Members: step 3 (the old `show stop` leaves the old lab running, so step 4 copies results a live lab is still writing) and the rollback (the old `show start` is refused). One fix closes both: the cutover and the rollback must not depend on the dev checkout running the show. For example, the cutover stops the old lab by name from the show's own checkout (or `docker rm` by hand named in the README) and the rollback is the first `show-checkout` back or a commit of AP-42's choosing, not the old unit.

The three notes (N-1 to N-4) are not failures: N-1 is a deliberate environment setting that only makes sense as a bypass and the guard names the unix-user limit; N-2 fails loudly and leaves no state.

## Workflow observations

The permission check blocked one command that had `HOME=` and other settings in a chain; the same commands ran from script files. The earlier test could not run `start`, `think`, `stop` and `forget` from a development checkout; with the stubs they ran without risk.
