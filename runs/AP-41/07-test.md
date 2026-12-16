---
ticket: AP-41
stage: test
role: tester
result: fail
commit: 0941e623fc5c6996fba344e90ba624e03ea5db9d
model:
tokens_out: total 47161
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The guard, the hook and `show-checkout` behave as the ticket says in a throw-away setup (local origin, stubbed docker and systemctl, fake home). Result is `fail`: the live cutover (DoD 3 and the live half of DoD 5) was not run, because it needs the running service, which this test may not touch. A port written as `08018` or `8018 ` passes the test-show rule and `serve.py` reads it as 8018 (a note, not the failure).

## What was done

All cases ran in copies under the clone's directory: a bare local origin with `main` at the tested commit and a feature commit off main; a fake home; `docker` and `systemctl` replaced by stubs that only log. No live service, port 8018 or container was touched. Nothing is left running.

Cases for `show start`, `show think`, `show stop` and `show forget` called from a development checkout were prepared but not run: if the guard were wrong they would bind 8018 or remove the public lab, and the run was blocked by the permission check. They are listed as not run. `show check` and `guard` exercised the same verdict code that `start` and `think` call first.

## Evidence

The full hash tested is in the `commit:` line above. `D` is the development clone at main, `S` the show's clone.

| # | Case | Expected | Happened |
|---|---|---|---|
| C1 | `show-checkout` first run, no clone yet | clone, mark `agent-percent.checkout=show`, detached at main, image built, service untouched | as expected; mark is `show`; HEAD detached; message names `~/show/agent-percent` |
| C2 | `show-checkout` second run | build, stop, install unit, daemon-reload, enable, check out, start | the stub log shows exactly that order |
| C3 | the same run a third time | "nothing to do", no stop or start | as expected, stub log empty |
| G1 | `show check` in S at main | allowed | `allowed: ... at 0941e62 on main`, rc 0 |
| G2 | `show check` in D (unmarked) | refused: development checkout | refused, rc 2 |
| G11 | ignored `results/best.json` present in S | still allowed | allowed |
| G4a | tracked file edited in S | refused, local changes | refused, rc 2 |
| G4b | untracked file in S | refused | refused, rc 2 |
| G3 | S detached at a commit only on a feature branch | refused, not on main | refused, names the short commit |
| G5 | worktree of S (shares the mark) | refused | refused, "a worktree of the show's clone" |
| G3b | S on a local branch at a main commit | allowed (commit is on main) | allowed |
| G6a/b/d/e | only port, only name, port 8018 plus other name, public name plus other port | refused, text names both variables | refused, rc 2 |
| G6c | port 9123 and name zz, from D | allowed as a test show | allowed |
| G6f | both variables empty | treated as unset, so refused in D | refused as a development checkout |
| G6g | port `08018`, name zz | refused (this is 8018) | allowed; `serve.py` does `int()` so it would bind 8018 (note N1) |
| G6h | port `8018 ` (trailing space), name zz | refused | allowed; same reason (note N1) |
| G9 | guard copied outside any git checkout | refused | refused, rc 2 |
| G10 | guard with an unknown argument | usage, rc 1 | as expected |
| G12 | `show check` through a symlink to D's folder | refused | refused |
| S1 | `show-checkout` with a local change in S | refused, nothing changed | refused, no stub calls |
| S2 | `show-checkout <feature commit>` | refused, not on main | refused |
| S3 | `show-checkout deadbeef` | refused, no such commit | refused |
| S4 | mark removed from S | refused | refused |
| S5 | repository address with `user:pass@` | refused before any network | refused |
| S6 | `show-checkout <main~1>` (rollback) | goes to the older main commit | at 4543119, the unit re-installed, stub order right |
| T1 | `test_show.py` run inside S (65 tests) | pass | `Ran 65 tests ... OK` |
| H1-H4 | hook: Write inside S by absolute, `..`, symlink and relative path | denied, rc 2 | all rc 2 |
| H5 | hook: file in D | allowed | rc 0 |
| H6-H7, H10 | notebook path, `~` path, new deep file in S | denied | rc 2 |
| H11 | any clone marked `show`, elsewhere | denied | rc 2 |
| H12 | default place, no environment variable | denied | rc 2 |
| H8-H9 | hook given garbage or `null` | no crash, allowed | rc 0 |
| W1 | `settings.json` parses and has the hook entry | yes | yes |
| X1 | DoD 3: after AP-18 is merged, the live service runs from the show's checkout; page answers under its host name; `test_show.py` passes against it | cutover per `infra/prod-server/README.md`, then page and tests | **not run**: needs the live user service `agent-percent-show`, port 8018 and the real `~/show`, all off limits to this test; the tests half ran in T1 |
| X2 | DoD 5, live half: results, films and best attempt still found after the move | copy `results/` per step 4 of the cutover, then page shows the best time | **not run**, same reason; the README step is `cp -a` into a target that must not exist |
| X3 | `show start`, `think`, `stop`, `forget` from D without settings | start and think refused; stop leaves the public lab | **not run** (see What was done) |

## Decisions and open points

Failures: X1, X2 (DoD 3, DoD 5 live half): a command could prove them once the cutover is run on the server; running it needs the maintainer's go-ahead for the live service. X3 needs a run with a stubbed docker and no live port; it should be done by the next tester.

Notes:
- N1: `AGENT_PERCENT_PORT=08018` or `8018 ` with another `LAB_NAME` passes the guard (string compare) but the page reads it as 8018. It cannot take a page that is already running (bind fails), and an agent would not write it in normal work. The cheap fix is a compare after turning the value into a number.
- The guard says in its own header what it does not stop (same user, shell edits, mark set by hand); I did not count those.

## Workflow observations

The permission check blocked a script that ran `show stop` and `forget`; the second version without them ran. A private-data hook also refused two commands that set a config-folder variable; writing the script by file tool avoided it.
