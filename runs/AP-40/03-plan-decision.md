---
ticket: AP-40
stage: plan
role: decider
result: approved-with-conditions
commit: 73bce0eb4a47661b1a875e7f8eb949e7efebf413
model: claude-opus-5-5
tokens_in:
tokens_out: total 70481
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The plan `runs/AP-40/01-plan.md` is approved with nine conditions. It covers every Definition-of-Done item with a check
that is seen to fail. Its clean-up stays inside the project's own, unpublished things, and its alarms carry only fixed
words, a kind, a level, a number and a time. One defect has to be fixed in the build: the 3 GB absolute disk level,
applied to "either filesystem", would hold `/tmp` (1.9 GB in total) at critical all the time (condition 1). On the
three questions: the outbox reading stands, the build cache may be pruned at critical with an age filter, and a
`server` kind is added to the request template.

## What was done

Read `docs/workflow.md` (the decider and the roles), `.claude/rules/RULES.md`, the ticket `board/backlog/003-AP-40.md`,
`docs/decisions/2026-12-15-alarms-through-ntfy.md`, `board/backlog/001-AP-41.md` and the plan. To test the plan's
claims, read `services/runner/show`, `services/web/live/serve.py`, `.gitignore`, `.claude/settings.json` and
`docs/templates/human-request.md`, and searched the repository for code that reads the request `kind`.

### Definition of Done against the plan

| DoD item | Covered by the plan | Note |
|---|---|---|
| measured by script, every part named | yes | standard-library script, no model client, checked with `grep` |
| written intervals | yes | 1 minute for the cheap probes, 15 minutes for the costly ones |
| ≤ 1 % of one core, measured over an hour | yes | `getrusage` of itself and its children, plus the container daemon's delta; method goes into the record |
| own user, nothing of the other project | yes | `statvfs` and `/proc` totals only; `du` only on the project's own roots |
| one configuration file, starting values | yes, with a defect | condition 1 |
| alarm text, since, action, self-clearing | yes | |
| refuse builds and films at critical, seen to fail | yes | the film hook waits for AP-22; condition 6 |
| clean-up keeps published and outside files | yes | conditions 2, 3, 4 |
| clean-up recorded | yes | kind, count and bytes; never an outside path |
| not enough or not ours: raise, do not act | yes | measured through the lab's cgroup share |
| page restart once, second failure to a human | yes | condition 6 |
| admin session shows alarms first | yes | `SessionStart` hook; condition 7 |
| page line (AP-25, AP-32) | yes, for now | `/alarms` until AP-25's state file exists; that hand-over is named |
| one request per condition | yes, through the outbox | question 1, condition 5 |
| nothing private in alarm, page, request or message | yes | known test values of every kind, plus `tools/check_private.py` |
| ntfy, one message per change, push off without a topic | yes | condition 8 |
| failed push retried and counted | yes | three tries at most |
| capped history and logs | yes | 20 MB, thinned to hourly |
| timer that survives a restart, installed by AP-23 or written in `infra/` | yes | linger is on |
| described in `docs/` | yes | `docs/monitoring.md` |

### Can the clean-up ever delete something that is not ours, or that is published?

Not as planned, provided conditions 2 to 4 hold. Each candidate is `lstat`ed, resolved with `realpath` inside an
allowed root, owned by the user and not a link, and a film is deleted only when it is not in the published list. The
gaps the plan leaves open are a missing published list, a scratch root that others can write to (a `/tmp` race), and
`docker image prune` sent to a daemon other than the user's rootless one. The conditions close each of them. The hold
marker goes into `services/runner/results/`, which `.gitignore` excludes (`services/runner/results*/`), so it makes no
local change of the kind AP-41 refuses. `serve.py` serves fixed routes only, so the marker is never published.

### Can an alarm disclose anything that helps an attack?

No more than the ntfy decision allows. The message builder takes enumerated fields only: a kind from a closed list, a
level, a number with its unit and a UTC time. The page file and the request texts are built from the same fixed words.
The disclosure check feeds known test values of every kind through the probes' outputs and error texts and must be
seen to fail. A public "disk critical" or "page down" says how the server is doing. The maintainer accepted that in
condition 1 of the ntfy decision ("the kind of alarm, its level, a number and the time"). The HTTP client's default
`User-Agent` names the Python version to the ntfy service; condition 8 replaces it.

### Is every check seen to fail?

Yes. The plan's table names a deliberately broken build for every item except the document, which has no check to run.
The cost check is failed against a 0.01 % limit, which is acceptable. Condition 1 and conditions 3 to 7 each add a check
of their own, and those must be seen to fail too.

### Does anything loosen a rule or need the maintainer (RULES §4)?

No. There is no money, no account, no licence question and no published content to delete. The `SessionStart` hook
adds a check and loosens no guard. The ntfy topic is the maintainer's to write when wanted; push stays off until then,
as condition 3 of the ntfy decision allows. Pruning the build cache deletes something regenerable that the project owns
and never published, so it falls outside §4.

## Rulings on the planner's three questions

**1. Request texts go to an outbox, and the admin session commits them. Approved, and this reading of the DoD item is
binding for review and test.** The monitor cannot write into `admin/requests/` of any checkout. AP-41 refuses to start
a show whose checkout has local changes. A development checkout is shared by agents, and a stray file there lands on
somebody's branch. Committing through a branch and a pull request is what RULES §5 requires anyway. The DoD item
("writes one request in `admin/requests/` from the template, one per open condition and never a second") is met when
condition 5 holds. A rewording by the pm is welcome but not required.

**2. Pruning the project's own image build cache at disk critical, with an age filter. Approved.** The ticket's clause
is "cleans up what it owns". The build cache is the project's, on the user's own rootless daemon, never published, and
rebuilt on demand. Losing it costs build time and no data. It is the cheapest large thing to give up (1.6 GB at 4.7 GB
free), much cheaper than an unpublished film, which cannot be rebuilt. Pruning it loosens no rule (§4 covers published
content) and adds no reach outside the project. The listed kinds remain the only other candidates. The build records
this ruling as the authority for the extra kind (condition 4).

**3. A `server` kind in `docs/templates/human-request.md`. Approved.** It adds a value to a list in a template, a wording
change. No tool parses `kind`: a search of the repository finds the list only in the template. The decision is
propagated as RULES §7 requires (condition 9).

## Conditions (each checkable in the build, review or test record)

1. **Levels per filesystem.** `thresholds.toml` gives the levels for each watched filesystem. The absolute "less than
   3 GB free" level applies only to filesystems large enough for it to mean something; on `/tmp` (1.9 GB) only the
   percentage levels apply. The hold on builds and films follows only the filesystem that holds the container data and
   the films. A test gives a 1.9 GB fake filesystem at 15 % used and shows no alarm and no hold. It is seen to fail
   against the plan's "either filesystem" rule.
2. **The published list fails closed.** When AP-22's published list is missing, unreadable or does not parse, no film is
   deleted and the alarm says the clean-up could not run. A test removes the list and shows every film kept. It is seen
   to fail.
3. **Clean-up only where it helps, only in safe roots.** A candidate is deleted only when it is on the filesystem that
   is critical (`st_dev` matches). A scratch root is used only when it is owned by the user and cannot be written by
   group or others; otherwise the whole root is skipped and counted. Deletion uses `shutil.rmtree` or an equivalent
   that follows no links. Tests cover a root writable by others and a candidate on another filesystem, and each is seen
   to fail.
4. **Order and daemon.** The clean-up deletes regenerable things first, then the irreplaceable ones, oldest first within
   each kind: dangling images (`docker image prune`, never `-a`), the build cache
   (`docker builder prune --filter until=24h`, never `--all` without the filter, never `system prune` or volumes),
   scratch older than a day, and last the unpublished films. Both `docker` calls run only after the monitor confirms
   the daemon is rootless and its socket is the user's own; otherwise they are skipped and counted. A test with a fake
   `docker info` that is not rootless shows no prune. It is seen to fail. The build record cites this decision for the
   build cache.
5. **The outbox reaches `admin/requests/` by one command.** `monitor.py` or a script in `tools/` turns the outbox
   texts into files in `admin/requests/` of a named checkout, from the template, and the admin session runs that
   command. A condition whose request already exists there (by its key, while it is open) gets no second file and no
   second outbox text. A test runs the command twice for one condition and finds exactly one file. It is seen to fail.
6. **No build during a restart at critical.** A restart at page critical while builds are held starts the show from
   the existing image, or, when there is none, refuses in plain words and raises the alarm for a human. It never builds
   or pulls. The monitor writes the hold marker again on every run while held, because `show forget` moves the results
   folder away. A test shows a restart under hold that builds nothing. It is seen to fail.
7. **The session hook can never get in a session's way.** The `SessionStart` hook uses the existing `[ ! -f ] ||` guard
   form, always exits 0 and prints no path. Where no state folder exists (another machine) it prints nothing, not the
   stale line. A test shows silence with no state. It is seen to fail.
8. **A neutral client.** A ntfy POST sends a fixed `User-Agent` (for example `agent-percent-monitor`), carries no tags
   or headers beyond the title and the body, and never puts the topic in output, logs or the brief. The disclosure test
   also asserts on the headers the stand-in receives.
9. **Propagation.** The `server` kind is added to the template's list. `STATUS.md`, `infra/README.md`,
   `admin/README.md` and `docs/monitoring.md` say where the alarms show and how the outbox is committed. The build
   record names the hold-marker file as the interface for AP-22's film writer and AP-24's deploy.

## Evidence

- `.gitignore`: `services/runner/results*/` is ignored, so the hold marker is not a local change of the show's checkout.
- `services/web/live/serve.py`: the routes are fixed (`/`, `/level`, `/story`, `/picture` and the stream), and
  `RESULTS = HERE.parents[1] / "runner" / "results"`. No arbitrary file under the results folder is served.
- `services/runner/show`: `show forget` moves `$results` to `$results-<date>`, so a marker written once would be lost
  (condition 6).
- `docs/templates/human-request.md`: `kind: # money | account | legal | public-content | rule-loosening`. The values
  appear in no tool, so adding `server` breaks nothing.
- `.claude/settings.json`: the existing hooks use `f=...; [ ! -f "$f" ] || python3 "$f"`, the form condition 7 asks for.
- The plan's evidence: `/tmp` is its own 1.9 GB filesystem, so "less than 3 GB free" is always true there (condition 1).

## Decisions and open points

- **Options considered for question 1:** the monitor writes into a checkout (refused: AP-41, shared checkouts); the
  monitor commits and opens a pull request itself (refused: it would need push rights and branch handling in a
  one-minute timer); an outbox and a commit by one command (chosen).
- **Options considered for question 2:** leave the build cache out (refused: it means deleting unpublished films first
  while 1.6 GB of regenerable data stays); prune it without a filter (refused: it would also drop the layers of a
  build in progress or a recent one); prune it with `until=24h` after the dangling images (chosen).
- **Revisit when:** AP-22's published list takes a different form (conditions 2 and 4), AP-24's deploy takes over image
  pruning, the server moves (AP-4), or a pruned cache is seen to slow a deploy past its health check.
- **Urgency, which does not change what is allowed:** the disk is at 88 % with 4.7 GB free, 1.7 GB above critical.
  The plan builds `infra/monitor/` first and adds the AP-22 and AP-41 hooks after they merge. The measuring, alarms,
  ntfy and the image and build-cache clean-up need neither ticket, so they can be built and installed first.
- Nothing goes to the maintainer.

## Workflow observations

- The ticket's absolute disk level was written for one filesystem. The plan applied it to two without checking their
  sizes, and only the plan's own evidence showed the clash. A plan that applies a threshold to more than one target
  should state, for each target, the value the threshold takes there.
- Token counts are not available to this agent.
