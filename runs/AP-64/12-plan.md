---
ticket: AP-64
stage: plan
role: developer
result: done
commit: 8516277743273406c955c879d654f8d02210f675
model: opus
tokens_out: total 139535
started: 2026-12-22
ended: 2026-12-22
---

## Summary

One standard-library Python command, `infra/worker/pool.py`, follows the maintainer's guide step by step: it asks every
registry worker in parallel, places jobs by `limits.cpus` and `memory_max`, runs them detached with `systemd-run --user`
and an `EXIT` file, brings results back with rsync and checksums, and keeps its record on the server. With no worker it
runs the job on the server. Every item is proven against a stand-in (stub `ssh`, `systemd-run`, `systemctl`,
`ap-worker-info`, `podman`, `nproc`; real local `rsync`) in CI, with no worker and no outside call. The build is light.

## What was done

Read: `.claude/rules/RULES.md`, `CLAUDE.md`, the ticket with its three comments, `runs/AP-64/01-pm.md`, `06-pm.md`,
`11-pm.md` and the verdict lines of the board checks `02` to `10`, `infra/worker/README.md` (the guide, the contract),
`install-worker.sh` (the shape of `worker.json` and of `ap-worker-info`'s output, its lines 225 to 266) and
`uninstall-worker.sh`, `docs/decisions/2026-12-18-worker-pcs.md`, `2026-12-16-one-heavy-build-light-beside.md`,
`2026-12-21-worker-script-address-exception.md`, ADR-002, AP-65 with its comments,
`admin/requests/2026-12-22-tester-outside-call.md` (open), the first paragraph of `.claude/skills/finish/SKILL.md`
(it binds this plan; each of its rules is answered below), `.claude/agents/tester.md`, `.github/workflows/ci.yml`,
`tools/check_ci_tests.py`'s rules, `tools/check_private.py`'s patterns, the hooks in `.claude/settings.json`,
`infra/prod-server/deploy`'s `NOTHING` list, and `runs/AP-69/02-plan.md` as a model. No code was changed, no worker was
reached, no registry file, key, credential or environment file was read. One measurement was made (Evidence).

### Files

| File | New or changed | What |
|---|---|---|
| `infra/worker/pool.py` | new | the pool: one command, standard library only; about 750 lines (estimate) |
| `infra/worker/test_pool.py` | new | its tests, `unittest`, run by CI |
| `infra/worker/standin/` | new | the stand-in worker: `ssh`, `systemd-run`, `systemctl`, `ap-worker-info`, `podman`, `nproc`, small Python scripts; no `test_` name |
| `infra/worker/POOL.md` | new | the pool's own notes (DoD item 17) |
| `runs/AP-64/seen_to_fail.py` | new | applies each broken version below and shows its test fail |
| `.github/workflows/ci.yml` | changed | a job `worker-pool`: checkout, then `python3 -B infra/worker/test_pool.py` |
| `infra/README.md`, `docs/architecture.md`, `STATUS.md` | changed | name `infra/worker/` and the pool |
| `infra/worker/README.md` | **unchanged** | the maintainer's guide |

`infra/worker/` is in the deploy's `NOTHING` list, so the merge restarts nothing and deploys nothing. No unit, timer or
service is installed by this ticket.

### The commands

`python3 infra/worker/pool.py <command>`:

| Command | Does |
|---|---|
| `workers` | asks every registered worker, prints one line each: name, usable or the reason not, at the desk or not, free cores, memory and disk against the limits (item 4) |
| `submit <folder> --cpus N --memory 8G --disk 20G --runtime 2h [--heavy]` | checks the folder (item 13), copies it into the pool's state, records the job as waiting, prints its id. All four sizes must be declared; `--heavy` says the job starts a container or builds an image (it matters only for the server fallback) |
| `tick` | one round: ask all workers, poll running jobs, fetch, collect, declare lost, place waiting jobs, clean up, cache budget, fallback. Idempotent; everything it knows is in the record |
| `run <folder> <sizes>` | `submit`, then `tick` every 30 s until the job is counted; exit code is the job's `EXIT`. This is what AP-65 calls |
| `status [id]`, `cancel <id>` | the record, by worker name only; cancel (item 10) |

One process at a time: every command that writes takes an exclusive `flock` on `<state>/lock`, non-blocking; a second
one says `pool busy` and ends with 75, without touching anything (two runs at once, a limit below).

### Where things live

- **Registry**: `~/.config/agent-percent/workers/<name>.json`, the guide's folder; `AGENT_PERCENT_WORKERS` points it
  elsewhere. The tests set `HOME` to a scratch folder as well, so even the default resolves away from the real one.
- **State**: `~/.local/state/agent-percent/pool/` (`AGENT_PERCENT_POOL_STATE` points it elsewhere, as
  `AGENT_PERCENT_DEV_STATE` does for `devstate.py`): `pool.json` (the record), `pool.json.prev`, `events.jsonl`,
  `jobs/<id>/inputs/`, `jobs/<id>/last/` (last state fetched), `results/<id>/`, `orphans/`, `lock`. A state folder inside
  a Git work tree that does not ignore it is refused (`git check-ignore`), so results never stand where `git add` reaches.
- **On a worker**: only `jobs/<id>/` and `cache/` in the worker user's home, as the guide says.

### The choices the guide leaves to the project

All are constants at the top of `pool.py`, written with the same values in `POOL.md`; a test compares the two.

| Choice | Value | Why |
|---|---|---|
| Answer time for `ap-worker-info` (whole call, not only the connect) | 10 s | the guide's "~10 s" |
| SSH `ConnectTimeout` | 10 s | the guide's command |
| Margin on one round of asking | 2 s | measured overhead 0.007 to 0.040 s for 3 and 10 parallel silent stand-ins at load 2 on this server (Evidence): 50 times the worst seen |
| rsync idle timeout (`--timeout`) | 120 s | a push of large inputs has no total bound; an idle one does |
| Poll and fetch commands | 30 s each | one short call per worker per round |
| Round in `run` | every 30 s | a tick costs one SSH call per worker with jobs plus one `ap-worker-info` per worker |
| Last state fetched while running | every 10 min | the most work a lost worker can cost; resumable jobs checkpoint in their folder |
| Lost worker | no answer for 10 min **and** 3 rounds in a row | a sleeping or rebooting PC; the round count keeps a clock step from declaring one lost |
| Disk margin | 10 GiB under `state.disk_bytes.free` after the job's need | the guide: everything counts against the cap, podman's layers grow while a job runs |
| Cache budget | 20 % of `state.disk_bytes.size` (40 GB on a 200 GB worker), `cache/` plus podman's images | leaves 80 % for jobs; least recently used first |
| Attempts after a kill | 3, then failed with "killed 3 times" | a job that always runs out of memory must not loop for ever |
| `RuntimeMaxSec` | as declared, at most 24 h | the guide's example is 6 h |
| `CPUQuota`, `MemoryMax` | `cpus x 100 %`, the declared memory; refused above the worker's `limits.cpus` and `memory_max` | the guide: "own limits" within the worker's |

### How a job goes

1. **Ask** (items 2, 3). One thread per registry file (at most 32 files are read; more are skipped with one line).
   Each runs `ssh -i <key> -o BatchMode=yes -o ConnectTimeout=10 -o ClearAllForwardings=yes <user>@<host>
   ap-worker-info` with stdin closed, in its own process group, stdout and stderr read up to 64 KiB. At the answer
   time the whole group is killed (`killpg`, so a grandchild holding the pipe cannot keep it open). The output must be
   one JSON object as a whole (`json.loads` of all of it): `worker.limits.cpus` an integer of at least 1,
   `worker.limits.memory_max` an IEC size, `state.enabled` and `state.maintainer_at_desk` booleans,
   `state.disk_bytes.size` and `.free`, `state.mem_available_bytes` integers of at least 0. Anything else is "not one
   JSON object" (the shape is the guide's: a test renders `install-worker.sh`'s own template, read from the file at test
   time, and parses it).
2. **Place** (item 5). A worker is usable when it answered, is enabled and is not the subject of a lost or disabled
   mark. For a job: the declared cores plus the cores of the pool's jobs running there are at most `limits.cpus`; the
   same for memory against `memory_max`; `disk_bytes.free` minus the declared disk is greater than the margin. Among
   those, the most free cores, then the most free disk, then the name. `nproc` is never called.
3. **Push and start** (item 6). `rsync -a -e "<the same ssh>" <state>/jobs/<id>/inputs/ <user>@<host>:jobs/<id>/`
   (or `last/` when resuming), then one SSH call:
   `systemd-run --user --unit=<id> --collect --working-directory=$HOME/jobs/<id> -p CPUQuota=<n>% -p MemoryMax=<m>
   -p RuntimeMaxSec=<s> sh -c './run.sh > log.txt 2>&1; echo $? > EXIT'`, with `$HOME` expanded on the worker. Ids are
   `ap-<yyyymmddhhmmss>-<6 hex>`; every value is checked against a pattern and passed through `shlex.quote`.
4. **Poll** (items 7, 9). One SSH call per worker with jobs per round: for each id, `systemctl --user is-active` and
   the content of `EXIT`, then `ls -1 jobs`. `EXIT` present with an integer 0 to 255: finished. No `EXIT` and the unit
   not active: killed, run again from the last state fetched (attempt counted). An `EXIT` that is empty or not an
   integer counts as killed (the shell was killed between creating and writing it).
5. **Fetch** while running every 10 min into `jobs/<id>/last/`; when finished, into `results/<id>/`.
6. **Count** (item 8). Before the final pull the worker prints `sha256sum` of every file under `jobs/<id>/`; after it,
   the pool computes the same on the server. Counted only when every file matches and `EXIT` is read. Then
   `results/<id>/pool-result.json` (exit, worker name, attempts, verdict), and only then `rm -rf jobs/<id>` on the
   worker. A mismatch pulls once more; a second one leaves the job "fetch failed" and the worker folder in place.
   `EXIT` not 0: reported `failed`; if the last 4 KiB of the fetched `log.txt` hold "No space left on device":
   `failed: no disk on <worker>`.
7. **Lost or disabled** (item 9). A worker with jobs that does not answer is lost after 10 min and 3 rounds; one that
   answers `enabled: false` is disabled at once. From then it is sent nothing but `ap-worker-info`, and its jobs go back
   to waiting with their last state fetched. A job whose worker answers and whose unit is active is never lost, however
   long (`maintainer_at_desk` slows it); past its `RuntimeMaxSec` plus 5 min while still reported active, it counts as
   killed.
8. **Tidy** (item 11). In each round, for each answering, enabled worker: folders in `jobs/` that the record does not
   assign to that worker are fetched into `orphans/<worker>/<id>/`, their unit is stopped and the folder removed (a
   lost worker that comes back loses its duplicate). Cache: `du -sb` of each `cache/<entry>` plus `podman system df`'s
   image total; over the budget, `podman image prune -f`, then entries by the time of `cache/<entry>/.ap-used` (the pool
   touches it when it starts a job that names the entry with `--cache <entry>`; no file counts oldest), oldest first,
   until under; still over: `podman image prune -a -f`.
9. **No worker** (item 14). When no worker answers, or none could ever take the job by its limits: one line
   `no worker answers: <id> runs on the server`, and a light job runs on the server at once, detached (`setsid`, pid and
   start time in its folder, the same `sh -c ... EXIT`, its runtime bounded by the pool). A `--heavy` job does so only
   when the caller says it holds the heavy slot (`--heavy-slot held`, RULES 6: whoever starts an agent says so);
   otherwise one line `waiting for the heavy slot` and it waits, and a worker that answers later takes it. It is done,
   only later.

### What a line of output may hold

Every line the pool prints or stores goes through one function that replaces each registry host, `user@host` and key
path with the worker's name and any other address-shaped text (the IPv4 and IPv6 patterns of `tools/check_private.py`,
imported) with `<address>`. SSH's and rsync's own messages are never printed raw: the pool prints a fixed reason
(`no answer`, `refused`, `connection lost`, `rsync failed (code N)`) and at most the redacted last line. The record and
`events.jsonl` hold worker names only. A Python error is caught at the top and printed as one fixed line; no traceback.

### Heavy slot and architecture

- **Proposal: a job on a worker does not hold the server's heavy slot.** The decision's reason is "the shared machine has
  two processors: one heavy job fills it", and its revisit line expects a separate machine to take heavy jobs off this
  one. A worker job uses one SSH call per round here; `pool.py` itself is light. A job that falls back to the server keeps
  the rule exactly (step 9). I do not read this as a loosening; if the decider does, a request goes to the maintainer,
  agents treat worker jobs as heavy until it is answered, and the code does not change (question 1).
- **Architecture: a recorded skip, no ADR.** The third kind of machine is decided and bounded by the maintainer
  (`docs/decisions/2026-12-18-worker-pcs.md`): SSH from the server to an unprivileged user, nothing back. The pool serves
  the development space only and gives a worker nothing of either space's credentials, so ADR-002's two spaces stand.
  `docs/architecture.md` gets the worker in its picture and one paragraph (question 2).

### What the stand-in stands for, and what not

The tests put `infra/worker/standin/` first on `PATH` and set `HOME`, the registry and the state to scratch folders.
Each stand-in worker is a folder (its home, its unit book, its settings: answer, silent, disabled, garbage, full, slow,
cut). Hosts are in the documentation ranges `192.0.2.0/24` and `2001:db8::/32`; the stand-in `ssh` refuses any other
host, and the test harness refuses an `ssh` that is not the stand-in's, so a mistake cannot reach a real machine.

| Stand-in | Does | Does not |
|---|---|---|
| `ssh` | logs its argv and pid; maps the host to a folder; runs the command with `sh -c` in a new session in that home, with an environment of `HOME` and `PATH` only, plus a variable only when its argv has `SendEnv` for it (as `sshd` would accept it); a silent host sleeps; a refused key fails at once with `BatchMode=yes` and waits on stdin without it; prints OpenSSH's message forms with the host in them; "cut" ends every live connection at a set time with code 255 and kills its session, as `sshd` does on a drop | encryption, host keys, `known_hosts`, the VPN, TCP keepalive, a half-open connection |
| `rsync` | the real local `rsync`, which calls the stand-in `ssh` through `-e`; so the real argument forms are run | a slow or lossy network; the stand-in can change a file after the checksum list (corruption) |
| `systemd-run`, `systemctl --user` | `systemd-run` checks the arguments the guide uses (absolute working directory, `--unit`, `--collect`, the three properties), starts the command in its own session (so a cut connection does not end it), records pid and start time, enforces `RuntimeMaxSec` with SIGKILL (no `EXIT`), forgets the unit when it ends (`--collect`); `is-active` and `stop` act on that book | cgroups: `CPUQuota` and `MemoryMax` are recorded and checked, not enforced; out-of-memory is simulated with SIGKILL |
| `ap-worker-info` | prints the install script's format with values from the settings, over several lines and in two writes with a pause | `loginctl`, `df`, `/proc` |
| `podman`, `nproc` | `podman` logs its argv and reports a set image total; `nproc` reports 32 | containers |

A worker switched off is simulated by killing its units by pid (no clean-up runs) and making the host silent.

## Checks for each item

All tests are in `infra/worker/test_pool.py`, run in CI by the new job and by any checker with
`python3 -B infra/worker/test_pool.py` in its own clone: no worker, no network, no container, no user manager, no
outside call. Every test also asserts at its end that no registry host and no address-shaped text stands in the output
or in the state folder (item 15), and that no stand-in process it started is still alive (by pid file). Tests that need
the default 10 s say so; the others lower the timeouts through the same constants' environment overrides
(`AGENT_PERCENT_POOL_TIMEOUTS`, read only by name and value pattern).

`runs/AP-64/seen_to_fail.py` applies each broken version below as an exact-text replacement in a copy of the clone,
asserts the text occurs once, runs the named test with `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`, and asserts it
fails; the build record lists every version with its failed test. Tests that cut, kill or stop something count how
often the stop fired and assert it did. Kills are SIGKILL by pid, so the code's own clean-up does not run.

**Item 1, the registry.**

| Case | Broken version it fails on |
|---|---|
| Two valid files: both listed usable | only the first file sorted is read |
| One file, `workers` run; a second file added and nothing else (the test diffs the folder and the environment): the second is usable | the pattern `*.json` replaced by a fixed name |
| `AGENT_PERCENT_WORKERS` points elsewhere: that folder is read | the variable ignored |
| Without it, with `HOME` a scratch folder: `~/.config/agent-percent/workers/` there is read | another default path |
| `host` missing | the field check removed for `host` |
| `user` missing | the same for `user` |
| `key` missing | the same for `key` |
| `host` a number | the type check removed |
| `host` beginning with `-` (an SSH option) | the pattern on `host` removed |
| `host` with a space, or with `@` | the same pattern widened to any text |
| `user` not a user name | the pattern on `user` removed |
| `key` empty, or with a space (it would split `rsync -e`) | the key check removed |
| not UTF-8 | the decode error not caught |
| not JSON; a JSON list | the shape check removed |
| a folder named `x.json`; a pipe named `x.json` (returns within 1 s); a link to nowhere | opened without the regular-file check (the pipe waits) |
| larger than 64 KiB | the size cap removed |
| a file name not of the form `<lowercase name>.json`, or the reserved name `server` | the name check removed |
| Each skip is exactly one line, naming the file, holding none of its content (a planted marker value in the file is absent from the output) | the line prints the value read |
| 40 files: 32 asked, 8 skipped with a line | the cap removed |

**Item 2, `BatchMode` and the connect timeout.**

| Case | Broken version |
|---|---|
| Every `ssh` argv in the log (all tests) has `-i <registry key>`, `-o BatchMode=yes`, `-o ConnectTimeout=` at most 10 and `<registry user>@` | `BatchMode` dropped from the one argv builder |
| The same for `rsync -e` | `rsync -e` built without it |
| A stand-in that refuses the key: the call ends in under 1 s, worker "refused" | `BatchMode` dropped (the stand-in waits on stdin) |
| Stdin of every call is closed | stdin inherited |
| `ConnectTimeout` at most 10 | `ConnectTimeout=30` |

**Item 3, asking before every use.**

| Case | Broken version |
|---|---|
| Output over 12 lines in two writes 0.3 s apart: usable, `worker` and `state` read apart | only the first line read |
| Two JSON objects one after the other | `raw_decode`, which takes the first |
| One object and a trailing word | the same |
| Truncated; empty; a list; not UTF-8; 65 KiB | the whole-output parse replaced by a prefix parse; the cap removed |
| `enabled` false: no job, no `systemd-run` in the log | `enabled` not read |
| `enabled` the string "false" | the boolean type check removed |
| One silent worker (lowered timeout 1 s): "no answer", round within 1 s plus the margin | no timeout on the call |
| A silent worker whose child keeps the pipe open | `kill` of the process instead of `killpg` |
| **Three silent workers, the real 10 s**: the round ends within 12 s | asking one worker after another |
| In each round with a dispatch, every `ap-worker-info` precedes the push in the log, and no answer older than the round is used | answers kept from the round before |

**Item 4, the listing.** One stand-in with a reachable, a silent, a disabled, a full, a garbage and a busy worker, one
at the desk.

| Case | Broken version |
|---|---|
| reachable: `usable`, its free cores, memory and disk | (positive case) |
| silent: `no answer` | silent reported as `not one JSON object` |
| garbage: `not one JSON object` | the shape check removed |
| disabled: `enabled false` | `enabled` not read |
| full (free under the margin): `too little free disk` | the disk check removed |
| busy (the pool's jobs fill `limits.cpus`): `too few free cores` | running jobs not counted |
| busy memory: `too little memory` | the memory check removed |
| `at the desk: yes` for the one, `no` for the others | the field not printed |

**Item 5, placing by limits.** Stand-in `nproc` reports 32 and `limits.cpus` is 6.

| Case | Broken version |
|---|---|
| A job of 4 cores beside a running one of 4: not on that worker | the limit taken from a call of `nproc` |
| 4 cores beside 2: placed | (positive) |
| Memory 8G beside 12G under 16G: not placed | memory of running jobs not added |
| Free 15 GiB, need 6 GiB, margin 10: not placed; free 17 GiB: placed | the need not subtracted |
| Free minus need exactly the margin: not placed | `>=` for `>` |
| Two usable: the one with more free cores; equal cores: more free disk | the first usable taken |
| A job above every answering worker's limits: to the server fallback | it waits for ever |
| `CPUQuota`, `MemoryMax` in the start command are the job's, and a job above the worker's limits is refused | the job's limits not checked against the worker's |

**Item 6, the job and a cut connection.**

| Case | Broken version |
|---|---|
| A folder without `run.sh` is refused at `submit` | the check removed |
| The push goes to `jobs/<id>/` with `rsync -a -e <ssh>` | another target folder |
| The start command is the guide's, element by element: `--user`, `--unit=<id>`, `--collect`, absolute `--working-directory`, the three `-p`, `sh -c './run.sh > log.txt 2>&1; echo $? > EXIT'` | `--collect` dropped |
| The same | a relative working directory (the stand-in refuses it as `systemd-run` does) |
| The same | `RuntimeMaxSec` dropped |
| **Cut:** a job of 20 steps of 0.2 s; every SSH connection is cut 0.5 s after it opens; the job still ends with `EXIT` 0 and 20 steps, and the result is counted; the stand-in counts the cuts and the test asserts at least one fired | the job run inside the SSH session (`ssh host 'cd jobs/<id> && ./run.sh'`) |

**Item 7, `EXIT`.**

| Case | Broken version |
|---|---|
| Finished only when `EXIT` exists: unit inactive with `EXIT`: finished | a finished unit taken as done without `EXIT` |
| Unit killed by pid (out of memory), no `EXIT`: run again, attempt 2, then counted | an inactive unit counted finished |
| Killed three times: `failed: killed 3 times`, no fourth start | no cap on attempts |
| `EXIT` empty, or `x`: counts as killed | the content not checked |
| `EXIT` 3: reported `failed` on the server, exit 3 | `EXIT` not read |
| `EXIT` 1 and the log ends in "No space left on device": `failed: no disk on <worker>` | the log not read |
| The same words in the middle of a long log, ending otherwise: plain `failed` | the whole log searched |

**Item 8, results.**

| Case | Broken version |
|---|---|
| Results in `results/<id>/` with `EXIT` and matching checksums: counted | (positive) |
| The stand-in changes one byte after the checksum list: pulled again, then `fetch failed`, not counted, the worker folder kept | the comparison removed |
| A file in the list missing on the server: not counted | only files present compared |
| The state folder inside a Git work tree that does not ignore it: refused at start | the `git check-ignore` refusal removed |
| The worker folder is removed only after counting (log order) | `rm` before the pull |
| No process the pool starts is `git` (other than `check-ignore`) or `gh` (a Python audit hook on `subprocess.Popen` in the tests) | a planted `git add results/` |

**Item 9, the record, lost and slow workers.**

| Case | Broken version |
|---|---|
| Restart: the pool process is SIGKILLed mid-job; a new `tick` finds the job by its record and collects it | the record kept in memory only |
| `pool.json` truncated (a crash in a write): `pool.json.prev` is read | no `.prev` |
| Lost: worker A goes silent at step 8 of 20 after a fetch at step 6; after the lowered timeout and 3 rounds the job goes to B and resumes from the fetched state (the job's log says "from 6") | resumed from the original inputs |
| The same | a worker never declared lost |
| Silent for less than the timeout: still A's, nothing re-sent | lost at the first silent round |
| A clock step of +1 h between two rounds, A answering: not lost | the round count removed |
| `last_seen` in the future (a step back): taken as now | the future time kept |
| Slow: A answers, unit active, `maintainer_at_desk` true, for longer than the lost timeout: still A's | lost by time since start |
| Past `RuntimeMaxSec` plus 5 min still reported active: counted killed | no bound |
| `enabled: false` mid-job: from then A's log shows only `ap-worker-info`, and its job runs on B | A still polled |
| The same | a `systemctl stop` sent to A |

**Item 10, cancel.**

| Case | Broken version |
|---|---|
| `cancel <id>`: `systemctl --user stop <id>`, then `rm -rf jobs/<id>`; the unit is gone, the folder is gone, the record says cancelled | the stop omitted |
| The same | the removal omitted |
| Cancel while the worker is silent: done at its next answer (the orphan rule) | the job forgotten, folder left |

**Item 11, the worker's disk.**

| Case | Broken version |
|---|---|
| The job folder is gone after counting | the removal skipped |
| A folder in `jobs/` the record does not know: fetched into `orphans/`, stopped, removed at the next look | no orphan sweep |
| Cache over a lowered budget: the oldest `.ap-used` entry goes first, until under | newest first |
| The same | the budget ignored |
| Over budget: `podman image prune -f` in the log before entries are removed | prune not called |
| Every remote command parsed: no write outside `jobs/` and `cache/`; the stand-in home compared before and after | a planted `touch .ap-pool-seen` |

**Item 12, one connection only.**

| Case | Broken version |
|---|---|
| The audit hook sees no `socket.connect` in the pool, and `Popen` only for `ssh`, `rsync`, `sh` (fallback) and `git check-ignore` | a planted reachability probe with `socket.create_connection` |
| No `-L`, `-R`, `-D`, `-W`, `-J`, `ProxyCommand`, `ProxyJump`, `Forward*`, `ControlMaster` in any ssh argv; `ClearAllForwardings=yes` in each | a planted `-L` |
| `rsync` only through `-e`, never `rsync://` | a planted daemon URL |
| No `-E`, `--setenv` or `Environment=` in `systemd-run`, and no server host name or address in any remote command | a planted `-E AP_SERVER=<the server's name>` |

**Item 13, nothing secret.** Each refused at `submit`, nothing pushed (no rsync in the log). Values are put together at
test time, never written in the file.

| Case | Broken version |
|---|---|
| a file `.env` | the env-file name rule removed |
| a file `x.env` | the same, suffix part |
| a path through a folder `credentials` | the folder rule removed |
| a file `id_ed25519` | the key-name rule removed |
| a file holding a `BEGIN ... PRIVATE KEY` line | the content scan removed |
| a file holding a GitHub token shape | the same, token patterns (imported from `check_private.py`) |
| a file holding a model API key shape | the same |
| `.netrc`, `.git-credentials` | the name list cut |
| a link (to anywhere), a pipe | links followed |
| a job folder inside the server's private configuration folder or `~/.ssh` | the location rule removed |
| `submit --env NAME=value` (any variable): refused, the pool gives jobs no variables | an `--env` option accepted |
| `GITHUB_TOKEN` set in the pool's own environment: the stand-in job's printed environment lacks it | a planted `-o SendEnv=GITHUB_TOKEN` |

What this guard does not stop: a secret with no known shape inside an ordinary file. What covers it: jobs are built by
agents from the public repository and their own outputs, the pool's environment never reaches a job, and the compliance
agent reads what a ticket ships.

**Item 14, no worker.**

| Case | Broken version |
|---|---|
| Empty registry, light job: one line `no worker answers`, the job runs on the server, `EXIT` 0, counted | the job failed when no worker answers |
| All workers silent: the same | the same |
| `--heavy` without `--heavy-slot held`: one line `waiting for the heavy slot`, nothing runs; a worker that answers in a later round takes it | a heavy job run on the server without the slot |
| `--heavy --heavy-slot held`: runs on the server | (positive) |
| Restart while a server job runs: the pid and start time find it again | the pid alone (a reused pid) |

**Item 15, no address.** Besides the check at the end of every test:

| Case | Broken version |
|---|---|
| A stand-in that fails with "ssh: connect to host <host> port 22: Connection timed out": the line says `<name>: no answer` | the raw stderr printed |
| rsync's "connection unexpectedly closed" with `user@host` | the same for rsync |
| "Host key verification failed" naming the host (IPv6 in brackets) | the redaction without brackets |
| An unexpected Python error: one fixed line, no traceback | the traceback printed |
| `pool.json` and `events.jsonl` hold names only | the host stored |

**Item 16, CI.** The job `worker-pool` has the shape `tools/check_ci_tests.py` counts (checkout, then one plain
`python3 -B infra/worker/test_pool.py`). Seen to fail: the seen-to-fail script removes the step and
`python3 tools/check_ci_tests.py` fails naming the file. Nothing goes into `.github/ci-not-run.txt`.

**Item 17, documents.** `git diff --exit-code 8516277 -- infra/worker/README.md` is empty on the built commit. `POOL.md`
links the guide, lists the commands, the choices above, and a table of every rule of the guide with the item and test
that checks it; a test compares its values with `pool.py`'s constants (seen to fail by changing one value in the copy).
`infra/README.md`, `docs/architecture.md` and `STATUS.md` name `infra/worker/` and the pool: checked by `grep`.

### Every limit, and what can grow against it

| Limit | What can grow or run against it | Its check |
|---|---|---|
| One round of asking within 10 s + 2 s | the number of workers (capped at 32), an output that never ends (64 KiB cap, then killed), a child holding the pipe (`killpg`), a slow machine (measured) | item 3 rows |
| One pool process at a time | two `tick`s, `run` and `cancel` together | a second process gets `pool busy` (broken version: the `flock` removed) |
| The worker's cores and memory | the pool's own other jobs; a job above the limits; `nproc` | item 5 rows |
| The disk margin | the job's declared need; podman's images; the cache | item 5 and 11 rows |
| The cache budget | images, entries without `.ap-used`, a `du` that fails (counts as over, prune only) | item 11 rows |
| Attempts | a job killed every time | item 7 row |
| Lost after 10 min and 3 rounds | a clock step either way; a restart (the record keeps `last_seen` and the count) | item 9 rows |
| Runtime | a unit reported active for ever | item 9 row |

### Every file the pool reads

Each gets, in a test: bytes that do not decode, another shape, a folder, a pipe (the test ends within 1 s) and a link to
nowhere. A file that cannot be read counts as missing, never a crash or a wait.

| File | Missing means |
|---|---|
| registry `<name>.json` | that worker is skipped with one line |
| `pool.json`, then `pool.json.prev` | an empty record; jobs on workers are then orphans, fetched into `orphans/` before removal, so no result is lost |
| `events.jsonl` (only `status` reads it) | no history shown |
| `lock` | made anew |
| a server job's pid file | the job counts as killed and runs again |
| fetched `EXIT`, `log.txt`, the checksum list | `EXIT`: killed; log: no disk reason; list: not counted |
| `ap-worker-info`'s output (a stream, same feeding) | `not one JSON object` |
| `infra/worker/install-worker.sh` (tests only) | the shape test fails |
| `tools/check_private.py` (imported) | the pool refuses to ship any job: missing means deny for a guard's policy |

## Evidence

- Base: `git rev-parse HEAD` gives the hash above.
- Overhead of one parallel round with silent stand-ins, Python 3.14 on this server (2 cores, load average 1.98):
  a scratch script started N `python3` processes that sleep, waited 1 s with a timeout, killed each group, five times:
  N = 3: 0.040, 0.016, 0.007, 0.014, 0.022 s over the timeout; N = 10: 0.027, 0.033, 0.039, 0.035, 0.029 s.
  Start of `python3 -I -c pass`: 39 ms.
- `command -v` on this server finds `rsync`, `ssh`, `flock`, `systemd-run`. GitHub's `ubuntu-latest` image lists
  `rsync` among its packages (not checked here: no outside call); the tests fail, not skip, when `rsync` is absent.
- `ap-worker-info`'s format: `install-worker.sh` lines 225 to 266: `worker` is `worker.json` (with `limits.disk` as
  text such as `200G`, `limits.cpus` a number, `memory_max` text), `state.disk_bytes` has `size`, `used`, `free`.
- `infra/prod-server/deploy` line 107: `infra/worker/` is in `NOTHING`.
- `tools/check_private.py`: the documentation ranges are allowed, so stand-in hosts in them pass the privacy check.

## Decisions and open points

### What only a real worker can show, and who shows it

All 17 items are proven against the stand-in, as the ticket asks; none is moved. What the stand-in does not stand for
is shown on the real worker in AP-65, whose checks the reviewer runs (pm comment of 2026-12-22: no tester makes an
outside call while `admin/requests/2026-12-22-tester-outside-call.md` is open; the tester judges the record):

| Only on a real worker | Why | Where |
|---|---|---|
| The real `ap-worker-info` parses and the listing shows it usable | the stand-in prints the script's template, not the live PC | AP-65 item 1 |
| A unit survives a real dropped SSH connection; `EXIT`; real checksums | real `systemd-run --user`, linger and `sshd` | AP-65 item 2 |
| `jobs/` emptied, nothing outside `jobs/` and `cache/` | real home and podman storage | AP-65 item 3 |
| `BatchMode`, the key and `known_hosts` with no prompt | real OpenSSH | AP-65 items 1 and 2, by their running at all |
| `MemoryMax` and `RuntimeMaxSec` really kill without `EXIT`; podman's prune on real images; `ap-worker-off` mid-job | cgroups and podman are not stood for | **not in AP-65 today**; proposed to the pm as items for AP-65 (question 4). AP-64's items do not depend on them |

### Questions for the decider

1. **The heavy slot.** Recommendation: a job on a worker does not hold it (above). If the decider reads that as a
   loosening, a request goes to the maintainer and agents treat worker jobs as heavy meanwhile; nothing in the build
   changes. If not, a short dated decision `docs/decisions/2026-12-22-worker-jobs-and-the-heavy-slot.md` records it.
2. **Architecture.** Recommendation: a recorded skip, no ADR (above).
3. **A full disk.** The ticket asks for "failed for want of disk", reported. Recommendation: report only, do not move
   the job to another worker by itself: a job that fills one worker's 200 GB likely fills the next.
4. **For the pm:** whether AP-65 takes the three real-worker checks in the last row above. AP-64 does not wait on it.
5. **`run` loops in the caller's session; no timer.** A unit that ticks on its own is a deploy to the server and belongs
   to whoever first needs jobs to go on without a caller (AP-49 or AP-36). Recommendation: accept.

### Risks

- **The server's disk is nearly full** (AP-57). Inputs are copied into the state and results come back to it. A pull
  that runs out of room fails, the result is not counted and the worker folder stays, so nothing is lost; the job waits.
  A room check before the pull is left out (an estimate of result size does not exist).
- **Rounds act on workers one after another** after the parallel asking; a slow rsync to one delays the others by up to
  the idle timeout. Acceptable with one to three workers.
- **A lost worker that comes back** may have run the job to the end beside its second run; the orphan sweep keeps its
  folder in `orphans/`, so the work is not lost, only done twice.
- **The suite's time** is an estimate, under two minutes including the one 10 s round; no pass rests on it. The CI job
  gets `timeout-minutes: 10`.
- **The stand-in `rsync` is real**; if GitHub's image ever drops it, CI fails loudly.

### In the ticket, found wrong or out of date

- The Related line says AP-66 "publishes the guide's `install-worker.sh`"; it is in `infra/worker/` on this base.
- `limits.disk` in `ap-worker-info` is text (`"200G"`), while the ticket says `disk_bytes`: the pool uses
  `state.disk_bytes` for free and size, as the item's words mean.

## Workflow observations

- The guide's install script is the only source of `ap-worker-info`'s shape. Rendering the stand-in from the script itself
  keeps the stand-in honest without a real worker.
- The registry's default folder is the real one on this server. Every test sets `HOME` as well as the override, so a
  checker that forgets the override still cannot read it.
