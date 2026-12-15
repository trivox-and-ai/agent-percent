---
ticket: AP-18
stage: compliance-plan
role: compliance
result: clear
commit: 797d87ab9e02bab8c907fc7d9018724f2924c291
model: claude-sonnet-5-5
tokens_in:
tokens_out:
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Clear. The plan touches no personal data, credentials, money or outside services, and nothing leaves the computer.
Licences (GPL engine, BSD-3 game, Debian packages, DejaVu font) allow what is planned. Four conditions for the build are below as notes.

## What was done

Read the ticket and `01-plan.md`. Checked `.gitignore` and the existing `services/runner/proof/` contents.

## Evidence

1. What it touches: a game, its own container, a virtual screen, local video capture. No viewer data, no web pages, no accounts.
2. Where it goes: a Git-ignored folder (ledger, routes, input files, logs); the committed parts are one evidence file,
   one record and one still picture. Nothing is sent to another company; no port is opened (`watch` pipes the capture to
   the host player). Nothing is on air.
3. Less: the plan already keeps only inputs of records, one line for other attempts, a size limit on the ledger, a fixed
   host name, and no network, display, socket or home folder handed in.
4. Failure: the picture stops when a foreign window appears; the engine message goes to the local log.
5. Licences: dsda-doom GPL-2+, Freedoom BSD-3-Clause, ffmpeg and the virtual screen and DejaVu from Debian, none
   redistributed by us. Freedoom's notice is shown. Not "Doom" as our title. No money spent.

## Decisions and open points

Notes, not blocks. Each is for the build and will be looked at in the second look:

- `.gitignore` has no entry yet for the lab's results folder (ledger, input files, logs). The build must add it before
  anything is written there. The existing `*.mp4`, `*.mkv` and `roms/` rules do not cover other capture or demo files.
- The committed evidence of the measurement and the still picture must carry no host name, user name, absolute path,
  network address or machine serial. The processor model and counts are fine. The still must be taken of the game only.
- Logs and the ledger must not record the environment or the host's paths; only the container's.
- Image fetching must be by Debian digest and version pins as planned; the fonts and game data come from packages, not from
  a download of an unknown site. The comparison with the video of the bar stays without copying its footage.

## Workflow observations

None.
