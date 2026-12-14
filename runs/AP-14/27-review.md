---
ticket: AP-14
stage: review
role: reviewer
result: merge
commit: 27a33b7e4bb42e29964bc55d82d48f239b88af25
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 33231
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Merge. All Definition-of-Done items are proven, 70 tests pass, and the two earlier findings (unknown `gh` commands, built
git options) are closed. No blocking findings.

## Definition of Done

| Item | Proof |
|---|---|
| `compliance` agent, plan and change | `.claude/agents/compliance.md`; run records 02, 04 (plan), 06, 10, 14, 18, 22 (change) |
| Answers data, credentials, outside data at plan | the agent file asks them; plan clearances record them |
| `block` stops the merge; board refuses close without `clear` on present code | `tools/board.py` plus `test_board.py`; whole suite run by me: 70 tests OK; fail-first in `runs/AP-14/evidence/` |
| Never repeats a private value | agent file rule; the hook and scan deny without echoing (seen: denial text names only the kind) |
| One scan of files, messages, author and committer addresses; hook before commit and push; CI | `tools/check_private.py` (subcommands commits, files, staged, message, pre-push); `ci.yml`; `check_emails` folded in |
| Private values kept outside the repository, match not printed | scan reads the list from the maintainer's config folder; I did not open it; tests use a fixture |
| PR or comment text scanned before sending; unreadable text denied | `private_data.py`; I ran it on 27 commands |
| Each kind of finding has a test seen to fail first | `test_check_private.py`; `evidence/*-before.txt` files show failures |

## Evidence

- `python3 -m unittest discover -s tools/tests`: 70 tests, OK. `tools/board.py validate`: board valid.
- Ran the hook on 27 normal commands (script in the scratchpad). Passed: `gh pr create`, `pr view`, `pr comment --body`, `git commit -m`, `git push`, `git status`, `log`, `diff`, `-C`, `stash`, `worktree`, `checkout -b`, `show`. Denied: `gh co 3` (unknown), `gh pr comment -b "$(...)"`, `git commit -n`, `--no-verify` on commit and push, `--body-file` naming a missing file.
- The new rules work: an unknown `gh` command is denied, so an alias is of no use.
- Scanned the added lines outside `runs/` for private paths, addresses and tokens. Only test fixtures matched.
- The loosening (a deliberate bypass of the command hook is a note) rests on `docs/decisions/2026-12-14-what-the-command-hook-is-for.md`, recorded in the admin session file. The hook file, reviewer and tester name the limit and the decision. It covers this hook only.

## Findings

- note: `docs/decisions/2026-12-14-what-the-command-hook-is(for).md`, owner maintainer, was written in the build. I cannot check the maintainer's wording; the session record says it was decided in the admin dialogue.
- note: until AP-4 and AP-8 land, a deliberate bypass of the command hook could publish something. The decision and tickets AP-4 and AP-8 say so.
- Changed files no Definition-of-Done item needs: none of substance. The board renumbering and the new backlog tickets (AP-18, AP-19, AP-20), the `admin/` files and the decisions on support work were made in earlier rounds as part of this branch's work and are not the subject of this commit.
