---
ticket: AP-24
stage: plan-decision
role: decider
result: approved
commit: 2ad4cb1c1cadd199ec2b56636c43ae935bd99729
model: opus
tokens_out: total 114006
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Plan 05 is approved for the build, under the 16 conditions below. It replaces 02. The design of 02 still stands. 05 meets
the ten conditions of `04-plan-decision.md` and compliance's three. Its table of limits is the first in this project that
names outside input for each limit.

I accept four of its corrections to 02 and 04 as written and one with a condition. I do not accept how the plan splits
the two monitor items moved from AP-40. Only the installed monitor can prove either of them, and that monitor exists only
after the merge. So both move to the follow-up ticket whole and word for word, as the pm already judged in
`runs/AP-40/05-pm.md`.

Reading the code turned up five gaps the plan does not name:

- The first `show-checkout` to the merged code would start a show with no page (condition 4).
- The monitor's one remedy for a dead page would stop working (condition 5).
- A monitor run under test names would still probe the live page and could restart the live show (condition 9).
- The deploy unit has no time limit, and the worst case of L1 is understated (condition 6).
- The stand-in is a new server that viewers reach, and it appears in no limit (condition 7).

The approval takes effect for the build only once the pm has filed the follow-up ticket and rewritten AP-24 as in
condition 1.

## What was done

I read `CLAUDE.md`, `.claude/rules/RULES.md`, `docs/workflow.md`, the head of `.claude/skills/finish/SKILL.md`, the ticket
`board/backlog/006-AP-24.md`, `runs/AP-24/02-plan.md` (the parts 05 changes), `04-plan-decision.md`, `05-plan.md` and
`06-compliance-plan.md`. I checked the plan's claims against the code at `2ad4cb1`:

- `infra/monitor/monitor.py` reads its levels only from `thresholds.toml` next to itself. It has no switch for another
  file. That file probes `http://127.0.0.1:8018/` and restarts the unit `agent-percent-show` after two failed page checks.
  When the disk is critical, its clean-up prunes the daemon's dangling images and removes scratch folders under
  `/tmp/claude-{uid}`. It pushes to ntfy when `~/.config/agent-percent-monitor/ntfy-topic` exists. That file does not
  exist today. Only `AGENT_PERCENT_MONITOR_STATE` moves its state folder. A "test-named instance" with "the real
  `thresholds.toml`" therefore acts on the live show.
- The monitor's page remedy restarts the show unit only (`probes.restart(config["show"]["unit"])`). Plan 05 moves the page
  into a unit of its own, so this remedy would no longer restart the page.
- `infra/prod-server/show-checkout` installs only the show's unit, then stops and starts it. `services/runner/show` starts
  the page with `setsid nohup` inside `show start`. If the merged `show` stops starting the page "under the unit", the
  manual cutover leaves the show running with no page until `deploy install` has run.
- `infra/prod-server/agent-percent-show.service` is `Type=oneshot` with `TimeoutStartSec=900`. Plan 05 gives no timeout
  for the deploy's own `Type=oneshot` unit, and systemd sets none by default for that type.
- Prerequisites (04, condition 10): the merges of AP-41 (`dea1a12`), AP-22 (`92fb01f`) and AP-40 (`d85d130`) are
  ancestors of this commit. `services/runner/guard` exists, and `show` has `FIRST_FILM=840`. The `SessionStart` hook
  calls `infra/monitor/monitor.py brief` of the project folder.
- Disk: the home filesystem is 87 % used with 4.7 GB free (05 says 4.9 GB). `agent-percent-lab:latest` is 912 MB. The
  plan's headroom rule needs 3 GB plus 1.5 times 0.912 GB, which is 4.37 GB. A lab-changing deploy would pass today with
  0.33 GB to spare, and would be held once about 0.3 GB more is used.
- `board/` has no AP-45 in this clone. The plan treats AP-45 as a risk only, and I agree.

### Proposal and options considered

The proposal is plan 05 as written. I considered three alternatives:

- **Keep the plan's split of the monitor items.** Its build would run an hour of a test-named monitor and a test-named
  timer, and only the restart and the live half would move. I rejected this for three reasons:
  1. The ticket text says the monitor is measured on the server and runs as a timer. Only the installed monitor on the
     show's checkout can do either, and the plan itself says that monitor exists only after the merge.
  2. A test instance is not the item's subject. To make it safe it must be pointed away from the live page, the live
     show, the push channel and the scratch clean-up, which changes what it costs.
  3. The hour adds the hazard of condition 9 on a shared machine at 87 % disk.

  The full-history round under a time budget in `test_deploy.py` stays as cheap early evidence.
- **Restart the public show during the build** to prove conditions 1 and 2 of 04 on the live unit. I rejected this. It is
  a step on the live stream that the ticket's build does not own. The real user manager with test units sees the same
  cgroup and `oneshot` behaviour that 04's observation was about.
- **Reject and ask for plan 06.** I rejected this. Each gap below has a narrow fix that does not change the design, and
  the build can carry it as a condition.

I chose the proposal with the conditions below.

### Judgement by question

- **Every current DoD item has a check.** Yes for all 15 items. Each has a check with named mutations in
  `seen_to_fail_deploy.py`.
  - The two monitor items and the live clause of the AP-43 item move (condition 1).
  - "Within ten minutes after each merge" cannot be met while a deploy that takes up to about an hour holds the lock. The
    plan says so openly as a bound in words. A DoD item the code cannot meet must be reworded before the build, not
    after it (condition 1).
- **Each earlier condition is honoured.** Yes for all ten of 04 (table in 05), with the corrections judged below, and
  for compliance's three (condition 16).
- **Every limit lists what can run against it, including outside input.** Mostly yes. These are missing:
  - L1: the deploy's own worst-case length. 26 minutes leaves out the 600 s build and a rollback's second restart of up
    to 900 s plus 120 s.
  - L1: a `git fetch` that hangs on GitHub (outside). Only `ls-remote` has a timeout.
  - L9: the deploy's settings drifting from the show's settings after `deploy install` (outside: the maintainer edits
    `show.env`). A changed host name would fail health (a) and put an innocent commit on the failed list.
  - A new limit for the stand-in: requests from viewers (outside) to a server that is new and reachable through the
    public page.
  - L5: the actions a test monitor takes on shared things.

  Conditions 6, 7, 9 and 12 cover these.
- **Tests seen to fail.** Yes for the DoD rows. The cases in the limits table (slow-loris, endless body, garbage
  `ls-remote`, huge `ideas.jsonl`, clock step, 1 000 idle polls) have no named mutation. A check counts only once it has
  been seen to fail (condition 11).
- **What cannot be proven here.** Named honestly, in six points plus four limits that are proven nowhere. I add the cutover
  order and the monitor remedy to it.
- **Figures the pass rests on.** Two figures are measured: the disk (87 %, 4.7 GB free) and the image (912 MB, which I
  measured above; the plan omits it). All other figures are chosen starting values, and the tests feed them from both
  sides. No pass rests on an estimate. The headroom margin is thin and must be recorded (condition 14).

### The corrections of 02 and 04

1. **The stale marker (04, condition 5): accepted.** My figure in 04 (health window plus `IDEA_LIMIT`, 12 min) was
   wrong. A live show deploy runs longer, so the age of the marker would have called a healthy deploy dead. The lock is
   the right test: a live deploy holds it, and the kernel releases it when the holder dies. The age fallback with the
   lock free is redundant, but it does no harm. The lock holds only if no child process inherits the lock's descriptor
   (condition 6).
2. **No record for a poll that finds nothing new (02): accepted.** 02 would have written 288 records a day. One
   overwritten time of the last poll, plus one record per hold, is right. L10's test bounds it.
3. **Conditions 1 and 2 of 04 proven on test units, not on the public show: accepted.** 04 asked for "a real `systemctl
   --user restart agent-percent-show`". The point was the real service manager, and test units on the same user manager
   give that. The live poll moves to the follow-up (item F5).
4. **The stand-in answers `/` with 200 and a marker header (02 left it open and kept `/version` at 503): accepted with
   condition 5.** Health (a) must still reject it by header and body. The probe log maps it to 503 for `downtime`.
   With 200, AP-40's page check no longer counts a deliberate update as a dead page, but a stand-in left up after a
   failed rollback is then seen only through the deploy's critical alarm. The plan names that limit. What the plan
   misses is that the monitor's restart no longer reaches the page once the page has its own unit.
5. **One image definition with labels, and the lab name taken from settings instead of the hard-coded
   `agent-percent-lab` of 02's health (c): accepted.** The DoD item on the named lab requires it. Comparing the
   container's image id with the tagged image is stronger than 02's label alone.

## Evidence

```
$ git rev-parse HEAD
2ad4cb1c1cadd199ec2b56636c43ae935bd99729
$ git log --oneline --merges | grep -E "AP-41|AP-22|AP-40" (first parents of main)
dea1a12 Merge pull request #9 from trivox-and-ai/agent/AP-41-show-from-main
92fb01f Merge pull request #8 from trivox-and-ai/agent/AP-22-resting-load
d85d130 Merge pull request #15 from trivox-and-ai/agent/AP-40-resource-monitor
$ grep -n 'url =\|unit =\|scratch_roots' infra/monitor/thresholds.toml
url = "http://127.0.0.1:8018/"
unit = "agent-percent-show"
scratch_roots = ["/tmp/claude-{uid}"]
$ grep -n 'CONFIG = \|TOPIC = \|AGENT_PERCENT_MONITOR_STATE' infra/monitor/monitor.py
38:CONFIG = HERE / "thresholds.toml"
40:TOPIC = Path.home() / ".config" / "agent-percent-monitor" / "ntfy-topic"
1218:    base = os.environ.get("AGENT_PERCENT_MONITOR_STATE")
$ grep -n 'restart(' infra/monitor/monitor.py
611:            restarted = self.probe("restart", self.probes.restart, self.config["show"]["unit"])
$ grep -n 'systemctl --user st' infra/prod-server/show-checkout
182:if ! systemctl --user stop "$service"; then
201:if ! systemctl --user start "$service"; then
$ grep -n 'setsid nohup' services/runner/show
110:    AGENT_PERCENT_PORT="$port" setsid nohup python3 "$here/../web/live/serve.py" >/dev/null 2>"$results/page.log" &
$ df -h ~ | tail -1        (home filesystem: 87 % used, 4.7 GB free)
$ docker image ls --format '{{.Repository}}:{{.Tag}} {{.Size}}'
agent-percent-lab:latest 912MB
```

## Decisions and open points

**Decision: approved.** The build, the review and the tester check each condition by number.

1. **Before the build, the pm files the follow-up ticket and rewrites AP-24.** The board tool does not move AP-24 to
   `in-progress` before this. The build record names the commit on `main` that carries both changes. This decision
   covers exactly the rewording below. Any other change to AP-24's Definition of Done needs a new plan.
   - From AP-24, remove these two items, which move word for word to the follow-up:
     - "The monitor itself costs at most 1 % of one core on average and no model call, measured over an hour on the
       server and written into the run record with the method"
     - "The monitor runs as a timer of the project's user and survives a restart of the server; it is installed by the
       setup script of AP-23 (until that script exists, the steps are written in `infra/` for it to take over)"
   - In their place, AP-24 gets this item: "`deploy install` installs the deploy's and the monitor's units as timers of
     the project's user from the show's checkout, idempotently, and the steps are written in `infra/` for AP-23's setup
     script to take over; proven with test names on the real user manager, and seen to fail".
   - In the item "The deploy uses AP-43's `public-check`…", replace ", and the first deploy record shows their output
     against the live show" with ", and the record of a test deploy beside the show shows their output". The removed
     clause moves word for word to the follow-up.
   - The item "It runs by itself, without a person, within ten minutes after each merge to `main`…" gets this after
     "`main`": "; a merge that comes while a deploy is running is taken within ten minutes after that deploy ends".

   **The follow-up ticket for the pm to file.** Task, epic EPIC-06, P1, ranked right after AP-24, `blocked_by` AP-24's
   merge. The title is exactly:

   > The first live deploy: the monitor installed on the show's checkout and the deploy seen working on the live show

   Its Definition of Done is exactly:

   > - [ ] F1. The monitor itself costs at most 1 % of one core on average and no model call, measured over an hour on
   >       the server and written into the run record with the method (moved word for word from AP-24, which took it
   >       from AP-40)
   > - [ ] F2. The monitor runs as a timer of the project's user and survives a restart of the server; it is installed by
   >       the setup script of AP-23 (until that script exists, the steps are written in `infra/` for it to take over)
   >       (moved word for word from AP-24, which took it from AP-40)
   > - [ ] F3. AP-43's `public-check`, `downtime` and `results-check` and the hints of `show-checkout` that print no
   >       public name or home path: the first deploy record shows their output against the live show (moved word for
   >       word from AP-24)
   > - [ ] F4. The show's own checkout is brought to AP-24's merge and `deploy install` is run on it, in the order
   >       AP-24's README gives, and the live page answers at every sample of a 1 s poll from before the first step to
   >       after the last; `systemctl --user list-timers` shows the deploy's and the monitor's timers, and the record
   >       holds the poll's `downtime` figure
   > - [ ] F5. During the first restart of the live show by the deploy, a 1 s poll of `/` gets the real page or the
   >       "updating" page at every sample, and the page comes back by itself; the record holds the poll's `downtime`
   >       figure
   > - [ ] F6. The first merge to `main` after the install and the next five each start a deploy within ten minutes of
   >       the merge, or the record names the running deploy that delayed it; each merge time and deploy start is in the
   >       record
   > - [ ] F7. On the show's checkout `git config --get-regexp credential` prints nothing, and after the first live
   >       page-only deploy has ended no process is left in the deploy service's cgroup
   > - [ ] F8. Once its history has reached 48 hours, the installed monitor is measured again for an hour with a deploy
   >       inside that hour, and both averages are written into the run record with the method

2. **Plan 05 replaces 02.** Where they differ, 05 and this decision bind. The ten conditions of 04 bind as 05 meets them,
   with the corrections accepted above.
3. **The page is never orphaned by the split into units.** No order of the cutover may leave the show running without a
   page. Either `show start` under the unit keeps starting the page while `agent-percent-page.service` is not installed
   and enabled, or `show-checkout` installs the page and stand-in units together with the show's. The README gives the
   one cutover order that F4 runs. Test: with test names, `show-checkout` to the new code on a user manager with no page
   unit installed ends with the page answering. Seen to fail with the page taken out of `show start` and no fallback.
4. **The README's cutover steps are part of the build's documentation work.** They come from the commands that the test
   of condition 3 runs, and they are not written separately.
5. **The monitor's remedy for a dead page still reaches the page.** Under the page unit, a page that hangs or stops while
   the show is meant to be on is restarted by the monitor's remedy. Either the show unit's restart restarts the page
   unit, without breaking the no-gap order of step 8, or the monitor restarts the page unit. That second way is a change
   to AP-40's files and needs a reason in the build record. The marker case of the plan's risks stays: with
   `results/updating` present, the monitor restarts nothing. Test (stubbed manager): a dead page triggers a restart that
   brings the page back, and with the marker present it triggers none. Seen to fail with the remedy pointed only at the
   show unit.
6. **The deploy cannot hang or hold the lock for ever.** Rules:
   - `agent-percent-deploy.service` gets an explicit `TimeoutStartSec`. It must be at least the sum of all the
     deploy's own bounds: idea limit, build, show start, health, plus a rollback's second start and health. The sum is
     written out in the unit's comment.
   - Every subprocess has its own timeout, `git fetch` and `git archive` included.
   - The lock's descriptor is not inherited by any child.

   Tests:
   - A static test compares the unit's timeout with the sum of the constants.
   - A `git fetch` stub that sleeps past its timeout ends the run as "unreachable".
   - A deploy killed with SIGKILL while a child keeps running for 30 s: the next run takes the lock at once.

   Each test is seen to fail. L1's text in the README uses the corrected worst case.
7. **The stand-in is a server viewers reach.** `updating.py` serves fixed routes only, with fixed bodies:
   - every other path is a fixed 404;
   - a request is read with a timeout and a size cap;
   - nothing from a request is written to a log or an answer.

   It is a row of its own in the build's limits table. Cases: a slow client, an oversized request line, a path with
   `..`. Each is seen to fail.
8. **Health (a) never takes the stand-in for the page.** The probe requires the real page's marker and rejects
   `X-Agent-Percent: updating`. The probe log records the stand-in as 503. Both are in the case list, each seen to fail.
9. **Nothing run under test names acts on live things.** This covers:
   - the `deploy install --test` instance;
   - the real-manager suite;
   - the 12-minute timer run.

   Any monitor round started by the build reads a `thresholds.toml` in its own test clone whose page URL, show unit,
   container and scratch roots name test objects only. It pushes nothing: the build shows the topic file absent, or
   runs the round with a home of its own. Before any real-manager step, the build reads the live show unit's state and
   start time and the live lab container's id and start time, then reads them again after the last step and records
   that they are unchanged. The hour of monitor rounds under a test unit (05, monitor cost row and [S] list) is not run.
   The proof is F1 and F8. The full-history round under a time budget in `test_deploy.py` stays.
10. **The first deploy without a last good commit is defined.** Before its first switch the deploy checks the health of
    the running commit:
    - if that passes, the running commit becomes the last good one;
    - if it fails, the deploy goes ahead and says it has no rollback target; if the new commit then also fails health,
      it raises a critical alarm and tries nothing more.

    One case for each branch, each seen to fail.
11. **Every case in the limits table is seen to fail.** `seen_to_fail_deploy.py` has one named mutation per case of
    L1 to L11 and of condition 7, never one per group. A case that cannot be mutated is named in the build record with
    the reason.
12. **The deploy's settings drifting from the show's settings is an outside input of L9.** `deploy install` is
    idempotent and rewrites changed values (test). The README says to run it after any change to the show's settings
    file. When health (a) fails on both the new and the last good commit, the alarm says that the settings may have
    changed, in fixed words.
13. **Shell and shared-machine discipline as in 05.** Every [S] step uses test names. Long runs are detached, with a pid
    file and an exit-code file. No `pgrep -f` or `pkill -f`. At the end, the build counts the test units, images,
    containers and clones left, writes the count into its record, and the count must be zero.
14. **Disk.** Before each real-docker step the build runs `monitor.py allows-build` and the headroom rule. Under a hold
    it waits and records the wait. It never skips a check silently. The build record gives free space before and after
    the real-docker steps, the lab image size, and the headroom margin of a lab-changing deploy on the day of the build.
    That margin was 0.33 GB on 2026-12-16 (4.7 GB free against 4.37 GB needed). If the margin is under 1 GB, the build
    record says that the first live lab-changing deploy is expected to be held, so F4 to F6 can plan for it.
15. **Build order (04, condition 10).** The build rebases on the newest `main` before its first commit and lists the
    lines it adds on top of AP-22's in `show` and `serve.py`. It says how the deploy's alarm reaches the `SessionStart`
    brief: through `monitor.py brief` or through a second call in the hook.
16. **Compliance's three conditions (`06-compliance-plan.md`) bind as written.**
    - The snapshot of `results/` goes in a mode 700 folder under the state folder and is removed on every exit path,
      with a leftover removed by the next run.
    - `~/deploy.env` is created with mode 600 before any value is written, and no failure path of `deploy install`
      echoes a value.
    - The probe log and the stand-in text hold no host name, URL or body.

    The privacy test also scans the output of `deploy install`.

**What would make me revisit this.**
- If AP-45 is merged before the build and changes the exit codes of `public-check`, `downtime` or `results-check`, the
  build re-reads it. The plan's AP-45 risk still holds: those tools record evidence and never decide a rollback
  alone.
- If the build finds that condition 3 or 5 needs the show unit's design changed (for example `PartOf=` across the
  units), that is a plan change and comes back to me.
- If the first live deploys in the follow-up regularly hold the lock longer than ten minutes, the pm should weigh a
  ticket to shorten the first film's wait.

**Accepted as limits, recorded:**
- A rollback does not undo data changes in `results/`.
- The snapshot misses an in-place rewrite of a large hard-linked file.
- While the stand-in answers 200, the monitor sees no dead page; the deploy's critical alarm covers a failed rollback.
- The wall between the deploy and the show is AP-23's separate user.
- A deploy record in `runs/` waits for `admin/requests/2026-12-14-foreman-github-login.md`.

Nothing new goes to the maintainer. A restart of the server for F2 is asked for through the follow-up only if none
comes by itself.

## Workflow observations

- Plan 05's table of limits found two wrong figures of 02. It still missed the actions of the program it reuses. A test
  instance of the monitor with the real configuration would have probed the live page and could have restarted the live
  show. For the plan template: a row that runs an existing program under test names says what that program's
  configuration points at.
- A plan that splits a moved DoD item into a part proven here and a part proven live rewrites an item that was moved
  word for word. A moved item should move whole, unless the pm rewords it.
