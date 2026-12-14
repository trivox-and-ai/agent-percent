---
ticket: AP-18
stage: plan
role: developer
result: done
model: claude-opus-5-5
tokens_in:
tokens_out:
started: 2026-12-14
ended: 2026-12-14
---

## Summary

A container, the lab, in which a script searches for a faster way through Freedoom E1M2 without a picture, and plays its
attempts at real speed on a virtual screen. One command starts it, one shows it in a video player, one stops it.

## What will be built

In `services/runner/`, from the proof of AP-1, which it replaces:

- **`lab start | watch | status | stop`**, a small script on the host around one container. `stop` removes everything that
  `start` made; records stay.
- **The container:** Debian by digest, with fixed versions of dsda-doom, freedoom, a virtual screen, ffmpeg and one free
  font. No network, no capabilities, an ordinary user, limits on memory and processor, a read-only root. The only
  folder it can write is the one for its results.
- **The pilot** drives a route: points, doors, keys and switches, in a text file with a version. E1M2 needs the blue,
  the red and the yellow key in this order, then the exit. The first route is written by hand.
- **The search** changes a route a little (points, the way corners are cut, when a door is used), plays it without a
  picture, and keeps what is faster. Code only; no model is called.
- **The ledger**, one line for each attempt: number, time or why it failed, and the versions of route, engine and game
  data. The inputs of each record are kept, so that it can be replayed. The fastest is the standing record.
- **The picture:** the engine plays attempts on the virtual screen, with number, running time, standing record, the time
  to reach, the line "played by a script" and Freedoom's notice. ffmpeg captures this screen. `watch` pipes the capture
  from the container into ffplay on the host, so that no port is opened.
- **The check of the picture:** before and while it captures, the lab lists the windows on the virtual screen and stops
  the picture when there is any but the game's. The test opens a foreign window and expects the stop.
- **The measurement** of processor, memory and graphics load, written to the evidence for AP-4.

Tests without Docker run in CI: route file, ledger, record rule, demo file. The rest runs through `lab` and is recorded.

## Order

1. A hand-written route that finishes E1M2. 2. Ledger and search, until a later route beats an earlier record. 3. Picture,
overlay, check. 4. Measurement. Reaching 55.49 s is not asked here; how far it got is written down.

## Licences

- Engine GPL-2 or later, game BSD-3-Clause, ffmpeg and the virtual screen: installed from Debian, not distributed by us.
- The font is DejaVu, free, also from Debian. No sound.
- The notice is compared with Freedoom's licence file in the package. No picture says "Doom" as a title of ours; the
  engine's own window title is not in the picture.

## Data this touches

- Personal data, credentials, accounts, money: none. Nothing is sent anywhere; nothing is on air.
- Written: ledger, routes, input files and logs, in a folder that Git ignores. Only a short evidence file, one record and
  one still picture of the game are committed. The host name of the container is fixed, so logs hold none of this computer.
- The virtual screen belongs to the container. It cannot reach the desktop of the host: no display, no socket and no home
  folder are handed in.
- Kept: input files of records only; other attempts leave one line. The ledger is limited in size.
- On failure: the lab stops the picture rather than show something else, and the engine's message goes to the local log.

## Decisions and open points

- The version of the level in the video of the bar is compared by eye later, by a person or with permission of the site;
  until then no time is called better than the bar.
