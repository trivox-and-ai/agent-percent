---
title: The worker install script's exception in the privacy check holds three more general IPv6 ranges, eleven values in all
status: decided
owner: the maintainer
last_updated: 2026-12-22
---

# The worker install script's exception in the privacy check holds three more general IPv6 ranges, eleven values in all

**Decided by:** the maintainer, 2026-12-22, with option (a) of
[the request](../../admin/requests/2026-12-22-worker-script-ipv6-ranges.md) (`admin/sessions/2026-12-22-worker-script-ipv6-ranges.md`).
**Supersedes in part** [the eight-value exception](2026-12-21-worker-script-address-exception.md), whose other terms
stand. **Built by:** AP-67; the terms are in `runs/AP-67/03-plan-decision.md`.

## Decision

- **Three values are added**, each passing only as a whole word in `infra/worker/install-worker.sh`: the general IPv6
  ranges for unique-local addresses (the `/7` range), link-local addresses (the `/10` range) and multicast (the `/8`
  range), each with its prefix length. They stand on the script's line that lists the IPv6 networks a worker job may not
  reach. Every network uses them; none is an address of a machine, home or VPN.
- **Why now:** AP-67 makes the check see IPv6 addresses in their shortest form, and with that it sees these three, which
  it could not see before.
- **Everything else is unchanged:** the one path, compared for equality; every other address refused, also one inside a
  listed range; values as constants in `tools/check_private.py` that no option or file can set; the compliance agent
  reads every later change of the script whole for personal details; and only the maintainer widens the list, in the
  admin dialogue. There is no twelfth value without that.
