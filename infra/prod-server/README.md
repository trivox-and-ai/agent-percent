# `infra/prod-server/` — the operational space

What the public show needs on the server, apart from the code it runs (ADR-002). Until AP-24 gives a deploy command
and AP-23 sets the server up by script, this folder holds the one written step that brings the show to a newer `main`.

## Where the show runs from (AP-41)

The show, its user service `agent-percent-show` and `show think` run from **the show's own checkout**,
`~/show/agent-percent`: a plain clone of the public repository over https, with no credential, outside `~/work`
where every development checkout and worktree lives. Its own git configuration carries the mark
`agent-percent.checkout=show`. It stands detached at a commit of `main`; no development session works in it.

- `services/runner/guard` refuses to start the public show (page port 8018, lab `agent-percent-lab`) from any other
  checkout, from a worktree, with a local change, or at a commit that is not on `main`; `show check` prints its verdict.
  A test show beside it needs both `AGENT_PERCENT_PORT` and `LAB_NAME` set to other values (`services/runner/README.md`).
- `.claude/hooks/show_checkout.py` denies a session's Edit or Write into that checkout.
- What neither stops: a shell command of the same Unix user that changes files there. The next start and the next
  `show-checkout` refuse such a change; the real wall is a separate operational user (AP-23).

## Bringing the show to a newer `main`: `show-checkout`

    ~/show/agent-percent/infra/prod-server/show-checkout            # the newest main
    ~/show/agent-percent/infra/prod-server/show-checkout <commit>   # an older commit of main, to roll back

It runs from the show's own checkout, or piped from `main` (`git show origin/main:infra/prod-server/show-checkout |
sh -s -- [arguments]`) when that checkout does not exist yet or stands at a commit from before AP-41. It never needs a
development checkout to run the show. On a later run it refuses a clone that is not the show's or has local changes,
fetches `main`, refuses a commit that is not on it, builds the lab's image while the old show still runs, then stops the
service (and says so in plain words if it cannot), installs `agent-percent-show.service` from that commit when it
changed (the old unit is kept beside it as `agent-percent-show.service.before-<date-time>`), puts the clone at the
commit and starts the service. A commit from before AP-41 has no unit file; the clone's present unit is kept, so a
rollback runs the old code from the show's own checkout, never through a development checkout. A refusal changes
nothing. The page is down only between the stop and the start. Its first run only clones, marks, checks out and
builds; it does not touch the service, which is what the cutover below is for. GIT_* variables in the environment are
dropped, so they cannot point it, or the guard, at another repository.

A later run goes on only from a clone that has `services/runner/results`, the show's films and best attempt; a clone
with none would start an empty show, so it is refused before the image build and before any `systemctl` call, with the
two ways forward: `--move-from <old checkout>` (the cutover below) or `--fresh`, which starts from nothing on purpose
(a new server, AP-23). The refusal does not catch results that exist but are wrong (`results-check` below does), or a
shell command that deletes them (AP-23's operational user). The script always acts on the lab `agent-percent-lab` and on
the page port it is given: it is never run outside the show's own checkout, and a test deploy beside the show waits for
AP-24, which names the lab from the show's settings.

The unit reads its settings from `~/show.env`, which is not in the repository. Neither the script nor these steps
print it; never `cat` it on the server, the screen may be on air.

## Checks that print no public name and no home path (AP-43)

Every command of this README that prints is safe on a screen that may be on air. Each of these reads what it needs and
prints a number or a verdict, and `test_readme_commands.py` runs every command of this README against test values and
fails when one appears:

| Command | Prints |
|---|---|
| `infra/prod-server/public-check` | the HTTP code the page answers with under its public name (read from `~/show.env`, never printed, not even by an error); `name not set` when there is none |
| `infra/prod-server/downtime <log>` | seconds the page was down, from the watcher's log: any code but `200` is down, every outage counts from its first failed sample to the next good one, a log across midnight is right, and a log that ends down exits 1 with `still down` |
| `infra/prod-server/results-check <old> <new>` | `ok` and counts, or `FAILED` and names of files: every old file is in the new folder unchanged, each `.jsonl` is the start of the new one, and the best attempt is an event of the whole `story.jsonl` (the page's `/story?after=0` shows only the last 400 events, so a check on the page would give another answer an hour later) |
| `infra/prod-server/show-log [lines]` | the service's state and the last lines of its journal, without the lines that hold the public name, with `~` for the home folder |

The hook that keeps a session out of the show's checkout is loaded from `.claude/settings.json`. Its exact command, with
an Edit of a file in the show's clone as input, prints the exit code: 0 where the hook file does not exist (the
development checkout before AP-41), 2 where it does:

    echo '{"tool_name":"Edit","tool_input":{"file_path":"~/show/agent-percent/README.md"}}' | CLAUDE_PROJECT_DIR=~/work/agent-percent sh -c 'f="$CLAUDE_PROJECT_DIR/.claude/hooks/show_checkout.py"; [ ! -f "$f" ] || python3 "$f"' 2>/dev/null; echo $?

The command in `.claude/settings.json` is the `sh -c` text above, and `test_readme_commands.py` fails when they differ.

## The cutover from the development checkout, once (AP-42)

**It ran once, in AP-42 (`runs/AP-42/04-deploy.md`), and is not repeated on this server:** `show-checkout --move-from`
refuses once the clone has results ("the move is done once"). The commands stay, corrected after that run, as the record
of the move and for a new server (AP-23). What was proven here: the corrected commands, run in this order against a
stand-in (a scratch clone, a stub unit, a stand-in page on a test port, synthetic results), in AP-43's build record. The
procedure on a live service is not proven again, and no ticket claims to prove it; a deploy through `show-checkout`
uses the checks above, and its record shows their output.

Needs AP-41 merged to `main`. **No step runs the show from the development checkout, and none depends on the commit
that checkout is on:** it may still be at the `main` from before AP-41, or already hold the guard, and its show may be
running or already down. The old unit is used for nothing but the first stop, and whatever that stop leaves behind
(with the guard, the old `show stop` leaves the public lab running) is ended by `show-checkout --move-from`, which runs
no code of the old checkout. Never `cat` the environment file `~/show.env`; nothing below prints it. Each "seen to
fail" line is run before the step that makes it pass, and its output goes into AP-42's deploy record with the rest.

    U=~/.config/systemd/user

    # 0. Before: the seen-to-fail half of AP-42's items 1 and 3
    systemctl --user cat agent-percent-show | grep ^Exec      # names %h/work/agent-percent: the development checkout
    [ -e ~/show/agent-percent ]; echo $?                       # 1: no such folder

    # 1. While the old show still runs: clone from main, mark, check out, build the lab's image. The service is not
    #    touched, and the development checkout is only asked for main's copy of the script. Run it once: with the
    #    clone there, a second run is refused until step 3 has moved the results (or --fresh says to start from nothing).
    git -C ~/work/agent-percent fetch --quiet origin main
    git -C ~/work/agent-percent show origin/main:infra/prod-server/show-checkout | sh -s
    ~/show/agent-percent/services/runner/show check            # allowed: the show's own checkout, at <hash> on main
    # The commit just before AP-41's merge, written as the literal: computing it from the guard's last commit is right
    # only straight after that merge, and gives a commit that already holds AP-41 once the guard changes again.
    ROLLBACK=31feace
    git -C ~/show/agent-percent merge-base --is-ancestor "$ROLLBACK" origin/main; echo $?   # 0: it is on main
    [ -d ~/show/agent-percent/services/runner/results ]; echo $?    # 1: no results yet, which step 3 corrects

    # 2. Keep the old unit as the record of what ran before. It is not a way back: it runs the show from the
    #    development checkout, which the guard refuses once that checkout holds it.
    cp -p $U/agent-percent-show.service $U/agent-percent-show.service.before-AP-41

    # 3. The move, with a log of the page's answers, once a second, around it: 000 while it is down (seen to fail),
    #    200 after. show-checkout stops the service, ends the old page, agent and lab by pid file and by name, checks
    #    that nothing answers on 8018 and no lab is left, copies the results (films and best attempt, with their
    #    times; the old folder is kept), installs the new unit and starts the show from its own checkout.
    ( while sleep 1; do echo "$(date +%T) $(curl -s -o /dev/null -m 1 -w '%{http_code}' http://127.0.0.1:8018/)"; \
        done ) > /tmp/cutover-page.log 2>&1 & watcher=$!
    ~/show/agent-percent/infra/prod-server/show-checkout --move-from ~/work/agent-percent
    until curl -s -o /dev/null http://127.0.0.1:8018/; do sleep 1; done; sleep 2; kill $watcher
    ~/show/agent-percent/infra/prod-server/downtime /tmp/cutover-page.log
                                                               # N seconds down in K outages; a 502 counts, a hang counts

If step 3 stops with "The show is stopped, and nothing was copied or started: ...", end what it names and run step 3
again; nothing was copied, so it starts from the same state. If the start fails after the copy, its hint names the
rollback commit of step 1 (`$ROLLBACK`), not the commit just started, and `infra/prod-server/show-log` says why.

**Between the merge and the cutover** the old unit still starts the show from the development checkout. If `main` is
pulled there and the service restarts by itself (a reboot, a crash), its start is refused and the page is down, while
the old lab may still run: the guard fails closed, so nothing unmerged goes on air. The cutover above works from that
state too (its step 3 ends the lab and copies the results). So: run AP-42 right after the merge, do not pull `main`
into `~/work/agent-percent` before it, and if the page is found down in that window, run the cutover rather than the
old unit.

**Proof of each item of AP-42**, run right after step 3 and written into its deploy record:

1. *The show, its service and `show think` run from their own checkout of `main`, outside every development checkout;
   no development session works in it.*

        systemctl --user cat agent-percent-show | grep ^Exec     # names %h/show/agent-percent
        tr '\0' ' ' < /proc/$(cat ~/show/agent-percent/services/runner/results/page.pid)/cmdline | sed "s#$HOME#~#g"; echo
                                                                 # python3 ~/show/agent-percent/.../serve.py
        git -C ~/show/agent-percent config --local agent-percent.checkout          # show
        git -C ~/show/agent-percent merge-base --is-ancestor HEAD origin/main; echo $?   # 0
        git -C ~/show/agent-percent status --porcelain                              # empty
        git -C ~/work/agent-percent worktree list | sed "s#$HOME#~#g"              # does not list ~/show
        echo '{"tool_name":"Edit","tool_input":{"file_path":"~/show/agent-percent/README.md"}}' | CLAUDE_PROJECT_DIR=~/work/agent-percent sh -c 'f="$CLAUDE_PROJECT_DIR/.claude/hooks/show_checkout.py"; [ ! -f "$f" ] || python3 "$f"' 2>/dev/null; echo $?
                                                                 # 0: before the pull, the hook file is not there
        git -C ~/work/agent-percent pull --ff-only               # safe now: the show no longer runs from here
        echo '{"tool_name":"Edit","tool_input":{"file_path":"~/show/agent-percent/README.md"}}' | CLAUDE_PROJECT_DIR=~/work/agent-percent sh -c 'f="$CLAUDE_PROJECT_DIR/.claude/hooks/show_checkout.py"; [ ! -f "$f" ] || python3 "$f"' 2>/dev/null; echo $?
                                                                 # 2: after it, the hook refuses the Edit
        ~/work/agent-percent/services/runner/show think 0; echo $?   # refused: this is a development checkout; 2

   `show think` from the show's checkout needs no terminal and no model call to be proven: with `0` ideas the same
   `agent.py` of the same checkout replays the best for about a minute, and its pid file holds its own process. It
   takes the place of the service's agent (it ends the one the service started), so run it only when that is wanted:

        ~/show/agent-percent/services/runner/show think 0 >/dev/null 2>&1 &
        sleep 2
        tr '\0' ' ' < /proc/$(cat ~/show/agent-percent/services/runner/results/agent.pid)/cmdline | sed "s#$HOME#~#g"; echo
                                                                 # python3 ~/show/agent-percent/services/runner/agent/agent.py --ideas 0
        kill $(cat ~/show/agent-percent/services/runner/results/agent.pid)

   A session's Edit of a file under `~/show/agent-percent` is denied by `.claude/hooks/show_checkout.py` (its tests,
   `tools/tests/test_show_checkout_hook.py`).

2. *The page answers under its host name as before, and the tests of the live show pass against it.*

        curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8018/            # 200
        ~/show/agent-percent/infra/prod-server/public-check                         # 200, the name is not printed
        cd ~/show/agent-percent
        nice python3 -m unittest services/runner/test_show.py                       # OK
        nice python3 infra/prod-server/test_show_checkout.py                        # OK
        git status --porcelain                                                      # still empty
        services/runner/show check                                                  # still allowed

3. *The results, films and state stay where the show finds them; the best attempt is still shown; nothing published
   is deleted.*

        ~/show/agent-percent/infra/prod-server/results-check \
            ~/work/agent-percent/services/runner/results ~/show/agent-percent/services/runner/results
                                                                 # ok: counts; the same an hour later
        [ -d ~/work/agent-percent/services/runner/results ]; echo $?   # 0: the old folder is still there

**Rollback** if step 3 or a proof fails, from the show's own checkout and never through the old unit:

    git -C ~/show/agent-percent show origin/main:infra/prod-server/show-checkout | sh -s -- 31feace
    ~/show/agent-percent/services/runner/show status          # page: running
    git -C ~/show/agent-percent rev-parse --short HEAD         # 31feace

It stops the show, keeps the unit (the commit from before AP-41 has none of its own), puts the clone at `31feace`
and starts the old show there, with the moved results. When the new `main` is only partly broken, an earlier commit of
`main` that holds AP-41 works the same way. Forward again: `git -C ~/show/agent-percent show
origin/main:infra/prod-server/show-checkout | sh -s`. The old results in the development checkout are never touched;
removing them is a decision of its own, not part of the cutover.
