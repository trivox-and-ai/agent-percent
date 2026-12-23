---
ticket: AP-72
stage: compliance
role: compliance
result: clear
commit: 557132fd4ac3b4c89a107f80439ec7de2138cbbb
model: sonnet
tokens_out: total 69276
started: 2026-12-23
ended: 2026-12-23
---

## Summary

Clear. The one thing `16-compliance.md` asked for is done: AP-86 now leaves nothing in the browser of a visitor who did
not agree. The change stays documents only; nothing private, nothing licensed added, no money spent.

## What was done

Third look. Read AP-72's records `13-build.md` (with its round 2 and round 3 notes), `14-compliance.md`, `15-test.md`
and `16-compliance.md`, both pm records of AP-86, `git diff base...HEAD` outside `runs/` in full, the change to `board/`
since the commit of round 2, the commit messages and addresses, and the pull request's title, body and comments. The
first look (`02-compliance-plan.md`) covers the check's plan, not this admin change.

The four questions, for this change:

1. Touches: rules, decisions, admin records, the board and run records. No code, no new data source.
2. Ends up: the repository and pull request 86, both public. The new public text is work directions in the maintainer's
   words and facts the repository already carried.
3. Less: the stored word that remembered a "no" is gone from AP-86. The design it describes now stores nothing without
   consent and keeps no identifier past the day.
4. Failure: nothing runs here. For the design, AP-86's item now asks for identifiers to be gone once the day closes, also
   after a crash or a restart.

Licences, platform terms and money: nothing added, nothing spent. The legal answer on visitor counting is the
maintainer's, and the ticket now matches it.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: exit 0. It warns that the private list is absent in this clone,
  so names and streets were checked by reading only.
- AP-86, fourth Definition-of-Done item: the storage is empty after a visit that did not agree, "not even a word that
  remembers "no"". A search of `board/`, `docs/`, `admin/`, `STATUS.md` and `services/web/` for "remember" and "day is
  folded" finds no other allowance of a stored "no" and no "once the day is folded".
- Commit authors and committers: the project account's no-reply address; co-author lines name a model.
- A search of the added lines for home or temporary paths, mail addresses, dotted addresses and key or token shapes:
  no match.
- CI, pull request 86, head equal to the commit above, at the time of this look (run 51318756755): `private` pass;
  `board`, `deploy`, `show`, `worker-pool` pending. No conclusion was named in the prompt.

## Decisions and open points

Notes, none blocking:

1. For AP-86's plan, still from `14-compliance.md`: give the identifier in the browser an end date and name it on the
   fields page; claim on the footer and fields page only what this server keeps, since the forwarding service in front
   of it is another company that sees addresses.
2. The pm records of AP-86 still say that one remembered "no" is left to the plan. They are history; the ticket and the
   decision are what a plan follows.

## Workflow observations

The heavy slot was not held and the live show was thinking; no test suite was run.
