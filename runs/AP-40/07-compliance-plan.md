---
ticket: AP-40
stage: compliance-plan
role: compliance
result: clear
commit: 38b48b262642e8f6c820b4b75824cd13f26e280c
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 31839
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. The rewritten plan only narrows the design cleared in `02-compliance-plan.md`: the monitor deletes no film and adds no public route.
The tester's real run touches only a test show and a second image name. Three notes below; none stops the plan.

## What was done

Read the reworded ticket, `06-plan.md`, the first look (`02-compliance-plan.md`), the ntfy decision, and the branch's changed files by name.
I ran `python3 tools/check_private.py commits base..HEAD`: no finding. It warned that the maintainer's private list is empty, so names and the like are not checked.

1. **What it touches.** Unchanged from the first look: totals every user may read, the project's own folders, its own container daemon, the show's unit state, a loopback request. New in this plan: a SessionStart hook that runs the repository's monitor `brief`, and `show start` asking `allows-build`.
2. **Where it ends up.** The state folder is outside every checkout. `alarms-public.json` stays there, and no `/alarms` route is added, so the page's public surface is not widened. Requests go to the outbox and later `admin/requests/`. ntfy.sh is the only other company. The topic stays in a private configuration file, and `thresholds.toml` holds only the service base.
3. **Less.** Against the first plan this plan has less: no film deletion, which makes published content safer, and no new route.
4. **Failure.** The `show start` message under hold is plain words with no path or address. The hook ends with `|| true` and a 10 s timeout, so a failed brief cannot break a session. A failed push is retried a few times, counted, and never stops the run.

Licences and money: standard library only, no new dependency, no account, no cost. ntfy.sh is the maintainer's recorded decision.

## Evidence

- `06-plan.md` items 13, 14 and 15 prove the private-value checks with a known test value of each kind. They cover logs, readings, the public alarm file, the outbox, filed requests, the brief, stdout and the message body and headers. Each is seen to fail by a named mutation.
- The tester's real run (06-plan.md, last section) is limited to a test show, with a name and port that differ from the live show's, a scratch state folder, and a second image name. It never runs the clean-up for real or touches the live service. This is acceptable.

## Decisions and open points

Notes for the build, review and the second look:

1. The empty private list means the pattern check cannot find names or the like. The second look must read the diff by eye for those, including the run records the tester adds, which should name no host, address or path outside the repository (disk figures are fine).
2. The tester's record of the real run: no container or image ID, mount path or socket path, and no account name.
3. The plan says the real read-only measurement of 2026-12-15 was written into `04-build.md` (public). The second look checks that it holds only figures and no host or path.
4. The SessionStart hook runs a script from the checkout at every session start. This is the project's own file and the change is reviewed, so there is no block. It is a new place where the monitor's brief is shown on screen, so the brief must stay free of private values. Item 11 and the check in item 13 cover this.

## Workflow observations

None for compliance.
