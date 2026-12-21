---
title: The resource monitor of the server
status: active
owner: the developer
last_updated: 2026-12-17
---

# The resource monitor of the server

The project runs on a small server that it shares with another project (`docs/decisions/2026-12-15-the-first-server.md`).
A script watches the disk, the memory, the load, the game and the page, warns before something runs out, holds large
writes and cleans up what the project owns. It calls no model. Code: `infra/monitor/monitor.py`; every level is in
`infra/monitor/thresholds.toml`; install steps: `infra/monitor/README.md`. Ticket: AP-40.

## What is measured, and how often

A user timer starts one round every minute, at low processor and disk priority, as the project's user without
administrator rights.

| Every minute | Every 15 minutes |
|---|---|
| free space on each filesystem the project writes to (the main disk and the agents' scratch space) | the project's own disk use by part: container images and build cache (as the container tool counts them), checkouts, results, run records, films, agents' scratch |
| available memory | |
| the 15-minute load average | |
| the game container's processor and memory use, read from its control-group files | |
| whether the show is meant to be on, and whether the page answers | |
| the monitor's own processor time, and that of the container daemon while it is asked | |

Of the other project nothing is read but the totals every user of the server sees (free space, memory, load). `du`
runs only on the project's own folders, and a folder reached through a link is not walked.

## The levels, and what happens at each

| What | Warning | Critical | What the project does |
|---|---|---|---|
| main disk | 85 % used, or the pace of the last six hours reaches critical within a day | 92 % used, or less than 3 GB free | at critical: holds image builds, pulls and new films; cleans up (below); a person when that is not enough |
| scratch space (about 2 GB) | 85 % used, or the pace as above | 92 % used (no absolute level: the space is too small for it) | cleans up old scratch of this project's own, by exact folder name; holds nothing |
| memory | below 10 % available in five readings in a row | | a person, when the game uses less than half of what is in use |
| load | 15-minute average above 8 | | a person, when the game causes less than half of it |
| the game, while the agent rests | above 25 % of one core over ten minutes | | watched (AP-22 keeps it low) |
| room for a lab build (AP-57) | free space below the need of a lab build plus `build_room_margin_gb` (1 GB) | free space below the need: the deploy holds every change of the lab | frees the project's own dangling images by label (below); a person when that is not enough; its level (need plus margin) also ends a hold at critical |
| the page | | no answer to two checks in a row while the show is meant to be on | restarts the show once; a second failure within an hour goes to a person |

An alarm says what was measured, the level, since when and what is done. It clears by itself when the value is back
below the warning level, and the clearing is recorded. A show stopped on purpose is "show off", not an alarm.

### Room for a lab build (AP-57)

The deploy holds a build of the lab (`infra/prod-server/deploy`) unless the free space is above the *need*: the
stricter of the two critical levels of the main disk plus `build_headroom_images` (1.5) lab images. The need is one
function, `build_need` in `monitor.py`, used by the deploy and by the monitor. Above the need the monitor keeps a margin
(`build_room_margin_gb`, 1 GB, about one lab build's cost). Below need plus margin, and not at disk critical (that has
its own clean-up), a round removes the project's own dangling images, at most once in 15 minutes, only while it holds the
deploy's lock without waiting (a deploy that polls then ends as busy; the lock folder is found by the deploy's own rule),
and the `room` alarm warns with a request for a person when that is not enough, before the deploy holds. The deploy asks
once for the same clean-up (`monitor.py make-room --locked`) before it holds. `monitor.py room` and `deploy room` print
the figures and change nothing. The build cache cannot be told apart from the other project's, so no step prunes it.

### At disk critical

1. **Hold.** The monitor writes a hold marker. `monitor.py allows-build` then refuses, so no image is built or pulled,
   and the game's film writer records no new film and cuts a render under way; `show start` builds no image and starts
   from the one it has, or refuses in plain words when there is none. The hold ends when the free space is back
   above the room a lab build needs plus its margin (the `room` level above), and never while the disk is critical or
   while a pace warning says it fills toward critical; the warning and critical levels are unchanged
   (`docs/decisions/2026-12-17-disk-hold-ends-at-room-level.md`, `runs/AP-57/07-plan-decision.md`). The monitor
   judges the end with the image size it last measured (1 GB when it has none) and asks the container daemon nothing;
   the deploy measures the image again before it builds.
2. **Clean up what the project owns**, regenerable things first and the oldest first within each kind, until the disk
   is 1 GB below critical: dangling container images of the project (found by the label `agent-percent.project=1`; the daemon may hold
   the other project's images too, and the build cache has no label, so it is never pruned: AP-57); the agents' scratch
   folders of this project's own, by exact folder name, whose newest file is older than a day. Under the user's scratch
   root, only the folder named after a checkout listed in `scratch_checkouts` is this project's; every other entry
   there, the agent tool's own and folders whose names only look like this project's, is kept whole (AP-57). Only on the user's own rootless
   container daemon, only folders of the user that nobody else can write to, only files on the full filesystem, never
   through a link. Films are never deleted by the monitor: the lab keeps its own (one shown and one being rendered). What was deleted is recorded as a
   kind, a count and bytes, never a path.
3. **Not enough, or not ours:** the monitor does nothing more and asks a person.

## Where an alarm shows

- **The start of every session in this repository.** A `SessionStart` hook runs `monitor.py brief`: request texts
  waiting, then the open alarms in plain words, and "the monitor has not run for N minutes" when it stopped. On a quiet
  server, and on a computer without the monitor, it prints nothing.
- **The page.** The monitor writes one plain line per open alarm, for example "disk nearly full: the lab records no new
  films and builds no images", with no figure. The development state's exporter (`tools/devstate.py`, AP-25) copies
  each line into `dev-state.json` only when it is one of the sentences this monitor can write, at most 10, and the
  Agentic Lab shows them under the development line. A file older than 300 s, or one that cannot be read whole, shows
  as "The resource monitor has not reported lately: alarms may be missing."; a missing file shows nothing. The page
  never reads the state folder itself, and has no route of its own for alarms.
- **A request for a person.** A condition that needs a person gets one text from `docs/templates/human-request.md`
  (kind `server`) in the monitor's outbox, never a second while it is open; a return adds a "seen again" line. The
  admin session runs `python3 infra/monitor/monitor.py file-requests <checkout>`, which writes the files into
  `admin/requests/` of that checkout after the private-data check, and commits them on a branch through a pull request.
- **ntfy.** One message per change of state (opened, raised to critical, back to normal) to the maintainer's ntfy
  topic (`docs/decisions/2026-12-15-alarms-through-ntfy.md`). A message holds a title from fixed words, such as
  "Agent% disk: critical", and a body with one number and the time in UTC, such as "93 % used, 17:30 UTC"; nothing
  else, and the client sends no header beyond the title. The topic is one line in a file of the user's own
  configuration folder, never in the repository and never printed; without it push is off and everything else runs. A
  failed message is tried at the next two rounds, then dropped and counted.

No alarm, page line, request, message, brief or log holds a host name, address, port, login, path outside the
repository, service or container name, error text or token: every one is built from fixed words, a kind, a level, a
number and a time.

## What it keeps

A state folder outside every checkout (the user's state folder), capped at 20 MB: minute readings for two days, then
hourly averages, one file a month, the oldest removed first; its own logs rotate at 1 MB with two old copies. The cap holds against odd input as well: if the minute readings alone are past it, the oldest of them go first. A file of
the folder that holds something of the wrong shape (a damaged state, a line that is no reading) is not allowed to stop
the monitor: the damaged part starts from empty and the log says so in plain words. One round runs at a time (a second
one says it skipped and ends), and no single command of a round may outlast the unit's five minutes. The hold
marker is also written in the show's results folder, which Git ignores; it is the interface for AP-22's film writer
and AP-24's deploy.

A file another program reads (`alarms-public.json`, `state.json`, the request texts in the outbox and the files filed in
`admin/requests/`) is written whole or not at all: `write_whole` writes `<name>.tmp` beside it and renames it, so a
reader meets the previous file or the new one, never half of one (AP-48). Appends and the hold markers are not written
this way; `runs/AP-48/07-build.md` says why.
