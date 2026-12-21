---
ticket: AP-68
stage: compliance
role: compliance
result: clear
commit: 15cb145340331604257c0644b1d4263a6f25efbe
model: sonnet
tokens_out: total 33644
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Clear. The change writes public unit names, short commits and one private state file; nothing personal, no credential, nothing from outside leaves the server.
No new dependency, asset, service or spending. The three notes of the first look are met.

## What was done

Read the ticket, `02-compliance-plan.md` and `git diff base...HEAD` (54 files; the code is `deploy`, its tests and the README). Ran `python3 tools/check_private.py commits base..HEAD`.

- **New places data is written or shown.** `units.json` goes to the deploy's private state folder (`state.write`), never into a checkout. Records and alarms use the fixed words `units-installed` and `units-failed` and the fixed alarm sentence with a short commit. Console text for a failure names fixed reasons ("the manager did not reload", "a file could not be read or written"); the `OSError` and its text are caught and dropped, as are the exception text in `main` (type name only).
- **First look, note 1** (no exception text or path in a record): the build's U26 plants error text and a path; the test file also keeps planted host, home, address, login and token values and asserts they appear in no output (`SECRETS` checks). Met.
- **Note 2** (README names no home path, host or public name): the new README section and table row L14 hold unit names, folder names relative to the state folder and no path, host or account. Met.
- **Note 3** (state file not in the checkout): met, see above.
- **Test isolation**: tests use their own unit prefix and stand-ins; the diff contains no call to the public units. Only loopback addresses appear in the added lines.
- **Test data**: `testdata/deploy-1d985de` and `deploy-10c8a4a-to-1d985de.diff` are the repository's own earlier script and its diff, already public; scanned, no host, address or home path.
- **Retention**: `units.json` holds timer names, one flag; alarms keep the existing cut-off. Nothing new is kept long.
- **Failure**: a failed repair says so in fixed words, writes one record and alarm per commit, ends with exit 1, tries again next poll; a killed run leaves `open`.
- **Licences and money**: none added. The ticket moves, board renumbering and `runs/AP-64/11-pm.md` carry no private content.

## Evidence

- `git rev-parse HEAD` in the clone: 15cb145340331604257c0644b1d4263a6f25efbe.
- CI run 50843359023 on this commit: success.
- `python3 tools/check_private.py commits base..HEAD`: printed only a warning that the private list is missing or empty, so names, streets and the like were not checked by the tool; no other finding. I read the added lines for home paths, addresses, accounts and tokens by pattern and by eye: only loopback addresses and planted test values (built from split strings) turned up.
- `python3 tools/check_private.py files` and `ls -l` of this record are quoted in the reply.

## Decisions and open points

Notes, not blocks:

- The private list is missing on this machine, so the tool's name check did not run. It does not change this result, since the change adds no person's name, but the maintainer should run `tools/check_private.py install` (already a known item).
- A person who turns a timer off for good must use `disable --now`; documented in the README. No data concern.

## Workflow observations

The warning about the missing private list appears at every run of the tool; the retro may want it surfaced once in `STATUS.md`.
