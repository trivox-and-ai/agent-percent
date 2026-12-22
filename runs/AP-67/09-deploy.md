---
ticket: AP-67
stage: deploy
role: coordinator
result: done
commit: aacd6e4585959a23914c11d500876d7185b0dbce
model: opus
tokens_out:
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Condition 7 of `03-plan-decision.md`, after the merge of PR #77 (`main` at aacd6e4): the main checkout ran
`python3 tools/check_private.py install`, which printed `installed: pre-commit, pre-merge-commit, commit-msg, pre-push`.
The installed copy of the check in the main checkout's hooks folder and the merged `tools/check_private.py` are the same
file (`cmp` printed nothing and exited 0). Every worktree of this checkout shares those hooks, so all of them use the
wider check from now on.

## Open branches

The open branch of AP-52 still carries the old example address in `services/runner/test_show.py`. Its builder was told
not to stage that file in its old form, not to work around the hook, and not to merge `main`. The coordinator replays the
branch's commits onto `main` before its next push, as retro proposal 3 says.
