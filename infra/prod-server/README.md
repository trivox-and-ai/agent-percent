# `infra/prod-server/` — the operational space

What the public show needs on the server, apart from the code it runs (ADR-002): the show's unit, the deploy that brings
a merged `main` to it by itself (AP-24, below), and the checks of AP-43. Until AP-23 sets the server up by script, the
install steps are written here for its script to take over.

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
the page port it is given: it is never run outside the show's own checkout. Since AP-24, `show-checkout` is used once more,
for the cutover to the deploy below, and the deploy takes every later step; a test deploy beside the show uses the deploy,
which names the lab from the show's settings.

The unit reads its settings from `~/show.env`, which is not in the repository. Neither the script nor these steps
print it; never `cat` it on the server, the screen may be on air.

The CV screen (AP-33) has one setting of its own, and it is not in `~/show.env`: `AGENT_PERCENT_CV`, the absolute path
of a folder outside every clone that holds `cv.json` and `email.txt` (format and checker: `services/web/live/cv.py`). It
lives only in a drop-in of the page's unit, `~/.config/systemd/user/agent-percent-page.service.d/cv.conf` (AP-54,
`runs/AP-54/03-plan-decision.md`, ruling 1), because `~/show.env` is loaded by every shell of this user and by the show's
unit: there it would hand the real CV to every test, screenshot and page server an agent starts. The deploy leaves the
drop-in alone, so every restart keeps it. A page server started by hand gets no setting and shows the placeholder;
give it a made-up folder for a screenshot. It has no default. Its value is never written in this repository, in a record
or on a screen. `infra/prod-server/cv_live.py` writes and removes the drop-in from a one-line file, restarts the page
under the deploy's lock, and checks the live screen with counts only (`/cv/text`, the checker of `cv.py` on the page process's
folder, the picture, the setting found nowhere else, the leak scan); its tests are `test_cv_live.py`.

## The deploy: `deploy` (AP-24)

A merged change reaches the show by itself. The user timer `agent-percent-deploy.timer` looks at the public repository
every five minutes (`git ls-remote`, no credential, no prompt) and runs `deploy auto`, which deploys the newest `main`
when it is new and has not failed before. By hand, from the show's own checkout:

    ~/show/agent-percent/infra/prod-server/deploy                # the newest main
    ~/show/agent-percent/infra/prod-server/deploy <commit>       # a commit of main, or a tag on main
    ~/show/agent-percent/infra/prod-server/deploy health         # the four health parts against the running show
    ~/show/agent-percent/infra/prod-server/deploy brief          # its open alarms (the admin session shows them at its start)

One deploy, in order: take the lock (a second run says "busy" and ends; the kernel frees the lock when a deploy dies);
refuse a clone that is not marked, is a worktree, has a local change, or whose mark does not fit its names; fetch;
refuse a target that is not on `main`; group the changed paths (`git diff --no-renames --name-only -z`) into
*nothing* (documents, board, runs, tools, the monitor, the deploy's own script), *page* (`services/web/`) or *show*
(`services/runner/`, the units, any path not listed); when `services/runner/lab/` changed, ask the monitor
(`monitor.py allows-build`; any answer but 0 is a hold) and check the room for the build (free space above the monitor's
`critical_free_gb` plus 1.5 times the lab's image), then build the lab's image with the labels `agent-percent.project=1`
and `agent-percent.lab-tree=<tree>` and `--pull=false` while the old show runs, the old image kept as `:previous`;
copy the results for `results-check` (every entry is copied, skipped as `results-check` skips it, or named as not copied; a file is opened without following a link or waiting, large ones are linked only after they open); write `results/updating`; wait for an idea under way, up to `IDEA_LIMIT` (10 min),
after which the stop ends it and the agent keeps it as "Cut off by an update."; install the units of the target and
`daemon-reload` when one changed; switch the clone; restart through units only (*show*: stop the page, start the
stand-in, restart the show, start the page; *page*: start the stand-in, restart the page; *nothing*: none); check the four
health parts within 120 s; then record, prune the project's dangling images (`--filter label=agent-percent.project=1`)
and close old alarms, or roll back.

**Health**, one try every 5 s for 120 s after the show's unit is active: (a) the page answers 200 under its host name
with the real page's marker header (`X-Agent-Percent: page`), never the stand-in's; (b) `/story` answers JSON and
`/picture` delivers a whole JPEG; (c) the lab's container runs the image its tag names, labelled with the tree of
`services/runner/lab` at the deployed commit (*show* only); (d) `/version` reports the deployed commit as `head`, and as
`started` for *page* and *show*. Every probe has its own time limit and size cap; a failure names its part only.

**Rollback**, when a part fails: the commit goes on the failed list and is never deployed again by itself (a newer merge
deploys normally); the clone goes back to the last commit that passed a health check, not to the one before; the same
restarts and the same check run again, and an alarm names both commits and the ticket. When the rollback fails too, or
there is no good commit (the first deploy checks the running commit first and takes it as the good one when it passes),
the stand-in says that the update failed, the alarm is critical and nothing more is tried. When part (a) failed on both
commits, the alarm says that the settings may have changed: run `deploy install` again after any change to `~/show.env`.
A rollback does not undo what a new version wrote into `results/`. A deploy that died half-way left `results/updating`
behind; the next run, holding the lock, finishes it or rolls back, with an alarm.

**The viewer** gets the stand-in (`services/web/live/updating.py`, unit `agent-percent-updating`) from the moment the page
stops until it is back: 200 with `Retry-After`, a page that reloads every 10 s, `/story` and `/level` answer
`{"updating": true}`, and an open page says so and reloads only when `started` of `/version` changes. It answers fixed
routes with fixed bodies, every other path a fixed 404, reads a request within 5 s and 8 KB, and writes nothing of a
request anywhere. The page runs in a unit of its own (`agent-percent-page`); the two units conflict, so starting one
stops the other. Neither binds the port itself under its unit: the socket unit `agent-percent-page.socket` holds it, and
both take it from the service manager, so a request that comes while one hands over to the other waits in the queue and
is answered by the next one, never refused; on its stop each takes no new request and finishes the ones under way. `show stop` closes the port with the page, except while the deploy updates
the show (`results/updating`), when the stand-in keeps it. `show start` restarts the page's unit once a film is stored, so the monitor's remedy for a dead page
(a restart of the show) reaches the page; while that unit is not installed, `show start` starts the page itself as
before. While `results/updating` is there, the monitor restarts nothing.

**The record.** Each deploy that changes something, and each hold (once, not per poll), leaves one record in
`~/.local/state/agent-percent-deploy/deploys.jsonl` (1 MB, two old copies) and the last 50 in `results/deploys.json`,
served at `/deploys`: start and end in UTC, the commits before, targeted and after, the ticket key (`AP-<n>` from the
merge subject only), the group, what was restarted, seconds of the stand-in, the idea (none, ended, cut), each health
part, the rollback, the verdicts of `public-check`, `downtime` (from the deploy's own probe log of one sample a second,
the stand-in counted as 503) and `results-check`, the image's size and the free space. What the snapshot of the results
could not copy is named in `checks.not_copied` (at most 20 paths under the results folder, `\xNN` for odd bytes, each cut at
200 characters) with its count in `checks.not_copied_count`; a comparison of less than the results is `not-run`, never `ok`
(`failed` still wins when a loss is found in what was copied). Both are `null` when no snapshot was taken, and after a
rollback they stay with `results_check` `null`. Nothing else: no host name,
address, login, path or text from outside. A poll that finds nothing new writes only the time of the last poll. The
record waits for the foreman's login (`admin/requests/2026-12-14-foreman-github-login.md`) to be written into `runs/`;
the server pushes nothing until then.

**What it may act on.** Its names come from its own settings file `~/deploy.env` (mode 600, three values copied from
`~/show.env` by `deploy install`: `AGENT_PERCENT_HOST`, `LAB_NAME`, `AGENT_PERCENT_PORT`) and the unit prefix
`AGENT_PERCENT_UNITS`. A clone marked `agent-percent.checkout=show` acts only on the public port 8018, lab
`agent-percent-lab` and units `agent-percent-*`; a clone marked `test` only on others, so a test deploy beside the show
(another clone, port, `LAB_NAME` and unit prefix) never touches the public ones. The strict forms are
`services/runner/guard`'s.

### The limits

Starting values; a change names its reason in a run record. Inputs the deploy did not write itself are marked
(outside). Each case is a test in `test_deploy.py` and a mutation in `seen_to_fail_deploy.py`.

| Limit | What runs against it | How it is kept |
|---|---|---|
| L1 a merge is deployed within ten minutes | the 5 min poll and `AccuracySec=10s`; `ls-remote` or `fetch` that hangs or answers garbage (outside); a deploy that holds the lock | `ls-remote` 30 s, `fetch` 60 s, then "unreachable"; one line of 40 hex and `refs/heads/main` or nothing; a held lock ends the run at once and the next poll takes the merge. A running deploy delays the next one by its own length, at most 4200 s (fetch 60 + build 600 + idea 600 + two times a show restart 1020, its health 120 and three unit steps 180, + 300): `TimeoutStartSec=4200` |
| L2 only what changed restarts | an unlisted path, a rename, a very long change (outside) | an unlisted path restarts the show; renames count on both sides; a list over 1 MB counts as everything |
| L3 the idea's wait, 10 min | an idea that never ends; an open idea of a dead agent; a huge or broken `ideas.jsonl` (outside); a clock step | the monotonic clock; no wait when the pid file names no live agent; only the last 64 KB are read, a broken last line is no idea |
| L4 the health check, 120 s after the unit is active | a probe that hangs, a slow or endless answer, a huge picture (outside); a daemon that hangs; a unit stuck starting | 3 s and 2 MB (4 MB for the picture) per request, a deadline for the whole request; 10 s per `docker` call; the wait for the unit is bounded by its own start limit |
| L5 the monitor's cost | a full history, many checkouts and scratch entries | a round under a stated budget in `test_deploy.py`; the hour on the server is AP-46's (F1, F8) |
| L6 no name, address, login or path in an output | the merge subject (outside), error texts of git, docker and systemctl (outside), the settings | every output is built from fixed words; the test plants known values of each kind in every input and scans every output |
| L7 no build, no pull under a hold | the monitor's answer 1, 2 or none; the show's own marker | every answer but 0 holds; the build has `--pull=false`; a rollback builds nothing and uses `:previous` |
| L8 only the named lab | odd spellings of the names (outside: the settings) | the guard's strict forms; the mark and the names go together |
| L9 rollback once, to the last good commit | growing lists, a gone commit, a first deploy | 200 commits each, main's failed head never dropped; a gone commit is skipped; the first deploy checks the running commit |
| L10 the public record | 288 polls a day, a long hold | no record for nothing new; one per hold; 1 MB with two old copies; 50 on the page |
| L11 only the project's images pruned | tagged, unlabelled or used images | `docker image prune --filter label=agent-percent.project=1`, never `-a` |
| L12 the stand-in, a server viewers reach | slow clients, long requests, odd paths (outside) | 5 s and 8 KB for a request head, 1 KB for its line, 64 at once; fixed routes; nothing echoed |
| L13 the board status: a pushed move on the page within 15 minutes, and nothing but the column (AP-61) | GitHub's interface or the repository slow, refusing (403, 429) or answering garbage (outside); many branches; a dead timer; a clock step | a run every 5 min, a deadline of 120 s for the whole run (30 s list, 60 s fetch, 10 s for each wait and 30 MiB a call, 30 pull requests in each, so that the longest descriptions fit); at most 3 calls a run and, after a refusal, none until it is allowed, at most an hour; names only, matched in full; any failure writes a failed file at once, and the board tool ignores a file that is failed, older than 12 min, from the future or of any other word; the store is made again above 64 MB; `known.json`, at most 1,000 branches and 256 KB, remembers each branch's pull request, and one that cannot be used counts as empty (AP-69). Not held: the first run, or one after a lost memory, needs one run for each old branch, new branches first; a third new branch pushed at once can pass 15 minutes; while outsiders keep both lists turning over faster than a run, the same first branch can take the question every time and the others show `main`'s column. Measured on the live page, one push at a time, by board-lag (AP-63) |
| L14 a unit that a merge adds is in place, its timer on, in the first run after the deploy that took it (AP-68) | a script that knows only the units of its own commit; a unit folder that cannot be written, a reload or an enable that fails or hangs (outside); a run killed half-way; a lost or damaged `units.json`; a person who turned a timer off | every run looks at the units before anything else; 20 s for the reload and for each timer; a failure ends the run with 1 whatever else it did, leaves one record and one alarm per commit, and every poll tries again; nothing is restarted or rolled back for it |

### How a unit that a merge adds gets installed and enabled (AP-68)

By itself, with no step by hand. `deploy` holds the lists: a unit file in `UNIT_FILES`, its timer also in `TIMERS`; a
unit in neither list is never touched.

1. The poll after the merge deploys it, but with the script from before the merge, whose lists lack the new unit.
2. The next poll, five minutes later, runs the merged script. Every run starts by looking at the units of the
   checked-out commit, also when nothing is new, `main`'s newest commit failed, a hold is on or the repository does not
   answer. It writes a file that is missing or differs, reloads the manager and switches the new timer on
   (`enable --now`). It restarts neither the show nor the page and runs no health check; the first deploy of a merge that
   adds a unit under this folder still restarts the show once (L2). A new service that no timer starts is installed, not
   enabled.
3. Every later poll finds all in place, calls nothing and writes only the time of the poll.

So the timer is on about ten minutes after the merge, plus the length of a deploy that was running when it landed. When
its first run comes after that is the timer's own business.

- **Told as:** `units-installed` in the record when something was put in place. When something could not be, the output
  says "the units of ... are not all in place" and what is wrong, the run ends with 1 (also when it is held or the
  repository does not answer), the record says `units-failed` and `deploy brief` shows an alarm, both once per commit.
  Every poll tries again; the alarm goes when it works.
- **To turn a timer off for good:** disable it with `--now`, or only stop it until the server restarts. The deploy
  switches each timer on once and keeps that in `units.json` in its state folder, so it stays as you left it. If that
  file is lost, each timer is switched on once more, with a record; the deploy's own timer and the monitor's never are,
  only `deploy install` switches those on. `deploy install` switches every timer on.
- **To change a unit on the server for good:** use a drop-in (`systemctl --user edit`). A change in the installed file
  itself is written back at the next poll.
- **A unit that a merge removes** stays installed and may keep running: such a merge needs its own step to disable the
  timer and delete the files. Added again later, its timer is switched on again.
- **A commit on the failed list** gets no units: they come with the next merge that passes.

### Install, and the cutover to the deploy (AP-46 runs it on the live show)

`deploy install` writes `~/deploy.env` (mode 600, never printed, created with its mode before any value is written),
installs the units of the deploy, the page and its port's socket, the stand-in, the monitor, the board status (AP-61)
and the development state's exporter (AP-77) from the checkout into `~/.config/systemd/user` (the checkout's path and
the show's port filled in), reloads the manager when one changed and enables the timers of the deploy, the monitor, the
board status and the development state; a second run changes nothing. A test requires every unit file here to be
installed, except those `NOT_YET_INSTALLED` in `deploy` names with the open ticket that installs them (none now). The
exporter writes `dev-state.json` into its markers folder (the user's state folder, `agent-percent-dev`), and the page's
`/dev-state` finds the same folder by the same rule (AP-82). No live unit, no `~/show.env` and no drop-in sets
`AGENT_PERCENT_DEV_STATE`: `deploy install` writes only the keys of `SETTINGS_KEYS`, so both take the default. Only a
test render gives the page and the exporter the same test markers folder (AP-77). Run it again after any change to
`~/show.env`. These are
the steps of AP-23's setup script to take over. On this server, in this order:

    ~/show/agent-percent/infra/prod-server/show-checkout          # the show's checkout at AP-24's merge; the show restarts and starts its page itself, since no page unit is installed yet
    ~/show/agent-percent/infra/prod-server/deploy install         # the settings, the units and the two timers; nothing is restarted
    systemctl --user list-timers agent-percent-deploy.timer agent-percent-monitor.timer
    loginctl show-user "$(id -u)" --property=Linger              # Linger=yes: the timers survive a restart

The page moves into its own unit at the first restart of the show after that: the next *show* deploy, or the monitor's
remedy. Until then a change of the page alone restarts the show too, since the page still runs inside it. In that first
restart the deploy stops the old page itself (the process named in `results/page.pid`, only if its command line is the
page's) just before the stand-in takes the port, so the stand-in answers through the show's restart as in every later one.

Test names (AP-24's build, `test_deploy_live.py`): a clone marked `test`, its own `show.env`, and `SHOW_ENV`,
`DEPLOY_ENV`, `AGENT_PERCENT_UNITS`, `AGENT_PERCENT_DEPLOY_STATE`, `AGENT_PERCENT_MONITOR_STATE` and
`AGENT_PERCENT_MONITOR_HOME` (a home of its own for the monitor's unit, so that it sends no push) and
`AGENT_PERCENT_BOARD_STATE` (the board status's own folder, written into every unit) in the environment of
`deploy install`. A test install gives the exporter's unit and the page's unit, and no other, the same `AGENT_PERCENT_DEV_STATE`, a
markers folder `dev` in the test's deploy state folder, so that a test copy never takes the live exporter's lock nor
reads the live markers, and the test page serves the test exporter's file; a live install names none.
To remove it: `systemctl --user disable --now agent-percent-deploy.timer agent-percent-monitor.timer agent-percent-board-status.timer agent-percent-devstate.timer`,
then remove the unit files and reload.

### The development state (AP-25, AP-77)

`agent-percent-devstate.timer` runs `tools/devstate.py export` from the show's checkout every 20 s, a short job
(`TimeoutStartSec=15`, `Nice=10`, idle I/O) that writes `dev-state.json` into its markers folder, which the page serves at `/dev-state`.
Nothing the exporter writes lies under the show's results folder. The deploy installs both units and switches the timer on once, at the poll after the poll that took the
merge of AP-77; that merge restarts nothing (its paths are all of group `nothing`, a test holds them to it).

- **Its settings** live in a drop-in of `agent-percent-devstate.service` that the coordinator writes by hand, mode 600:
  the development repository, the folder the development sessions work in, and the page's public host name. They are
  never committed, and nobody prints the drop-in (no `systemctl --user cat`, no `show -p Environment`, no `cat`); check
  it only by its mode and by `/dev-state` showing a known state. Without it the page says that the state of development
  is not known. The deploy never writes or reads drop-ins.
- **To stop it for good:** `systemctl --user disable --now agent-percent-devstate.timer`. `units.json` keeps it off at
  every later poll, also when a merge changes its files. The timer is not one the deploy leaves to `deploy install`
  alone, so if `units.json` is lost the next poll switches it on once more, with a record: disable it again then. A stop
  that holds without that note is a merge that takes the timer out of `TIMERS` (or into `BY_HAND`) in `deploy`.
  **`deploy install` undoes the stop:** run by hand, for example after a change to `~/show.env`, it switches every
  timer of the deploy on again, this one included (also a `BY_HAND` one). After it, disable the timer once more.

### The board status (AP-61)

The live page's board shows a ticket in progress or in review as soon as its own branch is pushed, not only once it
is merged. The script board-status beside this file runs every five minutes under its own user timer, installed by
the deploy, and never in a terminal. It reads the public repository with no login: the names of the branches
`agent/AP-n-topic`, the file names under `board/` on each (a blob-less fetch into a bare store of its own, so no
file's content is on the server) and, from GitHub's public interface, the state of the pull requests. It writes
`columns.json` into its state folder, `~/.local/state/agent-percent-board` (mode 700, outside every checkout, not in
Git), and the page's board tool lays those columns over `main`'s. Titles and texts stay `main`'s. When the file
cannot be used, the page shows `main`'s columns and says that statuses may lag. Its journal holds fixed words only:
"board status: read N branches" or "board status: unreadable (fetch)" and the like; `large` means that GitHub's answer was
above the limit, `api` that it never came or was broken. A second file there, `known.json`, is the job's own memory of
each branch's pull request (AP-69, `docs/decisions/2026-12-21-board-status-remembers-branches.md`). It can be deleted at
any time: the job then asks about the old branches again, one a run. The rule and its numbers are in
`docs/decisions/2026-12-18-board-columns-from-pushed-branches.md`; its limit is L13. Its first install restarts the show once, because its units are under this folder
(the decider's ruling 1).

#### Measuring the lag (AP-63)

The script board-lag beside this file times one pushed move of a ticket to the live page's board. It is read-only and
light: it asks the user manager whether `agent-percent-board-status.timer` is active and enabled, then reads the page
on loopback every 30 seconds, its own HTML and `/board`, and renders that answer with the page's own Lab script under
`node`, with the hand-made DOM that the show's tests use (`LAB_NODE` in `services/runner/test_show.py`, read, never
imported). The page reaches `node` through an inherited pipe, so the check writes no file. The ticket counts only when
its rendered row names the column and the answer says the columns come from the branches. It fails above 15 minutes
from the push time it is given, and it prints fixed words, numbers, the key and a commit hash only. One read with no
time is its `--look` form. Its tests, with each case seen to fail, are `test_board_lag.py` and `runs/AP-63/seen_to_fail.py`.

Its limits: it measures one push, not a lasting watch; a third new ticket branch pushed in the same minutes can pass
15 minutes (L13), so a measurement is made when no other ticket branch is pushed and nothing is merged; and a Lab
script that `LAB_NODE` no longer fits gives "cannot render" with exit 2, which is no result at all, neither a pass nor
a fail of the board status.

## Checks that print no public name and no home path (AP-43)

Every command of this README that prints is safe on a screen that may be on air. Each of these reads what it needs and
prints a number or a verdict, and `test_readme_commands.py` runs every command of this README against test values and
fails when one appears. It reads three shapes: lines of indented blocks, lines of fenced blocks and inline code spans.
Each is run, or listed in the test with its reason (named in prose and not told to run, a placeholder whose runnable
form is in a block, or a fragment that is not a command); a single word that is not a script of `infra/prod-server/`
or `services/runner/` is not a command. A command written any other way (in an image, a link's text) is not read.

| Command | Prints |
|---|---|
| `infra/prod-server/public-check` | the HTTP code the page answers with under its public name (the first of the list, never printed, not even by an error); `name not set`, exit 2, when there is none |
| `infra/prod-server/downtime <log>` | seconds the page was down, from the watcher's log: any code but `200` is down, every outage counts from its first failed sample to the next good one, a log across midnight is right; a step back of the clock of up to 12 hours (summer time ending, an NTP step) counts as no time and is noted as `clock stepped back N times`, a longer one is midnight; a log that ends down exits 1 with `still down`; a time that is not one (`99:99:99`), an odd byte, or a log that is not a regular file is refused, exit 2, without quoting it |
| `infra/prod-server/results-check <old> <new>` | `ok` and counts, or `FAILED` and names of files: every old file is in the new folder unchanged, each `.jsonl` is the start of the new one, the best attempt at the start (`best.json` of the old folder) is an event of the whole `story.jsonl` (the page's `/story?after=0` shows only the last 400 events, so a check on the page would give another answer an hour later), and the new folder's `best.json`, which the running show may move on, is one too; an entry that cannot be read is `FAILED unreadable`, and a link, a pipe or a socket in the old folder `FAILED not a regular file`, never followed; the deploy's old folder is a snapshot that names what it could not copy (`checks.not_copied`) |
| `infra/prod-server/show-log [lines]` | the service's state and the last lines of its journal, without the lines that hold any public name in any letter case, with `host` for the machine's name and `~` for the home folder; `name not set`, exit 2 and nothing shown when there is no name |
| `infra/prod-server/public-name` | not run by a person: it prints the public names for the two scripts above, which read the settings (`~/show.env`, or `SHOW_ENV`) through it alone; a name that is not a host name, or a settings file that is not a regular file, counts as no name |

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
