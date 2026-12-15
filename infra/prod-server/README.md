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

    infra/prod-server/show-checkout            # the newest main
    infra/prod-server/show-checkout <commit>   # an older commit of main, to roll back

Run it from any checkout of the repository. On a later run it refuses a clone that is not the show's or has local
changes, fetches `main`, refuses a commit that is not on it, builds the lab's image while the old show still runs, then
stops the service, installs `agent-percent-show.service` from that commit when it changed (the old unit is kept beside
it as `agent-percent-show.service.before-<date-time>`), puts the clone at the commit and starts the service. A refusal
changes nothing. The page is down only between the stop and the start. Its first run only clones, marks, checks out
and builds; it does not touch the service, which is what the cutover below is for.

The unit reads its settings from `~/show.env`, which is not in the repository. Neither the script nor these steps
print it; never `cat` it on the server, the screen may be on air.

## The cutover from the development checkout, once (AP-42)

Needs AP-41 merged to `main`, so that the clone holds the guard and the unit; `show-checkout` refuses a `main` without
them. Everything runs from the development checkout `~/work/agent-percent`, clean and on `main`. Never `cat` the
environment file `~/show.env`; nothing below prints it. Each "seen to fail" line is run before the step that makes it
pass, and its output goes into AP-42's deploy record with the rest.

    cd ~/work/agent-percent
    git status --short                       # empty
    git pull --ff-only                       # main, with AP-41 merged
    U=~/.config/systemd/user

    # Before: the seen-to-fail half of AP-42's items 1 and 3
    systemctl --user cat agent-percent-show | grep ^Exec      # names %h/work/agent-percent: the development checkout
    ls ~/show/agent-percent                                    # no such file or directory

    # 1. While the old show still runs: clone, mark, check out, build the lab's image. The service is not touched.
    infra/prod-server/show-checkout
    ~/show/agent-percent/services/runner/show check            # allowed: the show's own checkout, at <hash> on main
    services/runner/show check                                 # refused: this is a development checkout ...
    diff -r services/runner/results ~/show/agent-percent/services/runner/results   # seen to fail: Only in ...: results

    # 2. Keep the old unit for a rollback.
    cp -p $U/agent-percent-show.service $U/agent-percent-show.service.before-AP-41

    # 3. Stop with the old unit, so that the old `show stop` ends the old page and lab. The downtime starts here.
    date +%s.%N
    systemctl --user stop agent-percent-show
    curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8018/   # seen to fail: 000, no answer

    # 4. Copy the results, films and best attempt with their times. The target must not exist yet, or cp nests it.
    #    The old folder stays where it is; nothing is deleted.
    cp -a services/runner/results ~/show/agent-percent/services/runner/results

    # 5. Install the new unit, reload, start from the show's checkout.
    infra/prod-server/show-checkout
    until curl -s -o /dev/null http://127.0.0.1:8018/; do sleep 1; done; date +%s.%N   # the downtime ends here

**Proof of each item of AP-42**, run right after step 5 and written into its deploy record:

1. *The show, its service and `show think` run from their own checkout of `main`, outside every development checkout;
   no development session works in it.*

        systemctl --user cat agent-percent-show | grep ^Exec     # names %h/show/agent-percent
        tr '\0' ' ' < /proc/$(cat ~/show/agent-percent/services/runner/results/page.pid)/cmdline; echo
                                                                 # python3 ~/show/agent-percent/.../serve.py
        git -C ~/show/agent-percent config --local agent-percent.checkout          # show
        git -C ~/show/agent-percent merge-base --is-ancestor HEAD origin/main; echo $?   # 0
        git -C ~/show/agent-percent status --porcelain                              # empty
        git -C ~/work/agent-percent worktree list                                   # does not list ~/show
        services/runner/show think 0; echo $?                    # refused: this is a development checkout; 2

   `show think` from the show's checkout, in a terminal the maintainer is connected to, and its process line from a
   second terminal while it thinks (then Ctrl-C in the first):

        ~/show/agent-percent/services/runner/show think 1
        tr '\0' ' ' < /proc/$(cat ~/show/agent-percent/services/runner/results/agent.pid)/cmdline; echo
                                                                 # python3 ~/show/agent-percent/services/runner/agent/agent.py --ideas 1
                                                                 # (show writes its own pid there and execs the agent)

   A session's Edit of a file under `~/show/agent-percent` is denied by `.claude/hooks/show_checkout.py` (its tests,
   `tools/tests/test_show_checkout_hook.py`).

2. *The page answers under its host name as before, and the tests of the live show pass against it.*

        curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8018/            # 200
        curl -s -o /dev/null -w '%{http_code}\n' https://<the public name>/          # 200, the name from the README
        cd ~/show/agent-percent
        nice python3 -m unittest services/runner/test_show.py                       # OK
        nice python3 infra/prod-server/test_show_checkout.py                        # OK
        git status --porcelain                                                      # still empty
        services/runner/show check                                                  # still allowed
        cd ~/work/agent-percent

3. *The results, films and state stay where the show finds them; the best attempt is still shown; nothing published
   is deleted.*

        diff -r -x level.json -x live.jpg -x live.new -x watched -x in -x '*.pid' -x '*.log' -x beat.json \
            services/runner/results ~/show/agent-percent/services/runner/results
                                                                 # only what the new show wrote since the copy
        curl -s 'http://127.0.0.1:8018/story?after=0' | python3 -c '
        import json, sys
        best = json.load(open(sys.argv[1]))
        shown = [e for e in json.load(sys.stdin)["events"] if isinstance(e, dict) and e.get("better")]
        print("page:", shown[-1].get("time") if shown else None, shown[-1].get("reached") if shown else None)
        print("best.json:", best.get("time"), best.get("reached"))' ~/show/agent-percent/services/runner/results/best.json
                                                                 # the two lines agree
        ls -d services/runner/results                            # the old folder is still there

**Rollback** if step 5 or a proof fails: `systemctl --user stop agent-percent-show`, then
`cp -p $U/agent-percent-show.service.before-AP-41 $U/agent-percent-show.service`, `systemctl --user daemon-reload`
and `systemctl --user start agent-percent-show`. The old results were never touched, so the old show finds them as it
left them. Removing the old results folder from the development checkout is a decision of its own, not part of the
cutover.
