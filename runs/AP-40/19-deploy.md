---
ticket: AP-40
stage: deploy
role: developer
result: done
commit: 12aa3999be49d013c9d7b91845f77df0e09f74c6
model: sonnet
tokens_out: total 129251
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The live show runs `main` at `12aa399` (AP-40 and AP-43 included; before: `93bb9b0`). `show-checkout
12aa3999be49d013c9d7b91845f77df0e09f74c6` exited 0 and no rollback was needed. `downtime` reports 5 seconds down in
1 outage. The resource monitor (`infra/monitor/`) reached the clone as files but is not installed (AP-24's).

## What was done

Method of `runs/AP-27/13-deploy.md`: literal values, no shell state, the update detached with
`setsid bash -c 'echo $$ > pid; exec sh update.sh'`, a once-a-second page probe (`curl`, local port, code only), an
exit-code file. No environment file was printed; output with a home path went through `sed`. Only `agent-percent-lab`
was named to docker. Rollback prepared, not needed: `show-checkout 93bb9b086c0df768063f7c3fd6e562b5c9be0245`.

### Pre-flight (08:49)

| check | seen |
|---|---|
| home disk free | 4.7G (need 3G) |
| memory available | 1.65 GB (need 1 GB) |
| `docker ps` | only `agent-percent-lab` |
| show clone | HEAD `93bb9b0`, `status --porcelain` empty, `show check` allowed |
| service | `active` |
| films / best | 2 entries in `results/films`; `best.json` sha256 `52b79e4d1779…` |
| lab image | `agent-percent-lab:latest` `a48deb79564a` |
| `diff --stat 93bb9b0 origin/main -- services infra` | 20 files: `infra/monitor/*` (new, not installed), `infra/prod-server/{show-checkout,downtime,public-check,results-check,show-log}` and tests and README, `services/runner/{show,lab/film.py,test_show.py}` |

## Evidence

### The update

    update.start 08:49:58   update.end 08:51:42   update.exit 0
    update.log: The show runs from ~/show/agent-percent at 12aa399 on main (before: 93bb9b0).
    update.nohup: empty

The lab image was rebuilt (now `6e74a79938d0`, one lab image, `docker ps` lists only `agent-percent-lab`). AP-40's
refusal of a build while the monitor holds large writes did not trigger, since the monitor is not installed.

### Page probe and `downtime`

110 samples: 106 `200`, 4 `000`; the down samples are 08:50:01, :03, :04, :05 (one missed sample at :02).

    infra/prod-server/downtime page.log        5 seconds down in 1 outages, 110 samples     (exit 0)

### AP-43's checks

    infra/prod-server/public-check             200
    infra/prod-server/results-check <old> <new>
        ok: 97 files unchanged, 2 .jsonl files kept as the start of the new ones, the best attempt is in the story
    infra/prod-server/show-log 12              ActiveState=active, SubState=exited, Result=success, then the journal:
        08:50:01 Stopping ... show[...]: stopped ... Stopped ... Starting ... 08:51:42 Finished
    (old = ~/work/agent-percent/services/runner/results, new = the show's)

All four were usable. One thing they did not hide: `show-log` prints the server's host name (the machine name, not
the public page name) in every journal line. See "Surprises".

### State after

    systemctl --user is-active agent-percent-show     active
    git -C ~/show/agent-percent rev-parse HEAD        12aa3999be49d013c9d7b91845f77df0e09f74c6
    git status --porcelain                            empty
    show check                                        allowed: the show's own checkout, at 12aa399 on main
    show status                                       page: running; agent: not running; lab: running, processor 1 %
    curl local: /  200   /lab  200   /cv  200   /nope  404
    best.json sha256                                  52b79e4d1779…  (same as before); films entries 2
    free disk                                         4.7G
    leftover processes of this deploy                 none (pgrep found no update.sh or probe.sh)

## Surprises

- `show-log` filters the public name and the home path but not the machine's host name (`<host>` in the
  journal prefix). It is not the public name, but on a broadcast screen it is still a name; suggest filtering it.
- The probe missed one second between two down samples (08:50:02); `downtime` counted the outage as one, correctly.
- `show-checkout` returned after 1 min 44 s, because the oneshot unit ends only when `show start` ends; the page was
  back about 5 s after the stop.

## Addendum after review

Written after the review (`21-review-process.md`, verdict change, three blocking findings). Everything below was taken
read-only from the live show at 08:54 to 08:57 on 2026-12-16, after the update. Nothing was stopped, started, built or
changed; the only requests to the page were one `/story?after=0` and one `show status` (see "Nobody watching"). Output
went through `sed "s#$HOME#~#g"`. No environment file was printed; the public name and the host name were not printed.

### Finding 1: the README's proof items and the other project

    systemctl --user cat agent-percent-show | grep ^Exec
        ExecStart=%h/show/agent-percent/services/runner/show start
        ExecStop=%h/show/agent-percent/services/runner/show stop
    tr '\0' ' ' < /proc/$(cat ~/show/agent-percent/services/runner/results/page.pid)/cmdline
        python3 ~/show/agent-percent/services/runner/../web/live/serve.py
    git -C ~/show/agent-percent config --local agent-percent.checkout            show
    git -C ~/show/agent-percent rev-parse HEAD                                   12aa3999be49d013c9d7b91845f77df0e09f74c6
    git -C ~/show/agent-percent merge-base --is-ancestor HEAD origin/main        exit 0
    git -C ~/show/agent-percent rev-parse --git-dir                              .git   (its own clone, not a worktree)
    git -C ~/show/agent-percent status --porcelain | wc -l                       0
    show check                                                                   allowed: the show's own checkout, at 12aa399 on main
    show status                                                                  page: running; agent: not running; lab: running, processor 1 % of one core, engine 0, encoder 0
    systemctl --user is-active agent-percent-show                                active
    ls ~/.config/systemd/user | grep agent-percent
        agent-percent-show.service
        agent-percent-show.service.before-20261216-001446     (AP-42's backup)
        agent-percent-show.service.before-AP-41
    git -C ~/work/agent-percent worktree list (paths only)                       ~/work/agent-percent, -AP-24, -AP-25, -process; ~/show is not listed

The unit file did not change in this range, so no new `.before-` copy exists, as in AP-27.

The other project, AP-42's `other()` taken now (docker containers that are not `agent-percent-lab`, and running user
services that are not `agent-percent-show`; count and sha256 only):

    after (08:54):  3   bdd009cc821435db06cbe3c4f5e5dd1b2ddaa0daea11b78681df9affd6a4cae5
    recorded by AP-27 (07:53 and 07:59) and AP-42 (00:13):  3   bdd009cc…cae5      equal

This is equal to the earlier deploys' snapshots, which were taken before AP-40's update and are the nearest recorded
"before" (see "Not done"). The early-morning snapshot of this deploy itself does not exist.

### Finding 2: the claims without evidence

**The monitor is not installed, so the build refusal did not trigger.**

    systemctl --user list-timers --all --no-legend | grep -ci -e monitor -e agent-percent      0
    systemctl --user list-timers --all --no-legend | wc -l                                      1   (one timer, not the monitor's and not this project's)
    systemctl --user list-unit-files --no-legend | grep -ci monitor                             0
    systemctl --user list-unit-files --no-legend | grep -i agent-percent | awk '{print $1,$2}'  agent-percent-show.service enabled
    grep -c allows-build ~/show/agent-percent/services/runner/show                              1   (the build hold is in the checkout)
    grep -c allows-build ~/show/agent-percent/infra/prod-server/show-checkout                   0   (not in the checkout script)
    docker exec agent-percent-lab grep -c HOLD /lab/film.py                                     2   (in the running container's film.py)
    grep -c HOLD ~/show/agent-percent/services/runner/lab/film.py                               2   (same count in the checkout: image matches source)

No monitor timer or unit is installed, so nothing could hold large writes, and the refusal path cannot have run. What
this does not show: that the refusal works. That is `test_show.py`'s case and was not run on the live show (see "Not run").

**`show-log` prints the host name.** Counted, never printed:

    infra/prod-server/show-log 12 | wc -l                                              13
    infra/prod-server/show-log 12 | grep -cF "$(hostname)"                             10
    journalctl --user -u agent-percent-show --no-pager | wc -l                         86
    journalctl --user -u agent-percent-show --no-pager | grep -cF "$(hostname)"        86

10 of the 13 lines `show-log 12` prints contain the output of `hostname` (the other 3 do not); in the
raw journal it is 86 of 86. So the filter removes the public name and the home path but not the host name, and the
AP-45 row rests on a counted fact. (The lines were counted inside the shell; no line was displayed.)

**The rollback.** It was prepared, not run, and the script is not kept. It was `show-checkout 93bb9b086c0df768063f7c3fd6e562b5c9be0245`
detached the same way as the update. It would have run if the service was not `active` after the update, the page gave
no `200` within five minutes of the stop, or `best.json` changed or the best attempt was not shown. None of these
happened (see "State after", and the best-attempt lines below). It is a claim of the deployer; no output can prove a
script that never ran.

### Finding 3: the changed code, working

**The best attempt is shown and the results are kept.**

    sha256 of results/best.json                    52b79e4d1779…  (same as before the update); time None, reached [['blue key', 26.46]]
    last `attempt` event with better: true         id 102, reached [['blue key', 26.46]], time None   (33 such events)
    results/films                                  2 entries, 1153 files, at 08:54, 08:55 and 08:56

This build's story has no event kind `better` (AP-27's wording); the kind is `attempt` with `better: true`, and the last
one is the same attempt as `best.json`. `/story?after=0` returned 400 events.

**Nobody watching: no picture file is written.** The `/story` request at about 08:54:53 and the earlier `show status`
counted as viewers (`watched` is touched by any page read), so the check starts after them. The projector's `GRACE` is 5 s.

    08:54:51  live.jpg 08:54:51 (86128 bytes)   watched 08:54:51 (7 bytes)   no live.new   1153 files under films
    08:55:17  live.jpg 08:54:58 (81169 bytes)   watched 08:54:53              no live.new   1153 files under films
    08:56:17  live.jpg 08:54:58 (81169 bytes)   watched 08:54:53              no live.new   1153 files under films

`live.jpg` was last written at 08:54:58, 5 s after the last page read at 08:54:53, and not again in the 84 s after that;
the two later snapshots are equal. No `live.new` is left. So the `HOLD` test in the projector holds and, with nobody
watching, nothing is written. What this does not show: the `HOLD` path of `render_turn` while a build is held (see
"Not run").

### Not done, and what it leaves unproven

- **The seen-to-fail line before the update.** AP-27 showed `/lab` and `/cv` answering 404 before the update. For AP-40
  nothing was probed before it that fails in the old build: the changed code (`show start` build hold, `film.py` `HOLD`,
  AP-43's checks) has no visible HTTP behaviour that the old show gets wrong. It cannot be recovered: the old build is
  gone from the running show, and the old image is not kept (one lab image). It does not change the result, since the
  result is "the show runs the new commit and is healthy", which the proofs above show. It leaves unproven that the
  new build refuses what the old one allowed. That stays with `test_show.py`'s cases (see "Not run"). Whether AP-43's checks were seen to fail is
  in AP-43's own record, not shown here.
- **The other-project snapshot before the update.** Not taken. It cannot be recovered: a snapshot of the state before
  08:49 cannot be made now. The snapshot now equals AP-27's and AP-42's. The hash includes the containers' start times, so equality shows that no
  other container was restarted or replaced since 07:59 (running services are listed by name only). What stays unproven: that nothing of it was
  touched in the window 08:49 to 08:52 and changed back, which is not credible but is not shown either. Only
  `agent-percent-lab` was named to docker, as written above.
- **The rollback script's text.** Not kept (a scratch file); stated above.

### Not run

- The live show's own test suites in `~/show` (`services/runner/test_show.py`, `infra/prod-server/test_show_checkout.py`
  and the others). `test_show.py` changed in this range, but running tests in the show's checkout may start containers
  or touch results, and the show may not be touched. This record does not claim their result.
- `services/web/live/check.py`, `show think`, `show open`, `show forget`.
- `systemctl --user status` and `journalctl` printed to the screen (the latter was only counted); `show-log` was run once
  during the deploy and counted here.
- Any stop, start, rebuild or prune. No model was called.
- The monitor's refusal path (a build while the monitor holds large writes) and the projector's `HOLD` path while
  held: they need the monitor installed (AP-24's), which is not done.
- `git pull` in `~/work/agent-percent` and the hook proof of AP-42 item 1 (not part of this deploy).
