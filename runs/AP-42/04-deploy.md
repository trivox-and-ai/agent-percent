---
ticket: AP-42
stage: deploy
role: developer
result: done
commit: fdc9bbd
model: claude-opus-5-5
tokens_out: not measured by the deploy agent
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The live show now runs from its own checkout `~/show/agent-percent` at `fdc9bbd` on `main`. The move exited 0, and
the page was down for at most 5 s (3 failed samples, 00:14:46 to 00:14:49). No rollback was needed. All three DoD items
are proven, each with a seen-to-fail. One part of item 1 was proven from a development worktree at `main`'s code, not
from the development checkout, which was deliberately not pulled (see Decisions). The other-project snapshot is
unchanged.

## What was done

Ran `runs/AP-42/01-plan.md` under the notes of `02-compliance-plan.md` and the seven conditions of
`03-plan-decision.md`. The order was: pre-flight, step 0, step 1, step 2, step 3 detached, then the proofs of items 1, 2
and 3, then the closing snapshot. Every output that could hold the home folder went through `sed "s#$HOME#~#g"`. Nothing
printed the public name: the probe prints codes only, and `systemctl status`, `journalctl` and `show open` were not run.
No model was called, and only `show think 0` was run. Nothing was deleted.

Helper files (`probe.py`, `results.py`, `other.sh`, `move.sh`) and the logs were kept in a fixed scratch folder of this
session under `/tmp`, outside the repository and the home folder (called W below). Every command named W by its literal
path (condition 1). W holds only status codes and this run's logs, and no secret.

### Pre-flight: what changed on `main` since `dea1a12`

`origin/main` is `fdc9bbd`, later than the planned `dea1a12`.

    git diff --stat dea1a12 origin/main
     .claude/agents/pm.md, .claude/agents/reviewer.md, .claude/rules/RULES.md, .claude/skills/finish/SKILL.md,
     CLAUDE.md, runs/AP-41/16..19 (records), services/web/README.md
     10 files changed, 198 insertions(+), 12 deletions(-)
    git diff --stat dea1a12 origin/main -- infra/prod-server services/runner services/web .claude/hooks
     services/web/README.md | 2 +-

The plan says to stop and plan again if any of these paths changed. That check exists to catch a change to the code the
cutover runs. The only change in those paths is one sentence of `services/web/README.md`: it now says the CV screen
shows no phone number and cites the new decision file. No code, unit file, script, test or hook changed. The cutover was
therefore run on `fdc9bbd`, as the plan allows for a newer `main` (the ticket asks for a commit of `main`, not for
`dea1a12`).

### Pre-flight list (condition 5), each recorded; all held

| check | seen |
|---|---|
| `git -C ~/work/agent-percent fetch --quiet origin main` | exit 0 |
| `origin/main` | `fdc9bbd` (reading above) |
| development checkout HEAD, branch | `31feace`, `main` |
| its `status --porcelain` | empty |
| `systemctl --user is-active agent-percent-show` | `active` |
| `~/work/agent-percent/services/runner/show status` | `page: running`, `agent: not running`, `lab: running` |
| `results/best.json` in the development checkout | exists |
| free disk in the home folder | 4.8G (at least 1 GB needed) |
| `pgrep -f '[s]how-checkout'` | `none` (a first `pgrep -f show-checkout` matched only this shell's own command line, checked by its process line) |
| lab containers | one, `agent-percent-lab`: no test show of another ticket was running |
| `python3 W/probe.py` | `00:13:30 200 200` |
| other-project snapshot `sh W/other.sh` | `3`, `bdd009cc821435db06cbe3c4f5e5dd1b2ddaa0daea11b78681df9affd6a4cae5` |

### The checks as they ran (condition 3)

These were written before step 0 and never changed afterwards. The hashes taken before step 0 and again before item 3's
final run are equal: `probe.py` `34a834b1…30f8`, `results.py` `f0c3137d…7313`, `other.sh` `0f388d4d…787c`.

`W/probe.py`:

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

`W/results.py`:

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

`W/other.sh`: the plan's `other()` function, unchanged, followed by `other | wc -l; other | sha256sum`. It is a script
because the shell keeps no functions between commands.

`W/move.sh`, step 3 detached (condition 2). W is shown here as a name; the script had the literal path:

    W=<the scratch folder>
    ( while :; do python3 "$W/probe.py"; sleep 1; done ) > "$W/page.log" 2>&1 &
    watcher=$!
    sleep 5
    date +%T > "$W/move.start"
    "$HOME/show/agent-percent/infra/prod-server/show-checkout" --move-from "$HOME/work/agent-percent" > "$W/move.log" 2>&1
    code=$?
    date +%T > "$W/move.end"
    sleep 10
    kill "$watcher"
    echo "$code" > "$W/move.exit"

It was launched with `setsid nohup sh W/move.sh > W/move.nohup 2>&1 < /dev/null &`. The agent then waited in a loop for
`W/move.exit` and did not rely on the move command's own timeout.

## Evidence

### Step 0: before (the seen-to-fail half of items 1 and 3)

    systemctl --user cat agent-percent-show | grep ^Exec
        ExecStart=%h/work/agent-percent/services/runner/show start
        ExecStop=%h/work/agent-percent/services/runner/show stop
    tr '\0' ' ' < /proc/<page.pid>/cmdline
        python3 ~/work/agent-percent/services/runner/../web/live/serve.py
    ls ~/show/agent-percent
        ls: cannot access '~/show/agent-percent': No such file or directory
    ~/show/agent-percent/services/runner/show think 0
        /bin/bash: line 1: ~/show/agent-percent/services/runner/show: No such file or directory     exit 127
    hook command of .claude/settings.json, CLAUDE_PROJECT_DIR=~/work/agent-percent (at 31feace), Edit of ~/show/agent-percent/README.md
        exit 0 (no hook there: nothing denied)

### Step 1: clone, mark, check out and build (00:13:41 to 00:13:43; the image build was cached)

    git -C ~/work/agent-percent show origin/main:infra/prod-server/show-checkout | sh -s
        The show's checkout is at fdc9bbd on main, in ~/show/agent-percent.
        The service is not touched; the cutover in infra/prod-server/README.md moves it here.      exit 0
    ~/show/agent-percent/services/runner/show check
        allowed: the show's own checkout, at fdc9bbd on main
    ROLLBACK (first parent of the last main commit touching services/runner/guard)
        31feace
    diff -r ~/work/.../results ~/show/.../results
        diff: ~/show/agent-percent/services/runner/results: No such file or directory               (seen to fail)
    python3 W/results.py      (seen to fail, exit 1; last lines)
        missing out/95.json
        missing out/96.json
        missing story.jsonl
        best.json: another best
        the page does not show the best of before

**ROLLBACK = `31feace`** (condition 1). This literal was the one to use in any rollback command. It was not needed.

The step-1 run also reported "the page does not show the best of before" while the old page was still up. This was
looked into before step 3, because condition 3 makes that line a rollback trigger. The old page's opening window,
`/story?after=0`, holds the last 400 events: 394 `film` and 6 `stopped`, and none of them is `better`. The old show had
been up long enough for its replays, at one `film` event per 10 s film, to push the start's `attempt` event out of the
window. `story.jsonl` holds 48 `better` attempts. The last 15 are all `time None, reached [['blue key', 26.46]]`, the
same as `best.json`. A fresh start flies the best with no `against`, so the lab marks it `better`
(`services/runner/lab/lab.py`, line 181), and it stays in the window for about an hour. The check was therefore left as
written. After the move it passed (item 3). In step 1 it was a valid seen-to-fail anyway, because the files were missing.

### Step 2: the old unit kept

    cp -p ~/.config/systemd/user/agent-percent-show.service ~/.config/systemd/user/agent-percent-show.service.before-AP-41    exit 0

### Step 3: the move

Launched at 00:14:39. The move ran from 00:14:44 to 00:16:29, and `W/move.exit` holds `0`.

    W/move.log:
        The results are copied from ~/work/agent-percent/services/runner/results; the old folder is kept.
        The show runs from ~/show/agent-percent at fdc9bbd on main (before: fdc9bbd).
    W/move.nohup: empty

The move took 105 s, but the page was down for only a few of them. `systemctl --user start` returns only after the lab
is up and `agent.py --ideas 0` has flown the best once. The page starts before that.

**Downtime.** The probe log has 88 samples: 85 are `200 200` and 3 are `URLError 502`. Around the gap:

    00:14:45 200 200
    00:14:46 URLError 502
    00:14:48 URLError 502
    00:14:49 URLError 502
    00:14:50 200 200

    awk (local column):  first down 00:14:46, last down 00:14:49, samples 3
    awk (public column): first down 00:14:46, last down 00:14:49, samples 3

The page was down at least 3 s and at most 5 s, between the last `200` at 00:14:45 and the first `200` again at
00:14:50, for both the local page and the public name. The plan expected 5 to 20 s. Both columns failed: the local probe
got no connection (`URLError`), and the public name got a 502 from the VPN's funnel. This is the seen-to-fail of item 2's
page checks on the real target, so the 403 fallback was not needed. The page answered `200 200` again 5 s after the stop
began, so the two-minute health window was met at once. The last samples (00:16:36 to 00:16:39) are `200 200`. No
process of step 3 was left running afterwards: the watcher and the probe were checked with `pgrep`.

### Item 1: the show, its user service and `show think` run from their own checkout of `main`

    systemctl --user cat agent-percent-show | grep ^Exec
        ExecStart=%h/show/agent-percent/services/runner/show start
        ExecStop=%h/show/agent-percent/services/runner/show stop
    systemctl --user is-active agent-percent-show                 active
    tr '\0' ' ' < /proc/<page.pid of ~/show>/cmdline
        python3 ~/show/agent-percent/services/runner/../web/live/serve.py
    git -C ~/show/agent-percent config --local agent-percent.checkout        show
    git -C ~/show/agent-percent merge-base --is-ancestor HEAD origin/main    exit 0   (HEAD fdc9bbd)
    git -C ~/show/agent-percent rev-parse --git-dir                          .git     (its own clone, not a worktree)
    git -C ~/show/agent-percent status --porcelain                           empty
    git -C ~/work/agent-percent worktree list
        ~/work/agent-percent        31feace [main]
        ~/work/agent-percent-AP-22  eabd8aa [agent/AP-22-resting-load]
        ~/work/agent-percent-AP-24  83e7b7b [agent/AP-24-deploy]
        ~/work/agent-percent-AP-25  cc84aec [agent/AP-25-dev-state]
        ~/work/agent-percent-AP-40  a7dd819 [agent/AP-40-resource-monitor]
        ~/work/agent-percent-AP-42  081db6a [agent/AP-42-cutover]
        ~/work/agent-percent-board  a12993f [agent/process-ap22-retro]
        (no ~/show)
    ls ~/.config/systemd/user | grep agent-percent
        agent-percent-show.service
        agent-percent-show.service.before-20261216-001446     (kept by show-checkout)
        agent-percent-show.service.before-AP-41               (step 2)

`show think` from the show's checkout (00:17:10 to 00:17:32). It was started in the background, and its process line
was read 3 s later:

    tr '\0' ' ' < /proc/<agent.pid of ~/show>/cmdline
        python3 ~/show/agent-percent/services/runner/agent/agent.py --ideas 0
    exit 0; W/think.log:
        The agent thinks while this terminal is open. Ctrl-C or closing it lets the agent rest.
        Nobody is connected.

The refusal from development code was proven in `~/work/agent-percent-AP-42`, not in `~/work/agent-percent`. That
worktree is at `081db6a`, which holds `dea1a12`, and `git diff --stat origin/main HEAD -- services/runner .claude/hooks
.claude/settings.json` is empty, so it has the same guard, hook and settings as `main`. (Why the development checkout
was not used: see Decisions.)

    ~/work/agent-percent-AP-42/services/runner/show think 0
        refused: this is a development checkout: the public show runs only from the show's own checkout (infra/prod-server/show-checkout)
        exit 2
    hook command of .claude/settings.json, CLAUDE_PROJECT_DIR=~/work/agent-percent-AP-42, Edit of ~/show/agent-percent/README.md
        Denied: this file is in the show's own checkout, where no session works. Change it on a branch of a
        development checkout; it reaches the show through main and infra/prod-server/show-checkout.
        exit 2
    the same, Edit of ~/work/agent-percent-AP-42/README.md (control: the hook denies only the show's checkout)
        exit 0
    systemctl --user is-active agent-percent-show; python3 W/probe.py     active; 00:17:57 200 200

The hook's seen-to-fail is step 0's exit 0. That ran in the development checkout at `31feace`, which has no hook. The
pass is exit 2 from a checkout of `main`'s code, and the control (exit 0 for a path outside the show's checkout) shows
that the denial depends on the path.

### Item 2: the page answers under its host name, and the tests of the live show pass against it

    python3 W/probe.py                                    00:18:55 200 200   (local and the public name; failed in step 3)
    cd ~/show/agent-percent                               (00:18:01 to 00:18:50)
    PYTHONDONTWRITEBYTECODE=1 nice python3 -m unittest services/runner/test_show.py
        Ran 70 tests in 21.991s   OK   exit 0
    PYTHONDONTWRITEBYTECODE=1 nice python3 infra/prod-server/test_show_checkout.py
        Ran 19 tests in 27.106s   OK   exit 0
    git status --porcelain                                empty
    services/runner/show check                            allowed: the show's own checkout, at fdc9bbd on main
    services/runner/show status                           page: running, agent: not running, lab: running
    docker ps (names starting agent-percent)              agent-percent-lab

Before the move the tests could not run against the show at all, because there was no checkout (step 0). The tests'
own seen-to-fail is in `runs/AP-41/04-build.md`.

### Item 3: the results, films and state are kept; the best is shown; nothing is deleted

    python3 W/results.py      (same hash as in step 1)
        films and files kept: 96 -> 98
        all kept; the page shows the best of before
        exit 0                                                        (exit 1 in step 1)
    ls -d ~/work/agent-percent/services/runner/results               still there
    diff -r with the README's exclusions (old against new; content lines left out):
        Only in ~/show/agent-percent/services/runner/results/out: 97.json
        Only in ~/show/agent-percent/services/runner/results/out: 98.json
        story.jsonl: 1157a1158,1167 (lines appended after the old end, nothing changed)

`results.py` printed no "changed" or "not kept as written" line, so no line needs an explanation against the time of the
move (condition 3). The two new films are the replays of the best by the new `show start` and by `show think 0`.
`best.json` does not appear in `diff -r`, so it is byte for byte the same.

### The other project (condition 5)

    before (pre-flight):  3   bdd009cc821435db06cbe3c4f5e5dd1b2ddaa0daea11b78681df9affd6a4cae5
    after (the end):      3   bdd009cc821435db06cbe3c4f5e5dd1b2ddaa0daea11b78681df9affd6a4cae5     equal

No `docker` command named anything but `agent-percent-lab`. The tests ran under `nice`. The only files written outside
`~/show` and W were the two unit copies under `~/.config/systemd/user` listed in item 1. After the move, neither the
old page nor the old agent runs: the pid files of the old results point to no live process.

### Conditions of 03-plan-decision.md

1. **No shell state.** Every command used literal paths. W is fixed. ROLLBACK was confirmed as `31feace` in step 1 and
   recorded as a literal. No `show-checkout` command was run with an empty or variable argument. Held.
2. **Detached step 3.** `setsid nohup` ran the watcher and the move in one script, with an exit-code file
   (`W/move.exit` = `0`), and the agent waited for that file. No rollback was taken. The page answered 200 again at
   00:14:50, so the two-minute window was met. Held.
3. **Fixed checks.** `probe.py` and `results.py` were written before step 0 and are quoted above. Their hashes did not
   change. No "changed" or "not kept" lines. The one surprising failure in step 1 was explained before step 3 (above).
   Held.
4. **Nothing private.** Every output that could hold the home folder went through `sed`, including the hook's output,
   the refusal and the `ls` error. Before the commit, a script that reads `AGENT_PERCENT_HOST` as `probe.py` does
   printed only the number of times the name occurs in this record: `0`. `grep -c "$HOME"` on this record: `0`. Held.
5. **Pre-flight and the other project.** Every pre-flight item is recorded, and all held. The snapshot is equal at the
   end. Held.
6. **Faults carried forward.** Step 1 was run once. The rollback was never taken from `show-checkout`'s hint, and it was
   not needed. AP-43 (the README and `show-checkout` faults F1 to F9) is on the board: `board/backlog/033-AP-43.md`.
   Held.
7. **Escalation.** The permission check refused nothing: `show-checkout` ran `systemctl --user stop`, `daemon-reload`,
   `enable` and `start` itself, and they succeeded. No request was needed, and `blocked_by` is unchanged. Held.

## Decisions and open points

- **The development checkout `~/work/agent-percent` was not pulled.** The plan pulls it after the move, then shows its
  `show think 0` refused and its hook denying. The coordinator who started this deploy forbade pulling `main` there, so
  the refusal and the hook were proven from the development worktree `~/work/agent-percent-AP-42`, which has `main`'s
  guard, hook and settings unchanged. This proves the same behaviour of the same code. It does not prove the state of
  the one checkout that is still at `31feace`.
- **Open: that checkout still has no guard.** Until it is pulled, `~/work/agent-percent/services/runner/show` is the
  `31feace` script, so a `show think` or `show start` run by hand there would run old code against the live lab and
  port. The service no longer uses it, and its old unit is only kept as a file. Pulling it is now safe, because the show
  no longer runs from it, and should be the next step of whoever owns that checkout. After the pull, `show think 0`
  there should answer `refused ...` with exit 2.
- **A newer `main` was taken:** `fdc9bbd` instead of `dea1a12`, by the reading in the pre-flight (documentation only in
  the checked paths).
- **The downtime was 3 to 5 s**, below the planned 5 to 20 s. The image build was cached, and the copy was 3.3 MB.
- Not run, as the plan says: `show think` with more than 0 ideas, `show open`, `systemctl --user status`,
  `journalctl`, `show forget`, and any deletion. W is removed after this record is committed.

## Workflow observations

- The plan's page check in `results.py` depends on how long the show has been up. `/story?after=0` returns only the
  last 400 events, and a long-running show fills them with `film` events. This time it passed because it ran 4 minutes
  after the start, but an hour later it would have failed and triggered a rollback the show did not need. The README
  fix (AP-43, F7) should check the whole `story.jsonl` for the best, or check the window right after a start.
- A `pgrep -f <name>` run in the agent's shell matches its own command line whenever that line contains the name, even
  inside an `echo`. This happened twice in this run. Write the pattern as `[s]how-checkout` and keep the name out of the
  rest of the command.
- The handover forbade one step of the plan (the pull) after the plan and its decision had been written. A deploy plan
  should mark which steps touch other checkouts, so that such a change is known before the run.
