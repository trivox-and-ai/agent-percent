---
ticket: AP-68
stage: compliance-plan
role: compliance
result: clear
commit: bb6e392e824367e322b974e6bfdc0d63eba3717f
model: sonnet
tokens_out: total 31561
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Clear. The design touches only public unit names, short commit hashes and one private state file; nothing personal, no credential, nothing from outside.
It adds no licence, no platform term and no spending. Failures print fixed words, never raw `systemctl` text.

## What was done

Read the ticket and `runs/AP-68/01-plan.md` (commit c4afa4f of the plan; the clone is at bb6e392). Checked the four questions against the plan, and `infra/prod-server/README.md` and `deploy` for where records and alarms go.

1. **What it touches.** Unit files and timers from the fixed lists `UNIT_FILES` and `TIMERS`; a new state file `units.json` (names of timers switched on, an open flag, one commit hash); records and alarms of the deploy. No viewer data, web page, game output or credential. Test stubs carry planted error text (U26), a good sign.
2. **Where it ends up.**
   - `units.json`: the private state folder, outside every checkout.
   - Records and alarms: the public record on the page (L10) and `brief`. They carry fixed result words (`units-installed`, `units-failed`), unit names of the public list and short commits. The plan states "never raw `systemctl` text", and U26 tests it with a planted value.
   - Error output: the same fixed sentence with unit names.
   - No other company or service receives anything.
3. **Less or shorter.** It reads only what it needs. Nothing new is kept long: `units.json` holds a few names and one hash, and alarms keep the existing cut-off (last 19). No clock, no host name, no path is written.
4. **On failure.** A failed repair says so in fixed words and writes one record per commit. It never adds a commit to `failed`, never rolls back and never restarts. A killed run leaves `open`, so the next run finishes the work (U20). A damaged `units.json` reads as missing (U21), not a crash.

Licences and terms: no new dependency, asset or service. Money: none.
Test isolation (U25) keeps the public units and state folder out of the tests. This is the right guard.

## Evidence

- `git rev-parse HEAD` in the clone: bb6e392e824367e322b974e6bfdc0d63eba3717f.
- Records go through `alarms.json` and the public record; the README (lines 151, 189 to 199) shows the state folder is mode 700 and outside the checkouts.
- No CI run is named in my prompt, so none is quoted.

## Decisions and open points

Notes for the second look, not blocks:

- Check that the new error text and the `units-failed` record never include the exception text of an `OSError` (it can hold a home path). U26 should plant a path as well as a value; confirm it does.
- Check that the README's new section names no home path, public name or host.
- `units.json` must not be written into the checkout or the repository; confirm the state folder is the only target.
- Open points 1 to 7 in the plan are product and design choices for the decider. Point 5 (a masked unit stays masked) and point 3 are tightening, not loosening, so they need no human.

## Workflow observations

None for compliance. The plan's privacy paragraph is short but accurate.
