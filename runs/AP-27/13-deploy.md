---
ticket: AP-27
stage: deploy
role: developer
result: done
commit: 93bb9b086c0df768063f7c3fd6e562b5c9be0245
model: claude-opus-5-5
tokens_out: total 79152
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The live show runs AP-27. The user service `agent-percent-show` runs from the show's own checkout
`~/show/agent-percent`, now at `93bb9b0` on `main` (before: `92fb01f`). `show-checkout 93bb9b0` exited 0, and no
rollback was needed. The page was down for 3 to 5 s: the probe failed from 07:54:09 to 07:54:11, and the films were
kept. `/`, `/lab` and `/cv` answer 200 locally, and before the update `/lab` and `/cv` answered 404. An unknown path
answers 404. With nobody watching for two minutes, no picture file was written. `best.json` is byte for byte the same,
and the best attempt is still shown. The other-project snapshot is unchanged.

## What was done

This deploy followed `infra/prod-server/README.md` ("Bringing the show to a newer `main`") and was run like AP-22's
deploy (`runs/AP-22/25-deploy.md`):

- **No shell state.** Every command used literal values. The target was the literal `93bb9b0`, and the prepared
  rollback target was the literal `92fb01f`.
- **Detached.** The update ran in a script started with `setsid nohup`. That script also ran a page probe once a
  second and wrote an exit-code file, and the agent waited for the file.
- **Nothing private.** Every output that could show the home folder went through a `sed` filter. The public name was
  read only inside the probe, which prints only the time and status codes. No environment file was printed, and
  `systemctl status`, `journalctl` and `show open` were not run.
- **Traps avoided.** The first-clone step was not run, because the clone already exists. `show-checkout`'s rollback
  hint was not used. No model was called, and `show think` was not run. No `docker` command named anything but
  `agent-percent-lab`, and nothing of the other project was touched.
- **Scratch files.** The helper scripts and logs were kept in a scratch folder of this session (W below), outside the
  repository and the home folder. W was removed after this record was committed.

### Pre-flight

`git diff --stat 92fb01f 93bb9b0 -- infra/prod-server services/runner services/web .claude/hooks` touches only
`services/runner/test_show.py` and `services/web/live/` (`serve.py`, `check.py`, `index.html`). The unit file,
`show-checkout` and the lab are unchanged. `92fb01f` is an ancestor of `93bb9b0`.

| check | seen (07:53) |
|---|---|
| `systemctl --user is-active agent-percent-show` | `active` |
| show checkout HEAD, mark, `status --porcelain` | `92fb01f`, `show`, empty |
| `show check` | `allowed: the show's own checkout, at 92fb01f on main` (exit 0) |
| unit `Exec` lines | `%h/show/agent-percent/services/runner/show start` / `stop` |
| free disk | 4.8G (87 % used) |
| lab images | one: `agent-percent-lab:latest` `ac1cd130bcb9`, 912 MB; no dangling image |
| lab container | `agent-percent-lab`, up |
| a running `show-checkout` | none |
| `results/best.json` sha256 | `52b79e4d…4534` |
| `results/films` | present (2 entries): the films are kept, so the start does not wait for a first film |
| probe (local, public) | `07:53:44 200 200` |
| other-project snapshot (AP-42's `other()`) | `3`, `bdd009cc821435db06cbe3c4f5e5dd1b2ddaa0daea11b78681df9affd6a4cae5` |

### Seen to fail, before the update

    curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8018/lab     404
    curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8018/cv      404

### The scripts as they ran

`W/probe.py` is the same as in `runs/AP-22/25-deploy.md`. It prints the time and the local page's code. With
`--public`, it also prints the code of the public name, which it reads from the environment file inside the script.
`W/other.sh` is AP-42's `other()` (`runs/AP-42/01-plan.md`), followed by `other | wc -l; other | sha256sum`.

`W/update.sh` was started at 07:54:00 with `setsid nohup sh W/update.sh > W/update.nohup 2>&1 < /dev/null &`. W is
written here as a name, but the script held the literal path:

    W=<the scratch folder>
    ( while :; do python3 "$W/probe.py"; sleep 1; done ) > "$W/page.log" 2>&1 &
    watcher=$!
    sleep 5
    date +%T > "$W/update.start"
    "$HOME/show/agent-percent/infra/prod-server/show-checkout" 93bb9b0 > "$W/update.log" 2>&1
    code=$?
    date +%T > "$W/update.end"
    sleep 10
    kill "$watcher"
    echo "$code" > "$W/update.exit"

`W/rollback.sh` was prepared but not needed. It was the same script with `92fb01f` as the target and its own log and
exit files. It would have run if any of these happened: the service was not active, the page gave no 200 within five
minutes of the stop, or the best attempt was not shown.

## Evidence

### The update

    W/update.start  07:54:05      W/update.end  07:56:26      W/update.exit  0
    W/update.log:   The show runs from ~/show/agent-percent at 93bb9b0 on main (before: 92fb01f).
    W/update.nohup: empty

The lab's image was rebuilt from cache in about 3 s while the old show still ran. The stop came right after.
`systemctl --user start` returned at 07:56:26. The unit is `Type=oneshot`, so the start returns only when
`show start` ends. The page itself answered again at 07:54:12, and no `update.sh` or probe process was left running.

**Downtime.** The probe log has 118 samples. 115 are `200`, and 3 are `URLError` (no connection).

    07:54:07 200          last answer of the old show
    07:54:09 URLError     first down
    07:54:10 URLError
    07:54:11 URLError     last down
    07:54:12 200          first answer of the new show

The page was down for at least 3 s and at most 5 s. AP-22's deploy took 174 to 177 s, because it had no kept film;
this time the films were kept, so the start served the page at once.

### The service runs from `~/show` at `93bb9b0`; the clone is clean; `show check` allows

    systemctl --user is-active agent-percent-show            active
    systemctl --user cat agent-percent-show | grep ^Exec
        ExecStart=%h/show/agent-percent/services/runner/show start
        ExecStop=%h/show/agent-percent/services/runner/show stop
    git -C ~/show/agent-percent rev-parse HEAD               93bb9b086c0df768063f7c3fd6e562b5c9be0245
    git -C ~/show/agent-percent merge-base --is-ancestor HEAD origin/main     exit 0
    git -C ~/show/agent-percent config --local agent-percent.checkout          show
    git -C ~/show/agent-percent rev-parse --git-dir          .git     (its own clone, not a worktree)
    git -C ~/show/agent-percent status --porcelain           empty (07:56 and 07:59)
    ~/show/agent-percent/services/runner/show check          allowed: the show's own checkout, at 93bb9b0 on main   (exit 0)
    tr '\0' ' ' < /proc/<page.pid>/cmdline                   python3 ~/show/agent-percent/services/runner/../web/live/serve.py
    ls ~/.config/systemd/user | grep agent-percent
        agent-percent-show.service
        agent-percent-show.service.before-20261216-001446    (from AP-42; no new copy, because the unit did not change)
        agent-percent-show.service.before-AP-41
    show status          page: running; agent: not running; lab: running, processor 3 % of one core, engine 0, encoder 0

### Three screens answer 200; other paths 404

    curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8018<path>      (07:56:49)
        /  200     /lab  200     /cv  200     /level  200     /story  200
        /nope  404     /lab/  404     /cv.html  404
    python3 W/probe.py --public        07:56:59 200 200      (local, public name)
    python3 W/probe.py                 07:59:30 200

### The best attempt is shown, and the results are kept

    the last `better` event of /story?after=0      time None, reached [['blue key', 26.46]]
    results/best.json                              time None, reached [['blue key', 26.46]]
    sha256 of results/best.json                    52b79e4d…4534 before; 52b79e4d…4534 at 07:56 and at 07:59
    files under results/films                      1153 at 07:57 and at 07:59

### Nobody watching for two minutes: no picture file is written

This deploy last read the page at 07:56:59. The two snapshots were taken 15 s and 135 s after that, well past the
projector's 5 s `GRACE`:

    07:57:22  live.jpg 07:57:07.28 (78841 bytes); watched 07:57:02.28; no live.new; 1153 files under films/
    07:59:23  the same (diff of the two snapshots: equal)

`watched` did not change in the window, so no viewer came through the public name either.

### Images and disk

    docker images agent-percent-lab     agent-percent-lab:latest  a48deb79564a  912 MB; no dangling image
    docker image inspect ac1cd130bcb9   no such image
    build cache                         1.628 GB, 803.8 MB of it reclaimable
    free disk                           4.8G before, 4.8G after

One lab image is kept: the current one. The previous image was not left behind as an untagged image. Its layers are
in the build cache, and the lab did not change between the two commits, so a rollback would rebuild from cache.
Nothing was pruned.

### The other project

    before (07:53):  3   bdd009cc821435db06cbe3c4f5e5dd1b2ddaa0daea11b78681df9affd6a4cae5
    after (07:59):   3   bdd009cc821435db06cbe3c4f5e5dd1b2ddaa0daea11b78681df9affd6a4cae5     equal

## Decisions and open points

- No rollback was needed. If one is needed later, the way back is
  `~/show/agent-percent/infra/prod-server/show-checkout 92fb01f`, run detached in the same way.
- Not run: the tests of the live show in `~/show`, `services/web/live/check.py`, `show think`, `show open`,
  `systemctl --user status`, `journalctl`, `show forget`, and any deletion or prune. This deploy did not need them,
  and AP-27's test ran its cases.

## Workflow observations

- `show-checkout` ends only when `systemctl --user start` returns. With the `Type=oneshot` unit, that was 2 min 14 s
  after the page was back. A deploy that waits for the exit-code file waits for that long, but the page is not down
  during it. The downtime has to be measured from the probe log, not from `update.start` and `update.end`.
- With films kept, the README's "the page is down only between the stop and the start" held at a few seconds, as
  AP-22's deploy record predicted.
