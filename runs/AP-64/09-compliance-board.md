---
ticket: AP-64
stage: compliance
role: compliance
result: clear
commit: f67b4ae0fc946267b1f15c037c3ed6ddbb4d624a
model: sonnet
tokens_out: total 30511
started:
ended:
---

## Summary

Clear. No worker address, host name, home path, key or personal detail is in any added line. The maintainer's guide and
uninstall script publish nothing private. The held-back install script is correctly out of the tree.

## What was done

Read the diff `base...HEAD` (11 files): the guide (`infra/worker/README.md`), `infra/worker/uninstall-worker.sh`, the
new request about the install script, the answered first-worker request, the session record, the pm's record, the
rewritten AP-64 and AP-65, STATUS, and the two earlier board records. Searched every added line for IPv4 and IPv6
addresses, `ts.net`, home paths, e-mail-like strings and key material.

- Hits: only the sentence "the server does not resolve `*.ts.net` names" (guide line 31, session record line 40), which
  names no host and hints only at the VPN product the project already links publicly in `README.md`. The key path
  `~/.ssh/ap_worker` is a convention, not a home directory, and the key itself is not present. `<ip>` and `<name>` are
  placeholders. `apworker` is the account name on the workers, generic and shared by all.
- The registration is on the server only; the answered request and the session record say so and leave the address out
  on purpose.
- Uninstall script: no address, host name or secret; it deletes only the worker's own user, storage image and units, and
  asks for the user name first. It runs on the maintainer's PC, not here.
- The install script is not in the tree; the new request (a to d) asks the maintainer to decide on the check's
  loosening. That is the right handling (a loosening of a guard is the maintainer's). The guide points at
  `install-worker.sh`, which the reader cannot see yet; that is covered by the open request and STATUS.
- Licence and platform terms: the files are the maintainer's own; nothing third-party is added. Money: none.
- First look's questions: data touched is worker addresses and the key path; they end on the server only; the
  repository carries the mechanism, not the inventory; a failed or lost worker is covered by the guide ("nothing on a
  worker is the only copy", nothing secret goes to a worker).

## Evidence

- CI run 50317559753 on this commit: success.
- `python3 tools/check_private.py commits base..HEAD`: exit 0, with the warning that the private list is missing or empty
  in this clone, so names and streets were not checked by the tool. They were read for by hand in the added text: none
  found.
- Own searches of the added diff lines for addresses, `ts.net`, `/home/`, `/Users/` and e-mail forms: only the hits above.

## Decisions and open points

- Note: the guide's `ts.net` sentence says which VPN product is used. Not private; a note only.
- Note: the check ran without the maintainer's private list; run it where the list is installed before relying on its
  silence about names.
- Note: the guide's "Adding a PC" step 1 names a file absent until the open install-script request is answered.

## Workflow observations

My first search command was refused by the private-data hook, probably on a word in the pattern; a simpler search
passed.
