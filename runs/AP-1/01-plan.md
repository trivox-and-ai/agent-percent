---
ticket: AP-1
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

Proposes Freedoom: Phase 1 on the engine dsda-doom, level E1M2 as fast as possible on the lowest difficulty. The bar is
55.49 s. The ticket ends with an ADR and a recorded proof that a script can start, drive and time the game.

## What will be built

1. **The comparison**, as `docs/adr/ADR-003-first-game.md`: Freedoom, Dungeon Crawl Stone Soup, SuperTux, SuperTuxKart
   and Neverball by popularity, licence of code, art and music, scriptability, run length and watchability, each with
   its source. The maintainer has agreed to Freedoom.
2. **The category and its timing rule**, in the ADR: the category "PdKM-Speed" of the public leaderboard, level E1M2,
   skill 1. Time is the level time that the engine counts, in steps of 1/35 s, from the first step of the level to its
   exit. The bar: time, rules, versions and a link to the run and its video.
3. **The proof**, in `services/runner/proof/`: a container with Debian's own packages of the engine, the game and a
   virtual screen; a script that writes the inputs of an attempt as a demo file, starts the engine on it and reads the
   time back. The recorded command and its output go to `runs/AP-1/evidence/`. Finishing E1M2 is not the aim here:
   that is AP-18. The proof plays E1M1, the shortest level, or shows the timing on a level that a script leaves.

## Licences

- Game data: Freedoom, BSD-3-Clause with a few GPL parts. Footage names the project and shows its copyright notice.
- Engine: GPL. It is installed from Debian, not copied into this repository.
- Music needs a sound font, whose licence would be on air too. The proof runs without sound. AP-18 may only use a sound
  font whose licence is checked first.
- The word "Doom" belongs to another company. Titles say "Freedoom"; the engine's name appears only where it is meant.
- The leaderboard's own content is CC-BY-NC. We take the time, the rules in our own words and links; no video, no
  picture, no text. Its terms page refuses automated reading, so nothing here reads that site by script. AP-20 has to
  settle how the bar is looked up before it automates that.

## Data this touches

- Personal data: none. The holder of the record is not named; the link leads to the public page.
- Credentials: none. Accounts: none. Money: none.
- From outside: the container image and packages from Debian, checked by Debian's signatures. The container runs the
  game without network, without the maintainer's home directory and as an ordinary user.
- Written: demo files, times and text logs inside the repository, without host names or paths of this computer.
- Removed afterwards: the container. The image stays on this computer until AP-18 replaces it.
- On failure: the engine's message goes to the same log, which the scan checks before it is committed.

## Decisions and open points

- Whether a video counts as a copy that needs the licence notice is unclear, so the notice is always shown.
