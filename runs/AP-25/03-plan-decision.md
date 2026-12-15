---
ticket: AP-25
stage: plan-decision
role: decider
result: approved-with-conditions
commit: dd48f85f1469c2aa2a85c89952e160a9d65c3abc
model: claude-opus-5-5
tokens_out: total 66799
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The plan in `01-plan.md` may be built, under the eight conditions below. The design is sound: a script, no model call,
one public file built from enums and fixed sentences, and every Definition-of-Done item has a check with a named
mutation that makes it fail. Two parts would break against the repository as it is: closing a stage by its record's
file name, and running the exporter from the show's checkout. They are conditions 1 and 3.

## What was done

Read `docs/workflow.md`, `.claude/rules/RULES.md`, `board/backlog/005-AP-25.md`, `runs/AP-25/01-plan.md` and
`runs/AP-25/02-compliance-plan.md`. Checked the plan's claims against the code and tickets it names:
`services/web/live/serve.py`, `.claude/hooks/usage_guard.py`, `services/runner/agent/agent.py`, `tools/check_private.py`,
the existing run records in `runs/`, and the Definitions of Done of AP-22, AP-36, AP-40 and AP-41.

### Options considered

1. **Approve as written.** Rejected. Conditions 1 and 3 point to defects that the planned tests would not catch,
   because the tests use fixtures built to match the plan's assumptions.
2. **Reject and ask for a new plan.** Rejected. The defects are local and can be checked; the design does not change.
3. **Approve with checkable conditions.** Chosen.

### Judgement by question

- **Each DoD item has a check that can fail.** Yes. The table in the plan gives each item a test and at least one
  mutation. Items 3 and 5 also need evidence from the server and must be seen to fail (conditions 4 and 8).
- **Simplest design that meets the ticket.** Mostly. The plan uses three sources (start markers, records in Git and
  the process table), and each one fills a gap the others leave. Without a start marker nothing can say what is running
  now. Records in Git close a marker when `end` was not called, and the process table tells a resting session from an
  absent one. The `next`/`expected` table is a copy of the workflow, but the DoD asks for it and AP-3 will replace it.
  One part of the plan goes beyond the ticket: it would remove AP-40's `/alarms` route (condition 6).
- **Cost.** A user timer every 20 s runs a standard-library script. No model is called, and the guard's `current()`,
  the only function that asks a model, is never used. The page polls a static file every 10 s. The plan's measurement
  target is under 1% of one core over 10 minutes. Accepted.
- **Privacy on a broadcast desktop.** The allow-list, the per-field filters (`PLAIN`, the host-name and login rule,
  `check_private.Scan`), the scan of the whole file before the rename and the fallback to `unknown` are enough for the
  file. The compliance notes about terminal output, logs and Git are made binding below (condition 7), because the
  stream shows the terminal, not only the page. The page showing that the maintainer's session is open is accepted: the
  maintainer asked for it, and it is present state only.
- **Conflicts.** AP-22: build after it is merged and rebase on it, as the plan says. AP-40: it has no code yet, so the
  plan guesses the alarm file's name and form (condition 5), and the route question is settled by condition 6. AP-41:
  it moves the show to a checkout of `main` of its own, which is where condition 3 comes from.

## Conditions

1. **A marker is closed by the stage in a record's frontmatter, not by its file name.** In the existing records the file
   name and the stage often differ: `retro.md` has no number, and `10-pm.md` is stage `product-review`. This record's
   stage, `plan-decision`, is in neither the template nor the workflow table. The lookup reads the `stage:` line of
   records that commits added after the marker's `since`, on every local branch, `main` included. A record committed
   on `main` before the branch exists also counts. The stage enum accepts every `stage:` value in `runs/*/*.md` at the
   build commit plus `plan-decision`. Check: a test runs over the real `runs/` folder and fails if any stage there
   would be refused. A fixture with a record named `retro.md` closes a `retro` marker. Each check is seen to fail once.
2. **The workflow-table test maps the workflow's stage names to the record names explicitly.** The workflow table says
   "Compliance, first look", not `compliance-plan`, so a direct parse cannot match. Check: the test fails when either
   side gains a stage the mapping lacks. It is seen to fail by removing one row of the mapping.
3. **The exporter does not depend on the show's checkout for Git, the board or the agent files.** After AP-41 the show
   runs from a separate checkout of `main`, which cannot see `agent/*` branches. The exporter reads the development
   repository from a location given at run time: an environment variable in the user unit, which is not committed with
   a value. The exporter writes `dev-state.json` into the results folder the show serves. A missing or unreadable
   location gives `unknown`, never `resting`. The marker folder, the usage guard's cache and `/proc` must be readable by
   the user the timer runs as. If a `claude` process's working folder cannot be read, the state is `unknown`, not
   `resting`. Check: tests for each case. The build record names, in words and without a path, which user the timer
   runs as and that it is the same user as the development sessions.
4. **"Within a minute" is measured on the page, not only in the file.** The server check runs against a second instance
   of the show on its own port (AP-22's `AGENT_PERCENT_PORT`; AP-36 is not built), never against the public show. It
   records the time from killing the stand-in session to the moment a headless browser shows both resting lines. Each
   time must be under 60 s. Check: the same measurement with the timer interval set to 120 s goes over 60 s and is
   recorded as the failing run.
5. **A missing alarm file means no alarm lines and does not change the state.** AP-40 is not built. A file that is
   present but cannot be parsed gives no lines and adds one to `refused`. The file name and its form are an assumption
   until AP-40 has a plan. The build record says so, and AP-40's plan has to confirm them or change this reader. Check:
   tests for a missing file and for a damaged one.
6. **AP-25 does not remove a route that another ticket built.** If AP-40's `/alarms` lands first, it stays, and the
   duplication is written in the build record and handed to the `pm`. AP-40's scope is changed through the `pm`, not
   through AP-25's diff.
7. **The compliance notes are binding.** `begin` and `end` refuse a bad value with a fixed message that never repeats
   the value. The exporter's stderr, its journal lines and its exception text hold only fixed words: no input value, no
   path, no host name. `refused` is a number. `dev-state.json` and the marker folder stay out of Git. Alarm lines are
   filtered a second time. Check: a test passes a known secret-shaped value to `begin` and forces an exception in
   `export`, then asserts the value and the test's home path are not in the captured output. It is seen to fail
   against a version that prints the value. A test asserts `git check-ignore` covers `dev-state.json`.
8. **Every "seen to fail" in the plan's table and in these conditions is shown in the build record.** For each one the
   record gives the mutation, the failing output and the passing output. The record also gives the tokens used and the
   measured CPU cost.

## Evidence

- File names and stages in the records differ: `runs/AP-1/retro.md` … `runs/AP-18/retro.md` hold `stage: retro`, and
  `runs/AP-18/10-pm.md` and `23-pm.md` hold `stage: product-review`. The stage values in `runs/*/*.md` are `build`,
  `compliance`, `compliance-plan`, `plan`, `product-review`, `retro`, `review` and `test`.
- `docs/workflow.md` names its stages in words ("Compliance, first look", "Compliance, second look"). The template's
  stage comment does not list `plan-decision`.
- `serve.py` serves from `services/runner/results` relative to its own checkout (line 17), and it has GET routes only.
- `usage_guard.py` has `checked()` (line 43), `over()` (line 70) and `current()` (line 87). Only `current()` asks.
- `agent.py` has `PLAIN` (line 101), `own_names()` (line 113) and `leaks()`. `check_private.Scan` exists (line 109).
- AP-41's DoD: the show runs "from a checkout of their own at a commit of `main`, outside every development checkout".
- AP-36 and AP-3 are in `backlog`, and AP-40 has only a `pm` record.

## Decisions and open points

- Decision: **approved-with-conditions**. The build may start once AP-22 is merged.
- Revisit this decision if any of the following happens:
  - AP-3's `authorize` or AP-8's foreman exists before the build ends; markers then come from there.
  - AP-40's plan fixes another way to deliver alarms.
  - The maintainer withdraws consent to showing that the session is open. A scraper of the public file could rebuild
    the session's hours from the `since` and `written` values; this is accepted as the maintainer's choice, but noted
    here.
- Nothing goes to the admin dialogue. The plan involves no money, account, credential, licence question, deletion or
  loosened gate.

## Workflow observations

- Records are written by name in free form (`retro.md`, `NN-pm.md`), while the stage is in the frontmatter. Any tool
  that reads the kitchen has to read the frontmatter. AP-3's run-log tool should fix the file-name form, which the
  retro can propose.
- The template's stage list has no decider stages (`plan-decision`, and later `architecture-decision` or
  `design-decision`), although the workflow gives the decider three of them. This is a wording fix for the supervisor.
