---
ticket: AP-22
stage: compliance-plan
role: compliance
result: clear
commit: ab08eaa6715ab6932f355fd2aac318a17ad7f301
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 24055
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. Plan v3 changes only the cold start: `show start` holds the page back until a complete film is stored. It adds
nothing that leaves the machine, no money, no licence. The conditions of `07-compliance-plan.md` stay in force.

## What was done

Read `09-plan.md` against `07-compliance-plan.md`. The four questions for the change:

1. **Touches.** Two small files under `results/films/`: `started` (one time) and `film.json` (pins and the facts the
   page already gets). No viewer data, no credential.
2. **Ends up.** Only in `services/runner/results/films/`, which `.gitignore` covers (checked with `git check-ignore`
   on `started`). Nothing sent out; the lab has no network.
3. **Less.** Holding the page back means no visitor reaches a page without a film. No seed film is added to the image
   (option C refused: 94 MB on a disk that is 84 % full). Adequate.
4. **Failure.** At the 840 s deadline, or on a `stopped` event, `show start` runs `stop`, deletes unfinished render
   folders and logs, prints a short code and exits 1. The deadline is under `TimeoutStartSec=900`, so systemd cannot
   cut it half-way and leave debris. A visitor in the wait sees the funnel's own error, as today during restarts.

Pins in `film.json` are hashes and a version, which are public. The measurements ran in a throwaway container with no
network and it was removed; nothing was published beyond numbers.

## Evidence

- `git check-ignore -v services/runner/results/films/started` matches `.gitignore` line 35.
- Plan, "What `show start` does now" steps 1 to 6, and "Bounds of the wait".

## Decisions and open points

- Result: clear.
- Conditions 1 to 5 of `07-compliance-plan.md` carry forward. The second look also checks that `started` and
  `film.json` hold only a time, hashes, a version and the story facts, and that the failure message holds a short code
  only.
- Note, not a block: a visitor in the first-ever wait gets the funnel's error. The page is not announced before AP-21.
- Note: item 1 margin (about 20 % against 25 %) is a scope risk for the decider, not a privacy one.

## Workflow observations

None.
