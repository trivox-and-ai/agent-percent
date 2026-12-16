---
ticket: AP-40
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 38b48b262642e8f6c820b4b75824cd13f26e280c
model: opus
tokens_out: total 120208
started: 2026-12-16
ended: 2026-12-16
---

## Summary

`runs/AP-40/06-plan.md` is approved with seven conditions. All 19 remaining items have a check that can fail, and each
has a broken version named for it. The items moved to AP-24, AP-25 and AP-32 belong there, and none was dropped. The
tester's real `show start` under a real hold cannot work as written, for two reasons. The image it tags is the live
one, built from `main`, and its film writer has no hold check. And with no stored film, the start waits up to 840 s,
longer than the command timeout. Conditions 1 to 5 rewrite that run so it tests the branch's code, ends by itself and
keeps away from the live show and the shared disk.

## What was done

Read `docs/workflow.md`, `.claude/rules/RULES.md`, `.claude/skills/finish/SKILL.md`, the ticket
`board/in-progress/001-AP-40.md`, `03-plan-decision.md`, `04-build.md`, `05-pm.md` and `06-plan.md`. Compared the
Definition of Done before and after the rewording (`git show afd77f0`). Read the moved items in AP-24, AP-25, AP-32 and
AP-23 (`git show b691efb`). To check the plan's claims, read `services/runner/show`, `services/runner/guard`,
`services/runner/lab/Dockerfile`, the hold in `services/runner/lab/film.py`, `infra/monitor/thresholds.toml`,
`Monitor.__init__`, `write_hold`, `allows_build` and `state_folder` in `infra/monitor/monitor.py`, the show's hold tests
in `services/runner/test_show.py`, `docs/monitoring.md` and `runs/AP-22/25-deploy.md`. Ran the monitor's tests once.
Took read-only readings of the server: `df`, `free`, `uptime`, `docker image ls` and `docker ps`.

### The Definition of Done against the plan

| # | Item | A check that can fail | Broken version named | Note |
|---|---|---|---|---|
| 1 | measured by script | yes | yes | |
| 2 | intervals | yes | yes | |
| 3 | own user | yes | yes | |
| 4 | one configuration file | yes | yes | condition 1 of `03` re-shown by `test_a_small_filesystem_has_no_absolute_level` |
| 5 | alarm text, clearing | yes | yes | |
| 6 | hold: no film, no build or pull | yes (stand-ins) | yes | the real run is wrong as written (conditions 1 to 5); "pulled" needs one line (condition 6) |
| 7 | clean-up keeps what it must, no film | yes | yes | stricter than the old text |
| 8 | clean-up recorded | yes | yes | |
| 9 | not enough, or not ours | yes | yes | |
| 10 | page restart once | yes | yes | the live unit is never restarted by a check |
| 11 | session brief | yes | yes | |
| 12 | one request per condition | yes | yes | outbox reading of `03`, ruling 1, stands |
| 13 | nothing private | yes | yes | |
| 14 | ntfy | yes | yes | stand-in only |
| 15 | push retried | yes | yes | |
| 16 | history cap | yes | yes | |
| 17 | log rotation | yes | yes | |
| 18 | units and steps written | yes (static) | yes | install is AP-24's |
| 19 | described | reviewer reads it | n/a | `docs/monitoring.md` says no film is deleted and that the page line waits for AP-25 and AP-32 |

### Did the moved items land where they belong, and was anything dropped?

The old text had 21 items and the new one has 19, so two left and two were reworded. The cost item ("at most 1 % of
one core ... and no model call, measured over an hour on the server") and the timer item ("runs as a timer ... and
survives a restart") moved word for word to AP-24 under "The resource monitor". Both can only be proven on the server
with the monitor installed, and the AP-24 deploy is what brings the monitor into the show's own checkout. The "no
model call" half also stays proven here, by item 1 (`test_no_model_is_called`). The page-line item was split by
screen: AP-25 carries it nearly word for word and AP-32 carries the Agentic Lab half. Both need a page change and a
browser check, which is AP-25's and AP-32's work. The private check of the lines the monitor writes stays here, in
item 13. AP-24 also gains the deploy's hold ("builds and pulls no container image") and the removal of unused images.
That is the pull half of item 6, which nothing in AP-40 can exercise. The clean-up item no longer says the monitor
"may delete films that are not published". It says the monitor deletes no film. The old text allowed film deletion
but did not require it, so the new text keeps every promise and is safer. Nothing that was promised was dropped.

One gap is left open by the move, and it is not a fault of the plan. The disk stays unwatched until AP-24, which is
fourth in line. Today the home filesystem is 87 % used with 4.8 GB free. That is already above the 85 % warning, and
1.6 GB above the 3.2 GB where 92 % critical starts. AP-24's comment says that if the disk reaches critical first, the
install becomes an obvious bug and is ranked first. But nothing watches the disk, so nothing would notice. See
"Decisions and open points".

### Can the tester's real run harm the live show or the shared disk?

The guard and the show script protect the live show. With `LAB_NAME` and `AGENT_PERCENT_PORT` both set to non-public
values, `guard start` allows a test show from any checkout, `guard lab` lets `show stop` remove only the test container,
and the page binds 127.0.0.1 only. With just one of the two set, the guard refuses. `write_hold` writes the marker in
the checkout that `monitor.py` was loaded from (`[show] checkout = ""` means `REPO`), so a hold written from the test
clone never reaches `~/show`. Three things in the plan are wrong, though:

1. **The tagged image is not the code under test.** `git diff base..HEAD -- services/` shows that the film writer's
   hold check (`film.py`, `HOLD = "disk-hold"`) exists only on the branch. The live image `agent-percent-lab`
   (`ac1cd130bcb9`) was built from `main`. Tagged as `agent-percent-lab-t40`, it would render a film under the hold. The
   real run would then either report a false failure or be read as "the lab did not ask for a render".
2. **Without a stored film, the start does not end the way step 3 says.** The test clone's results are empty. With the
   hold on, the branch's lab writes `level.json` but no film, so `show start` keeps waiting (`has_film`) and serves no
   page. After `FIRST_FILM=840` seconds it gives up and stops. The show's own stand-in test passes only because it
   stores a film first (`stored=True`). 840 s is longer than the 600 s command timeout, and the plan does not say to run
   the start detached, which the `finish` skill requires.
3. **The order breaks step 2.** Step 2 needs no image under the test name, and step 3 needs one. The plan does not say
   when the image is made between them.

The disk cost is small if the conditions are followed. The branch image differs from the live one only in its
`COPY *.py` layer. Built with `--network none`, a cache miss fails instead of downloading the roughly 0.9 GB apt
layer. A film goes into the test results on `/tmp`. That is a tmpfs with 1.6 GB free, and what is stored there uses
memory. The test lab is capped at 1 core and 1 GB, and memory available is 2.0 GB now. The other project's load
varies between 2.5 and 14, so the run needs measured preconditions.

### Does any figure rest on an estimate?

Not for the 19 items. The estimate of 0.1 to 0.2 % of one core left with the cost item, and AP-24 measures it. The
real run depends on one time: the lab flying the best and rendering the first film within the 840 s deadline once
the hold is lifted. That time was measured on this server, at 174 to 177 s with the default limits (one core, 1 GB),
when AP-22's deploy started from empty results (`runs/AP-22/25-deploy.md`, lines 17 to 19 and 132 to 133). It holds
only if the test show keeps those default limits, so condition 2 requires them.

## Conditions (each checkable in the test or review record)

1. **The test image is built from the branch, without network.** Step 3 does not use `docker tag agent-percent-lab
   agent-percent-lab-t40`. With no hold in place, from the test clone, the tester runs `nice -n 10 docker build
   --network none --quiet --tag agent-percent-lab-t40 services/runner/lab`. Free space on the home filesystem is
   recorded before and after. If the build fails, for example because the cache misses and apt has no network, the
   real run stops there. The record says so, and items 6 and 7 rest on the stand-in tests. The record shows the image
   holds the hold check: `docker run --rm --network none agent-percent-lab-t40 grep -c disk-hold /lab/film.py` gives
   1 or more.
2. **Step 3 runs detached and states the right outcome.** The order is hold, step 2, lift, build (condition 1), hold,
   step 3. For step 3, `show start` runs detached with its exit code written to a file in the tester's scratch, and
   with `LAB_CPUS` and `LAB_MEMORY` unset, so the measured 174 s first film holds. While held, for at least 3 minutes,
   the record shows four things: the test container runs; its image id equals the one built in condition 1, so nothing
   was built; `level.json` exists; and no `films/*/complete` exists. Then the tester lifts the hold with
   `write_hold({})`, and `allows-build` answers 0. Within the start's deadline, a `films/*/complete` appears, the test
   port answers 200, and the exit-code file says 0 with "The show is on". The record notes the time from the lift to
   the complete film. If the deadline passes, the result is a fail, with the start's last line as the reason.
3. **Step 2 runs under a name that has no image.** Before step 2, `docker image inspect agent-percent-lab-t40` fails.
   `show start` exits 2 with "no image to start from". No container `agent-percent-lab-t40` exists. The count from
   `docker image ls -q` is unchanged.
4. **Measured preconditions, and the live show seen untouched.** Right before the run, the record gives four
   readings: home free at least 4.0 GB, `/tmp` free at least 1.0 GB, memory available at least 1.5 GB, and load15
   below 8. If any one is missed, the run is put off, which is not a fail. Before and after the run, the record shows
   four checks: `http://127.0.0.1:8018/` answers 200; `systemctl --user is-active agent-percent-show` says active;
   `docker inspect --format '{{.State.StartedAt}} {{.Image}}' agent-percent-lab` is unchanged; and `~/.local/state/agent-percent-monitor`
   is absent both times. Every `show`, `monitor.py` and `write_hold` call carries its settings inline, as literals:
   `LAB_NAME=agent-percent-lab-t40`, `AGENT_PERCENT_PORT=` a free port other than 8018, and
   `AGENT_PERCENT_MONITOR_STATE=` an existing empty folder in the tester's scratch. No variable is carried between
   commands. The run never uses `monitor.py run`, never prunes, never runs `docker rm` or `rmi` on any name other than
   `agent-percent-lab-t40`, and never opens or writes `~/show`.
5. **Clean, and the disk returns to its start.** At the end, the tester runs `show stop` with the settings of
   condition 4, then `docker rmi agent-percent-lab-t40`, and removes the test results and the scratch state folder.
   `docker image ls` shows `agent-percent-lab` with its earlier id. Home free space is within 100 MB of the reading in
   condition 4, and `/tmp` is back within 100 MB as well. Each figure is in the record.
6. **"Pulled" in item 6 is answered in a line.** The review or test record states that no code of AP-40 pulls. `grep
   -n "docker pull\|--pull" services/runner/show infra/monitor/monitor.py` finds nothing. Under hold without an image,
   the show refuses before `docker run`, which would otherwise pull by itself
   (`test_under_hold_without_an_image_..._leaves_nothing` asserts no `run`). The deploy's pull is AP-24's item.
7. **The conditions of `03-plan-decision.md` still bind, except where the new text makes one moot.** Conditions 1, 3,
   5, 6, 7, 8 and 9, and condition 4 without its film step, are shown again by the tests that `04-build.md` names for
   them. Condition 2 (the published list fails closed) and the film step of condition 4 are moot, because the monitor
   deletes no film. `test_no_film_is_ever_deleted_by_the_monitor` and the mutation "the monitor deletes films" replace
   them. Review and test repeat `test_monitor.py`, `test_show.py` and `seen_to_fail.py` on the commit they judge and
   report the mutation count: 0 not caught.

## Evidence

```
$ git rev-parse HEAD
38b48b262642e8f6c820b4b75824cd13f26e280c
$ git diff base..HEAD --stat -- services/
 services/runner/lab/film.py  | 10 +++++-      <- the hold check exists only on the branch
 services/runner/show         | 13 +++++++-
 services/runner/test_show.py | 72 +++++++++++++++++++++++++++++++++++++++++---
$ docker image ls ; docker ps --format '{{.Names}} {{.Image}}'
agent-percent-lab:latest  ac1cd130bcb9  912MB      (the live image, built from main)
agent-percent-lab agent-percent-lab
$ df -h ~ /tmp ; free -m ; uptime                  (2026-12-16 07:23 UTC)
/dev/sda1  38G  31G  4.8G  87% /
tmpfs     1.9G 338M  1.6G  18% /tmp
Mem: total 3814  available 2002
load average: 2.51, 2.52, 4.38
$ AGENT_PERCENT_MONITOR_STATE=<scratch> nice -n 19 python3 infra/monitor/test_monitor.py
Ran 45 tests in 3.902s
OK
```

- `services/runner/show`, `start`: the hold branch skips `docker build` when an image exists. After `docker run` it
  waits for `has_film` until `FIRST_FILM=840`, then calls `give_up`, which stops the test show.
- `services/runner/test_show.py`: `test_under_hold_the_show_starts_from_the_image_it_has_and_builds_none` uses
  `stored=True`, a film already kept, which the real test results do not have.
- `services/runner/guard`: the test-show rules (`test_show`, `strict_forms`). `serve.py` binds `127.0.0.1`.
- `infra/monitor/monitor.py`: `Monitor.__init__` sets `checkout` to `REPO` when `[show] checkout` is empty.
  `write_hold` and `allows_build` use the state folder and `REPO/services/runner/results/disk-hold`.
- `runs/AP-22/25-deploy.md`: the first film from empty results took 174 to 177 s on this server, with the default
  limits.
- `services/runner/lab/Dockerfile`: the apt layer comes before `COPY *.py`, so a cached branch build adds one small
  layer.

## Decisions and open points

- **Options for the real run:** drop it and rely on the stand-ins (refused: the coordinator asked for it, and it is
  the only check of the real daemon and the real lab under a hold). Keep it as written (refused: it would test
  `main`'s film writer and fail by timeout). Rewrite it as in conditions 1 to 5 (chosen).
- **For the pm, not a condition:** until AP-24 installs the monitor, nothing watches a disk already above its warning
  level. A `df` of the home filesystem recorded at each ticket's close, with AP-24 ranked first once free space falls
  under 4 GB, would make the trigger in AP-24's comment observable. Ranking is the pm's call.
- Nothing loosens a rule or needs the maintainer (RULES §4). Nothing goes to `admin/requests/`.

## Workflow observations

- The plan's real run was written against the stand-in test, which keeps a stored film, not against what a fresh test
  show holds. A plan that runs a real service should name the state the service starts from, and which image or
  commit it runs, before it names the outcome.
- A rewritten plan by the pm, approved by a separate decider, worked without a new build round. No code changes.
- Token counts are not available to this agent.
