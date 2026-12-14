---
ticket: AP-1
stage: compliance
role: compliance
result: clear
commit: 57097d359f4af321438204735b2cf7894e947a9c
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 29171
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Clear. Nothing private is added, the game and engine come from Debian packages under free licences, and no money is spent.
One note: the leaderboard's terms were never read, and the build looked at its public interface once by hand.

## What was done

Read the ticket, the first look (`02-compliance-plan.md`) and `git diff base...HEAD`, records and evidence included.

- `python3 tools/check_private.py commits base..HEAD`: exit 0, with a warning that the private list is missing, so names and streets are not checked. A grep of the diff for home paths, addresses, e-mail, host names and secrets found nothing.
- Author of the commits is the project's public account with a no-reply address.
- `evidence/proof.txt` has relative paths only: no host, user, container ID or absolute path.
- `proof.py`: no network and no secret; the engine runs in a temporary folder. `prove` runs the container with no network, all capabilities dropped, no-new-privileges, 1 GB memory, a read-only mount of the proof folder, and an ordinary user. No secret in any argument.
- Where data goes: files in the repository (public) and an image on the development computer. Nothing is sent to a company other than Debian package downloads. Nothing reaches the website or the stream.
- Licences: engine GPL-2+ and game data BSD-3-Clause (two colour tables GPL-2+), read from the packages' copyright files and installed, not copied. Titles say "Freedoom". No sound, so no sound-font question. ADR-003 lists what is owed (notice, link to the licence text, naming).
- ADR-003 names no person: the run links carry no holder name.
- First look's notes: package licence confirmed in `03-build.md`; evidence scanned and clean; the ADR carries the notice and licence link; sound waits for AP-18.

## Evidence

- `runs/AP-1/evidence/proof.txt`, `services/runner/proof/{proof.py,Dockerfile,prove}`, `docs/adr/ADR-003-first-game.md`.

## Decisions and open points

Notes, not blocks:

- `03-build.md` says the leaderboard's terms page refused an automated request and was not read, yet its public interface was used for the comparison. This was a single look by the builder, nothing automated is shipped, and ADR-003 only links pages. AP-20 now has a Definition of Done item that terms are read first and that a doubt becomes an `admin/requests/` request. Until then no script reads that site. The ADR does not itself say the terms are unsettled; adding a line would help.
- The private list is empty here, so names and streets were not checked by the tool; the manual look found none.
- The tracker still says the CI job for private data is required only once AP-14 is merged; not part of this ticket.

## Workflow observations

The check tool warns that the private list is missing in this clone; the compliance agent cannot confirm name checks.
