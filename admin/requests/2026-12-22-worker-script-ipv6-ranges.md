---
title: May the worker install script keep its three general IPv6 ranges once the privacy check sees them?
status: answered
kind: rule-loosening
raised_by: the decider (`runs/AP-67/03-plan-decision.md`, condition 1), from AP-67's plan
blocks: AP-67
created: 2026-12-22
answered: 2026-12-22
---

## What is needed

Choose one:

- **(a) Recommended.** Add exactly three more values to the privacy check's exception for `infra/worker/install-worker.sh`:
  the general IPv6 ranges for unique-local addresses (the `/7` range), link-local addresses (the `/10` range) and
  multicast (the `/8` range). They are on the script's line that lists the IPv6 networks a worker job may not reach.
- **(b)** You change that line of the script yourself, and the exception stays at eight values.
- **(c)** AP-67 stays unbuilt, and the privacy check keeps missing IPv6 addresses in their shortest form.

## Why

AP-67 makes the privacy check see IPv6 addresses written with only two colons. Once it does, the check also sees these
three ranges in the worker script, which it could not see before. They are the same kind of value as the eight you
allowed on 2026-12-18 (`admin/requests/2026-12-18-worker-install-script-addresses.md`): general ranges that every
network uses, not an address of any machine, home or VPN. Your answer then covered eight values and said there is no
ninth, so these three need your word. Without it, CI would refuse the script as soon as the wider check merges.

## Cost

No money. One answer.

## Cheapest alternative

(b): you rewrite the line so it needs no exception. Nothing in AP-67 is built until you answer.

## Answer

(written in the admin dialogue; never by the agent that raised the request)

Written by the coordinating session of the admin dialogue, 2026-12-22. The session recommended (a) and asked: "For
AP-67, may I add exactly those three general IPv6 ranges to the privacy check's exception for the worker install
script?" The maintainer said: "Yes and yes (the answers)", the first yes answering this request. So: option (a), the
three ranges and no others, under the terms of the earlier exception. Recorded in
`docs/decisions/2026-12-22-worker-script-ipv6-ranges.md`; AP-67 builds it.
