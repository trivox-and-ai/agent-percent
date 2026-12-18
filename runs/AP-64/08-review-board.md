---
ticket: AP-64
stage: review
role: reviewer
result: change
commit: f169c8768e737a3cfca65131a426715b0a8a4683
model: sonnet
tokens_out: total 44916
started: 2026-12-18
ended: 2026-12-18
---

## Summary

The pm's rewrite of AP-64 and AP-65 is sound and checkable without a real worker, and the held-back install script is handled as the rules require. One blocking finding: the two files put in `infra/worker/` are not the maintainer's files unchanged, although the session note, the request and the pm record all say they are.

## What was done

Review of the change in `f169c87` against `base` (board, admin, STATUS, `infra/worker/`).

| Question | Result | Proof |
|---|---|---|
| Files the maintainer's, unchanged | NOT MET | `diff ~/inbox/ap-worker/USING-WORKERS.md infra/worker/README.md`: the whole "Adding a PC" section (lines 62-83, the install steps, the VPN policy example, removal) is replaced by a two-line bullet. `diff` of `uninstall-worker.sh`: last line changed from `("Adding a PC" in the worker guide)` to `(README step 3)`. |
| Held-back script handled per rules | Met | `install-worker.sh` is absent from `infra/worker/`. `admin/requests/2026-12-18-worker-install-script-addresses.md` names the refused lines, options a to d, the cheapest alternative, and leaves the answer empty for the maintainer. No change to `tools/check_private.py` or the hook. |
| AP-64 DoD follows the guide | Met | Each item names a guide section; I walked the guide's bullets and commands against the 17 items. All are stated against a stand-in, each "seen to fail". The README-unchanged item holds with the repository's README. |
| Every item checkable without a real worker | Met | Stand-in for `ssh`, `ap-worker-info`, `systemd-run`, `systemctl`, `rsync`; the real-machine items sit in AP-65. |
| pm reading 1: "only slower" means the job still runs on the server | Sound | The guide says "everything here must keep working, only slower, when no worker answers"; the item keeps the heavy-slot rule. |
| pm reading 2: scripts leave AP-65, the install script waits on its request | Sound | The maintainer gave the hand-over to the admin session ("Put all three in infra/worker/"); AP-65's real job does not use the install script. |
| AP-65 change right | Met | `blocked_by: AP-64`; first-worker request is answered in the diff; items use the guide's terms (`EXIT`, `jobs/`, `cache/`, `limits.cpus`, `memory_max`, `disk_bytes`, `maintainer_at_desk`). |
| Anything else on the board changed wrongly | No | Changed board files are only AP-64 and AP-65. STATUS lines 36-40 and 76-80 agree with them. |

## Evidence

- CI run 50315808485 on this commit: success (as given in the task; not rerun by me).
- `python3 tools/board.py validate` in the clone: `board is valid: 64 tickets`.
- `cmp` and `diff` of the three inbox files against the repository, as above. The inbox `install-worker.sh` was not copied, which is the intended hold.
- `grep -n "install-worker\|step 3" infra/worker/*`: `README.md:62` still says the maintainer runs `install-worker.sh` (not in the repository); `uninstall-worker.sh:39` points to "README step 3", which does not exist in the edited README.
- I could not run any worker command: no worker was tried and none is needed for this change.

## Findings

### Blocking

1. `infra/worker/README.md` lines 62-63 and `infra/worker/uninstall-worker.sh` line 39: the maintainer asked for his files, and this guide is declared the contract. They differ from the originals in `~/inbox/ap-worker/`: the README lost the "Adding a PC" and removal section, and the uninstall script's closing message was reworded. This is not disclosed. `admin/sessions/2026-12-18-worker-pcs.md` line 45 says "copied unchanged", `admin/requests/2026-12-18-first-worker.md` says the guide was handed over, and `runs/AP-64/06-pm.md` line 30 says "both unchanged". Those claims are false. The edit also leaves a dangling pointer: the script says "README step 3", but the README has no such step. Fix: either copy both files exactly (the VPN policy snippet holds no address; if the privacy check refuses something, file that as a request), or record the edit as such with the reason, in the session note, the request and the pm record, and make the script's pointer match the README. A change to the maintainer's contract text should be the maintainer's to approve.

### Notes

1. `infra/worker/README.md` line 62 names `install-worker.sh`, which the repository does not hold. The install-script request already records this.
2. `admin/requests/2026-12-18-first-worker.md`: the answer section says it is never written by the agent that raised it, yet the agent text sits below that line. It quotes the maintainer's words, so this is wording only.
3. AP-64's first item says "the registry folder the guide names"; the guide gives `~/.config/agent-percent/workers/<name>.json` only as "for example". The plan should state that it fixes this folder.
