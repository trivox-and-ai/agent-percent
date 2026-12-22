---
ticket: AP-60
stage: close
role: coordinator
result: done
commit: de374a409f7aef2d8f80ad3772e843f19a1c1a21
model: opus
tokens_out:
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Closed after one round of checks on de20963, where CI run 51078586543 succeeded: compliance `clear` (11), review `merge`
(12) and test `pass` (13). The reviewer held the heavy slot and ran the build's browser run itself, so no item rests on a
run only the builder made. All eight Definition-of-Done items are ticked.

Two detours before the checks, both in the retro: the first build start stopped on the plan's own revisit line, because
AP-25 had merged with a different data shape, and the decider amended the plan (08, 09). Then CI failed on two tests of
AP-63's `test_board_lag.py` that patch the Lab script by exact text; the fix changed only those tests, and `board-lag`
itself reads the new table (10, "After CI").

A correction to `10-build.md`, "After CI": it says `main` brought `test_board_lag.py` in after the build. That is wrong.
The coordinator merged `main` into the branch (e116353) before the second build start, so the test was on the branch
during the build, and the build did not run it. Retro proposal 1 is about exactly that.

## Retro

| # | Kind | Outcome |
|---|---|---|
| 1 | fix | on a process branch after this merge, with its own checks |
| 2 | fix | on a process branch after this merge, with its own checks |
| 3 | maintainer | request filed (`admin/requests/2026-12-22-private-check-png-chunks.md`), not applied |
| 4 | fix | on a process branch after this merge, with its own checks |

## For the pm

The reviewer noted that at 390 px the Title column wraps to one word per line, so long titles make very tall rows. It
meets the item but reads poorly.

## After the merge

The deploy restarts the page. On the live page a ticket is marked in work, with its agent, only once AP-47 installs the
exporter on the server.
