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

## The cutover from the development checkout, once

Needs AP-41 merged to `main`, so that the clone holds the guard and the unit. Run from a development checkout at
`main`; `$U` is `~/.config/systemd/user`.

1. While the old show still runs: `infra/prod-server/show-checkout` (clone, mark, check out, build the lab's image).
   Then `~/show/agent-percent/services/runner/show check` must say `allowed`, and `services/runner/show check` in the
   development checkout must say `refused: this is a development checkout`.
2. `cp -p $U/agent-percent-show.service $U/agent-percent-show.service.before-AP-41` (kept for a rollback).
3. `systemctl --user stop agent-percent-show`: the old unit runs the old `show stop`, which ends the old page and lab.
4. `cp -a ~/work/agent-percent/services/runner/results ~/show/agent-percent/services/runner/results`: the results,
   the films and the best attempt, copied with their times (the target must not exist yet, or `cp` nests the copy).
   The old folder stays where it is; nothing is deleted.
5. `infra/prod-server/show-checkout` again: it installs the new unit, reloads, and starts the show from its checkout.
6. Check: the page answers on `127.0.0.1:8018` and under its public name, its best time is the one in
   `results/best.json`, and `systemctl --user cat agent-percent-show` names `%h/show/agent-percent`.

**Rollback** if step 5 or 6 fails: `systemctl --user stop agent-percent-show`, then
`cp -p $U/agent-percent-show.service.before-AP-41 $U/agent-percent-show.service`, `systemctl --user daemon-reload`
and `systemctl --user start agent-percent-show`. The old results were never touched. Removing the old results folder
from the development checkout is a decision of its own, not part of the cutover.
