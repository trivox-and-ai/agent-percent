---
ticket: AP-22
stage: compliance
role: compliance
result: clear
commit: 2aa27c50d0fddf8ff1759b44162995ad56efe25c
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 27403
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. Nothing private or unlicensed gets out; the change uses less than before (no X server, no grabber, nothing
filming for nobody). The conditions of `07-compliance-plan.md` and `10-compliance-plan.md` are met, with one note.

## What was done

Read the ticket, the first looks and `git diff base...HEAD` (code, records, board). Ran
`python3 tools/check_private.py commits base..HEAD`: it found nothing but warns that the private list is missing on
this machine, so names and the like were not checked by pattern; I read the records and diff for them by eye.

New places where data is written: `results/films/` (films, `started`, `film.json`), `results/watched` (one word),
`results/page.log`. All are under `services/runner/results*/`, which `.gitignore` line 35 covers (checked with
`git check-ignore`). Sent anywhere: nothing; the lab has no network; the page server listens on loopback.

Conditions:
1. Test hook cannot weaken the guard: the added `freedoom2.wad` is only an input that the guard refuses (tests at
   the `refused(...)` cases); no environment switch in `film.py` reads it.
2. Pins: three SHA-256 values for the Freedoom IWAD, the engine WAD and the capture config are in `film.py` (public
   files); a changed input is refused.
3. Leftovers: `show stop` and start delete unfinished render folders and their log; failure codes are short.
4. Evidence: the build record and `measure` print numbers only. The page server's `handle_error` prints only the
   exception kind, not the viewer's address. `Presence` keeps one word in a file, nothing about who watches.

Licence and money: the image drops Xvfb and x11-utils and keeps ffmpeg (Debian package, pinned, already there);
no new package, asset or service, no spend. Footage is Freedoom as before.

## Evidence

- `git check-ignore -v` matches `.gitignore:35` for `started`, `watched` and `page.log`.
- Records and diff searched for home paths, addresses, e-mails and long tokens: only public WAD hashes and the loopback
  address.

## Decisions and open points

- Result: clear.
- Note: no test exercises `Server.handle_error` (the code is correct on reading). Not a block.
- Note: the private list is missing on this machine, so `check_private` could not check names.

## Workflow observations

None.
