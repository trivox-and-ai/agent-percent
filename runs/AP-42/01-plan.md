---
ticket: AP-42
stage: plan
role: developer
result: done
commit:
model: claude-opus-5-5
tokens_out: not reported to the session
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The cutover of `infra/prod-server/README.md`, run once on the server by the deploy stage: clone `~/show/agent-percent`
from `main` while the old show runs, then `show-checkout --move-from ~/work/agent-percent` stops the show, ends what is
left of it, copies the results and starts the show from its own checkout. Expected downtime 5 to 20 seconds, measured
from a once-a-second log of the local page and the public name. Rollback to `31feace` from the show's own checkout.
No code is written; nine points of the README are corrected here for the run (below), not in the README.

## What was done

Read `CLAUDE.md`, `.claude/rules/RULES.md`, `docs/workflow.md`, the ticket, `board/done/010-AP-41.md`,
`runs/AP-41/04-build.md` (rounds 1 to 3), `runs/AP-41/14-test.md`, `infra/prod-server/README.md`,
`infra/prod-server/show-checkout`, `infra/prod-server/agent-percent-show.service`, `services/runner/show`,
`services/runner/agent/agent.py`, `services/web/live/serve.py` and `index.html`, `.claude/hooks/show_checkout.py`.
Looked at the server read-only (no service, file or container was changed): the facts are under Evidence.

The plan below is what the deploy stage runs. It follows the README's steps 0 to 3, its proofs and its rollback, with
the corrections listed at the end. Paths are written from `~` here and in the deploy record: every command output that
holds the home folder is passed through `sed "s#$HOME#~#g"` before it is recorded.

### What must not happen

- **No environment file printed.** `~/show.env` is never `cat`, `grep`, `head`, `less`ed or passed to `systemctl show`.
  Only the probe script below opens it, reads `AGENT_PERCENT_HOST` and prints a status code.
- **The public name is written nowhere and shown nowhere:** not in a command line, a record, a commit, a log that is
  printed, or the screen. Three things print it and are not run unfiltered: `show open`; `systemctl --user status
  agent-percent-show` and `journalctl --user -u agent-percent-show` (the journal holds `show start`'s line
  "The show is on: https://..."); `show start` run by hand (the cutover never does that; systemd runs it). Use
  `systemctl --user is-active agent-percent-show` and, for a failure, `journalctl --user -u agent-percent-show -n 40
  --no-pager | grep -v 'The show is on'`.
- **The other project is untouched.** No `docker` command names anything but `agent-percent-lab`; nothing is killed
  except the pids in the show's own pid files, checked against their program (that is what `show-checkout` does); the
  tests run under `nice`; no file outside `~/show`, `~/.config/systemd/user/agent-percent-show.service*` and a temporary
  folder is written. Proven by the snapshot in step 0 and its repeat after the proofs.
- **The development checkout is not pulled before step 3 succeeds,** and the old unit is never started again (its
  start is refused once that checkout holds the guard). Nothing runs the show from `~/work/agent-percent`.
- **`show-checkout` without `--move-from` is never run before step 3 has succeeded** (finding F4): once the clone
  exists, that is the deploy path, which would start the show from `~/show` without its results.
- **Nothing is deleted:** not the old results, not `show forget`, not a film, not a unit (the old units are kept beside
  the new one).
- No model is called: `show think 0` flies the best attempt and thinks nothing (`agent.py`: `--ideas 0` "only shows
  the best"); no `show think` with a number above 0 is run.

### Before anything: is the state the one this plan was made for

Each must hold, else stop and record why (no step has changed anything yet):

    U=~/.config/systemd/user
    W=$(mktemp -d)                                   # outside the repository; nothing in it is committed
    git -C ~/work/agent-percent fetch --quiet origin main
    git -C ~/work/agent-percent rev-parse --short origin/main     # dea1a12, or a later main: see below
    git -C ~/work/agent-percent rev-parse --short HEAD            # 31feace (the development checkout, not pulled)
    git -C ~/work/agent-percent status --porcelain                # empty
    systemctl --user is-active agent-percent-show                 # active
    ~/work/agent-percent/services/runner/show status              # page: running, lab: running
    ls ~/work/agent-percent/services/runner/results/best.json     # exists
    df -h ~ | tail -1                                             # at least 1 GB free (5.1 GB at planning)
    pgrep -f show-checkout || echo none                           # none

If `origin/main` is later than `dea1a12`, read `git diff --stat dea1a12 origin/main -- infra/prod-server
services/runner services/web .claude/hooks`; if any of these changed, stop and plan again, else go on with the newer
`main` (the ticket asks for a commit of `main`, not for `dea1a12`).

The probe, written once into `$W` together with `results.py` (item 3, below); the probe prints the time, the local page's code and the public name's code, never the
name, and an error prints only its class:

    cat > "$W/probe.py" <<'EOF'
    import pathlib, time, urllib.error, urllib.request
    def code(url):
        try:
            return urllib.request.urlopen(url, timeout=2).status
        except urllib.error.HTTPError as error:
            return error.code
        except Exception as error:
            return type(error).__name__
    host = ""
    for line in (pathlib.Path.home() / "show.env").read_text().splitlines():
        key, _, value = line.partition("=")
        if key.strip() == "AGENT_PERCENT_HOST":
            host = next((name for name in value.strip().strip("\"'").split(",") if name), "")
    print(time.strftime("%H:%M:%S"), code("http://127.0.0.1:8018/"), code(f"https://{host}/") if host else "no-name",
          flush=True)
    EOF
    python3 "$W/probe.py"                                         # <time> 200 200: the page as before

The snapshot of everything that is not this show (printed as a count and a hash, never as names):

    other() {
        docker ps -a --no-trunc --format '{{.ID}} {{.Names}}' | grep -v ' agent-percent-lab$' | cut -d' ' -f1 \
            | xargs -r docker inspect --format '{{.Id}} {{.State.Status}} {{.State.StartedAt}}' | sort
        systemctl --user list-units --type=service --state=running --no-legend --plain | awk '{print $1}' \
            | grep -v '^agent-percent-show' | sort
    }
    other | wc -l; other | sha256sum                              # recorded; repeated at the end, must be equal

### Step 0: the seen-to-fail half of items 1 and 3

    systemctl --user cat agent-percent-show | grep ^Exec         # %h/work/agent-percent/...: the development checkout
    tr '\0' ' ' < /proc/$(cat ~/work/agent-percent/services/runner/results/page.pid)/cmdline | sed "s#$HOME#~#g"; echo
                                                                 # python3 ~/work/agent-percent/...serve.py
    ls ~/show/agent-percent                                      # No such file or directory
    ~/show/agent-percent/services/runner/show think 0; echo $?   # not found, 127: show think cannot run from there
    cd ~/work/agent-percent && echo '{"tool_name":"Edit","tool_input":{"file_path":"'"$HOME"'/show/agent-percent/README.md"}}' \
        | CLAUDE_PROJECT_DIR=~/work/agent-percent sh -c 'f="$CLAUDE_PROJECT_DIR/.claude/hooks/show_checkout.py"; [ ! -f "$f" ] || python3 "$f"'; echo $?
                                                                 # 0: the development checkout's settings deny nothing yet
                                                                 # (the same command as in .claude/settings.json)

### Step 1: clone, mark, check out and build, while the old show runs

Checked before: the list above. The service is not touched; the image build is cached (the lab's folder is the same
at `31feace` and `dea1a12`), so the 2 shared processors see a short load.

    git -C ~/work/agent-percent show origin/main:infra/prod-server/show-checkout | sh -s
                                                                 # The show's checkout is at <hash> on main, in ~/show/agent-percent.
    ~/show/agent-percent/services/runner/show check              # allowed: the show's own checkout, at <hash> on main
    ROLLBACK=$(git -C ~/show/agent-percent rev-parse --short \
        "$(git -C ~/show/agent-percent rev-list --first-parent -1 origin/main -- services/runner/guard)^1")
    echo "$ROLLBACK"                                             # 31feace (checked at planning; see F9)
    diff -r ~/work/agent-percent/services/runner/results ~/show/agent-percent/services/runner/results 2>&1 | sed "s#$HOME#~#g"
                                                                 # seen to fail: diff: ~/show/.../runner/results: No such file or directory
    python3 "$W/results.py"; echo $?                             # seen to fail: the results check below, 1

If step 1 fails: nothing of the show was touched. If the clone was made but the build failed, **do not run step 1
again** (F4): step 3 builds the image itself before it stops anything. If no clone was made, step 1 may run again.

### Step 2: keep the old unit as a record

    cp -p $U/agent-percent-show.service $U/agent-percent-show.service.before-AP-41

It is not a way back (its start is refused once the development checkout holds the guard).

### Step 3: the move, with the probe once a second around it

Checked before: `show check` said allowed; `ROLLBACK` is set; `~/show/agent-percent/services/runner/results` does not
exist; the probe says `200 200`.

    ( while :; do python3 "$W/probe.py"; sleep 1; done ) > "$W/page.log" 2>&1 & watcher=$!
    sleep 5
    ~/show/agent-percent/infra/prod-server/show-checkout --move-from ~/work/agent-percent > "$W/move.log" 2>&1; echo "exit $?"
    sed "s#$HOME#~#g" "$W/move.log"                              # exit 0; results copied; The show runs from ~/show/agent-percent at <hash> on main
    sleep 10; kill $watcher

If it stops with "The show is stopped, and nothing was copied or started: ...", end what it names (only a process of
this show, by its number, after reading its command line) and run step 3 again. Any other non-zero exit: rollback.

**The downtime**, from the log (both columns, a sample is one probe, about 1 to 3 seconds apart):

    awk '$2 != 200 { if (!a) a = $1; b = $1; n++ } END { print "local: first down", a, "last down", b, "samples", n }' "$W/page.log"
    awk '$3 != 200 { if (!a) a = $1; b = $1; n++ } END { print "public: first down", a, "last down", b, "samples", n }' "$W/page.log"
    tail -3 "$W/page.log"                                        # 200 200 again

The downtime is from the last `200` before the first failed sample to the first `200` after the last one, so it is
known to within one sample on each side. Expected: 5 to 20 seconds (the old `show stop`, the check that nothing is
left, a copy of 3.3 MB, a cached image, `docker run`, then the page starts before the lab's first screen). The failed
samples are the seen-to-fail of item 2's page checks on the real target. If the window falls between two samples and
no failed sample shows, that is recorded, and the seen-to-fail of the page check is shown with a host the page does
not serve: `curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: other.invalid' http://127.0.0.1:8018/` (403).

### What the viewer sees meanwhile

- Steps 0 to 2: the show as before; the build adds a short processor load.
- Step 3: a page that is open keeps its last picture and says "No connection to the lab" (`index.html`); a visitor who
  opens it then gets the VPN's error page. When the page is back, an open page goes on from the same place in the story
  (the copied `story.jsonl` keeps its byte offsets), and `show start`'s `agent.py --ideas 0` replays the best attempt,
  ending with "Nobody is connected."
- The proofs: `show think 0` replays the best attempt once more; the tests run under `nice` and show nothing.
- After a rollback: the same short gap, then the show of `31feace` with the same results.

### Proofs, right after step 3, in this order

**Item 1: the show, its user service and `show think` run from their own checkout of `main`, outside every
development checkout and worktree; no development session works in it.**

    systemctl --user cat agent-percent-show | grep ^Exec        # %h/show/agent-percent/services/runner/show start|stop
    systemctl --user is-active agent-percent-show               # active
    tr '\0' ' ' < /proc/$(cat ~/show/agent-percent/services/runner/results/page.pid)/cmdline | sed "s#$HOME#~#g"; echo
                                                                # python3 ~/show/agent-percent/services/runner/../web/live/serve.py
    git -C ~/show/agent-percent config --local agent-percent.checkout                     # show
    git -C ~/show/agent-percent merge-base --is-ancestor HEAD origin/main; echo $?        # 0
    git -C ~/show/agent-percent rev-parse --git-dir                                       # .git: its own clone, not a worktree
    git -C ~/show/agent-percent status --porcelain                                        # empty
    git -C ~/work/agent-percent worktree list | sed "s#$HOME#~#g"                          # only ~/work/...; no ~/show
    ~/show/agent-percent/services/runner/show think 0 > "$W/think.log" 2>&1 & sleep 3
    tr '\0' ' ' < /proc/$(cat ~/show/agent-percent/services/runner/results/agent.pid)/cmdline | sed "s#$HOME#~#g"; echo
                                                                # python3 ~/show/agent-percent/services/runner/agent/agent.py --ideas 0
    wait; cat "$W/think.log"                                    # ends "Nobody is connected." (no model was called)

Then the development checkout, now that the show no longer runs from it (checked first: `status --porcelain` empty,
on `main`):

    git -C ~/work/agent-percent pull --ff-only
    ~/work/agent-percent/services/runner/show think 0; echo $?  # refused: this is a development checkout ...; 2
    cd ~/work/agent-percent && echo '{"tool_name":"Edit","tool_input":{"file_path":"'"$HOME"'/show/agent-percent/README.md"}}' \
        | CLAUDE_PROJECT_DIR=~/work/agent-percent sh -c 'f="$CLAUDE_PROJECT_DIR/.claude/hooks/show_checkout.py"; [ ! -f "$f" ] || python3 "$f"'; echo $?
                                                                # 2 (was 0 in step 0): a session's Edit there is denied
    systemctl --user is-active agent-percent-show; python3 "$W/probe.py"                  # active; 200 200: the pull changed nothing on air

**Item 2: after AP-18 is merged (it is, `31feace`), the show runs from that checkout, the page answers under its host
name as before, and the tests of the live show pass against it.**

    python3 "$W/probe.py"                                       # <time> 200 200 (local and the public name; seen to fail in step 3)
    cd ~/show/agent-percent
    PYTHONDONTWRITEBYTECODE=1 nice python3 -m unittest services/runner/test_show.py      # OK (70 tests at dea1a12)
    PYTHONDONTWRITEBYTECODE=1 nice python3 infra/prod-server/test_show_checkout.py       # OK (19 tests)
    git status --porcelain                                      # still empty: the next start is not refused
    services/runner/show check                                  # still allowed
    services/runner/show status; python3 "$W/probe.py"          # page and lab running; 200 200 after the tests

The tests' own seen-to-fail is in `runs/AP-41/04-build.md`; here the before-state is that they cannot run against the
show at all (no checkout, step 0).

**Item 3: the results, films and state stay where the show finds them; the best attempt is still shown; nothing
published is deleted.** `results.py` is written into `$W` with the probe, before step 0, run in step 1 (seen to fail)
and here:

    cat > "$W/results.py" <<'EOF'
    import json, pathlib, sys, urllib.request
    old = pathlib.Path.home() / "work/agent-percent/services/runner/results"
    new = pathlib.Path.home() / "show/agent-percent/services/runner/results"
    passing = set()      # written again by every start; not kept state
    passing.update(["level.json", "live.jpg", "live.new", "beat.json", "page.pid", "agent.pid", "page.log", "agent.log"])
    bad = []
    for path in sorted(p for p in old.rglob("*") if p.is_file()):
        name = path.relative_to(old)
        if name.parts[0] in ("in", "watched") or str(name) in passing:
            continue
        other = new / name
        if not other.is_file():
            bad.append(f"missing {name}")
        elif name.suffix == ".jsonl":
            if not other.read_bytes().startswith(path.read_bytes()):
                bad.append(f"not kept as written {name}")
        elif name.name != "best.json" and other.read_bytes() != path.read_bytes():
            bad.append(f"changed {name}")
    best_old = json.loads((old / "best.json").read_text())
    best_new = json.loads((new / "best.json").read_text()) if (new / "best.json").is_file() else {}
    keys = ("route", "time", "reached", "left")
    if any(best_old.get(k) != best_new.get(k) for k in keys):
        bad.append("best.json: another best")
    events = json.load(urllib.request.urlopen("http://127.0.0.1:8018/story?after=0", timeout=5))["events"]
    shown = [e for e in events if isinstance(e, dict) and e.get("better")]
    if not shown or (shown[-1].get("time"), shown[-1].get("reached")) != (best_old.get("time"), best_old.get("reached")):
        bad.append("the page does not show the best of before")
    print("films and files kept:", len(list(old.glob("out/*"))), "->", len(list(new.glob("out/*"))))
    print("\n".join(bad) or "all kept; the page shows the best of before")
    sys.exit(1 if bad else 0)
    EOF
    python3 "$W/results.py"; echo $?                            # all kept ...; 0  (it was 1 in step 1)
    ls -d ~/work/agent-percent/services/runner/results | sed "s#$HOME#~#g"   # the old folder is still there

It compares with the **old** folder, which nothing writes any more, so "the best attempt is still shown" means the
best of before the move. `best.json` is compared on what makes the best (route, time, reached, left), not byte for
byte, because a replay may write it again; if the comparison of `time`/`reached` between the page's event and
`best.json` turns out to differ in form (a list against a list of lists), the run records both and the check is
corrected in the record, not loosened silently. The README's `diff -r` with its exclusions is run too, for the record.

**The end:** `other | wc -l; other | sha256sum` equals step 0's; `rm -rf "$W"` after the record is written (it holds
no secret, only status codes and this run's logs).

### When to roll back, and how

Roll back when the show is not healthy: step 3 exits non-zero (other than the "nothing was copied or started" case),
the service is not active, the local page or the public name does not answer 200 within two minutes after step 3, the
best of before is not shown, or `test_show.py` fails in the show's checkout. A proof that is only a record (the
worktree list, the hook) failing with a healthy show is a failed deploy without a rollback: the record says so and a
Bug is opened.

    git -C ~/show/agent-percent show origin/main:infra/prod-server/show-checkout | sh -s -- "$ROLLBACK"
    ~/show/agent-percent/services/runner/show status            # page: running, lab: running
    git -C ~/show/agent-percent rev-parse --short HEAD          # 31feace
    systemctl --user cat agent-percent-show | grep ^Exec        # still %h/show/agent-percent: never the old unit
    python3 "$W/probe.py"                                       # 200 200

The show of `31feace` then runs from its own checkout with the moved results; the old unit is not used, and
`show-checkout`'s own hint after a failed start (`show-checkout <before>`) is not the way back here (F5). Forward again
later: `git -C ~/show/agent-percent show origin/main:infra/prod-server/show-checkout | sh -s`. A rollback ends the
deploy with `result: fail`, the ticket is reopened and its cause becomes the next Bug.

### What goes to the maintainer

Nothing: restarting the project's own user service is the deploy stage's work, not a case of `RULES.md` §4 (the
ticket's comment of 2026-12-15). Only if the permission check refuses the deploy agent `systemctl --user stop` or
`start` of `agent-percent-show` (or `show-checkout`, which runs them), the refusal is recorded, a request goes to
`admin/requests/` and `blocked_by` is set on AP-42. Such a refusal in step 3 comes before anything is changed
(`show-checkout` stops first and copies after), or after the stop, which leaves the page down: then the rollback is
not possible either, and the request says the page is down.

### Proof table

| DoD item | seen to fail (before) | proof (after) |
|---|---|---|
| 1 own checkout, service, `show think` | step 0: unit and page process name `~/work/agent-percent`; `~/show` missing; `show think 0` there not found; hook command exit 0 | unit and page process name `~/show/agent-percent`; mark, ancestor of `origin/main`, own `.git`, clean; not in the worktree list; `show think 0`'s process line under `~/show`; dev `show think 0` refused, 2; hook command exit 2 |
| 2 page under its host name, tests pass | probe log shows non-200 for both during step 3 (else the 403 check) | probe `200 200`; `test_show.py` and `test_show_checkout.py` OK in `~/show`; still clean and allowed; page and lab still running |
| 3 results kept, best shown, nothing deleted | `results.py` exit 1 and `diff -r` fail in step 1 | `results.py` exit 0; old folder still there; films counted on both sides |

## Evidence

Read-only looks on the server at planning time (outputs as seen, paths from `~`):

    systemctl --user cat agent-percent-show | grep -E '^(Exec|Type|Remain|Environment)'
        Type=oneshot / RemainAfterExit=yes / EnvironmentFile=%h/show.env
        ExecStart=%h/work/agent-percent/services/runner/show start / ExecStop=... show stop
    systemctl --user is-active agent-percent-show       active
    curl ... http://127.0.0.1:8018/                     200
    ls -d ~/show                                        No such file or directory
    du -sh ~/work/agent-percent/services/runner/results 3.3M (out/ holds 96 files); best.json present
    du -sh ~/work/agent-percent/.git                    14M
    df -h ~                                             5.1G free; nproc 2
    docker ps: 1 container running, agent-percent-lab; image agent-percent-lab 921MB
    git -C ~/work/agent-percent status --short          empty; HEAD 31feace on main
    git diff --stat 31feace dea1a12 -- services/runner/lab                          nothing: the build is cached
    git rev-parse --short "$(git rev-list --first-parent -1 origin/main -- services/runner/guard)^1"   31feace

The page's story events of kind `attempt` carry `better`, `time` and `reached` (seen in `story.jsonl`); `/story?after=0`
returns the last 400 events (`OPENING` in `serve.py`), and `show start` replays the best, so a `better` event is among
them after the start.

## Decisions and open points

### Points of `infra/prod-server/README.md` found wrong or missing (not changed here)

- **F1.** The proof of `show think` needs "a terminal the maintainer is connected to" and `show think 1`, one model
  call: this run could not prove item 1 alone. `show think 0` execs the same `agent.py` from the same checkout,
  replays the best for about a minute and calls no model, so its `agent.pid` process line proves the same thing.
- **F2.** The public check names `https://<the public name>/`, "the name from the README": no README carries the name,
  and it must not be written. The probe reads it from `~/show.env` and prints only a code.
- **F3.** The downtime as `grep -c ' 000$'` counts samples, not seconds (a sample takes up to two seconds when the page
  hangs) and misses any answer other than no connection. The plan takes the first and last failed sample's times.
- **F4.** Running step 1 again after the clone exists is not a first run: without `--move-from`, `show-checkout` takes
  the deploy path, stops the show and starts it from `~/show` with no results (the agent begins from the first route),
  and `--move-from` then refuses because results exist. The README should say not to repeat step 1 once the clone is
  there; step 3 builds the image itself before it stops anything.
- **F5.** After a failed start, `show-checkout` says "back to the commit before: infra/prod-server/show-checkout
  <before>". In the cutover `<before>` is the commit just started (step 1 checked it out), so that command answers
  "nothing to do" and the page stays down. The way back from step 3 is `$ROLLBACK`.
- **F6.** The script's hints `systemctl --user status agent-percent-show` and `journalctl --user -u agent-percent-show`
  print the journal, which holds `show start`'s line with the public address: on a broadcast screen that shows the
  name. Use `--lines=0` or filter the line out.
- **F7.** Item 3's `diff -r` with exclusions passes on "only what the new show wrote since the copy", which is not a
  criterion: `story.jsonl` and `out/` change at every start. The plan checks each old file is present and unchanged,
  each `.jsonl` kept as a prefix, and the best against the old folder's `best.json`. The README's `/story` check also
  compares the page with the new `best.json`, which the new show writes itself; comparing with the old one proves the
  best survived the move.
- **F8.** The hook is proven only by its unit tests; the README gives no check of the hook as a session loads it. The
  plan runs the exact command of `.claude/settings.json`, before (exit 0, no hook at `31feace`) and after the pull (2).
- **F9.** `ROLLBACK` is computed as the first parent of the last commit on `main` that touched
  `services/runner/guard`. It is `31feace` today; once a later commit changes the guard it gives a commit that already
  holds AP-41. Run right after the merge, as the README says, it is right; the record writes the value down.

### Decisions

- The rollback is taken only for the show's health; a failing record-only proof with a healthy show fails the deploy
  without rolling back (the README says "if step 3 or a proof fails"; rolling the live show back for a worktree list
  would cost viewers a second gap for nothing).
- A newer `main` than `dea1a12` is taken as it is when the paths the cutover runs did not change; otherwise re-plan.
- The README is corrected in a follow-up ticket after the cutover (F1 to F9), so that AP-24's deploy command starts
  from a correct text; this stage changes no file but this record.

## Workflow observations

- The README was tested in AP-41 with stubs for `systemctl`, the page and the public name, so the points that only the
  real server shows (who is at the terminal, where the public name may appear, what the journal prints) surfaced only
  when a plan was written against the server. A cutover plan should list, per command, what it prints on screen.
- The proof items were moved here word for word; item 1's "`show think`" assumed a maintainer at the terminal, which
  the deploy stage cannot have. A DoD item meant for an autonomous run should be read for "who must be present".
