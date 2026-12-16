---
ticket: AP-22
stage: compliance-plan
role: compliance
result: clear
commit: 0654ee520b6948f22538a8aaae4b37aad585ebd0
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 30796
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear, with build conditions. Ruling asked by the plan: replacing the per-frame window check by a guard on the engine's
inputs is **not a loosening** under RULES section 4. Nothing new leaves the machine, no money, no new licence.

## What was done

Read the ticket, `03-compliance-plan.md` (first look), `05-plan.md` and `06-pm.md`; checked the lab Dockerfile for what
the image installs. The four questions, for the second plan:

1. **Touches.** Frames the engine draws from the two pinned files (Freedoom IWAD, the engine's own WAD); a capture config
   whose commands a shell runs; viewer presence (one word, unchanged); stored films.
2. **Ends up.** `results/films/` (Git-ignored), kept across restarts, at most two folders, about 230 MB; the picture on
   the page and stream as before. The engine's log lives in the render's temporary folder and is deleted. Nothing is sent
   to another company; the container has no network.
3. **Less.** Fewer processes than the first build (no X server, no grabber, nothing running for nobody). Storage is
   bounded and content-named, so a render is never repeated. No sound is rendered. Adequate.
4. **Failure.** Any failed check deletes the output and writes a `stopped` event; a film is marked `complete` last; a new
   best stops a running render and its output is deleted.

## Ruling: is the guard a loosening (RULES section 4)? No.

Reasons:

- The window check guarded one channel: another program's window reaching the picture of a screen. With `-viddump` and the
  dummy video driver there is no screen, so that channel does not exist. A guard for an absent channel is not weakened
  by removal.
- The channel that remains, "something other than the game given to the engine", is guarded by more than before: the
  command line is built in code from a fixed list with no loading option, three files are pinned by SHA-256, `DISPLAY`
  and an X server are refused, the engine's log must list exactly the two pinned files, the exit code and frame count and
  size are checked, and only then is a film stored or shown. The old check did not look at a foreign WAD at all.
- It fails closed (refuse, delete, record the reason), as the old one did, and is to be seen to fail first.
- What stays unguarded (text the engine draws itself from the pinned files; a bug in the engine; a changed binary) was
  equally unguarded under the window check. A risk that was there before and is not made worse is a note.

A reading of the same change as a loosening would need the guard to cover less published surface than before. It covers
the same surface (frames shown on the page and stream) with a stronger check on inputs.

On DoD item 2 as reworded by the pm: I agree it is not a loosening in the section 4 sense. It is a ticket's scope text,
rewritten by the pm, and it is stricter at rest and stricter on the two-second start; a bounded render per new best only
happens while the agent searches. The decider rules on it as the plan asks.

## Conditions for the build (the second look will check each)

1. **The test hook must not be able to weaken the guard.** The hook that adds `freedoom2.wad` may only add an input, so
   the guard must still refuse; it must not skip, loosen or override any check, and it must not be reachable from the
   running service (no environment switch the service reads, no default). A unit check shows that the production
   entry point ignores it.
2. **Pinned values.** The three SHA-256 values in `film.py` are set from the image the Dockerfile builds, and the capture
   config is read-only in the render's folder. The record names them as pinned, and a check shows a changed byte is
   refused.
3. **No leftovers on a crash.** Unfinished render folders and the engine's log are deleted at `show start` as well as at
   failure, so a killed render does not leave about 110 MB behind or a log in the published tree. The `stopped` reason
   holds a short code, never a path, a command line or log text.
4. **Evidence stays numbers and commands.** As in the first look: no process arguments, environment or connection lists in
   the build record or `measure` output; the page server's `handle_error` condition from `03-compliance-plan.md` still
   applies and is checked in the second look.
5. **`nice 10` and the one-render, one-start-in-five-minutes bounds** are constants with checks that fail without them, as
   the plan says. The disk bound (two folders) is enforced, not only stated.

## Evidence

- Dockerfile line 4 to 5 installs `dsda-doom`, `freedoom`, `xvfb`, `x11-utils`, `ffmpeg` from Debian at pinned versions;
  the plan removes the two X packages, so the image shrinks. The licence position of ADR-003 is unchanged; the JPEG
  encoder is Debian's ffmpeg, already present.
- Plan, "The guard that replaces the window check": the checks listed above and how each is seen to fail (unit checks
  that error on present code, and one run with the real engine).

## Decisions and open points

- **Result: clear.**
- Note for the decider and reviewer, not a block: DoD item 2 (as the pm reworded it) asks for two seconds on the
  first-ever case too, while the plan only measures and reports that case, and the engine's start alone is 2.1 to
  3.6 s. This is a scope conflict, not a privacy one; the plan has to say how it meets it, or the pm's own fallback
  applies (an admin request, not a reading down).
- Note: no alarm exists for free disk space; a technical-debt ticket was requested by the maintainer. Two folders at 230 MB
  is small against 6.2 GB free.

## Workflow observations

None.
