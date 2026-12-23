---
ticket: AP-72
stage: compliance
role: compliance
result: block
commit: 8c3f4a47ed365d356d8facaa6589114ec642504f
model: sonnet
tokens_out: total 50482
started: 2026-12-23
ended: 2026-12-23
---

## Summary

Block, on one line. AP-86's fourth Definition-of-Done item still allows a remembered "no" in the browser of a visitor who
did not agree; the maintainer's decision and AP-86's own rewritten Problem allow nothing. Nothing private gets out.

## What was done

Read AP-72's ticket, the first look (`02-compliance-plan.md`, which covers the check's plan, not this admin change),
`14-compliance.md`, `15-test.md`, `13-build.md` with its round 2 note, the change since the commit of the first round in
full, `git diff base...HEAD` again for the new records, AP-86 and the consent decision in full, the commit messages and
addresses, and the pull request's title and body.

The four questions, for this change:

1. Touches: rules, decisions, admin records, the board and run records. No code, no new data source.
2. Ends up: the repository and pull request 86, both public. Round 2 adds wording and two run records; neither holds a
   personal fact or a secret.
3. Less: see "Must change". The design can do without the stored word, and the decision says it must.
4. Failure: nothing runs, so there is no crash or half-finished run to leak.

Licences, platform terms and money: nothing added, nothing spent. The legal answer on visitor counting is the
maintainer's, and no agent widened it in the Problem, the decision or the session record.

## Must change

1. `board/backlog/048-AP-86.md`, fourth Definition-of-Done item: remove "(beyond the one remembered "no", if the plan
   keeps it)", so that the test finds the browser's storage empty after a visit that did not agree. Round 2 corrected the
   Problem and not this item, which is finding F1 of `15-test.md`; the round 2 note says all findings are fixed. The
   Definition of Done is what a plan and its tests follow, so as written a build could store a word in the browser of a
   visitor who declined, against `docs/decisions/2026-12-23-visitor-counting-with-consent.md`.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: exit 0. It warns that the private list is absent in this clone,
  so names and streets were checked by reading only.
- Commit authors and committers: the project account's no-reply address; co-author lines name a model.
- A search of the added lines for home or temporary paths, mail addresses, dotted addresses and key or token shapes:
  nothing.
- A search of `board/`, `docs/`, `admin/` and `STATUS.md` for the remembered "no": the fourth item of AP-86 still has it.
- CI, pull request 86, head equal to the commit above, at the time of this look: `private`, `board`, `deploy`, `show`,
  `worker-pool` all pending (run 51318194712). No conclusion was named in the prompt.

## Decisions and open points

Notes, none blocking:

1. The notes of `14-compliance.md` for the plans of AP-86 and AP-88 still stand. AP-86's item on different people says
   "no identifier once the day is folded"; the Problem says none beyond the current day. "Once the day closes" would
   say the same in both, since folding happens after 31 days.
2. AP-88's new wording, a sum of daily counts over a week or a month, asks for no longer keeping of identifiers.
3. The `RULES.md` section 6 sentence points worker jobs to their plan decision, as the maintainer's answer says. The pool
   still refuses without the server's slot until AP-85, so nothing is loosened in practice before then.

## Workflow observations

A fix for a finding about a ticket's text should search the whole ticket, the Definition of Done included.
