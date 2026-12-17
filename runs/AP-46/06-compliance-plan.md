---
ticket: AP-46
stage: compliance-plan
role: compliance
result: clear
commit: 53418d62aa7d91d1b9f2f7f5d254bbb6af257a82
model: sonnet
tokens_out: total 35462
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear, with four conditions for the build. The plan touches only the show's own checkout, unit, lab image, the deploy's
and monitor's state and a private evidence folder. Nothing new goes to another company, nothing is spent, and no new
licence is added. The plan scans every output by counts before it is read or committed.

## What was done

Read the plan (`runs/AP-46/04-plan.md`) and the ticket's place in `board/backlog/003-AP-46.md`. Answered the four
questions for personal data, credentials and outside data. No diff exists yet.

## Evidence

1. **What it touches.**
   - The host name, the home path and the public name, all in command output. They are handled only by the three-count
     scan, and never shown.
   - The git credential config that the show's checkout inherits (a `gh` helper at global scope). The plan reads scope
     names and counts only. It does not read any value.
   - `~/deploy.env` (mode 600) and `~/show.env`. The plan never prints them. `deploy install` prints only "3 of 3
     values".
   - The show's logs (`show-log`), which may hold game or viewer-derived text.
   - Public data: the live page, `/version` and `/deploys`.
2. **Where each ends up.**
   - Evidence files go to `~/.local/state/agent-percent-AP-46/` (mode 700). Only `poll.log`, `f1-monitor.txt` and the
     first deploy record, after the scan, go to `runs/AP-46/`.
   - `show-log` output stays in the private folder and is not committed. No stream exists yet, so reading it is off air.
   - The optional push of the monitor is off unless a topic exists, and none is set.
   - Nothing goes to a new outside party.
3. **Less or shorter.**
   - The poll stores only a time, a code and a kind word (about 1 MB a day at most).
   - The credential check prints scope counts, not values.
   - `show-log` is read only after the counts are 0 or explained.
   - The snapshot of `results/` is removed after each deploy.
   - Nothing needs a longer life than the evidence folder. Condition 4 below covers its end.
4. **Failure.**
   - A failed deploy leaves the "update failed" stand-in, which names no cause. The cause is read from `show-log` into
     a file and scanned.
   - A failed start or a rollback writes to `*.out` files in the private folder.
   - The poll stops by pid.
   - A crash of the builder leaves private files in a mode 700 folder, not in the repository.

## Decisions and open points

Conditions (the build may go on only with these):

1. **Scan more than the plan names.** The plan scans `step1.out`, `step2.out`, `deploys.jsonl`, `show-log.txt` and
   `poll.log`. Add the same scan, with 0 0 0 required, for `first-deploy-probe.log`, `rollback*.out`, `poll-codes.log`,
   `f1-monitor.txt`, and any other file before it is committed or read to the screen. Every file committed to
   `runs/AP-46/` must have been scanned.
2. **Decision 2 (F7's credential clause).** Moving the literal clause to AP-23 is acceptable, because the risk (a global
   helper in a shared Unix user) existed before and the deploy's own git ignores it (`GIT_CONFIG_GLOBAL=/dev/null`). The
   decider must record this as a move with a named owner ticket. It must not drop the clause. The `--local` check and
   the code fact stay in AP-46. If the decider reads it as a loosening, it is a request to the maintainer
   (`RULES.md` section 4), not a decision of the decider alone. The same goes for decision 1(b). Option 1(a) needs no
   request.
3. **`show-log` hits.** A hit of any kind in step 4 is not excused by the builder's word alone. Explain only hashes
   (counted as token-like) in the record by the line number, never by the value. Before any hit is published as a Bug
   body, describe it by kind and place.
4. **The evidence folder is not kept for ever.** Name in the build record when `~/.local/state/agent-percent-AP-46/` is
   deleted (after the tester has finished, and before the ticket closes), so that the private `show-log.txt` and the
   `*.out` files do not stay on disk.

Notes (not blocks):

- Step 0.7 prints the agent's command line to the screen with the home path replaced. The line may hold options only.
  Write it to a file and scan it, or print only the `--ideas` option.
- The plan itself is public and names "another project" on the shared server. This is generic and fine.
- Money: none. Accounts: none. The maintainer's restart request costs nothing. Licences and platform terms: nothing is
  added by AP-46.
- The disk hold for lab-changing merges is for the `pm` and is not a compliance question.

## Workflow observations

The plan's own scan, tested against a copy with planted values, is a good model for other tickets.
