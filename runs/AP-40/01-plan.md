---
ticket: AP-40
stage: plan
role: developer
result: done
commit:
model: claude-opus-5-5
tokens_in:
tokens_out: total 77220
started: 2026-12-15
ended: 2026-12-15
---

## Summary

A Python script with no model call (`infra/monitor/`), started every minute by a systemd user timer, measures disk,
memory, load, the lab's processor use and the page; thresholds live in one file; at disk critical it holds image builds
and new films and deletes only the project's own unpublished films, old scratch and dangling images. Alarms reach the
admin session, the page, a request outbox and ntfy, built only from fixed words, a kind, a level, a number and a time.
The build waits for AP-41 and AP-22 to merge for the three hooks that touch their files; nothing goes to the maintainer.

## What was done

Read the ticket, its pm record, the ntfy decision, the first-server decision, the push request, the token budget,
AP-22, AP-24, AP-41, AP-25 and the show's code. Checked the server with harmless commands (Evidence). No code written.

### Where it lives

`infra/monitor/`: `monitor.py` (standard library only, Python 3.14 is on the server), `thresholds.toml` (the one
configuration file), `agent-percent-monitor.service` and `.timer`, `test_monitor.py`, `README.md` (install steps
until AP-23's script takes them over). It runs from the show's own checkout of `main` (AP-41). Everything it writes
at run time goes to a state folder outside every checkout (the user's XDG state folder); nothing is written into a
Git checkout, because AP-41 refuses to start a show whose checkout has local changes and development checkouts are
shared by agents.

### What is measured, how often (all by script)

| Every minute (cheap) | Every 15 minutes (costly, at `nice 19` and idle I/O) |
|---|---|
| free space (`statvfs`) on each filesystem the project writes to: the one holding the home folder, the container data and the show's checkout, and the one holding `/tmp` (agents' scratch); used % and free bytes | disk use by part: container images and build cache (`docker system df`, from the user's own rootless daemon, no walk of its folder), films, results and put-away results, agents' scratch, run records and checkouts (`du` on the project's own folders only) |
| memory: `MemAvailable / MemTotal` from `/proc/meminfo` | |
| load: 15-minute average from `/proc/loadavg` | |
| lab processor: the delta of `usage_usec` in the lab container's cgroup `cpu.stat` (path found once with `docker inspect`, then read as a file; no `docker stats`) | |
| show and page: the show's user unit state (`systemctl --user is-active`), the lab container running, and an HTTP GET of the page on the loopback with a 3-second timeout | |
| its own cost: `getrusage` of itself and its children, plus the CPU delta of the user's container daemon around its calls | |

Nothing of the other project is read beyond what `statvfs`, `/proc/meminfo` and `/proc/loadavg` show every user; no
`du`, `ps` or file listing outside the project's folders.

### Levels (`infra/monitor/thresholds.toml`, the starting values of the ticket)

- disk **warning**: 85 % used, or the linear pace of the last six hours reaches critical within 24 hours
- disk **critical**: 92 % used or less than 3 GB free (either filesystem)
- memory **warning**: below 10 % available in five readings in a row
- load **warning**: 15-minute average above 8
- lab **warning**: above 25 % of one core averaged over ten minutes while the agent rests (AP-22)
- page **critical**: no answer in two checks in a row while the show's unit is meant to be on (active or failed);
  a unit stopped on purpose (inactive) is "show off", not an alarm
- clearing: a value back below the warning level closes the alarm; the clearing is recorded

### What happens at disk critical

1. **Stop writing large things.** The monitor writes a hold marker in its state folder and one in the show's results
   folder (the only place the read-only lab container can see). `show start` and AP-24's deploy command ask
   `monitor.py allows-build` and build or pull no image while it is held, saying so in plain words; the lab's film
   writer (AP-22's code) records no new film while the marker exists. Both resume when the disk is below the warning
   level and the markers are removed.
2. **Clean what the project owns, oldest first**, until the disk is 1 GB below critical or nothing is left:
   films in the films folder that are not in the published list (AP-22 keeps it; the record run is always in it);
   folders in the user's own scratch root whose newest file is older than a day; the user's own dangling images
   (`docker image prune` without `-a`, on the user's rootless daemon, which holds only this project's images).
   Every deletion is `lstat`ed: inside an allowed root after `realpath`, owned by the user, not a link, not published;
   anything else is skipped and counted. Each run writes what it deleted (kind, count, bytes, never a path outside the
   repository) to a capped clean-up log.
3. **Not enough, or not ours.** When the clean-up cannot bring the disk below critical, or memory or load is high while
   the project's own share (the lab's cgroup) is under half of it, the monitor does nothing more and raises the alarm
   for a human (below).

Open point for the decider: the build cache is 1.6 GB today and is the project's own; adding `docker builder prune
--filter until=24h` to the clean-up would free most of it. The ticket does not list it, so the build adds it only on
the decider's yes.

### Page critical

Two failed checks with the unit meant to be on: `systemctl --user restart agent-percent-show` once, recorded with the
time. A second failure within an hour is not restarted; it raises the alarm for a human.

### Where an alarm appears

- **Admin session:** a `SessionStart` hook (`.claude/settings.json`) runs `monitor.py brief`, which prints the open
  alarms in plain words, "the monitor has not run for N minutes" when its file is older than five minutes, and nothing
  at all otherwise, so a quiet server costs no tokens. `admin/README.md` says so.
- **The page:** the monitor writes `alarms-public.json`, a list of plain lines such as "disk nearly full: the lab
  records no new films". Until AP-25 builds the state file, `serve.py` serves it at `/alarms` and the page shows one
  line per open alarm; AP-25 and AP-32 take it into their state file when they are built.
- **Requests:** a condition that needs a human gets one request text from `docs/templates/human-request.md` in an
  outbox in the state folder, keyed by the condition; the same condition never gets a second one, and a reopening adds
  a "seen again" line to the same text. The brief shows the outbox first; the admin session (later the foreman) commits
  it to `admin/requests/` through the normal branch and pull request. The request template has no `kind` for a server
  condition; the build adds `server` to its list (a wording change).
- **ntfy:** one POST per change of state (opened, raised to critical, cleared) to `https://ntfy.sh/<topic>`; the base
  address can be set for tests to a local stand-in. **The topic is supplied outside the repository**: one line in a
  file under the user's own configuration folder, mode 600, written by the maintainer or in an admin session; the
  monitor never prints it, and `monitor.py brief` says "push on" or "push off". With no topic, push is off and
  everything else runs.
- **What a message may say**, and nothing else: a title from fixed words, "Agent% disk: warning", "critical" or
  "back to normal", with the kind from a closed list (disk, memory, load, game processor, page); a body with one
  number and its unit and the time in UTC, for example "93 % used, 17:30 UTC" or "down since 17:30 UTC". The
  function that builds it takes only those enumerated fields, so there is no free text to leak: no host name,
  address, port, login, path, service or container name, error text, token or which check failed and how. It is a hint;
  the admin session and the page show the true state.
- **A failed push** is kept and retried at the next two runs (three tries at most), counted in the state, and never
  stops the run or the other channels.

### History and logs

Minute readings (about 200 bytes) for the last 48 hours, then hourly averages in one file per month; when the state
folder passes 20 MB the oldest hourly files go first. The monitor's own log rotates at 1 MB with two old copies, inside
the same 20 MB. About 0.6 MB a day of minute data and 2 MB a year of hourly data are expected.

### How it runs and what it costs

`agent-percent-monitor.timer` every 60 s (`AccuracySec=5s`, `Persistent=true`) starts a `Type=oneshot` service with
`Nice=10` and `IOSchedulingClass=idle`. Lingering is on for the user, so it survives a restart of the server. Expected
cost: one Python start and a few file reads a minute (about 0.1 to 0.2 % of one core) plus a `docker system df` and a
`du` every 15 minutes; no model call, no network but the ntfy POST on a change of state. Measured over an hour from the
cost each reading records (Definition of Done below).

### Definition of Done: the check for each item, and how it is seen to fail

Tests are `infra/monitor/test_monitor.py` (unittest), with the probes replaced by a table of fake readings, temporary
folders for the state, the films and an "other project" folder, and a local HTTP stand-in for ntfy; they never touch
the real unit or the container daemon. CI runs them. "Fail first" means the test is run against a deliberately broken
build and its failure is written in the build record.

| Item | Check | Seen to fail by |
|---|---|---|
| measures by script | a run with fake probes writes one reading with every field; `grep` finds no model client in `infra/monitor/` | removing a field |
| intervals | the reading records which probes ran; the 15-minute probes are skipped on the runs in between | running the costly probe every minute |
| ≤ 1 % of one core | on the server: the sum of the recorded cost over an hour divided by 3600 s, method in the build record | the same sum checked against a limit of 0.01 % |
| own user, nothing of the other project | the unit has no `User=` and runs as the user; a test gives a folder outside the allowed roots and shows it is never walked | allowing that root |
| one configuration file | the levels are read from `thresholds.toml`; changing a value there changes the alarm | a hard-coded level |
| alarm text and clearing | open, raise and clear a disk alarm from fake readings; the record has value, level, since, action, clearing | dropping the clearing record |
| refuse at critical | with a pretended critical disk, `allows-build` refuses and the film writer records no film | a build that ignores the marker |
| clean-up keeps what it must | a published film, the record run, a link to a file outside and a file outside the roots stay; an old unpublished film and old scratch go | a build without the published list or the root check |
| clean-up recorded | the clean-up log names kind, count and bytes freed | not writing it |
| not ours, not enough | fake readings with a small lab share raise a request and delete nothing | a build that cleans on load |
| page restart | two failed fake checks restart once; a second failure within the hour raises a request | restarting twice |
| admin session | `monitor.py brief` prints the open alarms, and the stale line for an old file | an empty brief with open alarms |
| page line | `/alarms` returns the lines; the page shows them (browser check as in AP-18) | an empty list with open alarms |
| one request per condition | two runs with the same condition leave one request text | a build that writes per run |
| nothing private anywhere | known test values of each kind (host name, address, port, login, path outside the repository, unit and container name, error text, token) are put into the probes' outputs and error texts; the test fails if any reaches an alarm, the page file, a request, the brief or a message, and `tools/check_private.py` also runs on those outputs | a build that puts the probe's error text into the alarm |
| ntfy | the stand-in receives one message per change of state and none for an open one; no topic means "push off" and the rest runs | sending on every run |
| failed push | a stand-in that answers 500 gets three tries, the count rises, the other channels still write | an exception that ends the run |
| capped history | writing a year of fake readings and a big log leaves the folder under 20 MB, older readings hourly | a build without thinning |
| timer survives restart | `systemctl --user list-timers` shows it after install; linger is on; written in the record | the timer not enabled |
| described | `docs/monitoring.md` in plain words, no address; `check_private.py` passes on it | n/a (a document) |

### Files that AP-22 or AP-41 also change

- `services/runner/show`: AP-41 adds the checkout check, AP-22 the resting and the films; AP-40 adds one call to
  `allows-build` before `docker build`.
- the lab's film writer (`services/runner/lab/`, written by AP-22): AP-40 adds the check of the hold marker. There are
  no stored films before AP-22, so this hook waits for AP-22's merge.
- `services/web/live/serve.py` and `index.html`: AP-22 adds the viewer presence; AP-40 adds `/alarms` and one line.
- the show's user unit and `infra/README.md`: AP-41 moves the show to its own checkout and writes the upgrade step;
  AP-40 relies on the unit name and adds the monitor's install steps.
- `STATUS.md` and `.claude/settings.json` (a new hook) are shared by everyone.

Order: AP-41 and AP-22 are ranked before this ticket. The build writes `infra/monitor/` first, then rebases on `main`
after both merge and adds the small hunks above; the ticket closes only with all items, so it may wait for AP-22.

## Evidence

Harmless commands on the server, 2026-12-15 17:27 UTC: `nproc` 2; `free -m` total 3814 MB, available 2266 MB, swap
1273 MB used; `df` on `/` 38 GB, 87 % used, 4.8 GB free (above the warning level already, 1.8 GB above critical);
`/tmp` is its own 1.9 GB filesystem, 15 % used; load 3.43 / 3.70 / 5.49; `docker info` says rootless; `docker system
df` images 1.718 GB (805 MB reclaimable), build cache 1.628 GB; `loginctl` Linger=yes; `agent-percent-show.service` is
loaded and inactive (stopped while another ticket held the show); no project timer exists yet.

## Decisions and open points

- Requests are prepared in an outbox and committed to `admin/requests/` by the admin session, not written into a
  checkout by the monitor. The ticket says "writes one request in `admin/requests/`"; the decider rules whether this
  reading stands or the pm rewords the item.
- Build cache clean-up: on the decider's yes only (above).
- The hold marker in the show's results folder is the interface AP-22's film writer and AP-24's deploy read; AP-24's
  record should name it.
- To the maintainer: nothing. No money, account, licence or loosening is involved; the ntfy topic is the maintainer's
  to write when wanted, and push is off until then (decision condition 3).

## Workflow observations

- The disk was 87 % used while this plan was written, up from 84 % earlier the same day; at that pace it reaches
  critical within about two days, so the build should not wait long behind AP-22.
- Token counts are not available to this agent.
