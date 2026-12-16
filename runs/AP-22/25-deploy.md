---
ticket: AP-22
stage: deploy
role: developer
result: done
commit: 92fb01fb4b8c66eb96fffe84162289c95c43ad5b
model: claude-opus-5-5
tokens_out: total 103023
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The live show runs AP-22: the user service `agent-percent-show` runs from the show's own checkout
`~/show/agent-percent`, now at `92fb01f` on `main` (before: `fdc9bbd`). `show-checkout 92fb01f` exited 0 and no
rollback was needed. The page was down for about 3 minutes (174 to 177 s, 07:06:46 to 07:09:40). That is the expected
cost of this one start: the kept results held no stored film yet, so `show start` served the page only once the first
film of the best was complete. The lab's new image has no Xvfb. With nobody watching for two minutes, no picture file
was written. `best.json` is byte for byte the same. The other-project snapshot is unchanged.

## What was done

Followed `infra/prod-server/README.md` ("Bringing the show to a newer `main`"), run the way AP-42's deploy ran it
(`runs/AP-42/04-deploy.md`). Conditions 1, 2 and 4 of `runs/AP-42/03-plan-decision.md` applied:

1. **No shell state.** Every command used literal values. The target was the literal `92fb01f`. The rollback target
   was the literal `fdc9bbd`, the commit the show ran before.
2. **Detached.** The update ran in a script launched with `setsid nohup`. A page probe ran in the same script, and the
   script wrote an exit-code file. The agent waited for that file.
4. **Nothing private.** Every output that could hold the home folder went through a `sed` filter. The public name was
   read only inside the probe, which prints status codes only. No environment file was printed. `systemctl status`,
   `journalctl` and `show open` were not run.

The traps of AP-42's README faults were avoided. The first-clone step was not run (F4), because the clone exists.
`show-checkout`'s rollback hint was not used (F5). Neither the journal nor `systemctl status` was printed (F6). No model
was called and `show think` was not run. Nothing of the other project was touched: no `docker` command named anything
but `agent-percent-lab`. Helper scripts and logs were kept in a scratch folder of this session outside the repository
and the home folder (W below). W was removed after this record was committed.

### Pre-flight

`git diff --stat fdc9bbd 92fb01f -- infra/prod-server services/runner services/web .claude/hooks` touches only
`services/runner` (the lab's `Dockerfile`, `film.py`, `lab.py`, `capture.cfg`, `show`, `measure`, `test_show.py`, the
README) and `services/web/live` (`serve.py`, `index.html`). The unit file and `show-checkout` are unchanged, so the
unit was not reinstalled. `fdc9bbd` is an ancestor of `92fb01f`.

| check | seen |
|---|---|
| `systemctl --user is-active agent-percent-show` | `active` |
| show checkout HEAD, mark, `status --porcelain` | `fdc9bbd`, `show`, empty |
| `show check` | `allowed: the show's own checkout, at fdc9bbd on main` |
| unit `Exec` lines | `%h/show/agent-percent/services/runner/show start` / `stop` |
| free disk in the home folder | 4.7G (87 % used) |
| lab images | one: `agent-percent-lab:latest` `68b9e0e48181`, 921 MB |
| lab containers | one: `agent-percent-lab` |
| `pgrep -f '[s]how-checkout'` | none |
| `results/best.json` sha256 | `52b79e4d…4534` |
| `results/films` | does not exist: no film stored, so the start waits for the first film |
| probe (local, public) | `07:05:51 200 200` |
| other-project snapshot (AP-42's `other()`) | `3`, `bdd009cc821435db06cbe3c4f5e5dd1b2ddaa0daea11b78681df9affd6a4cae5` |

### Seen to fail, before the update

    docker run --rm --network none agent-percent-lab sh -c 'command -v Xvfb'     /usr/bin/Xvfb, exit 0
    stat of results/live.jpg, 20 s apart, no results/watched file                07:05:58 -> 07:06:18 (written at rest)

### The scripts as they ran

`W/probe.py` prints the time and the local page's code. With `--public` it also prints the public name's code, read
from the environment file inside the script:

    import pathlib, sys, time, urllib.error, urllib.request
    def code(url):
        try:
            return urllib.request.urlopen(url, timeout=2).status
        except urllib.error.HTTPError as error:
            return error.code
        except Exception as error:
            return type(error).__name__
    host = ""
    if "--public" in sys.argv:
        for line in (pathlib.Path.home() / "show.env").read_text().splitlines():
            key, _, value = line.partition("=")
            if key.strip() == "AGENT_PERCENT_HOST":
                host = next((name for name in value.strip().strip("\"'").split(",") if name), "")
        print(time.strftime("%H:%M:%S"), code("http://127.0.0.1:8018/"), code(f"https://{host}/") if host else "no-name", flush=True)
    else:
        print(time.strftime("%H:%M:%S"), code("http://127.0.0.1:8018/"), flush=True)

`W/update.sh` was launched at 07:06:26 with `setsid nohup sh W/update.sh > W/update.nohup 2>&1 < /dev/null &`. W is
written here as a name; the script held the literal path:

    W=<the scratch folder>
    ( while :; do python3 "$W/probe.py"; sleep 1; done ) > "$W/page.log" 2>&1 &
    watcher=$!
    sleep 5
    date +%T > "$W/update.start"
    "$HOME/show/agent-percent/infra/prod-server/show-checkout" 92fb01f > "$W/update.log" 2>&1
    code=$?
    date +%T > "$W/update.end"
    sleep 10
    kill "$watcher"
    echo "$code" > "$W/update.exit"

`W/other.sh` is AP-42's `other()` function, followed by `other | wc -l; other | sha256sum`.

The rollback was prepared but not needed. It would have been
`~/show/agent-percent/infra/prod-server/show-checkout fdc9bbd`, run detached the same way. Its triggers were: the
service not active; no 200 within five minutes of the stop; or the best attempt not shown.

## Evidence

### The update

    W/update.start  07:06:31      W/update.end  07:09:41      W/update.exit  0
    W/update.log:   The show runs from ~/show/agent-percent at 92fb01f on main (before: fdc9bbd).
    W/update.nohup: empty

The new image was built while the old show still ran, between 07:06:31 and the stop at about 07:06:46. The build
reused cached layers.

**Downtime.** The probe log has 155 samples: 19 are `200` and 136 are `URLError` (no connection).

    07:06:45 200          last answer of the old show
    07:06:46 URLError     first down
    ...
    07:09:40 URLError     last down
    07:09:42 200          first answer of the new show

The page was down at least 174 s and at most 177 s. The stop came at about 07:06:46. The page answered again at
07:09:42, within the five-minute window (it ended at 07:11:46), so no rollback was triggered. The gap is the start
waiting for the first film: lab start, the best flown once by `agent.py --ideas 0`, and the film rendered and marked
complete. AP-22's build and test measured 30 to 155 s for that step on this server. A later start that finds the kept
film serves the page at once. After the update, no `update.sh` or probe process was left running.

### The service runs from `~/show` at `92fb01f`; the clone is clean; `show check` allows

    systemctl --user is-active agent-percent-show            active
    systemctl --user cat agent-percent-show | grep ^Exec
        ExecStart=%h/show/agent-percent/services/runner/show start
        ExecStop=%h/show/agent-percent/services/runner/show stop
    git -C ~/show/agent-percent rev-parse --short HEAD        92fb01f
    git -C ~/show/agent-percent merge-base --is-ancestor HEAD origin/main     exit 0
    git -C ~/show/agent-percent config --local agent-percent.checkout          show
    git -C ~/show/agent-percent rev-parse --git-dir           .git     (its own clone, not a worktree)
    git -C ~/show/agent-percent status --porcelain            empty
    ~/show/agent-percent/services/runner/show check           allowed: the show's own checkout, at 92fb01f on main   (exit 0)
    tr '\0' ' ' < /proc/<page.pid>/cmdline                    python3 ~/show/agent-percent/services/runner/../web/live/serve.py
    ls ~/.config/systemd/user | grep agent-percent
        agent-percent-show.service
        agent-percent-show.service.before-20261216-001446    (from AP-42; no new copy, because the unit did not change)
        agent-percent-show.service.before-AP-41

### The page answers 200

    python3 W/probe.py --public       07:09:59 200 200
    python3 W/probe.py --public       07:13:03 200 200      (local, public name)

### The best attempt is shown, and the results are kept

    the last `better` event of /story?after=0      time None, reached [['blue key', 26.46]]
    results/best.json                              time None, reached [['blue key', 26.46]]
    sha256 of results/best.json                    52b79e4d…4534 before; 52b79e4d…4534 at 07:09 and at 07:13
    git -C ~/show/agent-percent status --porcelain still empty at 07:13

### The lab's image has no Xvfb

    docker run --rm --network none agent-percent-lab sh -c 'command -v Xvfb'     (no output), exit 127
                                                                                   (exit 0 before the update)
    docker images: agent-percent-lab:latest  ac1cd130bcb9  912 MB
    docker ps:     agent-percent-lab  Up

One lab image is kept: the current one. The previous one (`68b9e0e48181`) was not left behind as an untagged image.
Its layers are in the build cache (1.6 GB, 0.8 GB of it reclaimable), so a rollback to `fdc9bbd` would rebuild from
that cache. Nothing was pruned. Free disk afterwards: 4.6G.

### Nobody watching for two minutes: no picture file is written

The last request that counted as watching was this deploy's own `/story` read at 07:10:07. The projector rests 5 s
(`GRACE`) after the last sign of a viewer. Then, with no request to the page:

    07:10:55  live.jpg 07:10:12.98 (53979 bytes); watched 07:10:07.97; no live.new; 1153 files under films/
    07:12:55  the same, byte for byte (cmp of the two snapshots: equal)
    show status: page: running, agent: not running, lab: running, processor 1 % of one core, engine 0, encoder 0

`watched` did not change in the window, so no viewer came through the public name. Before the update the old show
rewrote `live.jpg` every few seconds with nobody watching (seen to fail, above).

### The other project

    before (pre-flight): 3   bdd009cc821435db06cbe3c4f5e5dd1b2ddaa0daea11b78681df9affd6a4cae5
    after (07:13):       3   bdd009cc821435db06cbe3c4f5e5dd1b2ddaa0daea11b78681df9affd6a4cae5     equal

## Decisions and open points

- **The downtime of about 3 minutes was accepted, not avoided.** The kept results came from `fdc9bbd`, which keeps no
  films, so this first start of AP-22 had to make the first film before serving the page, as AP-22's README says. It
  is well below the five-minute rollback bound. A later update that keeps the films should have a gap of a few seconds.
  A future deploy step (AP-24) could make the first film before the stop, in the same way the image is built before
  the stop.
- Not run: the tests of the live show in `~/show` (not asked of this deploy; AP-22's test ran them on this server),
  `show think`, `show open`, `systemctl --user status`, `journalctl`, `show forget`, and any deletion or prune.
- A rollback was not needed. If one is needed later, the way back is
  `~/show/agent-percent/infra/prod-server/show-checkout fdc9bbd`, run detached. The films kept by AP-22 stay in the
  results, and the old show ignores them.

## Workflow observations

- The README's "the page is down only between the stop and the start" holds, but since AP-22 that window includes the
  first film when none is kept. The README of `infra/prod-server` does not say so. AP-43, which collects the README's
  faults, is the place to add it. AP-43 is filed on the AP-42 branch (`board/backlog/033-AP-43.md` there); it is not
  on `main` yet, where `board/README.md` still names AP-43 as the next free key.
- A `/story` read by the deploy counts as a viewer for the projector. A proof of rest must start more than `GRACE`
  after the deploy's last read of the page.
