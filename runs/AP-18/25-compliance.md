---
ticket: AP-18
stage: compliance
role: compliance
result: clear
commit: f8a78ee4480383ce9a9669091578f0282cd47475
model:
tokens_out: total 21190
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. Since the look at 59af298 only `show open` changed: it prints the address a viewer opens and no longer needs a desktop. No new data path, no new dependency, no money.
The private-value check ran with an empty private list, so names were checked by reading only.

## What was done

- `python3 tools/check_private.py commits base..HEAD`: no finding; warning that the private list is missing or empty.
- Read the diff 59af298..HEAD for `services/runner/show` and `services/runner/test_show.py`; searched the new records 21, 23, 24 and the ticket for home paths, addresses, mail-like text, keys: only the local address and example test hostnames.

## Evidence

- `show open` prints either `https://` plus the first name from the `AGENT_PERCENT_HOST` environment variable, or the local address. The name is the page's public address, meant to be shown; it is read from the environment and not written to a file or sent anywhere. The browser is started only when a screen exists, with output discarded.
- The tests use example hostnames, run no secret, and do not touch the results folder or the running show.
- Record 24 names the tailscale funnel command only as a status check with its counts; no host name or account value is in it.

## Decisions and open points

- Note: the public name will appear in the terminal on the stream when `show open` runs; that is the intended public address, so it is not a leak.
- Note: the maintainer should fill the private list (`tools/check_private.py install`) so names can be checked by pattern.

## Workflow observations

- The empty private list keeps weakening the pattern check.

<!-- The session expanded the short hash f8a78ee in the commit line to the full hash, which the board tool requires; nothing else was changed. -->
