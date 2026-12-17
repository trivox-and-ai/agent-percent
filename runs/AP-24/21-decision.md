---
ticket: AP-24
stage: decision
role: decider
result: move
commit: 5f0d06aadc523759f28c3217f893ddb1453c16ff
model: opus
tokens_out: total 105128
started: 2026-12-17T10:38Z
ended: 2026-12-17T10:58Z
---

## Summary

Three rounds of checks did not agree. The one failure left is the same in all three: the item "`deploy install` ...
proven with test names on the real user manager, and seen to fail" cannot be checked by anyone but the builder on this
machine. Its only user manager runs the live show, checkers may not touch it, and a private `systemd --user` was
refused.

**The proposal as worded loosens a gate, and I do not take it.** It keeps the item in AP-24 and ticks it on the
builder's run 6 alone. That turns one item's proof from "review and test both show it" into "the builder shows it".
`RULES.md` §3 forbids that ("No agent approves its own work"), and so does the `finish` skill, step 2 ("Tick the
Definition-of-Done items that both records show as proven, and no others"). Three testers in a row declined to count
that run, and they were right to. Only the maintainer may decide this form (`RULES.md` §4, last line).

**I decide the move the skill allows instead.** The clause that cannot be proven here, "proven with test names on the
real user manager, and seen to fail", leaves AP-24 word for word. It goes to AP-49, whose own work runs it on a user
manager that holds no live show. AP-24 keeps what an independent checker can prove here: the install, idempotent, with
test names against a stand-in manager, seen to fail. AP-24 then claims less, and every claim it keeps is checked by
three agents. So this is a move, not a loosening, and no request to the maintainer is needed.

## The proposal

From the coordinator, after round 3 (`runs/AP-24/18-compliance.md` clear, `19-review.md` merge, `20-test.md` fail):
- The install item "stands as proven by the builder's run 6 plus the stubbed-manager tests".
- The independent re-run belongs to AP-49.
- The tester's other finding (a `set_aside` made a no-op is not caught by the builder's `TheDeploy` tests) gets a test
  and a mutation before round 4.

## What I read

`CLAUDE.md`, `RULES.md` (§3, §4), `docs/workflow.md`, `.claude/skills/finish/SKILL.md`, the ticket, AP-49, AP-46, the
checks of all three rounds (`12` to `20`), and the build record's live runs, Round 2 and Round 3 in
`runs/AP-24/11-build.md`. I also read condition 1 of `07-plan-decision.md`, the install rows of `05-plan.md` and the
round-3 mutations in `infra/prod-server/seen_to_fail_deploy.py`. I ran nothing.

## What all the failures have in common

| Round | Compliance | Review | Test | What failed |
|---|---|---|---|---|
| 1, f811f37 | clear | merge | fail | non-UTF-8 bytes in `good` or `failed` (fixed in round 2); install on the real manager not run |
| 2, bdde87c | clear | change | fail | install on the real manager: its code changed after the builder's live run, and no check ran it again; same gap for the tester |
| 3, b7942b8 | clear | merge | fail | install on the real manager not run (permission check refused a private manager) |

The kind "a file the deploy reads back may be damaged or of another shape" ran through rounds 1 to 3 and has converged.
Round 3's tester ran 45 shape subcases plus links, pipes and `/dev/zero`, and all passed.

The failure in every round is a proof bound to a resource the checkers may not use. The Definition of Done asks for one
item to be proven "on the real user manager". On this machine that manager is the live show's. So by design only the
builder can produce that proof, and no number of rounds can change it. This is the "move what cannot be met here" case
of the `finish` skill. It is not a design fault in the deploy code, so no design change is needed.

## Options considered

1. **The proposal: tick the item on the builder's run 6.** Rejected. It loosens the independence of the test for one
   item, which is the maintainer's to allow (see the summary). Note: AP-49's comment of 2026-12-16 by the coordinator
   ("The builder's run under test names stands for AP-24") records this form. It has to be replaced in the move (below).
2. **Let a tester install test-named units on the live manager.** Rejected. It changes what a checker may touch beside
   the live show, so it loosens a guard. Only the maintainer can allow it.
3. **A private user manager on this machine.** Already tried twice: it ended at once in round 2, and the permission
   check refused it in round 3. Retrying a refused action is not allowed.
4. **Move the real-manager clause word for word to the ticket whose work runs it, and keep in AP-24 what can be proven
   here.** Taken. Reasons:
   - The `finish` skill names this as the way out after the third round.
   - It is the same rule the plan stage applies to items only a later run can prove ("moved word for word into the
     Definition of Done of a follow-up ticket whose own work runs that check").
   - AP-49's work gives a separate user manager, and it already holds an item for this re-run.
   - AP-46 F4 is where the install first runs on the real manager with the live names. A checker can confirm it there
     without touching anything, with `systemctl --user list-timers`.
5. **A request to the maintainer now.** Not needed for option 4. The `finish` skill reserves the request for after the
   sixth round, or for a loosening.

### Why option 4 does not loosen

- No check is weakened or skipped. Every item AP-24 still claims is proven by compliance, review and test on the same
  commit. The real-manager proof is not dropped: it is moved, unchanged, to a ticket whose own work can run it
  independently.
- Merging AP-24 installs nothing on the live manager. The show's checkout holds neither the deploy nor the monitor until
  AP-46 F4 runs `deploy install` on it (`05-plan.md`, "The first install therefore follows the merge"). So no
  un-checked install reaches the live show through this merge.
- The builder's six live runs stay in `11-build.md` as evidence. They are not counted as a check.

### On `07-plan-decision.md` condition 1 ("Any other change to AP-24's Definition of Done needs a new plan")

This decision covers exactly the rewording below and nothing else. The code does not change, and the plan's checks for
this item stay as they are: the stubbed `Install.*` tests and the live suite (`05-plan.md`, install row). Only the place
of the independent real-manager proof moves. A new plan would add nothing a check could see. Compliance's round-4 look
covers the changed text. Any further change to the Definition of Done still needs a new plan.

## The decision

### (a) Move or loosening

A move, as worded in (b). The proposal as worded (option 1) is a loosening and is not decided here. If anyone wants
AP-24 to keep "on the real user manager", the maintainer has to decide it. The request would read:

> **AP-24: count the builder's own live run as the proof of one Definition-of-Done item.** AP-24's item "`deploy
> install` ... proven with test names on the real user manager, and seen to fail" cannot be checked by a tester on the
> shared server: its only user manager runs the live show, and a private one is refused. The builder ran it six times
> with test names (last on d84edd3: all passed, 0 leftovers, the live show unchanged). Asked: may AP-24 tick this item on
> the builder's run alone, without an independent check, or may a tester install test-named units on the live manager?
> Cost: none in money. Blocked: nothing, because the decider has moved the clause to AP-49 instead. Cheapest
> alternative: that move, which is already in effect.

I do not file this request, because the move makes it unnecessary.

### (b) The item after the move

In AP-24, the item under "The resource monitor's install" reads, word for word:

> - [ ] `deploy install` installs the deploy's and the monitor's units as timers of the project's user from the show's
>       checkout, idempotently, and the steps are written in `infra/` for AP-23's setup script to take over; proven with
>       test names against a stand-in user manager (a stubbed `systemctl`), and seen to fail. The proof "with test names
>       on the real user manager, and seen to fail" moved word for word to AP-49 (`runs/AP-24/21-decision.md`)

In AP-49:
- Its item "A tester re-runs a live install check of a ticket (such as AP-24's `deploy install` under test names) on the
  forge's own user manager, which holds no live show, so that the check is independent of the builder's run" is replaced
  word for word by:

  > - [ ] `deploy install` installs the deploy's and the monitor's units as timers of the project's user from the show's
  >       checkout, idempotently; proven with test names on the real user manager, and seen to fail, by a tester on the
  >       forge's own user manager, which holds no live show (moved word for word from AP-24, `runs/AP-24/21-decision.md`)

- Its coordinator comment of 2026-12-16 is followed by a comment that says the builder's run does not stand for AP-24:
  the clause moved here by this decision. The old comment is not rewritten.

The `pm` makes both edits, as the ticket's comments ask for any change to its Definition of Done. Each ticket gets a
dated comment naming this record. The edits go in a commit of their own on AP-24's branch: board text that travels
with the ticket, as the round-3 AP-49 commit did. That commit comes before round 4's checks start.

### What the tester of round 4 must and must not be asked to prove

The tester gets only what step 2 of `finish` gives: the key, a clone, the commit and a record path. The ticket's new
wording sets the scope, so the brief carries no description of the change and no mention of this decision. As in every
round, it may run test-named worlds with a stubbed `systemctl` and `docker` and its own loopback ports.

The tester must prove, on the round-4 commit:
- the install item as reworded, against the stand-in manager:
  - the settings file is written with mode 600 and only the three keys;
  - the eight units are rendered with test names, and no `@CHECKOUT@` is left;
  - `daemon-reload` and `enable --now` are called for both timers;
  - a second run changes nothing;
  - the item is seen to fail on a broken version, chosen by the tester;
- every other item of the ticket, by its own cases or by re-running the builder's suite on this commit.

The tester must not be asked to, and must not:
- write, enable, start or reload anything in the live user manager, its unit folder or the live docker objects. Listing
  them read-only is allowed;
- start a private `systemd --user` again: it was refused, and a refused action is not retried;
- count the builder's live run as its own proof;
- prove the moved clause. It is AP-49's, and if the record mentions it, it names it as moved, not as failed.

The tester may, if the tools allow it without contacting any manager, check the rendered test-named unit files with
`systemd-analyze verify` on the files alone. That is a note, not a pass condition.

## (c) Conditions for round 4

1. **The move first.** The two board edits of (b) are committed on the branch before the checks start. The build record
   names that commit. The board tool validates.
2. **The build record gets a "Round 4" section.** It says:
   - what all failures had in common (the section above, in the builder's words);
   - that the round-3 proposal (option 1) was not taken;
   - that the clause moved, and where to.
   It adds no new claim that the builder's live run proves an item.
3. **The tester's finding on `set_aside`.** `seen_to_fail_deploy.py` already has the mutation "round 3: nothing set
   aside", aimed at the two `Shapes` tests, so the finding may already be covered by a class the tester did not run. On
   the round-4 commit the builder:
   - (a) runs that mutation, and a second one in the tester's form (the whole body of `set_aside` replaced by
     `return False`), against the full `test_deploy.py`, not only `TheDeploy`;
   - (b) puts the output of both in the build record, naming the tests that fail.
   If the tester's form is not caught, add a test that fails on it and a mutation for it, and show the failure first. If
   both are caught, no new test is needed. The record says so with the output: "a test and a mutation" is the means, not
   the aim.
4. **Nothing else changes.** No code change to `deploy`, the units, `updating.py`, `serve.py` or the show, unless
   condition 3 needs a test file change. Any code change brings the whole suite and the mutation run back, as in round 3.
5. **The same three checks run again, with new agents.** Compliance looks at the change, the review and the test run on
   the same commit after CI is green. Tick only items both records show. The moved clause is not ticked in AP-24 and is
   not listed as open there.
6. **No round 4 if the move is refused.** If the `pm` or compliance finds that the reworded item no longer matches what
   the code does, the ticket goes back to the decider with that finding. A round 4 does not start on text the board does
   not carry.

## What would make me revisit this

- The maintainer allows testers to install test-named units on the live manager, or the forge exists. Then the clause's
  independent run can happen and the move stands as written: AP-49, or whoever runs it then.
- A round-4 check shows the stand-in manager differs from the real one in a way that matters: a unit the stub accepts
  and systemd would reject. Then the stubbed proof is not enough for the item's first half, and it is a design change:
  a check of the unit files that needs no manager.
- Round 4 fails on anything else. Then this is the fourth round without agreement, and the `finish` skill's count goes
  on toward the request after the sixth.
