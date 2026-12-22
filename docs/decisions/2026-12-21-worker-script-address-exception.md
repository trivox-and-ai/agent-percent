---
title: The privacy check lets eight general network values pass in the worker install script, and nowhere else
status: superseded
owner: the maintainer
last_updated: 2026-12-21
---

# The privacy check lets eight general network values pass in the worker install script, and nowhere else

**Superseded in part** by [three more general IPv6 ranges](2026-12-22-worker-script-ipv6-ranges.md): the exception
holds eleven values; everything else here stands.

**Decided by:** the maintainer, 2026-12-21, with option (b) of
[the request](../../admin/requests/2026-12-18-worker-install-script-addresses.md), on the condition that the script
reveals no personal details. **Built by:** AP-66; the terms are in `runs/AP-66/03-plan-decision.md`.

## Decision

- **The path** is `infra/worker/install-worker.sh`, compared for equality from the top of the repository, and only as a
  regular file in UTF-8. A copy under another name, a symlink at the path and the text sent anywhere else get no exception.
- **The values** are eight, each passing only as a whole word: the three home and office ranges, the link-local range,
  the VPN's shared range and the multicast range, each with its prefix length, and the VPN product's two DNS addresses
  (one IPv4, one IPv6). Every network uses the ranges, and the DNS addresses are publicly documented. None is an address
  of a machine of the maintainer.
- **Everything else stays refused** in that file as anywhere: every other address, also one inside a listed range, and
  every email address, credential, home path, phone number and value of the private list.
- **Only the maintainer widens it**, in the admin dialogue: no ninth value and no second path without that. Path and values are
  constants in `tools/check_private.py`; no option, variable or file sets them, and the script cannot. A test holds
  both a second time.
- **Every later change of the script is read whole by the compliance agent for personal details** before it is merged.
  The check cannot see a telling word beside an allowed range, or a name that is not on the private list.

## Notes

- The values stand in the check in pieces, because the check reads its own file like any other and refuses them there
  when they are written plainly. A reader can still see which range is meant, which a hash would hide.
- The installed copy of the check beside the git hooks carries the list with it. An older copy refuses the script and
  never lets more through; `python3 tools/check_private.py install` brings it up to date.
