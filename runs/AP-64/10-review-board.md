---
ticket: AP-64
stage: review
role: reviewer
result: merge
commit: f67b4ae0fc946267b1f15c037c3ed6ddbb4d624a
model: sonnet
tokens_in:
tokens_out: total 38655
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Merge. The guide and the uninstall script in `infra/worker/` match the maintainer's current files byte for byte. The
install script is held back through a request. AP-64's items follow the guide and need no real worker. AP-65's change is
right. No blocking finding.

## Definition-of-Done checks

| Question | Result | Proof |
|---|---|---|
| Files are the maintainer's current ones | Met | `cmp ~/inbox/ap-worker/USING-WORKERS.md infra/worker/README.md` and `cmp` of `uninstall-worker.sh`: no difference. The inbox files are dated 14:24 and the copies 14:43, so the copies are the revised hand-over, with "Adding a PC". |
| Held-back script handled as the rules require | Met | `install-worker.sh` is absent. The request names the refused lines. I compared lines 185-200 of the inbox script: ranges and the VPN DNS addresses, as stated. It gives options a to d, leaves "Answer" empty, and `tools/check_private.py` and the hook are untouched. STATUS lists it as the maintainer's open item. |
| AP-64 DoD follows the guide, including "Adding a PC" | Met | I walked the guide's contract bullets, the job commands and "Several workers" against the items. Each item names its guide section. The "Adding a PC" rule (one registry file, nothing else changes) is the registry item with a second file. Install and VPN steps are the maintainer's, so they are out of scope. |
| Every item checkable without a real worker | Met | All items are stated against a stand-in for ssh, `ap-worker-info`, `systemd-run`, `systemctl` and rsync, each "seen to fail". Real-machine checks are in AP-65. |
| AP-65 change right | Met | `blocked_by: AP-64` only. The first-worker request is answered. The install-script item is removed with its reason in the comment. The items use the guide's terms. |
| Records state what happened truly | Met | The session note says "copied ... byte for byte" and "revised ... review found the repository's copies were the earlier versions". That is true now. `06-pm.md` says "both unchanged", also true. |
| Other board changes | None wrong | Board diff is AP-64 and AP-65 only. STATUS lines agree with them. |

## Evidence

- CI run 50317559753 on this commit: success, as given in the task. I did not rerun it.
- `cmp` of all three inbox files against the repository: README and uninstall identical; the inbox `install-worker.sh` is absent from the repository, as intended.
- `python3 tools/board.py validate` in the clone: `board is valid: 64 tickets`.
- I could not run the private-values check on the two files by path, because the CLI takes subcommands. CI is green, and the files are the maintainer's.
- I did not check the "210 GB free" claim, since it needs the real worker.
- No worker address appears in the diff; the README holds only `apworker` and the key path, which are the maintainer's text.

## Findings

### Blocking

None.

### Notes

1. `infra/worker/README.md` names `install-worker.sh`, which the repository does not hold. The install-script request records this.
2. `board/backlog/008-AP-64.md`, first item: "the registry folder the guide names". The guide gives `~/.config/agent-percent/workers/<name>.json` only as "for example". The plan should state the folder it fixes.
3. The answer section of `admin/requests/2026-12-18-first-worker.md` is written by the coordinating session. It says so and quotes the maintainer. This is wording only.
