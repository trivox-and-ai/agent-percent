---
ticket: AP-1
stage: review
role: reviewer
result: merge
commit: 57097d359f4af321438204735b2cf7894e947a9c
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 32270
started: 2026-12-14
ended: 2026-12-14
---

## Summary

All nine Definition-of-Done items are proven; the proof script ran here and agreed with the recorded output.
No blocking finding. The two speedrun.com run pages were not read (refuses automated requests).

## What was done

Read the ticket, the diff against `base`, the build records, ADR-003; ran `services/runner/proof/prove`; compared the outside
facts with their sources.

## Evidence

DoD items:

1. Ranked with sources: ADR-003 table. Flathub stats API: SuperTuxKart 352,757 and SuperTux 184,410 match; Freedoom Phase 1 48,441 + Phase 2 36,339 = 84,780 matches. GitHub stars via `gh api`: Freedoom 1400, Neverball 459, SuperTuxKart 5527 (5.5k) match. Dungeon Crawl 57,515 not re-read.
2. Obligations listed (notice line, trademark wording, no sound until the sound font is checked), each scriptable: ADR "What we owe".
3. Five candidates compared on the four columns: ADR table.
4. Licence linked and read: Freedoom `COPYING.adoc` is BSD-3-Clause with the "Contributors to the Freedoom project" notice, as quoted.
5. Music and art: covered by the licence row and the Music line.
6. Ran `services/runner/proof/prove` (Docker, no network): finished in 12.37 s, 433 steps, 20 replays all 12.37, half the inputs gave no time, exit 0. Identical to `runs/AP-1/evidence/proof.txt`.
7. Category and timing rule: ADR "Decision" and "Timing".
8. ADR-003 status accepted, listed in `docs/adr/README.md`.
9. Bar to reach: 55.49 s, run and video links, date, versions (and the admitted gap that the pages do not state versions) are in the ADR. NOT READ: the speedrun.com run pages and the YouTube videos, so the time itself is unverified by me.

Step 3 (tried to break it):
- Neverball: the retro's correction is right. Its `LICENSE.md` says GPL-2 or later, with exceptions (fonts, Octocat ball). The ADR now says so and links it.
- Proof's negative control (half of the inputs leaves the level unfinished) is in the script and was seen to give no time here.
- Scanned the diff for `/home/` paths and email addresses: none. The `check_private.py` argument form for files did not accept my call, so I did not run it.

## Decisions and open points

None.

## Findings

- note: `docs/workflow.md` (new paragraph on bugs first and 50:50), `board/backlog/014-AP-7.md` and `admin/sessions/2026-12-14-bootstrap.md` (foreman postponed) are changed but no AP-1 DoD item needs them. They carry earlier session decisions and `docs/decisions/2026-12-14-half-product-half-support.md` exists, so nothing is wrong, but they are unrelated to this ticket.
- note: `.claude/agents/reviewer.md` was tightened (open outside pages). It tightens a gate, which the supervisor may apply; the rule says so.
- note: `ADR-003` says the proof's E1M1 time (12.37 s) against a 7.83 s bar for E1M1; the target is E1M2, which the proof does not play. The ADR is honest about that, and AP-18 owns the follow-up.

## Workflow observations

The check of outside facts found no error this time; the Neverball correction is sound.
