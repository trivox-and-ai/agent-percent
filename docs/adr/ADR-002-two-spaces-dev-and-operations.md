---
title: "ADR-002: two spaces, development and operations"
status: accepted
owner: the maintainer
last_updated: 2026-12-14
---

# ADR-002: two spaces, development and operations

## Context

The outline had three places: a development server, a production server and a website host. There is one computer
today. It is also somebody's personal machine, while the stream and the website are meant for everybody.

## Options

1. **Two spaces**, on one computer now and on two later. One space to protect from the public, one to expose.
2. Three places, the website hosted apart. One more thing to run and to keep in step.
3. One space for everything. Simple, but whatever is on the development side is one mistake away from the stream.

## Decision

Option 1, decided by the maintainer.

- **Development space:** the backend of the development ecosystem: foreman, agents, board, run records. Never public.
- **Operational space:** where the video stream is made: agent desktop, game, capture, studio, and the website with
  its backend. It becomes publicly available later.
- Both start on the present computer as separate spaces and move to separate computers without a redesign.

What this means while they share one computer:

- The operational space is isolated as if it were a different computer already: its own system, its own user, its own
  virtual screen and its own credentials. It sees no personal files, no development checkout and no real desktop.
- The two exchange only what is published anyway: releases go to operations through the pipeline, board exports and
  run results go out. Operations cannot start anything in development.
- Nothing public is served directly from a home connection, since that would publish its address.

## Consequences

- The website is part of operations. There is no third place.
- Which isolation is used (virtual machine or container) and how the website is reached are decided in AP-4.
- Moving to a second computer must be a deployment, not a project; AP-4 proves it by building the space from nothing.
- To revisit if the website must stay up while operations are down: then its static part may be hosted apart.
