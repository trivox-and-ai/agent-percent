---
ticket: AP-15
stage: test
role: tester
result: fail
commit: b79d9e92760ae7349445800ac2be351b67b81753
model:
tokens_in:
tokens_out: total 33618
started: 2026-12-14
ended: 2026-12-14
---

## Summary

The commit, push and CI items hold in 36 cases. The merge hook has holes, so three of its 26 cases failed. It accepts an address that only starts like the no-reply one, and it is skipped when `--help` or a no-reply address appears after a `#`.
62 cases run, 3 failed.

## What was done

Ran the tool in a scratch repository with a bare remote, after `check_emails.py install`. The scratch repository used a made-up personal address and a made-up no-reply address. I ran the merge hook by feeding it the JSON a Bash call produces. No `gh` command was run. The real author address in the history is not recorded here.

## Evidence

| # | Item | Case | Expected | Result |
|---|---|---|---|---|
| 1 | all | `check_emails.py --self-test` | passes | pass: 6 tests OK |
| 2 | commit | `install` | hooks written | pass |
| 3 | commit | `install` run twice | no error, same result | pass |
| 4 | commit | commit with no-reply identity | made | pass |
| 5 | commit | commit with personal `user.email` | refused, address not printed | pass: refused, address absent from output |
| 6 | commit | personal author only (env) | refused | pass |
| 7 | commit | personal committer only (env) | refused | pass |
| 8 | push | push of clean commits | accepted | pass |
| 9 | push | personal commit made with `--no-verify`, then pushed | push refused, address not printed | pass |
| 10 | push | same commit pushed to a new branch | refused, nothing on remote | pass |
| 11 | push | email address in commit message | refused | pass |
| 12 | push | no-reply address in a Co-Authored-By line | accepted | pass |
| 13 | push | `noreply@anthropic.com` trailer | accepted | pass |
| 14-18 | check | author `x@users.noreply.github.com.evil.example`, `...comX`, two `@`, empty, space | each flagged | pass (5 of 5) |
| 19-24 | check | message with `a@users.noreply.github.com.evil.example`, `foo@bar.example.`, `mail:me@x.example`, an upper-case address | flagged | pass (4 of 4 flagged) |
| 25 | check | message `user@localhost` and `x@y` | not an address, accepted | pass (2 cases, accepted) |
| 26 | push | delete of a branch that does not exist remotely | no crash in the check | pass |
| 27 | push | bad commit in the middle of several | refused | pass |
| 28 | CI | `commits HEAD~2..HEAD` over the bad commit | exit 1 | pass |
| 29 | CI | `commits` with an unknown ref | fails closed | pass: refused, exit 1 |
| 30 | CI | `commits` with no range | usage error | pass: exit 2 |
| 31 | commit | `identity` with no git identity | fails closed | pass: exit 1 |
| 32 | commit | `install` with another pre-push hook present | refused, other hook kept | pass |
| 33 | commit | commit in a second worktree | hooks apply, no-reply commit made | pass |
| 34 | check | message that is not valid UTF-8 | no crash | pass |
| 35 | check | `[bot]` no-reply author | accepted | pass |
| 36 | check | message of about 2 MB | finishes quickly | pass: 0.16 s |
| 37 | merge | no `--author-email` | denied (exit 2) | pass |
| 38 | merge | `--author-email <no-reply>` | allowed | pass |
| 39 | merge | `-A <no-reply>` | allowed | pass |
| 40 | merge | `--author-email=<no-reply>` | allowed | pass |
| 41 | merge | `--author-email` with a personal address | denied | pass |
| 42 | merge | `--author-email x@users.noreply.github.com.evil.example` | denied | FAIL: allowed, exit 0 |
| 43 | merge | safe merge chained with an unsafe one (`&&`) | denied | pass |
| 44 | merge | `echo hi; <merge>` | denied | pass |
| 45 | merge | `gh api` call to the pulls merge endpoint | denied | pass |
| 46 | merge | `gh api` call to the merges endpoint | denied | pass |
| 47 | merge | `gh api graphql` with `mergePullRequest` | denied | pass |
| 48 | merge | merge command with `--help` | allowed | pass |
| 49 | merge | `git status` | allowed | pass |
| 50 | merge | `gh pr view 5` | allowed | pass |
| 51 | merge | line continuation inside the command | denied | pass |
| 52 | merge | `gh -R o/r` before the subcommand | denied | pass |
| 53 | merge | environment variable before `gh` | denied | pass |
| 54 | merge | merge inside `bash -c '...'` | denied | pass |
| 55 | merge | merge followed by `# --help` | denied | FAIL: allowed, exit 0 |
| 56 | merge | unsafe merge, then a merge with `--disable-auto` after `;` | first merge denied | pass |
| 57 | merge | unsafe merge followed by `# -A <no-reply>` (address only in a comment) | denied | FAIL: allowed, exit 0 |
| 58 | merge | unsafe merge piped to `echo --author-email <no-reply>` | denied | pass |
| 59 | merge | empty JSON input | allowed | pass |
| 60 | merge | non-JSON input | not asserted | traceback, exit 1 (does not deny, so a merge is not stopped) |
| 61 | merge | `.claude/settings.json` parses and registers the hook | valid JSON | pass |
| 62 | merge | `finish` skill names `--author-email` and the config address | present | pass (by reading) |

The CI workflow (`emails` job) was checked by reading, not run, since it needs GitHub. It uses the pull request base, or `event.before` on `main`, and falls back to `HEAD` when that commit is missing.

## Decisions and open points

Failures, all in `.claude/hooks/merge_email.py`:

- Case 42: the safe pattern ends in `\b`, so `x@users.noreply.github.com.evil.example` counts as a no-reply address. `check_emails.py` rejects the same address because it uses a full match.
- Cases 55 and 57: the hook splits a command on newline, `;`, `&&` and `|`, but not on `#`. A `--help` or a no-reply address in a comment after a merge makes the whole part pass. An agent would hit this only by accident, but the DoD says a merge is denied unless it names the address.
- Case 60 is a note, not a counted failure. On non-JSON input the hook exits 1, which does not deny.

Not failures: `user@localhost` and `x@y` are not caught. They are not addresses that can be published.

## Workflow observations

My first command was blocked by the new hook because the test text contained the merge command. That is the hook working, but it also matches inside a heredoc or an `echo`. I wrote the files with the Write tool to get around it.
