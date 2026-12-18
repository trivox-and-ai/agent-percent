---
ticket: AP-64
stage: compliance
role: compliance
result: clear
commit: 7b91780c560471eda589f7b60e76262c916cd81e
model: sonnet
tokens_out: total 31537
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Clear. No worker address, host name, VPN name or personal home path is in any file of the change.
The loosening of the first-server decision is the maintainer's own: quoted in the session record, recorded as a partial supersession.
The last commit (7b91780) only separated the maintainer's words from the project's notes in the decision; it adds nothing private.

## What was done

Read `git diff base...HEAD` (44 files): the decision, the session record, the request, AP-64, AP-65, the pm record, the earlier compliance and review records, the first-server entry, STATUS, comments on other tickets, rank renames.
Scanned all added lines for IPv4 addresses, key material, user@host forms, home directories, local or tunnel domains and VPN product names. Ran the repository scan.
Compared the decision with the session record, to see whose words bind.

## Evidence

- CI run 50313190714 on this commit: success.
- `python3 tools/check_private.py commits base..HEAD`: no finding; one warning that the private list is missing or empty, so names are not checked (a standing note, not made worse here).
- Scan of added lines: no IPv4 address, no key line (neither public nor private), no user@host, no `/home/` path, no local, LAN or tunnel domain. "VPN" appears only as a word in prose.
- Paths present: the server configuration folder for worker files (a mechanism), `/srv/apworker`, the user name `apworker` and the setup folder name on the maintainer's PC. None names a host or a person.
- The request and AP-64 keep the address out of the repository, tickets, records and output. AP-64's Definition of Done fails a version that prints a host, SSH and rsync error text included, and refuses anything from `credentials/` or an environment file on a worker.
- Loosening: the decision names "the maintainer, admin session 2026-12-18" as decider; the session record quotes the maintainer ("This loosens the first-server decision ... I decide that here"). The first-server entry gains a "superseded in part" line with a link; nothing is rewritten. The key's public half is not in the repository; its private half is said to stay on the server.
- Licences and money: nothing added with a licence; no spending. The maintainer's two setup scripts are not in this change; AP-65 checks that they hold no address before they are committed.

## Decisions and open points

- Notes, not blocks: (1) the private list is missing, so names and streets are unchecked; (2) the real VPN rule is the maintainer's to put in, and the request says so; (3) AP-64's plan must say whether a job on a worker holds the heavy slot, and file a request if it loosens that decision (the pm already says this).

## Workflow observations

None.
