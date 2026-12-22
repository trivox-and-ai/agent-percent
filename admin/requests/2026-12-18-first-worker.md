---
title: The first worker PC - VPN rule in, the worker registered on the server, the two setup scripts handed over
status: answered
kind: credential, an action only the maintainer can take
raised_by: the pm, from admin session 2026-12-18 (`admin/sessions/2026-12-18-worker-pcs.md`, "Waiting on the maintainer")
blocks: AP-65 (the first real worker); AP-64 (the pool's mechanism) does not wait
created: 2026-12-18
answered: 2026-12-18
---

## What is needed

Three things that only you can give, all named in the admin session of 2026-12-18:

1. **The VPN rule is in**: the server may open SSH to the worker hosts the rule names, and nothing else. Say here only
   that it is in; the session then checks it once with `ap-worker-info` over the server's worker key.
2. **The first worker is registered on the server**: one file per worker in `~/.config/agent-percent/workers/` on the
   server (host, user, key path). Give the address in the admin dialogue so the session writes the file on the server,
   or write it yourself. Never into the repository, a ticket, this file or a session record; write here only the
   worker's file name (for example `pc1`).
3. **The two setup scripts** from `~/ap-worker-setup/` on your PC, handed to the session, so that AP-65 puts them in
   `infra/worker/`. You said they hold no addresses; the ticket's check confirms that before they are committed.

## Why

The worker pool (AP-64) is built and checked against a stand-in, without a real worker. Seeing it work on a real PC, over
the real rule and limits, needs the rule, a registered worker and the scripts. Access to a machine and the credential to
reach it are yours to give (`RULES.md` §4).

## Cost

No money. A few minutes: the rule, the file name, the two scripts.

## Cheapest alternative

None needed for the line: AP-64 goes on without this. Only AP-65 waits, and with it the first heavy job moved off the
shared server.

## Answer

(written in the admin dialogue; never by the agent that raised the request)

Written by the coordinating session of the admin dialogue, from the maintainer's words quoted below; the `pm`, which
raised the request, did not write it.

Answered by the maintainer in the admin dialogue, 2026-12-18 (`admin/sessions/2026-12-18-worker-pcs.md`):

- "The VPN rule is in, and step 5 has been checked from the server." The coordinating session checked it once more:
  `ap-worker-info` over the server's worker key answered with `enabled: true`, the limits as set, and 210 GB free.
- The first worker is registered on the server only, as one file in the project's configuration folder (host, user,
  key path). Its address is in no file of this repository.
- The two setup scripts and the maintainer's guide `USING-WORKERS.md` were handed over. The guide becomes
  `infra/worker/README.md`. "Give the guide to the pm for the worker-pool ticket: it's the contract the pool has to
  follow."

