---
ticket: AP-62
stage: compliance
role: compliance
result: clear
commit: 886d670491adc6bd699b6a156e2b2aaf025410bf
model: sonnet
tokens_in:
tokens_out: total 27031
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Clear. The change adds two words to closed lists, one standard-library checker, one list file and three CI steps. It
reads no personal data, credential or outside data, and prints only repository paths and fixed sentences. No licence,
terms or spending is involved. One note, not blocking.

## What was done

Read the ticket, the first look (`05-compliance-plan.md`) and `git diff base...HEAD` (17 files, records and evidence
included). Ran the private-value check. Grepped the added lines for home or scratch paths, addresses, token shapes and
long digit runs; found none. Checked the first look's three notes against the build.

## Evidence

- CI run 50307908120 on this commit: success.
- `python3 tools/check_private.py commits base..HEAD`: exit 0, no finding. It warned that the maintainer's private list is
  missing or empty, so names and streets were not checked by pattern; I read the diff for those by eye and found none.
- New places where data is written, sent or shown: none that are new. `tools/check_ci_tests.py` runs `git ls-files`, reads
  the workflow and `.github/ci-not-run.txt`, writes nothing, and prints test paths and fixed words. Its test plants a
  canary in the environment and asserts it is never printed. The workflow steps have no `env:` and no secret.
- The first look's notes: the scratch-state use of `coordinator` and `close` is in the build record; no scratch record or
  `role: nobody` file is in the committed tree (the diff lists none); the not-run list's one reason names the file's
  purpose and no private value.
- `devstate.py`: `coordinator` and `close` are added to closed lists; unknown values stay refused. `finish/SKILL.md` now
  calls `devstate.py begin/end` with plain words as arguments, no secret. A failed mark is noted and the close goes on.
- `.github/ci-not-run.txt` takes a test out of CI, which is a gate loosening; the file's header says only the admin dialogue
  may add an entry. The single entry (the live deploy test, needs the real service manager) was already not run by CI before
  this ticket, so the risk is not made worse.

## Decisions and open points

- Note: the private list is not installed on this machine, so the pattern check of names is blind here. The maintainer can
  run `python3 tools/check_private.py install`. This is not caused by this ticket.
- Licences and money: nothing added from outside; about 25 s more CI time, no spend.

## Workflow observations

None.
