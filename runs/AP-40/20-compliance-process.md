---
ticket: AP-40
stage: compliance
role: compliance
result: clear
commit: b9e76722e3f25b73da0898b8113c5c65c0019d67
model: sonnet
tokens_out: total 21017
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The change is a deploy record (`runs/AP-40/19-deploy.md`) and one table row in Bug AP-45. Nothing private is published.
No host name, public page name, home path, address or journal content appears. Result: clear.

## What was done

Read `git diff base...HEAD` (2 files, 87 lines added) in full. Ran `tools/check_private.py commits base..HEAD`: exit 0,
no hit, but it warned that the private list is missing or empty, so names and streets were not checked by the tool.
Therefore I also searched the record by hand for host names, domains, URLs, IP addresses, ports, `@`, and absolute home
paths. Found none. Home paths are written as `~/...`, the host name only as the word "host name" and `<host>`, and the
journal excerpt is cut to times and generic words. The `best.json` hash is shortened. The commit author is the
project's public account with a noreply address.

## Evidence

- Places where data goes: a file in a public repository only. No new log, send or display path; no code is changed.
- Environment file not printed (the record says so); no secret in any command shown.
- Licences, platform terms, money: nothing added, nothing spent.
- AP-45 row: describes the weakness (host name shown by `show-log`), contains no value. It records the open point the
  deploy found, so the next change can fix it.

## Decisions and open points

- Note, not a block: `show-log` still prints the machine's host name on a broadcast screen. Already covered by AP-45
  (the row added here). Until then, run `show-log` only off the broadcast desktop.
- Note: the private list is empty on this clone, so the pattern check does not cover personal names; the manual
  check above does.

## Workflow observations

The deploy author caught the host-name leak in the tool output and kept it out of the record, which is the right habit.
