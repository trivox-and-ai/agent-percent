---
ticket: AP-72
stage: compliance-plan
role: compliance
result: clear
commit: 08adaba4115eafa559802fa056024e97b512988c
model: sonnet
tokens_out: total 30311
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. The plan widens a privacy guard (it refuses more, never less), adds no new place where data is written, sent or
shown, spends no money, and adds no licensed material. Notes below, none blocking.

## What was done

Read the ticket and `runs/AP-72/01-plan.md`. Answered the four questions:

1. Touches: `tools/check_private.py` (a constant and one generator), its tests, a seen-to-fail script, `tools/README.md`,
   `CHANGELOG.md`, `STATUS.md`. The data it handles is the text of files, commits and pushes, which it only reads.
2. Ends up: nothing new is stored, logged or sent. A finding is reported as file and line only. Test data is written in
   pieces and joined at run time; the plan itself names no address (checked with `files`).
3. Less: the rule is a constant in the check, no policy file, no new input read; the plan states what stays unfound
   (hex keys of one to four digits) and why.
4. Failure: an old installed copy fails open for the new form; the plan says so, CI checks every pull request with the
   current copy, and the install is item 5. The live-hook proof runs in a throwaway clone that is deleted. Timing inputs
   are generated, not real data.

Licences and terms: nothing is added. Money: none; no container, no outside call.

## Evidence

- `python3 tools/check_private.py files` in the clone: exit 0 (warns that the private list is absent here; known).
- `git log base..HEAD`: the pm commit and the plan commit only.
- Plan table of `files` and `commits` over the branch and two open branches with a wide copy: only two test lines named,
  rewritten in step 1.

## Decisions and open points

Notes for the decider, none blocks:

1. Item 5 (install in the main checkout after merge) cannot be proven before it; the plan asks the `pm` to move it to a
   follow-up ticket first. Compliance agrees: until then the guard on the main checkout is the AP-67 copy and CI. The
   follow-up must exist before the build starts.
2. The pool's redaction of printed lines (`Redact`, `IP6.sub`) does not see `key:A2`; a printed line could show such an
   address on the stream. This is a risk that already exists, not made worse, so a note: the `pm` should file it or fold
   it into AP-65 (plan open point 3).
3. The quote and bracket rule (open point 2) is the safer choice for a public repository; agreed.
4. At the second look, check that the step-1 rewrite and the new tests contain no whole address in one piece, and that
   the timing inputs and logs are not committed.

## Workflow observations

None for compliance.
