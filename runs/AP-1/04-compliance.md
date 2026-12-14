---
ticket: AP-1
stage: compliance
role: compliance
result: clear
commit: b077f41f6c751736dfecca7a61a790c61fc1f185
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 25824
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Clear. The change adds an ADR, a proof script with its container, and one evidence file. No personal data, no credentials, no money, no new data sent anywhere.
The three notes of the first look were handled. The private-data scan found nothing, but its private list is empty on this clone, so names were not checked by it.

## What was done

Read the ticket, the plan, the first look's record, the build record and the full diff. Ran the scan on the commits and grepped the added lines for home paths, temporary paths, addresses, host-like strings and keys.

- New places where data is written: only the temporary folder inside the container (demo, ghost and level-statistics files, deleted on exit) and the printed output, which is kept in `runs/AP-1/evidence/proof.txt`. That file holds positions, step counts and times of the game, with no host name, user name, path or container ID.
- New places where data is sent: none. The container runs with no network, all capabilities dropped, no new privileges, a memory limit, as an ordinary user, with the proof folder mounted read-only. Package downloads from Debian happen only at build time.
- Failure: an engine error is raised as a plain message with the exit code; engine output is not echoed.
- Nothing is read from outside at run time. The leaderboard is not read by script (the build record says so), only its time and two links appear in the ADR, with no holder name and no leaderboard text.
- First look's notes: engine and game licences were read from the Debian packages' copyright files (GPL-2+, BSD-3-Clause with two GPL colour tables), recorded in the build record; evidence file is free of host details; the ADR carries the licence link, the notice text and the trademark rule, and says a script adds the line; sound stays off until the sound font is checked (the engine runs with sound off).
- Commit author is the project's public account with its noreply address.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: exit 0, with a warning that the private list is missing, so names and streets are not checked. A separate grep of the added lines found nothing but empty token fields in the run records.
- `runs/AP-1/evidence/proof.txt`: 21 lines, only game data.
- `services/runner/proof/prove` and `Dockerfile`: no secret in any argument, no environment value passed on.

## Decisions and open points

Notes, not blocks:

- The ADR says the choice was approved by the maintainer on 2026-12-14, and the free-games decision is linked. Compliance cannot confirm the approval from this diff; the reviewer may want it tied to a session record.
- The ADR's front matter uses `status: accepted`, which is not in the list of allowed values (draft, active, decided, superseded, archived). Wording only.
- The ADR's popularity figures and the copyright line "2001-2024" come from outside pages read by a research agent; the line should be checked against the project's licence file when AP-18 adds it to a video.
- The scan cannot check names until the maintainer installs the private list. Before this merges, a person who has it could run the scan once; nothing in the diff suggests a name.
- Video with sound (AP-18) needs the sound font's licence first, and the leaderboard's terms need settling before any script reads it (AP-20), as the ADR already states.

## Workflow observations

The scan warns on every run that the private list is empty, so its result is weaker than it looks until that list exists.
