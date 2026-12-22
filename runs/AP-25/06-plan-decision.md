---
ticket: AP-25
stage: plan-decision
role: decider
result: approved
commit: 1f7e5dc0a9c40bf1a99549f6481578bf99046c04
model: opus
tokens_out: total 95052
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The plan in `04-plan.md` replaces `01-plan.md`. It is approved and may be built under the thirteen conditions below.
It covers all six Definition-of-Done items. It meets the eight conditions of `03-plan-decision.md`, and it lists the
limits and the inputs it did not write in more detail than any earlier plan. Four things would go wrong if it were built
as written:

- It reuses the previous public file to cover a damaged alarm file, and that loop has no time limit.
- It does not say which checkout the exporter runs from or imports the monitor's code from.
- A systemd timer's default accuracy of one minute would break "within a minute" once the exporter is installed.
- The failing output of the privacy tests could put the real host name into a public build record.

The monitor's non-atomic write of `alarms-public.json` goes to a Bug ticket of its own. It is not fixed in AP-25's build.

## What was done

Read `CLAUDE.md`, `.claude/rules/RULES.md`, `docs/workflow.md`, `.claude/skills/finish/SKILL.md` (the plan rules), the
ticket `board/backlog/005-AP-25.md`, `runs/AP-25/03-plan-decision.md`, `04-plan.md` and `05-compliance-plan.md`. Checked
the plan's claims against the code at the commit: `infra/monitor/monitor.py` (`public_line`, the public write in `run`,
`brief`, `state_folder`, `main`, `save_state`, the module's top level), `infra/monitor/agent-percent-monitor.timer`,
`services/web/live/serve.py`, the `stage:` values in `runs/*/*.md`, and the board entries of AP-24, AP-40 and AP-41.

### Options considered

1. **Approve as written.** Rejected for the four faults in the Summary. Each one leaves a hole in a limit the ticket
   promises, and the planned tests do not cover it.
2. **Reject and ask for a new plan.** Rejected. The design holds, and each fault can be fixed with a condition that a
   test can check.
3. **Approve with numbered conditions.** Chosen.

### Judgement by question

- **Every current DoD item is covered.** Yes. Items 1 to 6 each have a check and at least one broken version, and the
  sixth item (alarms), new since the last decision, is built from the real `Monitor` class. That ties the test to
  AP-40's code, not to a guess.
- **Earlier conditions honoured.** Yes, one by one in the plan's table.
  - 1: the stage is taken from the frontmatter, and the enum was checked: there are 10 `stage:` values in `runs/*/*.md`
    today, `deploy` and `plan-decision` included.
  - 2: an explicit mapping of the workflow's stage names.
  - 3: `AGENT_PERCENT_DEV_REPO`, plus a test with a second checkout.
  - 4: the page is measured on a port of its own.
  - 5: a missing or damaged alarm file, and the file's form is now taken from the code.
  - 6: no route is added or removed.
  - 7: only fixed words in output.
  - 8: every seen-to-fail shown in the build record.

  One gap is left: condition 3 placed the exporter's output in "the results folder the show serves", but the plan does
  not say from which checkout the exporter runs. Condition 4 below closes this.
- **Limits and outside input.** L1 to L4 list one row per case, each with a broken version, including input the code
  did not write: a hand-edited file, a torn read, a link, nesting, a clock step, the viewer's clock, two runs at once.
  Four rows are missing:
  - the damaged-file fallback re-reads the exporter's own public output without a time bound (condition 3);
  - a crashed run that still holds the lock (condition 7);
  - a timer's accuracy (condition 6);
  - code imported from a repository whose branch nobody reviewed (condition 4).
- **Seen to fail.** Each row names its broken version, and the build record shows the failing and the passing output
  (earlier condition 8). The privacy rows need one more rule: the failing output must not print the value
  (condition 8).
- **Figures.** The worst case of 35 s rests on the design values 20 s, 10 s and an export under 5 s, which a test
  asserts. The plan marks the CPU cost as not measured and does not gate on it. The timer's accuracy is missing from
  the sum; with `AccuracySec=5s` the worst case is 40 s (condition 6).
- **What cannot be proven here.** Named honestly. Points 1, 2 and 4 of the plan's list have wording for the follow-up.
  Point 3, the real `claude` process of a session, has none and gets an item below (condition 1). The plan leaves
  open whether AP-24 or the follow-up carries the extra install item. Decided: the follow-up carries it, and AP-24's
  Definition of Done is not changed, so the deploy ticket does not depend on AP-25's route.
- **Cost.** A standard-library script and no model call; `current()` is never called. Accepted as in `03-plan-decision.md`.

### The non-atomic write of `alarms-public.json`

Options: (a) fix it inside AP-25's build, since AP-25 reads the file; (b) a Bug ticket of its own; (c) leave it.

Chosen: **(b), a Bug ticket of its own, filed by the `pm` and ranked as an obvious bug** (`docs/workflow.md`,
"Choosing the next ticket"). Reasons:

- AP-40 is merged and in `done`, and its code has its own tests and its own `seen_to_fail.py`. The `finish` skill says
  every commit on a ticket's branch holds only that ticket's work, and condition 6 of `03-plan-decision.md` changes
  another ticket's scope only through the `pm`.
- Fixing the writer removes no work from AP-25. The exporter must handle a torn or damaged file in any case, because it
  is input that AP-25 did not write: an older monitor on the server, a hand-edited file, a full disk.
- The fix is small and independent, so a Bug can be built before AP-25 or alongside it. Neither one waits for the
  other.

(c) is rejected: a page fed by a file that can be read half-written is a defect, and it is known now.

## Conditions

These bind the build, the tester and the `pm`. Conditions 1 to 8 of `03-plan-decision.md` still bind as written. The
plan's tables L1 to L4 and its DoD table are the build's checklist.

1. **Before the build: two tickets on `main`.** The `pm` files both through `python3 tools/board.py new` with the
   wording below, word for word. Each gets a normal `AP-n` key; "AP-25b" is not a valid key. `python3 tools/board.py
   move AP-25 in-progress` is not run until both are on `main`. The build record names both keys. AP-24's Definition of
   Done is not changed.

   **(a) Follow-up, type Task, depends on AP-24 and AP-25.**
   Title: `The development state reaches the page from the installed exporter and the installed monitor`
   Definition of Done:
   - [ ] With the monitor installed (AP-24) and the exporter's user timer installed by this ticket's work, a real alarm
         raised on the server (as the monitor's own mutation script raises one) appears as one plain line on the page
         within 90 s, and clears within 90 s of the monitor's clearing it.
   - [ ] On the server, against a second show instance on its own port, killing the maintainer's-session stand-in and
         the operational agent's work gives both resting messages on the page within 60 s, measured through the systemd
         timer; the same measurement with the timer at 120 s is shown to go over 60 s.
   - [ ] The exporter's measured share of one core over an hour with the timer running is written in the run record.
   - [ ] On the server, the installed exporter recognises a real development session: with a session open in the
         development checkout and a stage begun with `devstate.py begin`, the page shows that ticket and stage within
         60 s, and within 60 s of the session's closing it shows resting; a `claude -p` process alone does not count as
         a session.
   - [ ] After the install, `alarms-public.json` exists in the monitor's state folder and `/dev-state` shows its lines.

   **(b) Bug, priority P1, no dependency.**
   Title: `The monitor writes alarms-public.json in place, so a reader can meet half a file`
   Definition of Done:
   - [ ] `infra/monitor/monitor.py` writes `alarms-public.json` through a temporary file in the same folder and a
         rename, as `save_state` writes `state.json`; a test stops the write half-way and shows that the previous file
         is still whole, and it was seen to fail against the write in place.
   - [ ] Every other file the monitor writes for another program to read is written the same way, or the build record
         says for each why not.

2. **AP-25's diff changes no file under `infra/monitor/`.** It reads `monitor.py` and imports `public_line` from it,
   nothing more. The reader handles a torn file whether or not the Bug of condition 1(b) is merged.

3. **No carry-over from the previous `dev-state.json`.** The plan's fallback for a damaged alarm file copies the alarm
   lines of the previous public file. That reads the exporter's own public output back as input. It also has no time
   bound: each copy refreshes `written`, so a file that stays damaged would show the same alarms for ever. The fallback
   is dropped. A damaged file (cannot be parsed, wrong shape, a link, not a regular file, over 64 KB) gives `monitor:
   damaged` and `refused` +1. `alarms` then holds only the fixed sentence "The resource monitor has not reported
   lately: alarms may be missing.", the same one as for `stale`. `state` and `line` are unchanged. Checks: one test per
   damaged shape asserts the sentence. Broken versions: (a) a damaged file gives an empty list; (b) the previous file's
   lines are copied.

4. **The exporter runs from the show's own checkout of `main`, like the monitor.**
   - It writes `services/runner/results/dev-state.json` and imports `infra/monitor/monitor.py`, both found relative to
     its own file (`__file__`), never relative to the working folder and never from `AGENT_PERCENT_DEV_REPO`.
   - The development repository is only read for Git, the board and the agent files. It can sit on an unmerged branch
     whose code nobody has reviewed.
   - Check: a fixture development repository holds a planted `infra/monitor/monitor.py` that writes a marker file when
     imported. The marker never appears, and the allow-set still comes from the exporter's own checkout.
   - Broken version: the import from `AGENT_PERCENT_DEV_REPO`.
   - The unit file and `tools/README.md` say this in words, without a path.

5. **Importing the monitor is inert** (compliance note). A test imports `monitor.py` under a recorder of `open`,
   `print`/`stdout`/`stderr` and `subprocess`. It asserts that the import writes no output, opens no file beyond the
   module itself and starts no process. Broken version: a top-level `print` or `open` added to a copy of the module.

6. **The timer's accuracy is part of "within a minute".** The unit sets `AccuracySec=5s` or less, as the monitor's
   timer does. The systemd default is one minute and alone would break the 60 s promise. The static check asserts
   both the interval (at most 30 s) and the accuracy (at most 5 s). Broken version: `AccuracySec` removed. The build
   record gives the worst case as 20 + 5 + 5 + 10 = 40 s, marked as design values.

7. **One run at a time survives a crashed run.** The lock is a kernel lock (`fcntl.flock`) on an open file, released
   when the process ends. It is never a file whose existence means "locked". Check: an exporter killed with SIGKILL
   while holding the lock does not stop the next run. Broken version: a lock by file existence. This is a new row of L2.

8. **Failing output never shows a test value.** The values of L3 include the real host name and login. They exist only
   in the test's memory.
   - Assertion messages of `test_private_values`, of every L3 test and of `mutations.py` name the kind of value and the
     input ("a host name in the board title reached the file"). They never print the value or the file's bytes.
   - The failing outputs pasted into the build record (earlier condition 8) pass `tools/check_private.py` before the
     commit.
   - Check: a test calls the failing-message helper with a known value and asserts the value is not in the text.
     Broken version: the helper includes the value.

9. **The operational half of item 3 rests by its own path.** In `within_minute.py` the operational agent's resting
   line comes from the agent's own code writing its rest event, as the lab does when nobody watches. It is never a
   line written into the fixture by hand. The headless browser of the measurement must not be what keeps the lab
   awake. The record says how the measurement avoids counting as a viewer. If this cannot be done on this machine
   without starting a service, the operational half of item 3 is not claimed. It is already in the follow-up's second
   item, and the build record says so.

10. **Nothing the follow-up proves is claimed by AP-25.** The build record and the test record do not tick or call
    proven:
    - the installed timer;
    - the installed monitor's real alarm;
    - the real session's process shape;
    - the CPU share over an hour.

    The 10-minute CPU measurement of the plan is recorded as a figure, not as a gate.

11. **Marking a stage never stops a stage.** Where `.claude/skills/finish/SKILL.md` and `docs/workflow.md` gain
    `begin`/`end`, the text says that a refused or failing `begin` or `end` is noted in the record and the stage goes
    on. The workflow's gates do not come to depend on the exporter.

12. **The tester runs the page check and `within_minute.py` only against an instance on a port of its own**
    (`AGENT_PERCENT_PORT`, a scratch results folder), never the public show. The tester also checks that each row of
    L1 to L4, the new rows of conditions 3, 4, 5, 6, 7 and 8, and each earlier condition have a failing and a passing
    output in the build record.

13. **Propagation.** `docs/monitoring.md`, `tools/README.md`, `docs/workflow.md` and `STATUS.md` are updated as the
    plan lists. `STATUS.md` names the two tickets of condition 1 as open items.

## Evidence

- `infra/monitor/monitor.py`:
  - `run` writes `(self.folder / "alarms-public.json").write_text(json.dumps(public, indent=1))`, in place.
  - `save_state` writes `state.json` through `.tmp` and `replace`, so the atomic form already exists in the file.
  - `public_line` gives 14 distinct sentences (the plan's "15 at most" is an upper bound).
  - `brief` uses 300 s.
  - `main` runs only under `if __name__ == "__main__"`, and the module's top level computes paths but reads nothing.
- `infra/monitor/agent-percent-monitor.timer` sets `AccuracySec=5s`; the plan's unit says nothing about accuracy.
- `services/web/live/serve.py` line 18: `RESULTS = HERE.parents[1] / "runner" / "results"`, relative to its own
  checkout, so the exporter must write into the same checkout's folder.
- `board/backlog/006-AP-24.md`: the monitor is "built to run from the show's own checkout as a timer of the project's
  user"; AP-24 installs it. AP-40 and AP-41 are in `done`.
- `grep -h '^stage:' runs/*/*.md | sort -u` gives the 10 values the plan names.
- No ticket on the board holds the follow-up's wording or the monitor's write yet.

## Decisions and open points

- Decision: **approved**, under conditions 1 to 13.
- The non-atomic write goes to the Bug of condition 1(b), not into AP-25's build.
- The follow-up carries the install item that the plan offered to AP-24.
- Revisit if any of these happens:
  - the Bug of 1(b) is rejected (then the reader's damaged case is the only cover, and it stays as condition 3 says);
  - AP-24 is cancelled or does not install from the show's own checkout (then condition 4 and the follow-up's
    dependency change);
  - AP-3's `authorize` exists before the build ends (then markers come from there).
- Nothing goes to the admin dialogue: no money, account, credential, licence doubt, deletion or loosened gate.

## Workflow observations

- The skill's limit rule produced good tables. Two kinds of input were missed by both the plan and compliance: the
  program's own earlier output read back as input, and a library's or timer's default (systemd's `AccuracySec`).
  The retro may add both to the examples in the skill's limit sentence.
- Follow-up keys written as `AP-25b` cannot be filed. The plan rule could say "a follow-up ticket filed with its own
  key".
