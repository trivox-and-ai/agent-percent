---
ticket: AP-64
stage: compliance
role: compliance
result: clear
commit: f169c8768e737a3cfca65131a426715b0a8a4683
model: sonnet
tokens_out: total 28155
started:
ended:
---

## Summary

Clear. No worker address, host name or home path is in any file of the change; the two maintainer files publish nothing private.
The privacy check found nothing (its private list is not filled, so names and streets were checked by hand).

## What was done

Read `git diff base...HEAD` in full (9 files): the guide, the uninstall script, the request answered, the new request, the session record,
the pm's record and rewrite of AP-64 and AP-65, STATUS. Ran the check and searched every changed file for IPv4 addresses, `ts.net`,
home paths, e-mail forms, tokens, passwords and VPN product names.

## Evidence

- CI run 50315808485 on this commit: success.
- `python3 tools/check_private.py commits base..HEAD`: no finding; warning only that the private list is missing or empty.
- Search of the changed files: no IP address, no home path of a person. Matches are the generic user name `apworker`, the key
  path `~/.ssh/ap_worker` (a convention, no home directory), `<ip>` placeholders and the sentence that the server does not resolve `*.ts.net` names.
- `infra/worker/README.md`: placeholders only (`<worker host from the registry>`); it says registry, names and addresses stay on the server.
- `infra/worker/uninstall-worker.sh`: no address, key or personal detail; it asks for confirmation before deleting.
- The session record leaves the address out on purpose; the answered request says the address is in no file of the repository.
- Licences and money: nothing added from outside, nothing spent.

## Decisions and open points

- The install script is correctly kept out; its request (`admin/requests/2026-12-18-worker-install-script-addresses.md`) is the
  maintainer's to answer (loosening a guard). Not a block for this change.
- Note: the guide and one line of the session record mention `*.ts.net`, which hints at the VPN product. Not private; a note only.
- Note: the README points to `install-worker.sh`, which is not in the repository until the request is answered.
- Note: the private list is empty, so personal names are not machine-checked here (existing open item).

## Workflow observations

The coordinating session's hook refusal of the install script, followed by a request instead of a workaround, is the right way.
