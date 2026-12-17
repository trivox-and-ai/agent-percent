---
ticket: AP-46
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 9cdf000a76c355d793a035b2a2effea995a0ec39
model: opus
tokens_out: total 116695
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Approved, with twelve conditions. The plan's live steps (0 to 5) and F1's hour (step 6) may be built now, in the heavy
slot. They are the steps that switch on the rolling release (`docs/decisions/2026-12-17-rolling-release.md`). The
plan's findings are ruled as follows:

1. **F4's "answers at every sample": not moved, and not reworded by the decider.** The clause is about one switch on
   this server, from 12aa399 to AP-24's merge, which happens once. Moved to AP-23 it would be true with no test behind
   it: on a clean server no page answers before the first step, and on this server a second run of the script changes
   nothing. So the move would drop the check, not move it. Rewording F4 to accept the outage changes what the item
   accepts, which is a loosening and the maintainer's decision (`RULES.md` §4). The build goes ahead anyway: the outage
   happens whatever the wording says, and the record states it exactly. Only AP-46's close waits for the maintainer's
   answer (request A below).
2. **F7's credential clause moves word for word to AP-23.** There, the check tests the same property in the one place
   where it can hold: a separate operational user with no inherited helper. The exposure existed before AP-46, and
   AP-46 does not make it larger. The deploy's own git reads no global or system settings (`git_env()`, and
   `test_reading_runs_without_a_prompt_or_a_credential_helper` in `test_deploy.py`). Compliance accepted this move as a
   move with a named owner ticket (`06-compliance-plan.md`, condition 2).
3. **F6, ruled for its new ticket.** Two merges that one deploy takes together both count as started by it. A hold is
   not "a running deploy", so a held merge fails its row. A hold does not hold one merge: it holds every later merge,
   because the deploy always targets the newest `main`. The `pm` must free the disk before the first merge that changes
   the lab.
4. **The docker risk:** step 0.6 stays, run through a shell inside the unit (condition 2). If it fails, nothing is
   installed and a Bug blocks AP-46.
5. **The labelled image:** the plan's check after step 1 is enough, and it is kept as a stop.

The observation items go to a new follow-up ticket, word for word: F2's "survives a restart of the server", F6, the
second half of F7, and F8. AP-46 then closes on what its own build proves, instead of sitting in `in-progress` for days.
In that column the foreman would pick it first at every turn, and it would have nothing to do (`docs/workflow.md`, "Choosing the next ticket").

**What the maintainer must do:** answer request A (F4's wording), and restart the server once (request B). Neither
holds up the build.

## The proposal

`runs/AP-46/04-plan.md` (planner, at 497f074), cleared by compliance with four conditions in
`runs/AP-46/06-compliance-plan.md`. Read with the ticket (`board/backlog/003-AP-46.md`), `docs/workflow.md`, the first
paragraph of the `finish` skill, the two decisions named above, `runs/AP-24/21-decision.md` (the precedent for moves),
and these parts of `infra/prod-server/`, in ranges: `deploy` (`git_env`, `held`, the run from the poll to
`switch_and_check`, `rollback`), the deploy's unit and timer, `show-checkout` (the build before the stop), the
`show start` of f51c323 (its labelled build after the stop), the README's install section at f51c323, and
`test_deploy.py` around line 591. Checked: `services/runner/lab/` has not changed between f51c323 and `main` (6cad87c,
with AP-21's header). So the first deploy is still group **show**, with no build.

## Rulings

### 1. F4 versus the README's order (finding 1)

Options:

- (a) Move the clause to AP-23. **Refused.** The rule in the `finish` skill moves an item to "a follow-up ticket whose
  own work runs that check". The clause is about the outage of this one switch on this server. AP-23's script either
  sets up a clean server, where no live page answers before its first step, or runs a second time here, where it
  changes nothing. Either way the clause would hold with nothing tested. That is a drop. It does not match AP-24's move
  (`runs/AP-24/21-decision.md`, option 4), where the moved proof was still run in full by the ticket that received it.
- (b) Reword F4 so that the first step's outage is the recorded figure. **Not mine to take.** It lowers what F4
  accepts, from "every sample" to "every sample but those", and that is a loosening. Compliance said the same
  (condition 2).
- (c) Change the order or the code so that a stand-in exists before the show restarts. **Not taken.** The show's
  checkout at 12aa399 holds no deploy and no stand-in. Any order of the existing scripts begins with `show-checkout`,
  whose stop and start cause the outage (`show-checkout` lines 176 to 201). Avoiding it needs new code for a switch that
  happens once. It would also delay the rolling release that the maintainer asked for now.
- (d) **Taken:** build F4 as worded and record the result honestly. The poll runs from step 0.10 to the end of step 3.
  The record states whether the clause held, and if not, by how many seconds in how many outages. The item stays
  unticked until the maintainer answers request A. If the answer is yes, the `pm` writes the new wording and F4 is
  judged by it. If the answer is no, F4 stays unmet, and the `pm` proposes what to do with it.

Viewers' downtime, as stated. Step 1 is "about 5 s", taken from AP-40's measured restart. That figure is **an
estimate for this run**: `show start` of f51c323 now builds the labelled image (from the cache) after the service has
started, so inside the outage, which AP-40's start did not do. The pass of no remaining item rests on this figure, so it
stays an estimate and the record gives the measured figure. Step 2 changes nothing viewers see. In step 3 the stand-in
takes the port, so the page should keep answering. Within the plan's options the order is the smallest outage there is:
the only outage is unavoidable, and it comes first, before anything that could make it longer.

### 2. F7's credential clause (finding 2)

**Moved word for word to AP-23.** The clause is "On the show's checkout `git config --get-regexp credential` prints
nothing". AP-23's work sets up the separate operational user. On that user's checkout the same command is a real test:
it fails if a helper is inherited. So the check is moved, not dropped, and this is not a loosening. AP-46's record still
holds the `--local` check (nothing printed, exit 1) and the scope count (step 0.8), as evidence for AP-23. The second
half of F7 moves to the follow-up ticket (ruling 6).

### 3. F6: merges together, and holds (finding 3)

For the ticket that receives F6 (ruling 6):

- **Merges that arrive together.** A merge counts as starting a deploy when its commit is the target of that deploy, or
  an ancestor of the target, and the deploy's `started` is within ten minutes of the merge's time. This is what F6 says:
  a deploy started within ten minutes and took the merge. It is not a loosening. The merge's time is the committer time
  of the merge commit on `main`'s first-parent line, and both times are in UTC.
- **Holds.** A hold is not "the running deploy that delayed it". A merge held by the disk fails its row. I do not take
  the alternative of counting a named hold as a delay: that would widen what F6 accepts.
- **What a hold does.** The deploy always targets the newest `main` (`deploy`, from the poll to the hold). A range that
  includes a lab change is held as a whole, until the disk has room. So one lab-changing merge stops **every** merge
  after it from going live, page-only ones included. That would stop the rolling release itself. Today a build needs
  more than 3000 MB + 1.5 × 912 MB = 4368 MB free, and the plan measured 4217 MB.
- **What the `pm` must file now:** a Task, ranked before any ticket whose change touches `services/runner/lab/`. Its
  work: bring the free space of the shared disk above the build's need, with a margin that is measured and recorded, and
  keep it there. Any clean-up that deletes published films or other public content is a request to the maintainer
  (`RULES.md` §4), not part of the Task's own work. If a hold happens before that Task is done, the hold is an obvious
  bug, because merged work stops going live, and the `pm` takes it first.

### 4. The deploy unit and the rootless docker daemon (finding 4)

The risk is real: AP-24's live suite stubbed `docker`. Step 0.6 is the right check, with one fix (condition 2). As
planned, `systemd-run` looks up `docker` with the caller's `PATH`, not the unit's. The deploy's Python finds `docker`
with the unit's `PATH`. The check therefore runs a shell inside the unit, with the deploy unit's `Nice=5`.

The unit's other environment adds nothing that a transient unit lacks. Its settings file holds only the three keys
`AGENT_PERCENT_HOST`, `LAB_NAME` and `AGENT_PERCENT_PORT`, and the unit has no sandboxing.

**If it fails:** stop before step 1. Nothing is changed or installed, and the show keeps running 12aa399. File a Bug
("the deploy's unit cannot reach the rootless docker daemon") and set `blocked_by` on AP-46 to that Bug. The Bug's fix
changes AP-24's units or code, and it goes through the full line. Once it merges, AP-46 starts again from step 0. Not
checking would be worse: with the label check of part (c) failing, the first deploy would find no good commit and
would end `failed-no-target`, with the page showing the "update failed" stand-in (`rollback()`).

### 5. The labelled image (finding 5)

This is handled. `show-checkout` builds an unlabelled `agent-percent-lab` before the stop. Then `show start` of
f51c323 builds it again with `agent-percent.lab-tree`, from the cache, after the start. The plan compares the label
with the lab's tree in the checkout after step 1, and stops before step 2 if they differ. A stop at that point leaves
the show running f51c323 without the deploy, with the page up, and a Bug filed.

The step-2 rollback in the plan runs `rm` on the unit files. That is allowed only in the rollback named there.

### 6. The restart (F2) and the other observation items

The restart is not needed before AP-46 can close. It moves, together with the other items that only time and other
tickets' merges can prove. Kept in AP-46, they would hold it in `in-progress`, the column the foreman empties first,
with nothing to build for days. The `finish` skill's rule for items that only a later run can prove fits them.

A new follow-up ticket (filed by the `pm`; its work is light observation, read-only on the live server) receives these,
word for word:

- from F2: "survives a restart of the server";
- F6, whole, with ruling 3 as its reading;
- from F7: "after the first live page-only deploy has ended no process is left in the deploy service's cgroup";
- F8, whole.

Its `blocked_by` is request B until the restart has happened. Its plan uses the plan's step 7 (F6 table, F7 cgroup,
F8, F2) as its own proof table. Merging AP-46 itself, a documents-only merge, can be its first F6 row.

## The texts the `pm` writes (exact)

**AP-46, items after the moves** (F1, F3, F5 and F9 unchanged):

- F2: "The monitor runs as a timer of the project's user; it is installed by the setup script of AP-23 (until that
  script exists, the steps are written in `infra/` for it to take over) (moved word for word from AP-24, which took it
  from AP-40; its clause "survives a restart of the server" moved word for word to <follow-up key>, decision
  `runs/AP-46/07-plan-decision.md`)"
- F4: unchanged until the maintainer answers request A.
- F6: removed: "moved word for word to <follow-up key> (`runs/AP-46/07-plan-decision.md`)".
- F7: removed: its first clause is moved to AP-23 and its second to <follow-up key>, both word for word.
- F8: removed: "moved word for word to <follow-up key>".

**AP-23, a new item:**

- "[ ] On the show's checkout `git config --get-regexp credential` prints nothing, when the show runs as the
  operational user the script sets up (the first clause of AP-46 F7, moved word for word; decision
  `runs/AP-46/07-plan-decision.md`)"

**The follow-up ticket** (Task, EPIC-06, P1, title such as "The rolling release seen over its first days: six merges,
a page-only deploy, the monitor at 48 hours and a restart"). Its Definition of Done:

- [ ] F6 of AP-46, word for word: "The first merge to `main` after the install and the next five each start a deploy
      within ten minutes of the merge, or the record names the running deploy that delayed it; each merge time and
      deploy start is in the record" (read as ruled in `runs/AP-46/07-plan-decision.md`, ruling 3)
- [ ] From F7 of AP-46, word for word: "after the first live page-only deploy has ended no process is left in the
      deploy service's cgroup"
- [ ] F8 of AP-46, word for word: "Once its history has reached 48 hours, the installed monitor is measured again for
      an hour with a deploy inside that hour, and both averages are written into the run record with the method"
- [ ] From F2 of AP-46, word for word: the monitor's timer, installed by AP-46 as a timer of the project's user,
      "survives a restart of the server"

## Requests for the maintainer (text for the coordinator to file)

**A. `admin/requests/2026-12-17-ap46-f4-cutover-outage.md`**

> **May AP-46's F4 accept the one-time outage of the cutover?** F4 says that the live page "answers at every sample of
> a 1 s poll from before the first step to after the last". The first step in AP-24's README is `show-checkout`. It
> restarts the show before any stand-in exists, so the page is down for a few seconds, once (about 5 s the last time it
> was measured). No order of the existing scripts avoids this, and this switch happens only once on this server. The
> proposed wording: "... and the record holds the `downtime` figure of a 1 s poll from before the first step to after
> the last; outside the restart of the first step, the live page answers at every sample". Cost: none. What waits: only
> AP-46's close. The build and the first live deploy go ahead now, and the record gives the measured outage. Cheapest
> alternative: none useful. A ticket that keeps the page up through this switch would only matter on a server that has
> not had it yet. The other option, moving the clause to AP-23, was refused because there it would be true without a
> test (`runs/AP-46/07-plan-decision.md`, ruling 1).

**B. `admin/requests/2026-12-17-server-restart.md`** (the plan's text, with what it blocks corrected)

> **Restart the server once, at a time you choose.** The monitor's and the deploy's timers are installed as timers of
> the project's user, with `Linger=yes`. The follow-up of AP-46 has to see them survive a restart of the server. This
> user cannot restart the server (no sudo), and the server is shared with another project. Cost: no money. During the
> restart, the live page and every session are down for as long as the boot takes. What waits: only that one item of
> the follow-up ticket. AP-46 and the rolling release do not wait. Cheapest alternative: wait for the next restart that
> happens anyway.

## Conditions (numbered; T = for the tester)

1. **Before the first build commit**, the `pm` writes the texts above into AP-46, AP-23 and the new follow-up ticket,
   and files the disk Task (ruling 3). The coordinator files requests A and B. These reach `main` through their own pull
   request (`finish` skill). The moves need no new plan: this decision covers exactly these moves, and compliance
   cleared them. Any other change to AP-46's Definition of Done needs a new plan.
2. **Step 0.6 runs a shell inside the unit**, with the deploy's niceness:
   `systemd-run --user --wait --pipe --quiet -p Nice=5 /bin/sh -c 'command -v docker && docker info --format "{{.SecurityOptions}}"' > ~/.local/state/agent-percent-AP-46/step0-6.out 2>&1; echo $?`.
   The folder is created first, at 0.9. The output is scanned, and the record states whether `name=rootless` appeared.
   If not, the rule in ruling 4 applies.
3. **Step 0.7 prints only the `--ideas` option**, never the command line (compliance note). From 0.7 until step 3's
   deploy has ended, the coordinator starts no `show think` run. The build record says that none ran.
4. **Compliance's four conditions bind as written**: scan every file, hits explained by line number only, and the
   evidence folder deleted after the tester and before the close. Its deletion is named in the build record.
5. **Steps 0 to 5 hold the heavy slot, and only the builder runs them**, including every rollback. Nobody else touches
   the show's checkout, its units, the timers, `~/deploy.env` or the lab while they run. Step 6 is light. After F1's
   hour, AP-46 goes to `in-review`. It does not wait for the follow-up.
6. **Step 1's outage is measured, and bounded by a Bug, not by a stop.** The record gives the seconds and the number
   of outages from the poll, and the show unit's stop and start times from `journalctl --user -u agent-percent-show`.
   More than one outage, or more than 60 s, is filed as a Bug of `show-checkout`. The label check after step 1 stays a
   stop.
7. **Evidence the tester can recompute is committed after the scan and the step-4 private-value counts:**
   `step0-6.out`, `step1.out` (F3's "hints of `show-checkout`"), the first line of `deploys.jsonl`,
   `first-deploy-probe.log`, `poll.log` and `f1-monitor.txt`. `show-log.txt` is never committed.
8. **The deploy runs step 3 by itself.** The builder does not start a deploy except in the plan's rollback after a
   failed rollback. If the timer has not started a deploy within ten minutes of step 2, that is recorded and a Bug is
   filed.
9. **(T) The tester repeats each check without the builder**, in its own clone and with read-only commands on the
   live server only: `systemctl --user` with `show`, `list-timers`, `is-active` or `is-enabled`; `docker image
   inspect`; `journalctl --user`; `curl` to the page's local port; `git log`; reading `cgroup.procs`. It runs `show-log`
   only into a private file of its own, scans it the same way, and deletes it. It changes nothing on the server.
10. **(T) F4 and F5 are cross-checked against sources the builder did not write.** The poll's outage window must lie
    between the show unit's stop and start in the journal (F4). The poll's window for F5 must agree with the deploy's
    own `started` and `ended`, its probe log and the `downtime` figure in its record. A sample that timed out (`000`)
    inside the deploy's window fails F5. It is not explained away.
11. **(T) F1 is recomputed from the journal itself** over the same hour, not from the committed file alone. The sum is
    seen to fail with an added 40 s line, as the plan says. The figure is measured, not estimated. "No model call" is
    shown by a search of `infra/monitor/` for a model client, with 0 hits.
12. **(T) F4 is judged as worded until the maintainer answers request A.** The tester records the clause as not met,
    with the measured figure, if the poll shows an outage. It does not tick it. The tester also confirms the code fact
    behind the F7 move, by running `test_reading_runs_without_a_prompt_or_a_credential_helper` in its own clone. That
    proves nothing for AP-46's Definition of Done, and the record says so.

## What would make me revisit

- Step 0.6 or the label check stops the build. The plan then waits for the Bug's fix, and this decision is read again
  against the fix.
- The maintainer refuses request A. The `pm` then proposes what happens to F4, and that proposal needs a new decision.
- Any change under `services/runner/lab/` reaches `main` before step 3. The first deploy would then build, and the disk
  stops it (ruling 3). The plan must then be looked at again before step 1.
