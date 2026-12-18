---
title: The server may reach the maintainer's worker PCs over SSH, and nothing else
status: decided
owner: the maintainer
last_updated: 2026-12-18
---

# The server may reach the maintainer's worker PCs over SSH, and nothing else

**Decided by:** the maintainer, admin session 2026-12-18 (`admin/sessions/2026-12-18-worker-pcs.md`).
**Supersedes in part:** [the first server](2026-12-15-the-first-server.md), where it says the VPN's rules let the server
reach nothing.

## Decision

- The maintainer lends Agent% PCs of their own as workers: processor, memory and up to 200 GB of disk each, while they
  are on the VPN. Today there is one; there will be two or three. How to use them, what runs there and how their space
  is managed is the project's to decide.
- The VPN's access rules let the server open SSH to the worker hosts they name, and to nothing else. The rules' tests
  keep every other connection from the server refused. The maintainer keeps those rules.
- On a worker, Agent% runs as its own user with key-only SSH, accepted only from the server's VPN addresses: no
  forwarding, no administrator rights, no docker; rootless podman. A hard disk cap and a processor and memory slice keep
  it below the maintainer's own use. A worker reaches the internet, but not the maintainer's network, the VPN's other
  peers or the PC's own services.
- `ap-worker-info` on a worker reports its limits, its rules of use, free disk, load, memory, whether the maintainer is at
  the desk, and `enabled`. The maintainer can switch a worker off at any time, and the project respects that and the
  limits.
- The server has one key for the workers. Its private half never leaves the server, and only its public half is shown.
- **No worker address enters the repository.** Each worker is registered on the server only, one file per worker (host,
  user, key path) under the project's configuration folder in the server user's home. The repository holds the
  mechanism, never the inventory.
- A worker can vanish at any moment. Jobs are resumable and run detached, so a dropped connection does not end them.
  The server keeps the only copy of anything that matters, and nothing secret is sent to a worker.

## Why

The shared server is short of disk and processor for lab builds (AP-57, R2) while the maintainer has spare PCs. The
first server's rule kept a broken server from reaching machines that hold private data. Narrowing the opening to SSH
into one capped, unprivileged user, on hosts the VPN names, keeps that protection for everything else.

## Follow-ups

The worker pool ticket (filed by the `pm`) builds discovery, the job runner and the README in `infra/worker/`. AP-57's
request R2 and the forge request may be answered by the pool. The check of the VPN rule waits for the maintainer to say
it is in.
