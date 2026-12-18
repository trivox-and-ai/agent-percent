---
title: Admin session 2026-12-18, worker PCs
status: active
owner: the maintainer
last_updated: 2026-12-18
---

# Admin session 2026-12-18: worker PCs

- **The maintainer:** "I am lending Agent% my own PCs as workers: CPU, memory and up to 200G of disk each, while they
  are on the VPN. How to use them, what to run there and how to manage the space is yours to decide. Today it is one
  PC; there will be two or three. This loosens the first-server decision: the server may now open SSH to the worker
  PCs, and only to them. I decide that here."
- **The PC side, as the maintainer set it up and checked it:**
  - a user `apworker` with key-only SSH, accepted only from the server's VPN addresses;
  - no forwarding, no sudo and no docker; rootless podman;
  - a hard disk cap on `/srv/apworker`, which holds the home, the containers and temp;
  - slice limits of 6 cores, 12G soft and 16G hard memory, at low priority against the maintainer's desktop;
  - the worker reaches the internet, but not the maintainer's LAN, VPN peers or the PC's own services;
  - `ap-worker-info` over SSH returns JSON with the limits, the rules of use, live free disk, load, memory, whether the
    maintainer is at the desk, and `enabled`, so the maintainer can switch a worker off at any time.
- **Asked of the project:**
  1. Make the server's worker key and show only its public half.
  2. Record the decision and supersede the first-server entry where it says the server reaches nothing. The VPN rule
     names the worker hosts, and its tests keep everything else refused.
  3. Keep worker addresses out of the repository: each worker is registered on the server only (host, user, key path).
     The repository gets the mechanism, not the inventory.
  4. Open a ticket for the worker pool through the `pm`. Discover reachable workers with a short SSH timeout, then
     `ap-worker-info`. Respect `enabled` and the limits. Run jobs detached (`systemd-run --user`), ship inputs and
     results with rsync, and treat every worker as able to vanish mid-job: resumable jobs, the server keeps the only
     copy of anything that matters, nothing secret on a worker. Its README goes to `infra/worker/`, with the
     maintainer's two setup scripts, which hold no addresses.
  5. After the maintainer confirms the VPN rule is in, check it once with `ap-worker-info` over the new key.
- **Done in this session:** the key was made on the server (ed25519, comment `ap-orchestrator`, private half mode 600);
  only the public half was shown. The decision is
  [`docs/decisions/2026-12-18-worker-pcs.md`](../../docs/decisions/2026-12-18-worker-pcs.md). The `pm` files the ticket.
- **Waiting on the maintainer:** the VPN rule, the two setup scripts, and the first worker's address for its
  registration file on the server.
- **Later the same day, the maintainer:** "The VPN rule is in, and step 5 has been checked from the server. Register
  the worker [...]. The server doesn't resolve *.ts.net names, so use the IP. In ~/inbox/ap-worker/ you'll find my two
  setup scripts and USING-WORKERS.md, which says how to use workers; every command in it was tested from this server.
  Put all three in infra/worker/, with the guide as its README. Give the guide to the pm for the worker-pool ticket:
  it's the contract the pool has to follow." (The worker's address is left out here on purpose.)
- **Done:** the worker is registered on the server only; one check of `ap-worker-info` over the new key answered
  (enabled, the limits as set, 210 GB free); the files were read in full and copied unchanged into
  `infra/worker/`, the guide as `README.md`; the install script is held back (the privacy check refuses its network
  ranges; `admin/requests/2026-12-18-worker-install-script-addresses.md`). The `pm` makes the guide AP-64's contract
  and adjusts AP-65.
- **The maintainer revised the hand-over** a few seconds before the first copy was committed (a new "Adding a PC"
  section in the guide, and the scripts now point to it). The review of the change found the repository's copies were
  the earlier versions; the current versions were read in full and copied over, byte for byte.
