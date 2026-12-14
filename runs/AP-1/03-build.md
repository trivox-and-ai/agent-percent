---
ticket: AP-1
stage: build
role: developer
result: done
model: claude-opus-5-5
tokens_in:
tokens_out:
started: 2026-12-14
ended: 2026-12-14
---

## Summary

The first game is Freedoom, level E1M2 on the lowest difficulty, with 55.49 s to reach: ADR-003. A script starts the
game in a container, plays the practice level E1M1 by itself and reads its time, 12.37 s.

## What was done

- `docs/adr/ADR-003-first-game.md`: comparison of five games, the choice, timing rule, bar, and what we owe.
- `services/runner/proof/`: `prove` builds the container and runs `proof.py` without network. The script adds one step of
  input, plays the attempt again, reads the position that the engine exports, and steers to the next point of a route.
- `STATUS.md`, `CHANGELOG.md`, `CLAUDE.md`, `docs/architecture.md` and the runner's README follow.

Different from the plan: no virtual screen yet. The engine runs without one, and AP-18 needs it first.

## Evidence

- `evidence/proof.txt`: the command and its output. The same inputs gave the same time in 20 replays; half of the
  inputs gave no time, so a time appears only when the level was left.
- Package versions in the container: dsda-doom 0.29.0+dfsg-1, freedoom 0.13.0-2. Licences were read from the packages'
  own copyright files: GPL-2+ for the engine; BSD-3-Clause for the game, with two colour tables under GPL-2+.
- Sources of the comparison: the pages linked in the ADR, Flathub's statistics and the leaderboard's public interface,
  read by a research agent on 2026-12-14.

## Decisions and open points

- The leaderboard's terms page refused an automated request and was not read. Nothing here reads the site by script;
  AP-20 has to settle that first.
- The first route pressed "use" too far from the doors. The engine accepts it within 64 units.

## Workflow observations

- The command hook denied a script in a here-document that set `HOME` for a game. The file tool was the way to go, as
  its message says.
