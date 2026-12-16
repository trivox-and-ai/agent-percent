---
ticket: AP-40
stage: deploy
role: developer
result: done
commit: 12aa3999be49d013c9d7b91845f77df0e09f74c6
model: sonnet
tokens_out: total 62184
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
