---
title: "The hook on commands stops mistakes, not deliberate bypass"
status: decided
owner: the maintainer
last_updated: 2026-12-14
---

# The hook on commands stops mistakes, not deliberate bypass

Five test rounds of AP-14 each found one more way to write a command that `.claude/hooks/private_data.py` does not
recognise. A shell text can always be written in one more way, so "no way around" cannot be reached by reading it.

1. **The hook stops mistakes:** commands that an agent could write in normal work. If something private could get out
   that way, the ticket fails.
2. **A deliberate bypass is a note,** not a failure. This loosens what reviewer and tester block, for this hook only.
   Other guards keep the stricter rule unless a decision names them.
3. **Separation stops the rest:** agents that cannot reach private files or the maintainer's login (AP-4), and a scan
   outside their reach before anything is public (AP-8). Until then a deliberate bypass could publish something, and CI
   would report it only afterwards.

**Checks that do not agree no longer wait for the maintainer.** After the third round the session changes the design
or moves the requirement to the ticket it belongs to; after the sixth it files a request and takes the next ticket.
This replaces the three-round stop in [merging without asking](2026-12-14-merge-without-asking.md); the rest of that
decision stands, and loosening a rule, guard or gate is still the maintainer's.
