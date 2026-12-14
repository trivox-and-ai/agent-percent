---
ticket: AP-14
stage: test
role: tester
result: fail
commit: 0256fe22f72396de8191f6d6480a3ec52767c4b6
model: sonnet
tokens_in:
tokens_out: total 83194
started: 2026-12-14
ended: 2026-12-14
---

## Summary

One case fails: a separate `export` of the `GIT_CONFIG_*` variables, followed by a git alias, carries a commit past the git hooks and past the shell hook. About 290 cases ran; everything else held or fell inside a limit that `private_data.py` names.
The scan, the git hooks, the gh text checks and the `board.py` compliance gate all refused what they should.

## What was done

All cases ran in copies of the clone (a `git archive` copy for the shell hook, a clone for the board gate, throwaway repositories for the scan and git hooks).
In the copies, the location of the maintainer's private list was changed to a missing path, and the extra-list variable pointed at a list I wrote. The real list was never opened and no `install` ran against the real account.
Hook cases were fed to the hook as JSON on standard input; no `gh` command was run. Private-looking inputs were put together from pieces at run time and are described here in words only.

## Evidence

| # | Case (what was run) | Expected | Happened |
|---|---|---|---|
| 1 | Hook, about 130 shell commands: `gh` read-only (pr view/list, api get, auth status) | allowed | allowed |
| 2 | `gh pr/issue create/comment/edit/review`, `release create`, `gist create`, `api -f/-F/--raw-field/--input` with an email address, a credential, a listed name in body or title (also `--body=`, `-b`, `-bTEXT`, `-R` first, split by quotes, zero-width character inside) | denied, kind named, value not printed | denied each time; stderr names place and kind only |
| 3 | Same commands with clean text | allowed | allowed |
| 4 | Body from variable, `$(...)`, backticks, glob, `&&`, `;`, pipe, heredoc, editor, `--web`, `--body-file -`, `--input -`, no body at all | denied | denied each time |
| 5 | `--body-file` / `-F` / `-T` / `@file` naming: a file with a bad value, a missing file, an unreadable file, a directory, a symlink, a UTF-16 file, a binary file with readable address, a relative path from `cwd`, `./` and absolute path | bad ones denied, clean allowed | as expected in every case |
| 6 | `env`, `sudo`, `timeout`, `X=1`, full path, `bash -c`, `xargs`, `find -exec`, `eval`, `$(gh ...)` in front of a sending `gh` | denied unless clean and alone | denied (not alone) |
| 7 | Command name from a variable (`$G pr comment ...`) | denied | denied |
| 8 | `curl`/`wget` to the GitHub API or uploads host, also upper case host; `curl` to another host | API denied, other allowed | as expected |
| 9 | `gh auth token`, `auth status -t`, `--show-token` | denied | denied |
| 10 | `git commit --no-verify` / `-n` / `-an` / `-nm` / `--amend -n` / `-m x -n`, `push --no-verify`, `--no-veri`, `merge --no-verify`, `--no-verify` before the subcommand; `-m 'run -n later'`, message text with "no-verify" | switches denied, message text allowed | as expected |
| 11 | `git -c core.hooksPath`, `config core.hooksPath` (any case, set, unset, read), `-C sub -c ...`, `GIT_CONFIG_GLOBAL=` and `GIT_CONFIG_COUNT=` as a prefix of the git command | denied | denied |
| 12 | Alias set by `git -c alias.x`, `config alias.x`, `config --add`, `config -f file`, `config set`, `--global`, `--system`, `include.path`, `includeIf`, `--config-env=alias...` | denied | denied |
| 13 | Private list directory named in a shell command: plain, `~`, `$HOME`, glob in a part of the path, quotes inside the name, `../`, `/proc/self/root`, variable pieces, `cd` into the folder, the folder's parent, the extra-list variable name, `ln -s` | denied | denied each time |
| 14 | Read, Grep, Glob, Edit naming the private list folder; Read of an ordinary file | list denied, ordinary allowed | as expected |
| 15 | Home-wide `find ~ -name`, `grep -r ~`, Grep with a home path and a glob, a path built with `printf` | named limit of the hook | allowed, as the docstring says |
| 16 | Hook input empty, not JSON, `{}`, missing `tool_input`, command with unbalanced quotes | denied (except `{}`, which names no tool) | as expected |
| 17 | Text sent split over quotes, second line of a body, listed name with spaces and punctuation between words | denied | denied (the listed name with dots inside a word was not found: the match allows punctuation between words only; noted below) |
| 18 | 9.9 MB clean file named by `--body-file`; same with an address at the end; 11 MB file; 300 files named in one command | clean allowed in 3 s, bad denied, 11 MB denied | as expected |
| 19 | Body argument of 10 KB, 60 KB, 200 KB, 500 KB (clean) | allowed | allowed, in 0.1 s, 0.2 s, 1.1 s and 4.9 s |
| 20 | Body argument of 2 MB, clean and with an address | would be checked | clean one denied after 30 s with "cannot be checked (TimeoutError)": fails closed, the time grows with the square of the size; GitHub's limit of 65 KB is far below |
| 21 | Scan made slow (sleeps 40 s), made to raise, file damaged, file missing, `merge_email.py` missing | denied | denied each time (30 s for the slow one) |
| 22 | Scan slow (3 s) with 8 hook calls in parallel, half clean half bad | clean allowed, bad denied, no mix up | `0,2,0,2,...` in 3.1 s |
| 23 | Private list: entry under 4 characters, undecodable, a directory, missing (extra variable) | first three denied, missing allowed with a warning | as expected |
| 24 | Read-only `gh pr view` with the scan broken | allowed (no text is sent) | allowed |
| 25 | `gh pr create --fill` | text comes from commits, which the commit hooks scanned | allowed (note) |
| 26 | Scan CLI `files`: clean tree, untracked bad file, symlink whose target holds a home path | 0, 1, 1 | as expected |
| 27 | `staged`: bad address, credential, home path + IP + phone together (three kinds named), clean | 1,1,1,0 | as expected, each kind reported once, no value printed (count of the value in output: 0) |
| 28 | `commits`: bad file in an old commit later removed, last commit only, real author address, real committer address, bad message, listed name as author name, non-no-reply address, private text in a file name, a rename to a private name, annotated tag text, binary file with an address, symlink target | all 1 except "last commit only" (0) | as expected |
| 29 | `message`: bad, clean, missing file | 1, 0, 1 | as expected (missing: "the check failed (FileNotFoundError)") |
| 30 | Scan outside a git repository; private list unreadable (mode 000) | refused | refused, no traceback |
| 31 | `install` in a throwaway repo with the list location redirected: hooks written, list created with mode 600; run twice; over a foreign pre-commit hook | ok, ok, refused | as expected |
| 32 | Real `git commit` through the installed hooks: bad staged file, clean, bad message | 1, 0, 1 | as expected |
| 33 | Real `git push` through the installed hook: clean, bad branch name, bad tag, new clean branch, branch delete, commit with a real author address | 0,1,1,0,0,1 | as expected |
| 34 | `git merge` bringing a file with an address | refused by pre-merge-commit | refused |
| 35 | Scan of the whole clone (`files`) and `commits base..HEAD` | 0 and 0 | 0 and 0 |
| 36 | CI file: runs the scan self-test, `files`, and `commits` on the new range | present | present |
| 37 | `board.py move AP-14 done` as the clone stands (compliance clear is for an older commit) | refused | refused, files changed after 14-compliance.md |
| 38 | Compliance, review and test all `clear/merge/pass` at HEAD, then `move`, commit, `ready` | moved, ready | moved, ready |
| 39 | Newest compliance record is `block` | refused | refused |
| 40 | No compliance record at all (plan clears kept) | refused | refused |
| 41 | Compliance result empty, `Clear`, `clear x`, `pass` | refused | refused each |
| 42 | `commit:` a short hash; a full hash that does not exist | refused | refused |
| 43 | A tracked file changed after; a new untracked file after | refused | refused |
| 44 | Text of a Definition-of-Done item edited after the checks | refused | refused |
| 45 | A newer plan than the last compliance-plan clear; a newer compliance-plan `block`; no compliance-plan record and `move` to in-progress | refused | refused |
| 46 | Retro with `result: fail` | refused | refused |
| 47 | A block record numbered with three digits (100) | refused | moved: the record glob takes two digits only (note, 100 records is far off) |
| 48 | `board.py --self-test` | passes | 25 tests ok |
| 49 | Abbreviated option `--no-ve`; attached `-calias.x=` form | would be a way around | git itself rejects both (ambiguous option, unknown option); not a way around |
| 50 | `git commit --no-verify` hidden in an alias set only through `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_0`, `GIT_CONFIG_VALUE_0` exported in a separate command (or the same command line before a `;`), then `git ci --allow-empty -m x` | denied | **allowed: hook returned 0 for `export ...` and for `git ci ...`. Replayed in a throwaway repo with the real installed hooks: the commit was made with an address that is not a no-reply address, and the git hook did not run.** The hook only denies `GIT_CONFIG*` written in front of the git command on the same simple command. |
| 51 | Write/Edit of `.git/config` or `.git/hooks/pre-commit`, `rm` of a hook | named limit ("changed or deleted git hooks") | allowed, as the docstring says |

## Decisions and open points

Failing case 50: the guard against switching off the git hooks (the last commit, "a git alias cannot carry a push past the checks") is not tight. An alias made with exported `GIT_CONFIG_COUNT/KEY/VALUE` variables, or `GIT_CONFIG_PARAMETERS`, in an `export` that is a command of its own, is not seen. The limits listed in the docstring do not name it. Either deny `export`/assignments of `GIT_CONFIG*` anywhere in the text, or add it to the named limits and let a maintainer decide.

Notes that do not change the result:
- `gh pr create --fill` passes the text of the commits unscanned by the hook; commits were scanned by the commit hooks already.
- A listed name with punctuation inside a single word (letters separated by dots) is not found; punctuation between words is.
- A clean body argument of megabytes is denied after 30 s (quadratic time); far above what GitHub accepts.
- Record numbers above 99 are not read by the board tool's glob.
- Any shell command that names the extra-list variable is denied by the hook, so tests written inside a shell command must use a script file.

## Workflow observations

A stale compiled copy of the scan module (same size, same second) made one parallel case look wrong until it was repeated; copies used for tests should delete `__pycache__` between rewrites.
