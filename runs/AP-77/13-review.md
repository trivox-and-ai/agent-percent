---
ticket: AP-77
stage: review
role: reviewer
result: merge
commit: be3bf134bf89e3940472f449369b5897641a6d34
model: sonnet
tokens_out: total 95405
started: 2026-12-23
ended: 2026-12-23
---

## Summary

`merge`, no blocking finding. All five items are proven; the live suite's part rests on the tester's run in record 09
at `61b9b98`, and no file that run exercised has changed since. Six notes; the first asks for a bug ticket.

## What was done

Read the ticket, `git diff base...HEAD` without `runs/`, the build records `07-build.md` and `03-build.md`,
`04-decision.md`, records 09 to 12, and the conditions, heavy steps and revisit lines of
`runs/AP-47/03-plan-decision.md`. Read the finish skill. No outside page is a basis of an item. No container, browser,
show or unit was started and `test_deploy_live.py` was not run; the user journal and the unit and image lists were read
only.

### Definition of Done

| Item | Proof | Verdict |
|---|---|---|
| 1. Lists, replay over the old script, a person's stop stays | `Devstate` tests and four broken versions of `seen_to_fail_deploy.py AP-77`, run by me; records 09 (A1 to A3) and 12 (I1 to I3) | proven |
| 2. This change's own paths give `nothing` | own-paths test; the comment-line version and the page-path version fail (my run); 09 B1, 12 N1 | proven |
| 3. Test markers folder; live suite asserts `success` and cleans up | render and clean-up tests, six broken versions fail (my run); live half: record 09, H1a and H1f | proven |
| 4. Four documents | read the added lines of all four: timer, drop-in nobody prints, stop command | proven (note 3) |
| 5. Show and page deploys record `results_check ok` with the test exporter on | record 09, H1b (both lines quoted); offline render and suite-assertion tests, broken versions fail (my run) | proven |

The H1 run was the tester's, not the builder's, and I did not repeat it (no heavy slot). What holds it to this commit:
`git diff 61b9b98..HEAD` outside `runs/` and `board/` is two added lines of `infra/prod-server/README.md`, and
`test_deploy_live.py` does not name a README. What I could corroborate: the user journal shows the test exporter unit
started 34 times and finished 34 times between 09:43 and 09:57 UTC, and no `devstate` unit file of the live or the test
name is listed now. The journal does not hold the suite's own output, so the two `results_check ok` lines rest on the
record.

### Points left to the reviewer (`07-build.md`)

- "Needs the heavy slot": H1 has run (record 09). H0 comes after the merge and is no item of this ticket.
- `main` moved after 320e9e7: `base` is 883d0c3, merged into the branch; GitHub's compare of 883d0c3 with `main` shows
  0 commits ahead.
- "The live drop-in must never hold `AGENT_PERCENT_DEV_STATE`": nothing in the diff writes or reads a drop-in. I did
  not open the live drop-in; records 09 and 12 checked its mode only (600).
- Round 2, the unit comment left as it is: agreed, a change to a `.service` file restarts the show. The promised STATUS
  line is not there yet (note 4).
- Revisit lines of `runs/AP-47/03-plan-decision.md`: none has come true (no install yet, AP-74 is still in `backlog`,
  the others concern AP-47's measurements). This ticket has no plan decision of its own.

## Evidence

- CI run 51313793319 (`CI`, pull request 85) on be3bf134bf89e3940472f449369b5897641a6d34: completed, `success`; jobs
  `board`, `deploy`, `private`, `show`, `worker-pool` pass.
- `nice -n 10 python3 -B infra/prod-server/seen_to_fail_deploy.py AP-77`, after `ps` showed no other test process:
  "unchanged copy: 11 tests, OK", "21 mutations, 0 not caught", exit 0.
- `python3 tools/board.py validate`: `board is valid: 83 tickets`.
- Tries to break it and to check claims:
  - the new README sentence against the code: `install` in `infra/prod-server/deploy` enables every name of `TIMERS`,
    `BY_HAND` ones included, so the sentence is true;
  - the added lines of `base...HEAD` without `runs/` searched for home and temporary paths, mail and network
    addresses, token shapes and settings with values: no hit; every author and committer is the project's no-reply
    account;
  - record 09's account of the step 7 failure against the journal: the monitor's restart stopped the test show at
    09:49:07.8, the new page's service started at 09:49:10.3, the show's oneshot finished at 09:49:11.5, the next
    deploy started at 09:49:12.9. `remedy()` leaves its loop on the first page answer and then reads the show's
    `ActiveEnterTimestampMonotonic`, so a poll inside that 1.2 s reads the old value. The diff does not touch
    `remedy()`. This supports a race in the suite; it was not reproduced;
  - the test exporter now runs during step 7 (step 3b no longer stops its timer): it restarts nothing and the journal
    shows no failure of it.
- Wrong input, damaged `units.json`, concurrent polls and refused state paths were not repeated: the code is unchanged
  since records 09 (A5 to A9, C3) and 12 (I5 to I10, T3), which ran them.
- `python3 tools/check_private.py files` with this record written: exit 0, no input refused; it warns that the private
  list is empty, so names are not checked by it. `commits base..HEAD`: the same.

## Findings

No blocking finding.

1. **Note.** `infra/prod-server/test_deploy_live.py`, `remedy()`: H1 exited 1. Step 7 failed (a race, by the journal
   timing above; outside this change and outside the five items) and the leftover check failed on AP-74's two units. The
   finish skill says a failed test is kept by name and message in the build record; `07-build.md` names neither, only
   record 09 does. No ticket for step 7 is in this clone's `board/`; file a bug.
2. **Note.** `runs/AP-47/03-plan-decision.md`, condition 9, asks for leftovers "equal in count and names to AP-74's
   six"; record 09 counted seven. The seventh is an image dated a day before the run, so the run made no new leftover,
   which is what the condition's last sentence fails on. It is no longer listed now.
3. **Note.** `STATUS.md:136-137`, `tools/README.md` and `docs/monitoring.md` say the disable command stops the timer
   "for good" without the caveat that `deploy install` switches it on again. `infra/prod-server/README.md` says it, and
   the other three point to it or sit beside it.
4. **Note.** `infra/prod-server/agent-percent-devstate.service:4-5` speaks of two drop-in settings where the documents
   name three. `07-build.md`, "Round 2", says the coordinator adds this to STATUS on the next process branch; until then
   nothing tracks it but the record.
5. **Note.** Before and at the merge: condition 4 of the AP-47 plan decision (H0) still asks for the merge right after a
   thinking run and a read-only look at the timer, the deploy record and `/dev-state` before the next.
6. **Note.** Files no item needs: `board/backlog/008-AP-47.md` and `runs/AP-47/01-plan.md`, `02-compliance-plan.md`,
   `03-plan-decision.md`, `04-pm.md` (the split that made this Task; records and board text, no code).

## Decisions and open points

- Decided: `merge`. A heavy run carries over to a later commit here because every file it exercises is unchanged.

## Workflow observations

- The process could state when a heavy run carries over, and that a live suite's failures outside a ticket are filed as
  bugs by whoever ran it.
