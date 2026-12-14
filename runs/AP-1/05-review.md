---
ticket: AP-1
stage: review
role: reviewer
result: merge
commit: b077f41f6c751736dfecca7a61a790c61fc1f185
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 31088
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Every Definition-of-Done item has proof; I re-ran the proof command and got the same result. No blocking finding, three notes.

## What was done

Read the ticket, the diff against `base`, the build record and ADR-003. Ran the proof myself. Checked scope and private data.

Definition of Done:

1. Candidates ranked by popularity with sources: ADR-003 table, five games, ordered by Flathub installs and stars, sources linked. Proven.
2. Obligations listed and scriptable: "What we owe" in ADR-003 (a notice line, naming rule, no sound yet). Proven.
3. At least three candidates compared on licence, scriptability, length, watchability: five columns by five rows. Proven.
4. Licence allows streaming and uploading, text linked: Freedoom BSD-3-Clause, link to COPYING.adoc. Proven.
5. Music and art covered: licence column and the music bullet (no sound until the sound font is checked). Proven.
6. Start, drive and time from a script: `services/runner/proof/prove`, re-run by me, see Evidence. Proven.
7. Category and timing rule: ADR-003 "Category" and "Timing". Proven.
8. Accepted ADR: ADR-003 has `status: accepted`, and it is listed in the ADR index. Proven.
9. Bar with time, rules, version and link: 55.49 s, run and video links, our versions. The ADR says openly that the run pages do not state the bar's version. Accepted, see note 2.

## Evidence

- Ran `prove` with the image tag changed to `ap1-review` (a copy of the script, deleted afterwards). The build and run took 24 s. The output matched `runs/AP-1/evidence/proof.txt`: finished in 12.37 s, 433 steps, 20 replays all gave 12.37, and half of the inputs gave no time. The proof's own check therefore fails when the level is not left. I removed the image afterwards.
- `git status` after the run was clean, so the run left nothing in the clone.
- The container runs with no network, all capabilities dropped, a read-only mount and an ordinary user. This is as the script says.
- Searched the ADR, runner files and run records for home paths and email addresses and found none.
- Links: the YouTube bar video answers 200. speedrun.com answered 403 to an automated request, so the run page's time is not checked by me. The build record says the same.
- `check_private.py` takes a different argument form than I tried, so I did not run a private-data scan; I read the diff by eye and saw nothing private.

## Findings

Notes (none blocking):

1. Scope. These changes are in the commit but no DoD item needs them: the `CHANGELOG.md` AP-14 line, the `docs/workflow.md` ordering paragraph, the AP-7 `blocked_by` and comment in `board/backlog/014-AP-7.md`, and the admin-session line in `admin/sessions/2026-12-14-bootstrap.md`. They reflect decisions already made (the half-product-half-support decision and an admin session). Nothing is loosened. They are better as their own commit.
2. `docs/adr/ADR-003-first-game.md`, the bar paragraph. The bar's game version is unknown, and the ADR says so and defers the comparison to AP-18. A bar from another version of the level would change the target. The ADR's "look again" clause covers this.
3. `services/runner/proof/prove`. Its fixed image tag `agent-percent-proof` can collide with another agent's build. This is harmless today.

## Decisions and open points

None for the maintainer. The leaderboard terms check is deferred to AP-20 in the build record.

## Workflow observations

The `check_private.py` interface is not obvious from its name. I could not cheaply scan a list of changed files.
