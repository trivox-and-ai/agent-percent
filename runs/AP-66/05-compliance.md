---
ticket: AP-66
stage: compliance
role: compliance
result: clear
commit: 01eddab98959cb7cea290c2a84c2dc5008313ab4
model: sonnet
tokens_out: total 45003
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Clear. The install script was read whole: no name, contact, host name, key or address of the maintainer's machines. Its
sha256 is the one the plan look recorded. The tests, records and decision file hold no private value and no excepted
address written plainly.

## What was done

Read the ticket, the plan look (`02-compliance-plan.md`), the build record, `git diff base...HEAD` (15 files), the whole
of `infra/worker/install-worker.sh` (312 lines), the change to `tools/check_private.py` and both test files' added lines.
Ran `python3 tools/check_private.py commits base..HEAD` (exit 0). Addresses are not quoted here.

## The script, read whole

- sha256 of `infra/worker/install-worker.sh` at this commit: `4cd498c2637b47b2dd0b13d2fc96a8dd8191dcd9be1b65b583b6aef46ba65ea6`.
  The plan look's record (item 1 of the plan, confirmed in `02-compliance-plan.md`) gives the same value. `cmp` against the
  maintainer's original in the inbox is silent. Git mode is 100755.
- **Names, contacts:** none. The account is the generic default, its comment is the project name.
- **Host names, addresses of the maintainer's machines:** none. No worker or server address, no `*.ts.net` name; the
  orchestrator's addresses are a required argument.
- **Keys:** none; it reads a public key file at run time and refuses a private one.
- **Addresses present:** only the eight general values (six ranges every network uses, the VPN product's two published
  DNS addresses). They tell a reader which VPN product is used, which the answered request accepts.
- **Home paths, emails, phone numbers:** none. Paths are generic (`/srv/<user>`, `/var/lib/<user>`).
- **Platform facts:** an Arch-family PC with btrfs and Timeshift, "the maintainer's own PC" (generic phrase). Not personal data.
- **Outside services:** the distribution package manager and one request to a public code host as a connectivity test.
  No licence, platform-term or money point. No third-party code.
- Not checked: the maintainer's private list, which is missing on this server (the check printed its warning). The
  reading found no name-like word.

## Other files

- **Tests and the script of broken versions:** a search of every added line for IPv4 forms, IPv6 prefixes, `.ts.net`, email
  forms and home paths found only values written in pieces (the excepted ones joined at run time) and generic example
  addresses that are not the maintainer's (a private-range host and public resolver addresses, each split in the source).
  No excepted address is quoted plainly.
- **`tools/check_private.py`:** path and values are constants written in pieces; no option or file widens them; a finding
  prints place and kind only (test `test_a_refusal_at_the_path_shows_place_and_kind_only`). An old installed copy refuses
  the script, so it fails closed.
- **Records, decision file, ticket, STATUS, CHANGELOG, READMEs:** no private value, no name, no address.
- **First look's conditions:** 1 met (this record); 2 met (above); 3 the build touched no shared hooks folder yet, and the
  build record says how to update after the merge and how to undo; 4 the note about two-colon IPv6 forms is in the build record
  for the `pm`.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: exit 0, with the warning that the private list is missing or empty.
- No CI run exists: the branch is not pushed, by design. The test results in the build record are the builder's, not mine.

## Decisions and open points

- For the coordinator: after the merge, run `python3 tools/check_private.py install` in the main checkout (STATUS item).
- Note: the guide does not link the script; that is the maintainer's file and not a compliance point.
- Note: later changes of the script need this same whole reading.
- Nothing for the maintainer.

## Workflow observations

The private list's absence on this server means names are checked by reading only.
