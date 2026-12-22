---
title: The worker install script holds network ranges the privacy check refuses
status: answered
kind: loosening a guard, or a change to the maintainer's own script
raised_by: the coordinating session, while putting the maintainer's worker files into infra/worker/
blocks: the install script's place in the repository (the guide and the uninstall script are in)
created: 2026-12-18
answered: 2026-12-21
---

## What is needed

The maintainer asked for three files in `infra/worker/`. Two are in. The commit hook refused the third,
`install-worker.sh`, for four lines (189, 190, 197, 198): the egress rule's address sets. They are the private and
special ranges the worker may not reach (the home and office ranges, link-local, the VPN's shared range, loopback,
multicast, and their IPv6 counterparts) and the VPN's own DNS addresses. None of them is a worker's or the
server's address: they are general ranges every network uses.

`tools/check_private.py` lets through only loopback, unspecified, broadcast and the documentation ranges, and
nothing can be marked as allowed inside a file. Letting these lines through is a loosening, so it is the
maintainer's to decide. One of:

- **a.** Allow address ranges written with a `/prefix` (a network, not a host) in the check, and keep refusing single
  addresses. Least change to the script; loosens the check for every file.
- **b.** Allow these lines in `infra/worker/install-worker.sh` only, by an allow-list kept in `tools/` (path and the
  exact ranges). Narrowest; a new kind of exception.
- **c.** The maintainer changes the script so the ranges are not written as addresses (for example, read from a file
  kept off the repository). Keeps the check; changes a script the maintainer tested.
- **d.** Keep the install script out of the repository; the README says the maintainer holds it.

The script was read in full before this request: apart from these lines it holds no address, host name, key or
personal detail. The VPN DNS addresses show which VPN product is used; that is not private, but it is named here so
the answer covers it.

## Why

The guide (`infra/worker/README.md`) names `install-worker.sh` for adding a worker; without it in the repository the
guide points at a file the reader cannot see.

## Cost

None in money.

## Cheapest alternative

d: nothing changes in the check, and the README says where the script is.

## Answer

(written in the admin dialogue; never by the agent that raised the request)

Written by the coordinating session of the admin dialogue, 2026-12-21. The session recommended (b) and asked whether to
allow only those exact addresses in this one file and publish the script. The maintainer said: "I'm okay to reveal it
as it shows potentially ability to build scaling systems. But please be sure it does not reveal any personal details".
So: option (b), on the condition that the script holds no personal details. AP-66 does it.
