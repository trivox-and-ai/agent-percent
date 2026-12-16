---
ticket: AP-40
stage: compliance
role: compliance
result: clear
commit: 251f7a079ed2222c99afaf869592d99a4e04dbf3
model: sonnet
tokens_out: total 28635
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The change is the deploy record with its addendum, the two earlier stage records (20, 21) and one row in Bug AP-45.
No host name, public page name, home path, address or journal line is published. Result: clear.

## What was done

Read `git diff base...HEAD` in full (4 files). Ran `tools/check_private.py commits base..HEAD`: exit 0, but it warned
that the private list is empty, so names were not checked by the tool. By hand I searched all four files for the
machine's host name (the output of `hostname`: 0 hits, checked by count only), absolute home paths, URLs, IP
addresses, e-mail marks, domains and secret words: none. The commit author is the project's public noreply account.

## Evidence

- Home paths are written `~/...`; the journal is shown only as times and generic words; the host name appears only as
  the words "host name" and as the command `hostname` inside a count, never as a value.
- New data places: none (files in the repository only; the addendum was read-only on the live show and counts lines
  without printing them).
- The one hash of the "other project" (containers and services, count and sha256) is a digest of names and start times; it
  names nothing and cannot be reversed. Note only.
- AP-45 row describes the weakness (`show-log` shows the host name), no value. Licences, terms, money: nothing added.

## Decisions and open points

- Note: `show-log` still prints the host name on every journal line; AP-45 covers it. Do not run it on the broadcast
  desktop until fixed.
- Note: the private list is empty on this clone, so personal names were not pattern-checked.

## Workflow observations

None.
