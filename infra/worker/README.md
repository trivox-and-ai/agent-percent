# Using worker PCs

For the orchestrator on the server. A worker is one of the maintainer's own PCs, lent while it is on the VPN.
It is spare capacity, never a dependency: everything here must keep working, only slower, when no worker
answers. Every command below was run from the server against the first worker on 2026-12-18.

## The contract

- **Ask before every use.** `ssh … ap-worker-info` prints one JSON object, spread over several lines, so
  read the whole output. `worker` holds the fixed part: limits, rules, workdir. `state` holds the live part:
  `enabled`, free disk, available memory, load, `maintainer_at_desk`. Use no worker that does not answer within
  ~10 s or reports `enabled: false`.
- **Limits are the worker's, not the job's.** `limits.cpus` cores and `memory_max` cover everything the worker
  runs together, and the kernel enforces them. `nproc` (also inside containers) shows all cores of the PC: plan
  with `limits.cpus`, not `nproc`. The maintainer's desktop always has priority, so expect jobs to slow down
  when `maintainer_at_desk` is true.
- **Disk is a hard cap** (`disk_bytes`). Home, containers, temp files and caches all count. When it fills up,
  jobs fail with "No space left on device".
- **The network is internet only.** A worker cannot reach the server, the LAN, other workers or any port on its
  own PC (containers included). All traffic runs over the orchestrator's SSH connection: push inputs, pull
  results.
- **Nothing secret goes to a worker:** no API keys, no model subscription, no tokens. Workers run code: builds,
  experiments, search and rendering. They make no model calls.
- **Nothing on a worker is the only copy.** The PC can sleep, reboot or be switched off mid-job, and
  `ap-worker-off` stops everything at once.

## Running a job

```sh
S="ssh -i ~/.ssh/ap_worker -o BatchMode=yes -o ConnectTimeout=10"
W=<worker host from the registry>      # use the IP: the server does not resolve *.ts.net names
J=<job id, unique>

rsync -a -e "$S" ./inputs/ apworker@$W:jobs/$J/                      # 1 push inputs
$S apworker@$W "systemd-run --user --unit=$J --collect \
    --working-directory=\$HOME/jobs/$J \
    -p CPUQuota=400% -p MemoryMax=8G -p RuntimeMaxSec=6h \
    sh -c './run.sh > log.txt 2>&1; echo \$? > EXIT'"                # 2 start detached, own limits
$S apworker@$W "systemctl --user is-active $J"                       # 3 poll: active | inactive
$S apworker@$W "cat jobs/$J/EXIT"                                    #   finished when EXIT exists
rsync -a -e "$S" apworker@$W:jobs/$J/ ./results/$J/                  # 4 pull results
$S apworker@$W "rm -rf jobs/$J"                                      # 5 clean up
$S apworker@$W "systemctl --user stop $J"                            # cancel, if needed
```

- `systemd-run --user` keeps the job running when SSH drops. Reconnect later and collect it.
- `--collect` removes the unit when it ends, so the job must write its own `EXIT` file. Without `EXIT`, a
  finished unit means it was killed (out of memory, timeout, worker switched off): run it again.
- `--working-directory` needs an absolute path. `\$HOME` is expanded on the worker.
- Containers are rootless podman:
  `podman run --rm -v "$PWD:/work:Z" -w /work <image> …`. Images count against the disk cap.
- `cache/` is for things worth keeping between jobs (images, datasets, build caches). Managing it is up to
  you, for example least-recently-used with a size budget. `podman image prune` and `podman system df` help.

## Several workers

- One registry file per worker on the server only, for example `~/.config/agent-percent/workers/<name>.json`
  with `{ "host": "<ip>", "user": "apworker", "key": "~/.ssh/ap_worker" }`. All workers share the one key.
- Each round, ask every registered worker for `ap-worker-info` in parallel, then dispatch to the ones that
  answered, by free cores and disk. Record which job went where, so a lost worker's jobs can be re-dispatched
  (after a timeout you choose).
- Adding a PC: see below. You add one registry file and check it with `ap-worker-info`. Nothing else changes.

## Adding a PC

Done by the maintainer, because both steps need a person.

1. On the PC, read `install-worker.sh`, then run it:
   `sudo ./install-worker.sh --name <name> --orchestrator-ip <server VPN IPv4>,<server VPN IPv6> --pubkey <server's ap_worker.pub>`.
   It ends with its own checks and prints `done: <name> is a worker.`
2. In the VPN policy, let the server reach that PC on SSH only. Add a host entry (one for each address), add
   it to the server's grant, and add a test that the PC accepts port 22 and refuses another port:
   ```jsonc
   "hosts":  { "worker-<name>": "<PC VPN IPv4>", "worker-<name>-v6": "<PC VPN IPv6>" },
   "grants": [ { "src": ["tag:agent-percent"], "dst": ["worker-<name>", "worker-<name>-v6"], "ip": ["tcp:22"] } ],
   "tests":  [ { "src": "tag:agent-percent", "accept": ["worker-<name>:22"], "deny": ["worker-<name>:80"] } ]
   ```
   Keep the PC untagged, so it stays the maintainer's own device. The existing tests, which keep the server off
   every other device, stay as they are.
3. Tell the orchestrator the PC's VPN IPv4. It registers the PC and checks it.

Removing a PC: `sudo ./uninstall-worker.sh` on it (it asks first, and deletes the worker's data), then
remove its VPN entries and its registry file.

## Public repository hygiene

The repository may hold this guide, the scripts and the pool code. Worker names, addresses and the registry
stay on the server. A job's output is published only after the same checks as anything else.
