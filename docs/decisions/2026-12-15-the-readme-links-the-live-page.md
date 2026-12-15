---
title: The README links the live page
status: decided
owner: the maintainer
last_updated: 2026-12-15
---

# The README links the live page

**Decided by:** the maintainer, admin session 2026-12-15 (`admin/sessions/2026-12-15-lab-screens.md`). Supersedes, in
part, [the first server](2026-12-15-the-first-server.md), which said the page is "not announced before AP-21".

The maintainer's words: "Add link to the public URL to the README file - so github visitors can easily see the results"

## Decision

The repository's `README.md` links the public address of the live page, so that a visitor of the repository can watch
the search. This is the only change: posts elsewhere, a stream and a wider announcement still wait for AP-21, whose
fixes the maintainer wants first.

## What was checked before publishing the address

- The address belongs to the VPN's public-address service. Its network part is the service's random default and the
  machine part is the project's name, so it names no person, account or place.
- The page answered from outside with the Freedoom notice on it.
- The page server answers only under that name and serves only the page, the level, the story and the picture
  (AP-18, checks seen to fail).

## What visitors see, said plainly

Most of the time the agent rests: it thinks only while the maintainer is connected, so a visitor mostly sees the best
attempt replayed and a message that the agent waits for a human decision. The README says so.

## What would make us revisit

Load from visitors that the shared server cannot carry (AP-22, AP-26), anything private appearing on the page, or the
move to a different address (AP-24, AP-4): the link is then updated or removed by a decision of the maintainer.
