---
ticket: AP-53
stage: compliance-plan
role: compliance
result: clear
commit: ed27b2d8c8bccc88b33240174c5630207ea14a62
model: sonnet
tokens_out: total 23992
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The design adds two fields to the deploy record: relative paths of results files that were not copied, and a count. Names are escaped, cut and capped. No content, no absolute path, no error text. Nothing is spent, added or licensed.

## What was done

Read the ticket and `runs/AP-53/01-plan.md`. Answered the four questions.

1. **What it touches.** Names of entries in the runner's results folder (paths relative to it), and a count. It does not read content, credentials, viewer data or outside data. The names come from the runner, not from viewers.
2. **Where it ends up.** `checks.not_copied` (up to 20 strings) and `checks.not_copied_count` in the deploy record. That record is a log in the production home and is shown on the website `/deploys`. No other company, no stream window beyond what the deploy log already shows. The plan checks that nothing in `services/web` reads `checks`, so the page changes only if it prints the object.
3. **Less?** Already minimal: relative path only, `named()` is the only way in, 200 characters per name, 20 names, the rest counted. At most about 4 KB per record, inside the 1 MB log limit. `str(error)` is deliberately left out, which closes the usual leak (an error text with an absolute path or a home name).
4. **Failure.** A failed copy removes the partial file and names it. An unreadable folder is named once. Pipes and links are never opened or followed, so a hang or a read outside the folder is avoided. The verdict is `not-run` and never `ok` for a smaller comparison. A crash adds nothing beyond today's behaviour.

Licences, platform terms, money: nothing added, no new dependency, no service, no spend.

## Evidence

- Plan item 7 and check I: names escaped as `\xNN`, relative, cut, capped; the secrets `scan()` runs on the new record text; mutation `named()` returning an absolute path must fail.
- Plan check F: links and pipes named, never followed.
- Plan "What this does not do": no change to `results-check`, no content read, no live show touched.

## Decisions and open points

Notes for the build and the second look, none blocking:

- A file name can still carry a viewer-influenced or odd string if the runner ever names results after outside text; escaping covers control characters but not HTML. Whoever prints `checks.not_copied` on the website must escape it as text. The plan says the web does not read it today. The build should confirm that in its grep and record it.
- The second look will check that the record and the test output hold no home path, host, or content of the unreadable file, and that the test for `named()` really uses an absolute-path mutant.
- The deploy log lines (not just the JSON record) must not print the names with an error text either; the build should say where the names are logged, if anywhere.

## Workflow observations

None.
