---
ticket: AP-1
stage: test
role: tester
result: pass
commit: b077f41f6c751736dfecca7a61a790c61fc1f185
model: sonnet
tokens_in:
tokens_out: total 29143
started: 2026-12-14
ended: 2026-12-14
---

## Summary

The proof script plays E1M1 in a container, finishes in 12.37 s, repeats exactly, and fails loudly when broken. The ADR
covers every Definition-of-Done item. Outside facts (popularity figures, speedrun links) were not checked: no outside calls.

## What was done

Read the ticket and the diff, wrote the cases, ran the proof as the builder ships it, then ran altered copies of
`proof.py` in the same container settings (no network, read-only folder, no capabilities, ordinary user).

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | `services/runner/proof/prove` as shipped | level left, time printed, 20 replays equal, half input gives no time, exit 0 | 12.37 s, 433 steps, 20 replays `[12.37]`, half gives no time, exit 0 (run took 24 s) |
| 2 | Same command run a second time (image already built) | same time | same 12.37 s |
| 3 | Last step of the route (the exit switch) removed | not finished, nonzero exit | "the level was not left after 464 steps" |
| 4 | Step limit cut to 50 | not finished | "the level was not left after 85 steps" |
| 5 | Wad file name wrong (missing file) | clear failure | RuntimeError "the engine stopped with code 255" |
| 6 | Same route on map 2 (E1M2) | not a pass of the category; shows what is proven | level not left after 1435 steps: the proof drives E1M1 only |
| 7 | Container restrictions: user, network, writable root | not root, no network, no write | uid 1000, name lookup fails, `touch /x` permission denied |
| 8 | DoD: candidates ranked with sources (5, with install counts and stars) | present | by reading: table in ADR-003, figures cited to Flathub and GitHub; figures not re-checked |
| 9 | DoD: obligations listed, scriptable | present | by reading: notice line, engine GPL, no "Doom" in titles, no sound until a font is checked |
| 10 | DoD: three or more compared on licence, scriptability, length, watchability | present | by reading: five columns-compared rows |
| 11 | DoD: licence allows footage, text linked; music and art covered | present | by reading: link to COPYING.adoc, music addressed (no sound until checked); link not opened |
| 12 | DoD: started, driven, timed by script, recorded command and output | present | cases 1-2 reproduce `runs/AP-1/evidence/proof.txt` |
| 13 | DoD: category and timing rule written | present | by reading: E1M2, lowest skill, engine's level time, start and stop stated |
| 14 | DoD: ADR accepted | status accepted | `status: accepted`, listed in `docs/adr/README.md` |
| 15 | DoD: bar with time, link, version | present | by reading: 55.49 s, run and video links, versions; links not opened (no outside calls) |
| 16 | Board validation | valid | "board is valid: 20 tickets" |
| 17 | Absolute paths in the new files | none | none found |

Cases run: 17 (7 by command, 10 by reading or listing). Failed: 0.

## Decisions and open points

- Note: the script drives E1M1, the practice level; the chosen category is E1M2, which no script has driven yet. The ADR
  defers this to AP-18. The ticket only asks that the game can be driven and timed, so this is not a failure.
- Note: the ADR says the pages of the speedrun runs do not state the game version; this is stated openly.
- Not run: verification of popularity figures and links, which needs an outside service.
- `prove` builds an image tagged `agent-percent-proof`, which was already present; it was not removed.

## Workflow observations

The proof takes about 25 s and needs Docker; CI cannot run it unless Docker is on the runner.
