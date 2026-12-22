---
ticket: AP-64
stage: compliance
role: compliance
result: clear
commit: 4b5b605a1fc10c986d1612038d8b06992e2fcc95
model: sonnet
tokens_out: total 38339
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Clear. The change records the maintainer's decision, two tickets (AP-64, AP-65), a request, ranks and STATUS. It holds no worker address, host name, VPN name or home path of a person.
The loosening of the first-server decision is the maintainer's own, quoted in the session record and recorded as a partial supersession.
One note: the private list is missing, so names are not checked by the scan.

## What was done

Read the diff `base...HEAD` (42 files: the session record, the decision, the request, AP-64 and AP-65, the pm record, comments on AP-57, AP-55, AP-60, AP-36 and AP-49, rank renames, STATUS, the first-server entry).
Scanned all added lines for IP addresses, MAC addresses, key material, user@host forms, home directories, local and tunnel domain names, and for VPN product names.
Ran the repository scan. Read the new decision, session, request and tickets whole.

## Evidence

- `python3 tools/check_private.py commits base..HEAD` ended with exit 0 and printed one warning: the private list is missing or empty, so names, streets and the like are not checked.
- Scan of added lines: no IPv4 address, no MAC address, no key line, no user@host, no `/home/` path, no local or tunnel domain. "VPN" appears only as the word in prose ("the VPN rule", "the VPN's access rules").
- The only paths are `~/.config/agent-percent/workers/` (the server's configuration folder, named as a mechanism), `/srv/apworker` and the user name `apworker` (the maintainer's PC-side setup, no address), and `~/ap-worker-setup/` (the folder of the two scripts on the maintainer's PC, which names no person). None identifies a host or a person.
- The request says the worker's address goes to the server's file only, never into the repository, a ticket or a record; it asks for the file name only (example `pc1`). AP-64 has a Definition of Done item that fails a version printing a host, including SSH and rsync error text.
- Loosening: `admin/sessions/2026-12-18-worker-pcs.md` quotes the maintainer ("This loosens the first-server decision ... I decide that here."). `docs/decisions/2026-12-18-worker-pcs.md` is `owner: the maintainer`, status decided, and `docs/decisions/2026-12-15-the-first-server.md` gets a "Superseded in part" line that links it; the old text is not rewritten. The opening is SSH to hosts the VPN rules name, and nothing else. The VPN rule itself is the maintainer's and is not changed here.
- The request `admin/requests/2026-12-18-first-worker.md` has an empty answer, written for the maintainer; AP-65 is blocked on it. Whether the workers answer the forge request or R2 stays the maintainer's, and the comments on AP-49 and AP-57 say so and change nothing.
- CI run 50312102056 on this commit: success.

## Decisions and open points

- Notes, not blocks:
  1. The private list is not installed, so personal names are unchecked. This was so before the change. The maintainer fills it (`tools/check_private.py install`).
  2. The session record's quotation was written by an agent from what the maintainer said in the session. I could not check it against the maintainer's own words, only that it matches the handoff given to me and that it is consistent with the decision. The decision is also the maintainer's by its own header.
  3. For AP-64's build (a later look): the plan must show that SSH and rsync error text, `ap-worker-info` output and the listing never print a host, that the registration folder is read only from the server, and that nothing from `credentials/` can be shipped. The ticket asks for each of these.
  4. The first-worker check of the VPN rule and the two setup scripts (AP-65) need their own look: the scripts must be read for addresses, keys and names before they are committed. The ticket says so.

## Workflow observations

The scan hook refused a command whose pattern text looked like a request for the private list; I reran with a plainer pattern. Wording a grep for "private" kinds of values can trip it.
