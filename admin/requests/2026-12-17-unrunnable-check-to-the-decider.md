---
title: A check the tester may not run goes to the decider before the next round
status: open
kind: loosening a gate
raised_by: the retro of AP-24 (proposal 2)
blocks: nothing; until it is answered, such a check fails the round like any other, and the third-round rule applies
created: 2026-12-17
answered:
---

## What is needed

A decision of the maintainer: may the `finish` skill say that a check the tester reports it may not run (because it
would touch something the checkers may not use, such as the user manager of the live show) is brought to the decider
before the next round, instead of only after the third round without agreement?

## Why

AP-24 needed four rounds of checks. From round 1 the tester said it could not run one Definition-of-Done item on this
machine; rounds 2 and 3 failed on the same item, and only after round 3 did the decider move it, word for word, to the
ticket where it can be run (AP-49). About 290 000 tokens went to that one item (`runs/AP-24/retro.md`).

Compliance found, at its first look at 7ec16bf, that the sentence loosens a gate (the record of that look was lost before it was copied back; this states its finding): a tester's `fail` could be
set aside from the first round, while today that is allowed only after the third. So it is not applied.

## If yes

The skill says: the decider records the reason; the item moves word for word into the Definition of Done of the ticket
where it can be run, and stays unticked here; and the round still counts toward the third and sixth round limits.

## If no

Nothing changes. The plan rule from the same retro (a check must be one the tester can run in its own clone) should
keep such items out of a plan in the first place.
