---
ticket: AP-40
stage: compliance
role: compliance
result: clear
commit: 1a689ebbf208ff643b96987cf46e25b3a5d92987
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 31865
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. Round 2 adds only the film writer's hold check and the `show start` build check; neither sends or shows anything new.
Nothing private is in the diff or the records. Standard library only, no money, no account.

## What was done

Read the ticket, `07-compliance-plan.md`, `09-compliance.md` and the diff `base...HEAD` (34 files), with the round-2 changes in `film.py`, `show`, `test_show.py`, the hook, the CI step, the units and `thresholds.toml` read in full.
I ran `python3 tools/check_private.py commits base..HEAD`: no finding. The tool warned that the maintainer's private list is empty, so names and the like are not checked by it. I therefore searched the added lines of the records and docs for home paths, socket paths, long hashes and addresses, and read them by eye: nothing found beyond loopback test addresses and fixed test tokens.


## Evidence

- `film.py`: the hold is a marker file inside the results folder; the film writer only stops writing. It prints and sends nothing.
- `show start`: the refusal text is fixed words with no path or address. Without a monitor in the checkout nothing changes.
- Push client: sends title and body only, a neutral `User-Agent`, topic read from the user's own configuration file and in no repository file; failures are caught and counted without the error text.
- No `/alarms` route added; `alarms-public.json` stays in the state folder.
- The `SessionStart` hook ends with `|| true` and a 10 s timeout.
- The tester's and the build's records (`11-test.md`, `12-build.md`) hold figures and fixed words, no host, container or image id, or mount or socket path.

## Decisions and open points

Notes, none stops the merge:

1. The private list is empty on this machine, so names are checked by eye only; the maintainer fills it with `tools/check_private.py install`.
2. The first look's notes 1 to 4 are done: records name no host or path, the brief holds fixed words.
3. The ntfy.sh topic is a secret held in the maintainer's configuration; the install step must create it with no other writer, as the monitor demands.

## Workflow observations

