---
title: A limited GitHub login for the foreman
status: open
kind: account
raised_by: the maintainer's session
blocks: unattended running of the foreman (AP-8); not its development
created: 2026-12-14
answered:
---

## What is needed

Create a GitHub App, or a second account, that can push branches, open and merge pull requests in this repository
and nothing else. Install it on this repository only.

## Why

Agents use the maintainer's own login today. GitHub therefore cannot stop one from switching off the protection of
`main` or changing other repository settings.

## Cost

No money; about fifteen minutes.

## Cheapest alternative

A fine-grained token of the maintainer's account without the administration permission. It limits what the agent can
change, but its work still appears under the maintainer's name.

## Answer
