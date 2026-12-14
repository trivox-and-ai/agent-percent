---
ticket: AP-14
stage: review
role: reviewer
result: merge
commit: b03f03f48c287e256030b3f2ca93e31d54c8898b
model:
tokens_in:
tokens_out: total 41835
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Every Definition-of-Done item is proven; 65 tests pass and my own hostile cases were denied or caught.
No blocking finding. Three notes.

## What was done

Read the ticket, the diff, the build record; ran the tests; attacked the hook and the scan with a made-up private list
(through the extra-list variable only).

## Evidence

Definition of Done:
- Agent takes the safety role, two looks: `.claude/agents/compliance.md`, the `finish` skill, `docs/workflow.md`; no stale "safety" text remains (grep).
- Plan questions (touches, where it ends, do without, failure): in the agent file, first look.
- Block stops the merge, the board refuses without a clear on the present code: `tools/board.py` (`latest`, `check_plan`, `check_records`); gate tests in `tools/tests/test_board.py`; `evidence/gate-tests-before.txt` shows them failing first. Full suite: 65 tests OK.
- Never repeats a private value: agent file rule; scan and hook output name only place and kind (seen below).
- One command scans files, messages, identities; hooks before commit and push; CI: `tools/check_private.py`, `ci.yml` job `private`. In a throwaway repository `install` created pre-commit, commit-msg, pre-merge-commit and pre-push. An email in a file, a listed value in a message, a non-no-reply address and a listed name in the author name were each refused; a clean commit passed.
- Private list outside the repository, matches not printed: output was only "line 1: a value from the private list".
- Text of pull requests and comments scanned, unreadable denied: I fed 33 JSON cases to `private_data.py`. Denied: inline private body, private body file, `--body-file=`, `-Fb.md`, missing file, command substitution, `&&`, pipe, stdin file, process substitution, `gh api -f`, `gh pr edit`, private title, credential, multi-line text, prefix assignment, `cd x &&`, split command name, curl to the API, bad JSON, skipping git hooks (three ways), reading the list, grep of the config directory. Allowed: clean body file, `-F` clean file, `gh pr view`.
- Each kind has a test seen failing first: `evidence/each-check-off.txt` and `gate-tests-before.txt`.

Whole-tree and commit-range scans of the clone were clean.

## Findings

- note, `.claude/hooks/private_data.py`: a command that only writes text mentioning such commands is denied (stated in its docstring); the live hook also denied my own commands that named the list's directory or had odd quotes. Documented limit.
- note, `STATUS.md` (open items) and `board/backlog/010-AP-4.md`: edits (server offer, name check result) are needed by no Definition-of-Done item and travel in this branch, against the finish skill's "only this ticket's work". Content is not private.
- note, skipping git hooks is stopped only by the hook layer; git alone still allows it, as the docstring says.

## Decisions and open points

The private list is still empty, so name-like values are unchecked until the maintainer fills it.

## Workflow observations

The hook guarding the private list also blocks a reviewer's inline commands; test scripts had to go in files.
