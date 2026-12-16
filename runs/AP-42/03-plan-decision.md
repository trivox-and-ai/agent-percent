---
ticket: AP-42
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 656b33ac336d0f8ca9040203130bcab626ee6de9
model: claude-opus-5-5
tokens_out: total 93908
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The cutover plan (`runs/AP-42/01-plan.md`, cleared by `02-compliance-plan.md`) may be run, under seven conditions.
Two of them are needed for it to work at all: the agent's shell keeps no variables between commands, and the move can
outlast the command timeout. No README fault (F1 to F9) needs a code fix first. The plan's workarounds are binding.

## What was done

Read the proposal and the ticket, `docs/workflow.md`, `.claude/rules/RULES.md`, and checked the plan's claims in
`infra/prod-server/README.md`, `infra/prod-server/show-checkout`, `infra/prod-server/agent-percent-show.service`,
`services/runner/show`, `services/runner/guard`, `services/runner/test_show.py` (what it touches),
`services/runner/agent/agent.py` (`--ideas 0`), `.gitignore` and `runs/AP-41/14-test.md`. I did not look at the server.
This record is the only file written.

### Options considered

1. **Approve as written.** Rejected. The plan carries `W`, `U`, `ROLLBACK` and `watcher` as shell variables from
   one command to the next. The deploy agent runs each command in a new shell, so these values are lost. With an
   empty `ROLLBACK`, the rollback line `show-checkout | sh -s -- ""` falls back to `${1:-origin/main}`. That redeploys
   the failing `main`, says "nothing to do" and leaves the broken show on air. Also, step 3 blocks in
   `systemctl --user start` until `show start` has waited for the lab (up to 420 s) and replayed the best attempt.
   That can outlast the command timeout. If the timeout kills `show-checkout` between its stop and its start, the
   page stays down.
2. **Reject until F1 to F9 are fixed in the README and `show-checkout`.** Rejected. None of the faults is hit by
   this plan (see below). A code fix would need a new merge to `main` and a new plan. The show would then cut over
   to a `show-checkout` that has never run live, and it would stay on development code for another round. That
   development code is the bug of AP-41, and it is still live.
3. **Approve with conditions.** Chosen. The plan is sound: it proves each item, has a rollback and states the
   downtime. The conditions fix how it is run and make the checks it may still edit count.

### Judgement, point by point

**Definition of Done, and checks that can fail.**

- Item 1: proven, with a "before" for each part. Step 0 shows the unit and the page process in
  `~/work/agent-percent`, no `~/show`, and the hook command exits 0. Afterwards there are the unit and process lines
  under `~/show`, the mark, the ancestor test, its own `.git`, a clean tree, the worktree list, the dev `show think 0`
  refused with exit 2 and the hook exiting 2. Using `show think 0` in place of `show think 1` (F1) is acceptable.
  `agent.py` documents `--ideas 0` as "only shows the best", with no model call. The process line of `agent.pid`
  proves where `show think` runs from, which is what the item asks.
- Item 2: proven. The probe answers `200 200` for the local page and the public name, and both test files pass in
  `~/show` and leave it clean. Before the move the tests cannot run there at all. The page check's seen-to-fail comes
  from the probe log of step 3, or, failing that, from the 403 for a foreign host. `test_show.py` uses temporary
  folders and a stub `docker`, so it touches neither the live service nor port 8018.
- Item 3: proven by `results.py`, which compares with the old folder. It fails in step 1 and must pass afterwards.
  This is a better criterion than the README's `diff -r` (F7). It has one weakness: the plan lets the check be
  "corrected in the record" during the run (condition 3).

**Rollback and when it is taken.** The trigger is right: the show's health (exit of step 3, service active, `200 200`
within two minutes, the best of before shown, `test_show.py`). A failing proof that only goes into the record does not
roll the show back; the deploy fails and a Bug is opened. That spares viewers a second gap. The way back is right too:
`show-checkout "$ROLLBACK"` from the show's own checkout. Since `31feace` has no unit file, the `~/show` unit is kept
and the old unit is never started again. `show-checkout`'s own hint (F5) is not the way back. The rollback is only
safe once `ROLLBACK` is a literal value that has been checked (condition 1).

**Downtime and what the viewer sees.** The page is down between the old `show stop` and the new `serve.py` start: a
stop, a check that nothing is left, a 3.3 MB copy, a cached image and `docker run`. Planning puts this at 5 to 20 s.
`serve.py` starts before the lab's first screen, so the gap does not include the lab's start. A viewer whose page is
open sees "No connection to the lab" and then the story again from the same place. A new visitor gets the VPN's error
page for that window. For a prototype show this is acceptable without a notice on air. The probe's first and last
failed samples measure the gap honestly. The README's `grep -c` did not (F3).

**README faults F1 to F9.** None has to be fixed in code before the run:

- F4 (re-running step 1 takes the deploy path and starts the show without results) is a trap of a path this plan
  forbids in plain words. F5 (the wrong "back to" hint) is only a printed hint; the plan's rollback does not use it.
- F6 (the journal holds the public address) is only a printed hint. The plan never runs `status` or `journalctl`
  unfiltered.
- F1, F2, F3, F7 and F8 are weak checks in the README, replaced by stronger ones here.
- F9 is safe only right after the merge, which condition 1 pins down.

All nine belong in a follow-up ticket before AP-24 builds on the README (condition 6).

**Privacy on a broadcast desktop.** The public name is read only inside `probe.py` and is printed only as a status
code or an error class. The commands that print it (`show open`, `systemctl status`, `journalctl`, `show start` by
hand) are excluded or filtered. The other-project snapshot prints only a count and a hash. Two gaps remain, closed by
condition 4: outputs that may carry the home path, such as the hook's deny message and the dev `show think 0` refusal,
are not all filtered; and the final record is checked against the public name only "by hand".

**The other project.** It is left alone. No `docker` command names anything but `agent-percent-lab`. `show-checkout`
kills a process only from the show's pid files, after checking its program. The tests run under `nice`. The build is
cached on 2 shared processors. The snapshot is taken before and after. The plan says the two snapshots "must be
equal" but does not say what happens if they are not (condition 5).

## Evidence

- `show-checkout`: `target="${1:-origin/main}"`. An empty first argument means `origin/main`, and a commit equal to
  `HEAD` with the same unit gives "nothing to do" and exit 0.
- `agent-percent-show.service`: `Type=oneshot`, `TimeoutStartSec=900`. `show start` waits up to 420 tries for
  `level.json`, then runs `agent.py --ideas 0` in the foreground, so `systemctl --user start` returns only after that.
- `show-checkout --move-from`: stop, `end_old_show`, `cp -a`, unit install, checkout, start. A kill between the stop
  and the start leaves the service stopped.
- `services/runner/test_show.py`: `tempfile` folders and a `docker` stub (lines 702 to 714). Port 8018 appears only
  as an expected printed address.
- `.gitignore`: `services/runner/results*/` and `__pycache__/` are ignored, so the moved results do not dirty the
  show's checkout for the guard.
- `agent.py`: `--ideas` "0 only shows the best"; the model call (`claude -p`) is on the thinking path.

## Decisions and open points

**Decision: approved with conditions.** Each condition is checked in the deploy record:

1. **No shell state between commands.** `W` is a fixed absolute folder outside the repository, created once and named
   in the record with `~`. `ROLLBACK` is written into the record and into every rollback command as a literal hash,
   once step 1 has shown that it equals `31feace`. If it is not `31feace`, stop before step 2 and plan again. No
   `show-checkout` command is run with an empty or variable argument.
2. **Step 3 and the rollback cannot be cut off by a timeout.** Each runs detached from the agent's command (`setsid
   nohup ... &`), with the probe watcher in the same script, its output in `$W/move.log` and its exit code in a file.
   The agent waits for that file and does not rely on one command's timeout. The record shows the exit-code file. The
   two-minute health window starts when the page first answers 200 again, or 2 minutes after the stop if it never
   does.
3. **The checks are fixed before step 0.** The full text of `probe.py` and `results.py` goes into the record as it ran.
   If either is changed after its seen-to-fail run, the changed version must be shown failing again (for example
   against a folder without the results) before it counts. "Changed" or "not kept as written" lines are recorded with
   the file's time against the time of the move. Item 3 stays unticked while any line has no explanation. Only
   "missing", "another best" and "the page does not show the best of before" trigger the rollback.
4. **Nothing private reaches the screen or the record.** Every output that may hold the home folder goes through the
   `sed` filter, including the hook's output, the dev `show think 0` refusal and the `ls` error. Before the deploy
   record is committed, a script that reads `AGENT_PERCENT_HOST` like `probe.py` prints only the number of times the
   name occurs in the record, and `grep -c "$HOME"` is run on it. Both are recorded as 0.
5. **Pre-flight and the other project.** Every item of "Before anything" is recorded. A failing one stops the run
   before anything changes. If the other-project snapshot differs at the end, the record says so (count and hash
   only), the show is not rolled back for it, and the difference goes to the retro.
6. **The faults are carried forward.** The workarounds for F1 to F9 are binding as the plan writes them: step 1 is
   never repeated once the clone exists, and the rollback is never taken from `show-checkout`'s hint. A ticket that
   fixes the README and `show-checkout` for F1 to F9 is on the board before AP-42 closes.
7. **The escalation stays as planned.** If the permission check refuses `systemctl --user` or `show-checkout`, that
   is recorded, `admin/requests/` gets a request and `blocked_by` is set. If the page is down when that happens, the
   request says so in its first line.

**Revisit this decision when:**

- `origin/main` has changed under `infra/prod-server`, `services/runner`, `services/web` or `.claude/hooks` since
  `dea1a12`;
- `ROLLBACK` is not `31feace`;
- AP-24's automatic deploy is active on the server;
- the permission check refuses the service restart.

## Workflow observations

- Plans written for the deploy stage assume one long interactive shell. The agent's tool gives a new shell per
  command and has a timeout. A plan template for server changes should ask for literal values and for detached
  long steps.
- The compliance look cleared the plan on what it prints. Whether the plan can run as written in the agent's shell
  is the plan decision's question; nothing earlier asked it.
