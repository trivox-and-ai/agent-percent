---
ticket: AP-15
stage: review
role: reviewer
result: change
commit: 32e8a01e99a6123b637625c6651c29be1278b8b1
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 28582
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Commit, push, CI and message checks hold. The merge hook can still be walked around with ordinary `gh` syntax,
so the DoD item on merges is not proven. One blocking finding.

## What was done

Read the ticket, the diff against `base`, `runs/AP-15/04-build.md`; ran the tests, the board validation and a probe
of the merge hook with 23 extra commands.

## Definition of Done

- Commit with a non-no-reply author or committer is refused before it is made: `check_emails.py identity` in the
  pre-commit hook; test `test_the_hooks_stop_a_commit_and_a_push` passes (self-test: 7 tests OK, run by me).
- Push refused for such an address or an address in a message: `pre-push` hook plus `commits`; tests cover author,
  committer, message and a push to another ref. Met.
- Agent merge denied unless it names the no-reply address, and `finish` names it: `finish` step 6 names it. The hook
  has holes (finding 1). NOT proven.
- CI checks new commits of every pull request and of `main`: `emails` job in `.github/workflows/ci.yml` with
  base/before range. Met by reading; not run here.
- The address is never printed: tests assert it is absent from stdout and stderr; the tool prints only a short
  hash and the place. Met.
- Each refusal has a test seen to fail first: `evidence/*-before.txt` show failures, `*-after.txt` pass. Met for the
  commit, push and message refusals; the merge hook is only as good as its cases (finding 1).

## Evidence

- `python3 tools/check_emails.py --self-test`: 7 tests OK.
- `python3 tools/board.py validate`: valid.
- Probe of the merge hook (exit 2 = denied, 0 = allowed). Denied correctly: no address, `--auto`, `env gh pr merge`,
  `sh -c "gh pr merge 5"`, `eval '...'`, here-document, `$(git config user.email)` instead of a written address,
  upper-case address, GraphQL `mergePullRequest`.
- Allowed wrongly (a merge that GitHub would write with the account address):
  - `gh pr -R a/b merge 5`
  - `gh pr merge 5 --body --help` (the word after `--body` is its value, not a help request)
  - `X=gh; $X pr merge 5` and a `gh alias set` followed by the alias
- Allowed correctly: `gh pr merge 5 --disable-auto`, `git merge x`, `gh run merge`.

## Findings

1. BLOCKING, `.claude/hooks/merge_email.py` lines 51-56. The check looks for the adjacent words `pr merge`, so a
   flag between them (`gh pr -R owner/repo merge 5`, which gh accepts) is not recognised as a merge and passes with
   exit 0. The `--help` exemption also looks at any word, so `--body --help` passes. The test list covers
   `gh -R a/b pr merge` but not these. Seen by running the hook on the commands above. The `finish` skill itself may
   use `-R`, so this is a likely path, not a contrived one. Fix: treat `merge` after `pr` with any flags between as a
   merge, and only honour `--help` as a standalone flag; add the cases to the test and see them fail first.
2. Note, same file. Variable and alias indirection (`$X pr merge`, `gh alias`) cannot be seen by static reading.
   Accept and say so in the hook's docstring, or deny any `gh` call whose command word is not literal.
3. Note, `.github/workflows/ci.yml`. A first push of `main`, where `github.event.before` is all zeros, falls back to
   checking the whole history. Intended, but it will fail on any old commit that carries a personal address; know
   this before the first run.

## Decisions and open points

None needed from the maintainer.

## Workflow observations

The merge hook has now needed two rounds; a list of known `gh` syntax variants in the test would help.
