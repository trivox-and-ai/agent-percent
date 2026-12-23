---
ticket: AP-77
stage: review
role: reviewer
result: change
commit: 61b9b9849c97ba1fcdd7de19f7d746a4b1ec619d
model: sonnet
tokens_out: total 119090
started: 2026-12-23
ended: 2026-12-23
---

## Summary

`change`, one blocking finding: the live deploy suite (H1) has not been run, so item 5 and the live half of item 3 are
unproven. No fault found in the code; the offline proofs were repeated and hold. Four notes.

## What was done

Read the ticket, the diff `base...HEAD` without `runs/`, `07-build.md`, `04-decision.md`, `06-compliance-plan.md`,
`02-compliance-plan.md`, the H1 part of `03-build.md` and `runs/AP-47/03-plan-decision.md`. No outside page is a basis
of an item. No container, browser, show or unit was started; `test_deploy_live.py` was not run against the real manager.

### Definition of Done

| Item | Proof | Verdict |
|---|---|---|
| 1. Lists, replay over the old script, a person's stop | `deploy` lists both units and the timer, `NOT_YET_INSTALLED = {}`; `Devstate` replay over the script blob of `base:infra/prod-server/deploy` (compared, equal); four broken versions fail | proven |
| 2. This change's own paths give `nothing` | `changed()` on the branch's real merge base and HEAD gives `('nothing', False, False)`; the own-paths test; the comment-line version fails | proven |
| 3. Test markers folder; live suite asserts `success` and cleans up | render and clean-up tests, six broken versions fail, live render of every unit holds no `DEV_STATE`. That the test copy does run with `success` needs H1 | offline part proven, live assertion not run |
| 4. Four documents | read all four: timer, drop-in nobody prints, `disable --now` (see note 1) | proven |
| 5. Show and page deploys record `results_check ok` with the test exporter on | only offline tests of the suite's own assertions with stubbed records, and the offline render test (that half holds) | **unproven** |

### Points left to the reviewer (`07-build.md`, "Decisions and open points")

- H1 and H0 need the heavy slot: H1 is this ticket's own proof and blocks (finding 1). H0 comes after the merge and is
  no item of this ticket.
- `main` moved after 320e9e7: the checked commit holds 883d0c3, which is `base`; the script the replay uses is `base`'s.
- The live drop-in never holds `AGENT_PERCENT_DEV_STATE`: nothing in the diff writes or reads a drop-in. Whether the
  drop-in of AP-47's condition 2 is in place was not checked: it is the coordinator's and lies outside this clone.
- No line of "What would make me revisit" in `runs/AP-47/03-plan-decision.md` has come true (AP-74 is still in
  `backlog`; no install has happened yet; the others concern AP-47's measurements). This ticket has no plan decision.

## Evidence

- CI run 51299041937 (`CI`, pull request 85) on 61b9b9849c97ba1fcdd7de19f7d746a4b1ec619d: completed, `success`; jobs
  `board`, `deploy`, `private`, `show`, `worker-pool` pass.
- `nice -n 10 python3 -B infra/prod-server/seen_to_fail_deploy.py AP-77`, run when no other test ran: "unchanged copy:
  11 tests, OK", "21 mutations, 0 not caught", exit 0.
- `python3 tools/board.py validate`: `board is valid: 83 tickets`.
- Tries to break it:
  - live settings, every unit of `UNIT_FILES` rendered from the checkout: `live_paths()` true, no placeholder left, no
    `AGENT_PERCENT_DEV_STATE` line;
  - `changed()` over the real merge base: `nothing`;
  - in a scratch world of `test_deploy.py`: after the exporter was installed, a person's `disable --now` turned its
    timer off; `deploy install` then ended 0 and the timer was on again (note 1);
  - a state path with a character a unit cannot carry is refused by the existing rule in `render()`, which covers both
    new lines (read, not run).
- `python3 tools/check_private.py files`: exit 0, no input refused; it warns that the private list is empty, so names
  are not checked by it. No server path, user, host or address seen in the added lines.

## Findings

1. **Blocking.** `infra/prod-server/test_deploy_live.py:313-340` and `:376-387`: the live deploy suite has not been run
   on this code by anyone. Item 5 says the suite runs the show and page deploys with the test exporter's timer on and
   each records `results_check ok`; item 3 says it asserts that the test copy ran once with `success`. Seen:
   `07-build.md` and `03-build.md` say it was not run, and no later record holds an output. What would let a checker
   accept it: H1 in the heavy slot, `AGENT_PERCENT_LIVE=t24`, on this commit or a later one that does not differ in
   `infra/prod-server/`, with an output a checker can read showing the step 3 and 3b PASS lines, both "results check is
   ok" lines, the 3b, 5 and 6 "timer is on" and "wrote nothing" lines, and the leftovers line with no devstate unit
   (the other leftovers equal to AP-74's six, `runs/AP-47/03-plan-decision.md`, condition 9). No code change is asked.
2. **Note.** `infra/prod-server/README.md:234-238` ("To stop it for good"): `deploy install` (`deploy:1335-1341`)
   enables every timer of `TIMERS`, `BY_HAND` ones too, so a later hand install, which the same README asks for after
   any change to `~/show.env`, switches the stopped exporter on again. The section does not say so, and "or into
   `BY_HAND`" is not a stop that holds against it. Seen in the scratch world above. One sentence would mend it.
3. **Note.** `infra/prod-server/agent-percent-devstate.service:4-5` says two settings come from the drop-in; the README
   and the decision name three (the page's host name too). The STATUS item that AP-82 deferred covers only the other
   half sentence of this comment. Editing the file here would restart the show, so it was rightly not touched.
4. **Note.** `runs/AP-77/03-build.md`, "What H1 must show", is out of date since the amended build (step 3b's check
   names changed, and the test timer is no longer stopped); `07-build.md` does not restate the list. Finding 1 names it.
5. **Note.** Files that no item needs: `board/backlog/008-AP-47.md` and `runs/AP-47/01-plan.md`,
   `02-compliance-plan.md`, `03-plan-decision.md`, `04-pm.md` (the split that made this Task; records, not code).
   `test_readme_commands.py`, the `testdata` diff and `seen_to_fail_deploy.py` serve items 1 to 5. The ticket still
   carries `blocked_by: AP-82`, which is done.

## Decisions and open points

- Verdict `change` for finding 1 alone; after the H1 output is recorded, only that evidence needs a new look.

## Workflow observations

- The review was started before the ticket's own heavy run, so it could only end in `change`. Running H1 before the
  step-2 checkers would save a round.
- The base rule "one test file when no other runs" meant about 15 minutes of waiting.
