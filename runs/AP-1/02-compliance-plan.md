---
ticket: AP-1
stage: compliance-plan
role: compliance
result: clear
commit: 153e9850de8f0f4e016b00d8810eaa39785fb2dc
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 18631
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Clear. The plan touches no personal data, no credentials and no money. Game data and engine are free licences, and the one non-free source (the leaderboard) is used only for a time, rules in our own words, and a link.
Three notes for the build and the second look.

## What was done

Read the ticket and `01-plan.md` and answered the four questions.

1. Touches: Debian packages (engine, game data, virtual screen), a container image, demo files, timing logs, an ADR with popularity figures and links, and the standing bar (time, rules, versions, link) from a public leaderboard.
2. Ends up: demo files, logs and the ADR in the repository (public); the image on the development computer only; nothing is sent to another company beyond package downloads from Debian. No website or stream use in this ticket.
3. Less: already minimal. No account, no network at run time, no sound (so no sound-font licence on air), no holder name, no leaderboard text, picture or video.
4. Failure: engine messages go to the same log, which the private-data scan checks before commit. This is acceptable provided the build also scans the evidence files themselves (see notes).

Licences: Freedoom data is BSD-3-Clause (with some GPL parts), and the engine is GPL and installed rather than copied. The leaderboard content is CC-BY-NC, and taking a number, a link and our own wording is acceptable. The plan does not automate reading a site whose terms refuse it. The trademark point is handled by titles saying "Freedoom". No money is spent.

## Evidence

- Plan states "Personal data: none. Credentials: none. Accounts: none. Money: none."
- Plan states the container runs without network, without the maintainer's home directory and as an ordinary user.

## Decisions and open points

Notes, not blocks:

- The build should confirm that the chosen engine package really is in Debian, with its licence read from the package. If it is not, building from source or fetching a binary changes the licence and provenance question, and that must come back to compliance.
- Evidence files must carry no host name, user name, absolute path or container ID of this computer. Run `tools/check_private.py` on `runs/AP-1/evidence/` before committing, and look at the demo file header for embedded names.
- The ADR must record the licence text link for Freedoom and the notice that footage must show. Obligations that remain (naming the project, copyright notice) should be written as something a script can add, as the ticket asks.
- A video with sound (AP-18) needs the sound-font licence check first, as the plan says.

## Workflow observations

None.
