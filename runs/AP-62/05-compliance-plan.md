---
ticket: AP-62
stage: compliance-plan
role: compliance
result: clear
commit: f92dc79865eabfcc01c7e5a399cfc2745eb3caad
model: sonnet
tokens_in:
tokens_out: total 26355
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Clear. The plan touches no personal data, credential or outside data. It adds one checker that reads Git's file list, the
workflow and a list file, and prints repository paths and fixed sentences only. No licence, platform term or spending is
involved. Three notes for the build, none blocking.

## What was done

Read the ticket, `runs/AP-62/01` to `04` (the plan at the commit above), the stage and role comments in
`docs/templates/run-record.md`. Answered the four questions of the first look.

## Evidence

1. **What the design touches.** Two closed word lists in `tools/devstate.py` (`close` stage, `coordinator` role), the
   template's stage comment, one new standard-library checker and its test, one list file `.github/ci-not-run.txt`, and two new
   steps in `ci.yml`. The checker's inputs are `git ls-files`, the workflow text and the list file. No viewer data, web page,
   game output, credential or personal data is read.
2. **Where it ends up.** CI log (public) and the build record (public). What is printed is limited by the plan to
   repository-relative test paths and fixed sentences; the checker never reads `os.environ`, never prints a workflow line and
   never prints an exception's text. The workflow step has no `env:` and no secret. The unit test plants a canary value in the
   environment and checks it appears in no output (and is seen to fail against a variant that prints the workflow line).
   Nothing goes to another company; no new service or account.
3. **Less is possible?** The design is already minimal: allow-list, closed vocabularies, no free text. `coordinator` is a
   plain word added to a closed list, so no guard is loosened and nothing unsafe becomes accepted (decision 1). Unknown values
   stay refused and stay shown as `(hidden)`.
4. **On failure.** The checker catches `OSError` and prints the file name with a fixed word. The record tests report an unknown
   role or stage only when it is a plain word, otherwise `(not a plain word)`, so a hostile or private value in a record
   cannot be echoed to the log. The red-on-base evidence is to be trimmed to the assertion line, with no home path.
5. **Licences, terms, money.** Nothing added from outside; CI minutes of the same job (about 25 s more), no spend, no account.

## Decisions and open points

Notes for the build (none blocks):

- The `coordinator` and `close` checks run against a scratch state folder, as the plan says; do not run `devstate.py begin`
  live, because it writes the real private state.
- The tester's scratch records (`role: nobody`) and scratch clones must stay out of the committed tree and out of any
  pushed branch; quote only the fixed failing sentences in the build record.
- `.github/ci-not-run.txt` reasons are public text: keep them to the file's purpose (the plan's entry is fine and names no
  private value).

## Workflow observations

None beyond the plan's own.
