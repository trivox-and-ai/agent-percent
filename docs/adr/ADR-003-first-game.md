---
title: "ADR-003: the first game is Freedoom, level E1M2"
status: accepted
owner: the maintainer
last_updated: 2026-12-14
---

# ADR-003: the first game is Freedoom, level E1M2

## Context

The first game must be popular, free of legal obligations as far as possible
([decision](../decisions/2026-12-14-free-games-only.md)), playable by a script, fun to watch, and have a published
speedrun video to beat ([decision](../decisions/2026-12-14-when-a-video-is-published.md)).

## Options

Ranked by popularity: installs from Flathub (its public statistics) and stars on GitHub, read on 2026-12-14. Freedoom
is counted with one of the engines that play it.

| Game | Popularity | Licence of art and music | Played by a script | Length of a run | To watch |
|---|---|---|---|---|---|
| [SuperTuxKart](https://github.com/supertuxkart/stk-code) | 352,757 installs, 5.5k stars | mostly CC-BY-SA, a long list of authors, some entries uncertain | no input file found; needs 3D graphics | 82 s and more for a track | very good |
| [SuperTux](https://github.com/SuperTux/supertux) | 184,410 installs, 3.2k stars | mostly CC-BY-SA; art not listed file by file | input recording is documented, not found in the present source | 24 to 50 s for a level, 12 min in full | very good |
| [Freedoom](https://github.com/freedoom/freedoom) | 84,780 installs in two parts, 1.4k stars | BSD-3-Clause, two colour tables GPL | yes, proven below | 8 to 55 s for a level, 33 min for an episode | good, fast, failure is plain |
| [Dungeon Crawl Stone Soup](https://github.com/crawl/crawl) | 57,515 installs, 3.1k stars | CC0 tiles, older ones unclear | yes, has its own script language | 17 min and more | slow, turn by turn |
| [Neverball](https://github.com/Neverball/neverball) | 459 stars | GPL-2 or later, [with listed exceptions](https://github.com/Neverball/neverball/blob/master/LICENSE.md) | not checked | 3 min and more | good |

- SuperTuxKart and SuperTux are more popular, but CC-BY-SA asks for every author's name and may bind the video itself
  to the same licence. That is the kind of obligation to avoid.
- Dungeon Crawl's leaderboards forbid scripts and automatic play, and it is slow to watch.
- Neverball is by far the least popular, and whether a script can play it was not checked.

## Decision

**Freedoom: Phase 1**, played by the engine **dsda-doom**. Approved by the maintainer on 2026-12-14
([session](../../admin/sessions/2026-12-14-bootstrap.md)). It is the most
popular candidate that asks for nothing but a notice.

**Category:** one level, **E1M2, as fast as possible on the lowest difficulty** ("Please Don't Kill Me", skill 1). Any
way through the level is allowed. On the leaderboard it is called PdKM-Speed. E1M1 is the practice level.

**Timing:** the time that the engine counts for the level, in steps of 1/35 s. It starts with the first step of the
level and stops when the exit is used. The engine writes it to `levelstat.txt`; nobody stops a clock by hand. For one
level this is also the time that the engine shows at its end.

**The bar to reach**, as published on 2026-12-14:

| Level | Time | Run and video |
|---|---|---|
| E1M2 | **55.49 s** | [run](https://www.speedrun.com/freedoom_phase_1/runs/ylpjl2nm), [video](https://youtu.be/jBCspawutek), 2025-03-17 |
| E1M1 (practice) | 7.83 s | [run](https://www.speedrun.com/freedoom_phase_1/runs/y4n152qm), [video](https://youtu.be/KJSRoMx9PBM), 2025-05-08 |

Our versions are Freedoom 0.13.0 and dsda-doom 0.29.0, from Debian 13. The pages of the two runs do not say in text
which versions they used; AP-18 compares the level with the video before it claims anything.

**What we owe**

- *In every video and on the stream's page:* "Freedoom, copyright 2001-2024 Contributors to the Freedoom project", with
  a link to [its licence](https://github.com/freedoom/freedoom/blob/master/COPYING.adoc). Whether a video needs it is not
  certain; it costs one line of text, which a script adds.
- *Engine:* GPL-2 or later. We use Debian's package and do not distribute it.
- *Names:* titles say "Freedoom", never "Doom", which is a trademark of another company.
- *Music:* the notes are part of Freedoom, but the sound font that plays them has a licence of its own. There is no
  sound until one is checked.

## Proof

`services/runner/proof/prove` builds a container, where a script plays E1M1 by itself. It finished in 12.37 s, and 20
replays of the same inputs gave the same time: `runs/AP-1/evidence/proof.txt`.

## Consequences

- An attempt is a small file of inputs and replays exactly, so a record can be proven and filmed again later.
- One attempt takes far less than a second without a picture. A search can try thousands of routes, with no model in
  the loop.
- A script plans over many tries, as a person at the keyboard cannot. Our runs are compared with the leaderboard but are
  not entered there, and every video says that a script played.
- Few people speedrun Freedoom, so the bar may fall quickly; then the next game follows (AP-20).
- We look again if the bar turns out to be from a different version of the level, or when the licence is doubted.
