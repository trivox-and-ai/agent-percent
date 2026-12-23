---
ticket: AP-72
stage: compliance
role: compliance
result: clear
commit: b9c44eff58b356608c1df48543c20d59b77826c6
model: sonnet
tokens_out: total 65006
started: 2026-12-23
ended: 2026-12-23
---

## Summary

Clear. The change is documents only: no personal data beyond the maintainer's own short answers, no credential, nothing
licensed added, no money spent. Notes for AP-86's plan below; none blocks this change.

## What was done

Read AP-72's ticket, its first look (`02-compliance-plan.md`, which covers the check's plan, not this admin change),
`13-build.md`, the whole of `git diff base...HEAD`, the commit messages and addresses, and the pull request's title and
body.

The four questions, for this change:

1. Touches: rules, decisions, admin records, the board and run records. No code, no new data source.
2. Ends up: the repository and pull request 86, both public. The new public content is the maintainer's quoted answers
   and idea (work directions, nothing personal) and facts about worker PCs that the repository already carried.
3. Less: nothing to cut here. For the designs the tickets describe, see the notes.
4. Failure: nothing runs, so there is no crash or half-finished run to leak.

Gates and legal: both loosenings match an answered request or the maintainer's words, each with a session record and a
dated decision (`RULES.md` section 4). The push sentence in finish step 1 is the one the request proposed, plus the P1
condition. The legal question on visitor counting was filed as a request and answered by the maintainer; no agent
settled it. AP-86 forbids outside scripts and services, so no third-party terms arise. Money: none.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: exit 0. It warns that the private list is absent in this clone,
  so names and streets were checked by reading only.
- Commit authors and committers: the project account's no-reply address; co-author lines name a model.
- A search of the added lines for home or temporary paths and for mail addresses: nothing.
- CI, pull request 86, head equal to the commit above, at the time of this look: `private` pass; `board`, `deploy`,
  `show`, `worker-pool` pending. No conclusion was named in the prompt.

## Decisions and open points

Notes, for the plans of AP-86 and AP-88 (each gets its own compliance look):

1. AP-86: the identifier should stay only for the current day. "No identifier once the day is folded" can be read as
   the 31-day folding of hours into days. The plan should keep identifiers in memory only, or remove them from disk when
   the UTC day closes, also after a crash or restart.
2. AP-88 shows "different people" for a week and a month. That must not lengthen how long identifiers are kept: show
   daily figures, or say that a longer figure is a sum of daily ones.
3. AP-86: the identifier in the visitor's browser has no lifetime. The plan should give it an end date and name it on
   the fields page.
4. AP-86: the footer and fields page should claim only what this server keeps; the forwarding service in front of it
   is another company that sees addresses.
5. The quotation in `docs/decisions/2026-12-23-worker-jobs-heavy-slot-per-case.md` corrects a typo that the request and
   session record keep. Wording only.

## Workflow observations

The clone has no git remote, so `gh pr checks` needed the repository named.
