---
title: The first server, shared for now, reached only through the maintainer's VPN
status: decided
owner: the maintainer
last_updated: 2026-12-18
---

# The first server, shared for now, reached only through the maintainer's VPN

**Decided by:** the maintainer, admin session 2026-12-15.

## Decision

- Development and operations of Agent% move to one small rented server that another project still uses until it
  moves out. A breakage there is acceptable to the maintainer for this short time.
- Agent% runs under its own user without administrator rights, with rootless containers and a limit on processor and
  memory for the lab. The files of the other services are closed to that user.
- The server joins the maintainer's private VPN with its own tag. The VPN's access rules let the maintainer's devices
  reach it and let it reach nothing; a test in those rules checks this on every change, and a connection attempt from
  the server to the maintainer's devices was seen to be refused. Nothing in the project names an address.
- The live page is public through the VPN's own public-address service, with no other open port of its own. It is not
  announced before AP-21.
- The model thinks on the maintainer's subscription only while the maintainer is connected in a terminal. Otherwise the
  page shows that the agent rests and waits for a human decision, or that it waits for tokens at the usage limit.

## Why

The maintainer wants to watch and steer from any device, and a public page is needed to learn from viewers. A separate
server costs money and time; the shared one is there now and will be cleaned. The VPN rules keep a broken server from
reaching the maintainer's other machines, which hold private data.

## Follow-ups

AP-22 (a resting show must not load the shared server), AP-23 (set the server up by script), AP-24 (deploy from `main`),
AP-25 (the development system's state on the page), AP-26 (many viewers). AP-4 keeps the decisions on the stack, the
stream and a separate server.

**Superseded in part** by [the README links the live page](2026-12-15-the-readme-links-the-live-page.md) (2026-12-15):
the README links the page; announcing it elsewhere still waits for AP-21.

**Superseded in part** by [worker PCs](2026-12-18-worker-pcs.md) (2026-12-18): the server may open SSH to the worker
hosts the VPN rules name, and to nothing else.
