---
title: The worker pool
status: active
owner: the developer
last_updated: 2026-12-22
---

# The worker pool

`infra/worker/pool.py` runs jobs on the maintainer's worker PCs the way their guide, [`README.md`](README.md), says,
and on the server when no worker answers. The guide is the maintainer's text and the contract; this file is the pool's
own: its commands, the choices the guide leaves to the project, and for each rule of the guide the check that holds it
(AP-64). Standard library only. The first job on a real worker is AP-65.

## Commands

`python3 infra/worker/pool.py <command>`:

| Command | Does |
|---|---|
| `workers` | asks every registered worker and prints one line each: its name, `usable` or why not (`no answer`, `refused`, `not one JSON object`, `enabled false`, `too little free disk`, `too few free cores`, `too little memory`), free cores, memory and disk against its limits, and whether the maintainer is at the desk |
| `submit <folder> --cpus N --memory 8G --disk 20G --runtime 2h [--heavy] [--cache NAME]` | checks the folder (it needs a `run.sh`, and nothing secret, below), copies it into the pool's state, records the job as waiting and prints its id. All four sizes are declared; `--heavy` says the job starts a container or builds an image; `--cache NAME` marks `cache/NAME` as used when the job starts |
| `tick [--heavy-slot held]` | one round: ask every worker, poll their jobs, fetch, count, declare lost, tidy, keep the cache under its budget, place waiting jobs, start a job on the server when no worker answers |
| `run <folder> <sizes> [--heavy] [--heavy-slot held]` | `submit`, then a `tick` every `TICK_SECONDS` until the job ends; ends with the job's own `EXIT` |
| `status [<job id>]` | the record, workers named by their registry file name only |
| `cancel <job id>` | `systemctl --user stop <id>`, then `rm -rf jobs/<id>` on its worker; on a silent worker at its next answer |

Exit codes: 0 done, 1 the job failed (`run`), 2 refused or a usage error, 70 an internal error (one fixed line, no
traceback: a traceback could name a worker), 75 `pool busy` or `waiting for the heavy slot`. Every command that writes
takes an exclusive lock on `<state>/lock` without waiting; a second one says `pool busy` and touches nothing.

## Where things live

- **Registry:** `~/.config/agent-percent/workers/<name>.json`, one file per worker with `host`, `user` and `key`, as the
  guide says; `AGENT_PERCENT_WORKERS` points it elsewhere. A file that is not of that form is skipped with one line that
  names the file and none of its content. At most `REGISTRY_MOST` files are read. Adding a worker is one more file.
- **State:** `~/.local/state/agent-percent/pool/` (`AGENT_PERCENT_POOL_STATE` points it elsewhere): `pool.json` (the
  record: which job went to which worker), `pool.json.prev` (the one before, read when `pool.json` is not sound),
  `events.jsonl`, `jobs/<id>/inputs/`, `jobs/<id>/last/` (the last state fetched), `results/<id>/`, `orphans/`, `lock`.
  The pool refuses a state folder inside a Git work tree that does not ignore it (`git check-ignore`), so a result never
  stands where `git add` reaches. Nothing the pool fetches is committed or published by it.
- **On a worker:** only `jobs/<id>/` and `cache/` in the worker user's home.

## Choices the guide leaves to the project

Constants at the top of `pool.py`; a test compares every value here with the code.

| Constant | Value | Why |
|---|---|---|
| `ANSWER_SECONDS` | 10 | the whole `ap-worker-info` call; the guide's "~10 s" |
| `CONNECT_SECONDS` | 10 | ssh `ConnectTimeout`, the guide's command |
| `ROUND_MARGIN_SECONDS` | 2 | one round of asking ends within the answer time plus this; measured overhead 0.007 to 0.040 s at load 2 |
| `RSYNC_IDLE_SECONDS` | 120 | `rsync --timeout`: idle time only, see the limits below |
| `CALL_SECONDS` | 30 | every other remote command |
| `TICK_SECONDS` | 30 | a round of `run` |
| `FETCH_EVERY_SECONDS` | 600 | the last state of a running job is fetched this often: the most work a lost worker costs |
| `LOST_SECONDS` | 600 | a worker with jobs is lost after this long without an answer ... |
| `LOST_ROUNDS` | 3 | ... and this many rounds in a row without one, so a clock step alone declares nothing |
| `RUNTIME_GRACE_SECONDS` | 300 | a unit still reported active this long after its `RuntimeMaxSec` counts as killed |
| `RUNTIME_MOST_SECONDS` | 86400 | the most `RuntimeMaxSec` a job may declare (the guide's example is 6 h) |
| `DISK_MARGIN_BYTES` | 10737418240 | 10 GiB: free disk minus the job's need must stay above it; images and temp files grow while a job runs |
| `CACHE_SHARE_PERCENT` | 20 | `cache/` plus podman's images stay under this share of the worker's disk (40 GB of 200 GB) |
| `ATTEMPTS` | 3 | a job killed this many times fails with "killed 3 times" |
| `REGISTRY_MOST` | 32 | registry files read |
| `READ_MOST` | 65536 | a registry file, `ap-worker-info`'s output, a remote command's output |
| `RECORD_MOST` | 16777216 | `pool.json` |
| `EVENTS_MOST` | 1048576 | `events.jsonl` is started anew above this (the old one is kept as `events.jsonl.1`) |
| `SUMS_MOST` | 8388608 | the checksum list of one job |
| `TAIL_BYTES` | 4096 | the end of `log.txt` searched for "No space left on device" |

`CPUQuota` is the job's `--cpus` times 100 %, `MemoryMax` its `--memory`, `RuntimeMaxSec` its `--runtime`; a job above
a worker's `limits.cpus` or `memory_max` is never started there.

**The timeouts only go down.** `AGENT_PERCENT_POOL_TIMEOUTS=name=seconds,...` (names `answer`, `connect`, `call`,
`rsync`, `tick`, `fetch`, `lost`, `grace`) lowers them, for the tests and a checker's own cases. A value above its
constant, an unknown name or another form is refused with one line, and then no override is taken at all.

## The heavy slot

A job submitted with `--heavy` (it starts a container or builds an image) is started on no worker and not on the
server unless the pool command that would start it was given `--heavy-slot held`, and only one heavy job runs at a time,
wherever it runs. Without it the job waits with one line, `waiting for the heavy slot`, and `run --heavy` ends at once
with 75. That is the rule of `docs/decisions/2026-12-16-one-heavy-build-light-beside.md` read as it stands; whether a
job on a worker should hold the server's slot is the maintainer's question in
`admin/requests/2026-12-22-worker-jobs-and-the-heavy-slot.md`, and until it is answered the pool does not assume it.
A light job (one that starts no container and builds no image) holds no slot wherever it runs.

## When no worker answers

When no worker answers, or none could ever take the job by its limits, the pool says so in one line
(`no worker answers: <id> runs on the server`) and runs the job on the server, detached, with the same `EXIT` wrapper,
its pid and start time in `jobs/<id>/server.json` and its runtime bounded by the pool; a heavy job only with the slot,
above. It is done, only later.

## What the pool keeps on the server

`jobs/<id>/inputs/` and `jobs/<id>/last/` are removed when the job ends (counted, failed or cancelled). `results/<id>/`
and `orphans/<worker>/<id>/` are kept until the caller removes them: either may be the only copy of a result, and the
guide says nothing on a worker is. A result can take as much disk as the job wrote, bounded only by its declared
`--disk`; the server's disk is nearly full (AP-57), so whoever runs a job removes its results once they are used.

## Names, never addresses

Every line the pool prints or stores passes one function: each registry host, `user@host` and key path becomes the
worker's registry name, every other address and home folder becomes `<address>` or `<home>`. That covers the end of a
job's `log.txt`, the stderr of every remote command, rsync's messages, the names of orphan folders and any value of
`ap-worker-info`; `ap-worker-info`'s own `name`, `user` and `workdir` are never printed or stored. So the registry file
name is what every output shows: **name a registry file neutrally (`w1.json`), never after the PC** — the guide keeps
worker names, addresses and the registry on the server.

## Nothing secret, and its limits

`submit` refuses a job folder that is inside `~/.ssh`, the server's private configuration or the registry, that holds a
link, a pipe, a socket or a device, a `credentials` folder, an environment file (`.env`, `*.env`, `.env.*`), a file
named like a private key or a credential file (`.netrc`, `.git-credentials`), or a file in which a pattern of
`tools/check_private.py` finds a private key or a token. A job gets no variable (`--env` is refused) and the pool's own
environment never reaches it. If `tools/check_private.py` cannot be read, nothing runs: missing means deny.

This is a list of what is bad, because a job's inputs are arbitrary build files and no list of good files exists. **It
does not stop** a secret of no known shape inside an ordinary file. **What covers that:** jobs are built by agents from
the public repository and their own outputs, the pool's environment never reaches a job, and the compliance agent reads
what a ticket ships.

## Other limits, as they are

- A push or a pull is bounded by rsync's idle timeout only: a transfer that trickles holds the round, and a `cancel`
  meanwhile gets `pool busy`. Acceptable with one to three workers; the decider asked to revisit it if a trickling
  transfer holds the pool for more than a round in real use, or a fourth worker is registered.
- A round acts on workers one after another once the parallel asking is done.
- A lost worker that comes back may have run the job to the end beside its second run: its folder is fetched into
  `orphans/` before it is removed, so the work is not lost, only done twice.
- `run` loops in the caller's session; no timer or unit runs the pool on its own yet.

## Each rule of the guide, and its check

Tests are in `test_pool.py`, by class; the broken versions that make each fail are in `runs/AP-64/seen_to_fail.py`.

| The guide | Ticket item | Tests |
|---|---|---|
| Ask before every use; one JSON object over several lines; `worker` and `state` apart; no answer within ~10 s or `enabled: false`: no job | 3 | `Asking` |
| Limits are the worker's: `limits.cpus` and `memory_max`, never `nproc` | 5 | `Placing` |
| Disk is a hard cap; "No space left on device" | 5, 7 | `Placing`, `Exit` |
| The network is internet only; all traffic over the orchestrator's SSH connection | 12 | `OneConnection` |
| Nothing secret goes to a worker; no model calls | 13 | `Secrets` |
| Nothing on a worker is the only copy; the PC can vanish | 9 | `Record` |
| Running a job: `BatchMode`, the key, `ConnectTimeout` | 2 | `Batch` |
| Push with rsync to `jobs/<id>/`, start with `systemd-run --user --collect`, own limits, `log.txt`, `EXIT` | 6 | `Job` |
| `systemd-run --user` keeps the job when SSH drops | 6 | `Job.test_a_cut_connection_does_not_end_the_job` |
| Finished when `EXIT` exists; a unit gone without it was killed: run again | 7 | `Exit` |
| Pull results; clean up; cancel with `systemctl --user stop` | 8, 10, 11 | `Results`, `Cancel`, `Tidy` |
| `cache/` with a size budget, least recently used; podman's pruning | 11 | `Tidy` |
| Several workers: one registry file each; ask all in parallel; dispatch by free cores and disk; record which job went where; re-dispatch after a timeout | 1, 3, 5, 9 | `Registry`, `Asking`, `Placing`, `Record` |
| Everything keeps working, only slower, when no worker answers | 14 | `NoWorker` |
| Public repository hygiene: names, addresses and the registry stay on the server; output published only after the usual checks | 8, 15 | `Results`, `NoAddress` |

Every file the pool reads is also fed bad bytes, another shape, a folder, a pipe and a link to nowhere (`Files`, and
`Registry` for the registry): it counts as missing, never a crash or a wait.

## The stand-in

The tests run against a stand-in worker in `standin/`: `ssh`, `systemd-run`, `systemctl`, `ap-worker-info`, `podman`
and `nproc`; the real `rsync` runs through the stand-in `ssh`. A checker can make stand-in workers by hand:

1. Put the stand-in first on `PATH` and point the registry and the state at new scratch folders, for example
   `PATH=<clone>/infra/worker/standin:/usr/bin:/bin AGENT_PERCENT_WORKERS=<scratch>/workers
   AGENT_PERCENT_POOL_STATE=<scratch>/state`. Check first that `command -v ssh` prints the stand-in's path. Never the
   default registry, never `HOME=` on a command line.
2. A registry file `<scratch>/workers/w1.json`: `{"host": "192.0.2.11", "user": "apworker", "key": "<scratch>/key"}`.
   Hosts must be in the documentation ranges `192.0.2.0/24` or `2001:db8::/32`: the stand-in `ssh` refuses any other.
   The key file need not exist.
3. The host's folder is `<world>/<host>/`, where `<world>` is `AGENT_PERCENT_STANDIN` when set, else `world` beside the
   registry folder (`<scratch>/world/192.0.2.11/`). It holds `home/` (the worker user's home; made at the first call),
   `units/` (the unit book), and `settings.json`, optional, a JSON object of these words:

| Setting | Means |
|---|---|
| `"mode": "answer"` | the default: every command runs |
| `"mode": "silent"` | every connection hangs, a child holding its pipe |
| `"mode": "timeout"` | ssh prints OpenSSH's "connect to host ... timed out" after `ConnectTimeout` |
| `"mode": "refused"` | the key is refused: at once with `BatchMode=yes`, never without it (a prompt waits) |
| `"mode": "hostkey"` | "Host key verification failed", naming `hostkey_for` (default: the host) in brackets |
| `"mode": "garbage"` | `ap-worker-info` prints `garbage` (text) or `garbage_hex` (bytes) instead |
| `"disabled": true` | `ap-worker-info` says `enabled: false` |
| `"full": true` | `ap-worker-info` says 1 GiB free |
| `"slow": true` | the maintainer is at the desk; `ap-worker-info` pauses 1 s between its two writes |
| `"cut": 1.5` | every connection still open after 1.5 s is cut (exit 255); the one that starts a job is held open until then and always cut |
| `"stuck": true` | `systemctl is-active` says active for ever and `RuntimeMaxSec` is not enforced |
| `"corrupt": true`, `"vanish": true` | after a checksum listing, a byte is added to a job's file, or its last file removed |
| `"rsync_refused": true` | the key is refused for rsync's connections only |
| `"stderr_says": "..."` | every other remote command prints this on stderr and fails |
| `"cpus"`, `"memory_max"`, `"disk_size"`, `"disk_free"`, `"mem_available"`, `"name"`, `"enabled_raw"`, `"padding"`, `"podman_images"`, `"pause"` | the values `ap-worker-info` and `podman` report |

`<world>/log.jsonl` logs every stand-in command with its argv (the `ssh` lines also the remote command and whether stdin
was closed), `<world>/<host>/cuts` counts cuts. A worker switched off is simulated by killing its units' processes by
pid (SIGKILL, from the unit book) and setting `"mode": "silent"`.

**What it does not stand for:** encryption, host keys and `known_hosts`, the VPN, TCP keepalive and a half-open
connection (`ssh`); a slow or lossy network (`rsync`); cgroups: `CPUQuota` and `MemoryMax` are checked and recorded, not
enforced, and out-of-memory is a SIGKILL by hand (`systemd-run`); `loginctl`, `df` and `/proc` (`ap-worker-info`);
containers (`podman`). The real `ap-worker-info`, `systemd-run --user` across a real dropped connection, real
checksums, podman's pruning on real images and `ap-worker-off` mid-job are shown on the real worker (AP-65).
