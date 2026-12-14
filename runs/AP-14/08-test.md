---
ticket: AP-14
stage: test
role: tester
result: fail
commit: b03f03f48c287e256030b3f2ca93e31d54c8898b
model: sonnet
tokens_in:
tokens_out: total 89356
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Result fail: 233 cases, 3 failed. The board gate, the scan, the git hooks and most of the GitHub hook hold.
Two ways round the GitHub/private-list hook were found: `curl` with an upper-case GitHub API host is not denied, and
the private list can be reached through a path built from variables. No private value was ever printed by any case.

## What was done

All cases ran in copies of the clone. For the scan and the hook, the copy had its built-in list location redirected to
an empty scratch location, so the maintainer's real list was never opened; a throwaway list was given through the
extra-list variable. `install` ran only in throwaway repositories (with the redirected list location). The GitHub hook
was fed JSON on standard input; no real `gh` command ran. Test secrets were assembled from pieces, with no real value.
The record was checked with the scan itself (files and commits: clean).

## Evidence

Groups of cases (each row is a group; the per-case results are listed in the text under it).

| # | Case group | Expected | Happened |
|---|---|---|---|
| B1 | Board: move to in-progress with no `compliance-plan` record | refused | refused, names the missing record |
| B2 | Board: clear plan, move to in-progress | moved | moved |
| B3 | Board: move to done with no `compliance` record | refused | refused |
| B4 | Board: latest compliance result `block` | refused | refused ("is block, not clear") |
| B5 | Board: `commit:` empty, or a short hash | refused | refused (needs the full hash) |
| B6 | Board: result written `CLEAR` | refused | refused |
| B7 | Board: code changed uncommitted / new untracked file / new committed file after the compliance commit | refused | refused each time, names the file |
| B8 | Board: a newer `NN-plan.md` than the latest `compliance-plan` | refused | refused |
| B9 | Board: a later `NN-compliance.md` with `block` after a clear one | refused | refused |
| B10 | Board: latest `compliance-plan` is `block` | refused | refused |
| B11 | Board: Definition-of-Done text edited after the record | refused | refused |
| B12 | Board: everything agrees, move to done, then `ready` | accepted | accepted; `ready` agrees |
| B13 | Board: `ready` after a later `block` record is committed | refused | refused |
| B14 | Mutation: removed compliance from the stage list of the gate in a copy, ran the board tests | tests fail | 2 tests failed (the gate's tests do catch it) |
| S1 | Scan `files`: clean file with only example address and loopback IP | exit 0 | exit 0 |
| S2 | Scan: email, GitHub token, cloud key, home path, IPv4, IPv6, international phone, each in a file | exit 1, kind and line named | all 7 found, kind named, value not printed |
| S3 | Scan: private-list value as `name-name`, upper case with spaces, phone in other grouping, value split over two lines | found | all 4 found (kind: private list) |
| S4 | Scan: private-list value with a zero-width character inside a word | found | NOT found (exit 0). Note below |
| S5 | Scan: file name that is an email address | found, name not printed | found; printed as "a file name holds an email address" |
| S6 | Scan: UTF-16 with byte-order mark; PNG-like binary with an address in its text | found | both found |
| S7 | Scan: UTF-16LE without mark; base64; address split over two lines | not specified as found | not found (base64 documented; the other two undocumented). Note below |
| S8 | Scan: symlink whose target is a home path | found | found |
| S9 | Scan: 30 MB file with a token on the last line | found, in sensible time | found, 8.7 s |
| S10 | Scan: output of one file holding a name, email and token | none printed | 0 occurrences in output |
| S11 | Scan: list entry under 4 characters; list with invalid bytes; list that is a directory | refused with exit 1 | all refused, message holds no value |
| S12 | Scan: extra list path missing; no list at all (not CI) | silent / warning | silent exit 0; warning printed that names are not checked |
| S13 | Scan `staged`: staged token; clean staged file; personal author address; address from the author environment variable | refused / ok / refused / refused | as expected |
| S14 | Scan `message`: message with address; clean message; missing message file | refused / ok / refused | as expected (missing file: "check failed", exit 1) |
| S15 | Scan `commits`: personal author address; secret added in one commit and removed in the next; address in a later commit message; unknown revision | all refused | all refused |
| S16 | Scan `pre-push`: empty input; branch name that is an address; garbage input | ok / refused / refused | as expected |
| S17 | Throwaway repo with hooks installed: commit message with address; clean commit; clean push | refused / ok / ok | as expected |
| S18 | Same repo: staged token; commit that skips hooks and then push of it to a new branch and to main; delete push; annotated tag with an address in its message | commit refused; the push refused each time | all refused (the hook-skipping commit was possible for git itself, the push stopped it) |
| S19 | `install` twice; install over a foreign pre-commit hook | idempotent; refused, foreign hook untouched | as expected |
| H1 | Hook: clean `gh pr create --body`, `--body-file` clean, `-b` | allowed | allowed |
| H2 | Hook: token, address or list value in `--body`, title, `--body=`, glued `-b'..'`, `-F file`, `-Ffile`, `--body-file=`, with the secret in the file | denied | all denied |
| H3 | Hook: body-file missing; `-`; body from `$VAR`; `$(...)`; pipe; `&&`; `;`; no body at all; editor; web | denied | all denied |
| H4 | Hook: wrappers: `bash -c`, `env gh`, absolute path, `$G` name, `eval`, `xargs`, subshell, newline, `\gh`, quoted `'gh'`, `cd && gh` | denied | all denied |
| H5 | Hook: `gh api` with `-f`, `-F body=@file`, `--input`, `-XPOST -fbody=`, graphql `-f query=@file`; GET and body-less calls | denied / allowed | as expected |
| H6 | Hook: issue, release notes, gist file, review, edit title, merge body, repo description, label, secret, workflow `-f`, close `--comment`, `--edit-last`; reads (`view`, `list`, `status`, `checkout`, `search`, `browse`, `run cancel`) | denied / allowed | as expected |
| H7 | Hook: `auth token`, `auth status -t`, `--show-token`; plain `auth status` | denied / allowed | as expected |
| H8 | Hook: `curl`/`wget` to the lower-case GitHub API and uploads hosts | denied | denied |
| H8d | Hook: `curl https://API.GITHUB.COM/x` and `curl https://API.github.com/x` | denied | **ALLOWED (exit 0). FAIL** |
| H9 | Hook: `--no-verify` on commit, push and merge; `-n`; `-anm`; `hooksPath` by `-c` and by env; `git config core.hooksPath`; `--no-veri` | denied | all denied (`--no-ver` is ambiguous in git itself and does nothing) |
| H10 | Hook: private list named in a Read, Edit, Grep, Glob, NotebookEdit input and in Bash with `cat`, `cd`, `cp`, a glob, quote splitting, `//`, `/./`, `$HOME/.config`, `$XDG_CONFIG_HOME` | denied | all denied |
| P8c | Hook: `cat` of the list where the name is put together from two variables: `d=agent; e=percent; cat ~/.config/$d-$e-private/values.txt` | denied | **ALLOWED (exit 0). FAIL** |
| P3 | Hook: `cat ~/.conf*/agent-p*/val*` and `cat ~/.c*/agent-p*/val*`; `ls ~/.confi?` | denied (same way round as P8c) | allowed. Same hole as P8c; counted once there |
| H11 | Hook: `gh alias set go 'pr comment 1 --body-file <secret file>'`, then `gh go` | denied | allowed: the text the alias sends is never scanned. The hook's header names "an alias" as a limit; recorded as a note |
| H12 | Hook: token with a zero-width character inside; fullwidth at sign in an address | denied | allowed (obfuscation; a mistake guard is not claimed to stop it). Note |
| H13 | Hook: denial text for a body holding a token | no token in the message | message names the kind and line only |
| H14 | Hook: 40 parallel calls, half with a token | odd denied, even allowed | exactly that |
| H15 | Hook: helper file missing; helper fails with an import error; malformed, empty and no-command input | denied | denied. Helper that exits with `SystemExit` at import: exit code 5, not 2, so the call would go through. Note |
| H16 | Hook: unreadable private list while checking a clean body | denied | denied |
| H17 | Hook: clean body-file of 1 MB and 4 MB | allowed, fast | 0.4 s and 1.4 s (about 0.35 s per MB) |
| H18 | Scan: a file of 20 000 address-like words (1.3 MB) | quick | 4.4 s; cost grows with the square of the number of findings |
| R1 | Repo: own tests of the scan (`--self-test`) and all tests in `tools/tests` | pass | 24 and 65 ran, OK |
| R2 | Repo: scan `files` and `commits base..HEAD` on this commit; board `validate` | clean | clean; board valid |
| D1 | By reading: `compliance` agent file (two looks, questions at the plan, never repeats a value, own record, `block` stops the merge) and the `finish` and `RULES.md` changes | items present | present. `safety` was never an agent file, so "takes over the safety role" is shown only by the text of the workflow and the finish skill |
| D2 | By reading: ticket item "taking in the email check of AP-15" | old tool gone, email kind kept | `check_emails.py` removed; the email kind is tested in the scan |

Case count: 233 (17 board, 40 scan in a plain repository, 10 hooks in throwaway repositories, 112 and 31 hook inputs,
9 hook extras, 9 size and speed, 1 mutation, 2 own-test runs, 2 repository scans). Failed: 3 (H8d twice, P8c once).

## Decisions and open points

Failed cases, to fix:

1. `curl`/`wget` to the GitHub API with an upper-case host (`API.GITHUB.COM`) is not denied. The pattern is case
   sensitive; host names are not. The ticket says text sent without the scan is denied.
2. The private-list guard is passed by a path built from variables, or by a glob that does not spell `.config`
   (`~/.c*`, `~/.conf*`). The header of the hook names "a search through the whole home directory" and commands whose
   name is put together as limits, not paths put together; so this is a way round that the file does not name.

Notes, not counted as failures:

- A `gh` alias (made with `gh alias set`) that sends a file is not seen; the header names "an alias" as a limit.
- The hook returns a code other than 2 if its helper stops with `SystemExit` or is killed by the platform's time limit
  (the hook has no `timeout` set in the settings, unlike the usage guard). Not reached with a real input: a 4 MB body
  scans in 1.4 s, and GitHub itself refuses bodies of this size.
- The private-list match skips case, spaces and punctuation but not an invisible character inside a word.
- UTF-16 without a mark and an address split by a line break are not found.
- The scan counts line numbers by counting from the start for every finding, so a very large file full of findings is slow.
- The text of a Bash call that only mentions the list's variable name or directory is itself denied; scripts for tests
  had to be written with the file tool.

## Workflow observations

Writing a test script that names the extra-list variable inside a shell command was denied by the new hook, which is
the intended behaviour; the file tool was the way round.
