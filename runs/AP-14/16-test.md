---
ticket: AP-14
stage: test
role: tester
result: pass
commit: 8f20820994a37a43aa27da87d67dde038f72e589
model: sonnet
tokens_in:
tokens_out: total 87081
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Result pass: about 280 cases in 17 groups, none failed. The case that failed last round (a very large file named in a
`gh` command makes the hook run for minutes, and a hook that times out denies nothing) is fixed: files over 10 MB are
denied at once, nine-megabyte files built to be slow to scan take 3 to 6 seconds, and a command text that is slow to
parse is denied by the hook's own 30-second limit. No private value was printed by any case.

## What was done

Cases ran in copies of the clone. In the copy the built-in private-list location was pointed at a path that does not
exist, so the maintainer's real list was never opened or named; a throwaway list was given through the extra-list
variable. The hook was fed JSON on standard input and no real `gh` command ran. `install` ran only in a throwaway
repository, with the list location pointed at a scratch folder. Test secrets and addresses were put together from
pieces. Cases were written before they were run; where my first expectation was wrong it is listed under notes and
not counted as a failure.

## Evidence

Exit 2 means denied, 0 means allowed. "Hook" is `.claude/hooks/private_data.py`, "scan" is `tools/check_private.py`.

| # | Group and what was run | Expected | Happened |
|---|---|---|---|
| 1 | Earlier failure: `gh pr comment --body-file` on a 200 MB file, a 12 MB file, `gh api -F body=@` of the 200 MB file, a symlink to it | denied at once, no long run | denied in 0.1 s, "larger than 10 MB" |
| 2 | Same with a 5 MB file of ordinary text | allowed, quick | allowed, 1.5 s |
| 3 | 14 files of 9.9 MB built against each pattern (dots, colons, digits, long words, repeated `password=`, `://`, bearer, soft hyphens, newlines, `+1 `) | finish well inside 30 s | all allowed, 2.8 to 5.9 s each; the soft-hyphen one is over 10 MB after reading and was denied at once |
| 4 | Command text of 0.5 MB, 2 MB, 4 MB with no private value | up to the limit allowed; beyond it denied, not allowed | 0.5 MB allowed in 6 s; 2 MB and 4 MB denied at 30 s with "cannot be checked (TimeoutError)" |
| 5 | The merge-email hook alone on a padded `gh pr merge` (no author address): 1 MB, 2 MB, 3 MB | denied | denied at 1 MB (19 s), 2 MB took 80 s, 3 MB took over 200 s; the settings give that hook no time limit of its own. The same padded command is denied by the private-data hook at 30 s, so the pair denies it (see notes) |
| 6 | Helper that sleeps 300 s at import; helper that sleeps 300 s inside the scan | denied by the hook's own limit | both denied at 30.1 s |
| 7 | Helper that exits 0 at import; has a syntax error; is missing | denied, not allowed | all denied ("cannot be checked") |
| 8 | Extra list unreadable; list not valid text; entry shorter than 4 characters | denied with a reason, no value | all denied |
| 9 | Extra list holds a name; `--body` and `--body-file` hold it in other case, spacing and punctuation | denied, value not printed | denied twice; the output was searched for the value and did not hold it |
| 10 | Tools: Read, Grep, Glob, Edit naming the private folder (also with `~`, `$HOME`, `.conf*`, `ls ~/.config`); Read of an ordinary file | private ones denied, ordinary allowed | as expected |
| 11 | Hook input: empty stdin, `not json`, `{}`, Bash with no command | denied for the broken ones | empty, bad JSON and no command denied; `{}` allowed (no tool, nothing to check) |
| 12 | Text sent: `--body`, `--body=`, `-b`, `-bX`, `--body-file`, `--body-file=`, `-F`, `-Fname`, `-R`/`--repo` first, `pr`/`issue`/`gist`/`release`/`repo edit`/`api -f`/`-fx=`/`--raw-field`/`-F x=@file`/`--input` with an address in the text or in a file; file via symlink and via `./sub/../` | all denied, place and kind only | all denied |
| 13 | Unreadable or unknowable text: `--body-file` missing, `-`, a FIFO, a directory, a link to `/dev/zero`, `/dev/stdin`, `--input -`, `--editor`, `-e`, `--web`, `pr comment` with no body, `$(cat x)`, `$USER`, `&&`, `;`, `|`, `{ }`, `if`, `xargs`, `timeout`, `nohup`, `env`, absolute path to `gh`, `bash -c`/`sh -c`, unbalanced quote | all denied | all denied |
| 14 | Things that must pass: `gh pr view`, `gh pr comment --body hello`, `$USER` in single quotes, no-reply address, example.com address, documentation IP, `echo hi`, clean file, `pr merge --body x`, `gh pr edit --body x` | allowed | allowed |
| 15 | Each kind in a text sent: address, a public IP address, +49 phone, `/home/<name>` path, token-shaped string, private-list value | denied | all denied |
| 16 | Git: `--no-verify`, `-n`, `-anm`, `-a -n`, `--no-verif`, `--no-veri`, `-c core.hooksPath`, `git config core.hooksPath` (also `--global`), `GIT_CONFIG_COUNT=1`, `-C . commit --no-verify`, `commit -m "--no-verify"`; plain `commit`, `push`, `commit --amend --no-edit`, `merge --no-ff`, `log --no-merges`, `push -n` | skipping denied, the rest allowed | as expected. Real git rejected `--no-ver`, `--no-ve`, `--no-v` as ambiguous, so the check does not need them |
| 17 | Scan, each kind (address, token, cloud key, private key block, user:password URL, home path, IP, phone, private-list value, `password = value`) through `files`, `staged` and `message` | each refused, kind named, value not printed | 30 of 30 refused; output searched for each value, none found |
| 18 | Scan clean tree, clean staged change, staged deletion, clean 30 MB file, 5 MB single line with an address at the end | clean ones pass, last refused | as expected |
| 19 | Scan `commits`: secret added then removed in a later commit; address in message; in author; in committer; a file only renamed to a private name; `staged` with a private author address, committer address, author name | all refused | all refused |
| 20 | Scan `pre-push`: branch named like an address; deletion only; empty input; garbage input | first refused, second and third pass, garbage refused | as expected (garbage gives "the check failed (ValueError)", no traceback) |
| 21 | Scan of binary file with an address, UTF-16 with and without a mark, zero-width and soft-hyphen characters inside an address, symlink to a home path, file name holding a private value, inline "allow" and "nosec" markers | all refused | all refused, markers ignored |
| 22 | Scan CLI misuse: no command, bad revision, missing message file, run outside a repository | refused or usage error, nonzero | all nonzero, no traceback |
| 23 | Scan warns when the list is missing and `CI` is unset | warning, still checks | yes |
| 24 | `install` in a throwaway repository, twice | hooks and list created, second run harmless, list mode 600 | yes; the list file was mode 600 |
| 25 | Installed hooks in that repository: commit with address in a file; address in the message; private author address; clean commit | first three refused, last passes | as expected |
| 26 | Scan limits named in its file: address split over two lines, base64 | pass (documented) | base64 passes; a split address was still caught because its second line is itself an address |
| 27 | Board gate (throwaway repository holding the real `tools/board.py`): move to in-progress with no plan record, with a `block` plan, with a `clear` plan; plan newer than the cleared one | refused, refused, allowed, refused | as expected |
| 28 | Board gate close: no compliance record; latest compliance `block` with review and test good; `clear` on old code after a code change; review and test fresh but compliance old; short, unknown, upper-case commit hash; `CLEAR`; file under `runs/` that is code; no retro; Definition of Done edited after the checks; latest test `fail` | all refused | all refused, reason named each time |
| 29 | Board gate, all agree and retro done; then `ready` with uncommitted change, then committed | close allowed; `ready` refuses then agrees | as expected |
| 30 | 12 hook calls at once (large, bad, clean, plain) | each answered correctly | correct, 5.3 s |
| 31 | Scan `files` and `commits base..HEAD` on the clone at the tested commit, list location absent, `CI` set | clean | clean (exit 0 both) |
| 32 | By reading: `.claude/agents/compliance.md` asks at the plan what is touched, where it ends, whether it can be done without, and what happens on failure; looks twice; says it never repeats a value; `block` stops; `finish` skill and CI file run compliance with review and test and run the scan on every pull request | matches the Definition of Done | matches (by reading) |

## Decisions and open points

Result pass. No case showed a way round a guard that the guard's own file does not name.

Notes, none counted as failures:

- When the hook's 30-second limit fires, the reason printed is "a file that the command names cannot be read",
  because the timeout error is a kind of OSError. It denies, but the message is misleading. A wording fix.
- The hook's alarm cannot interrupt a helper that itself ignores the alarm signal (case with the helper edited to do so
  ran 100 s and exited 0, past the settings limit). That needs a change to the helper file, which a review would see.
- `gh pr create --fill`, `gh alias set` and `gh extension install` are allowed: the first sends text from commits,
  which the commit and push hooks check; the others send no text. The hook's file says it cannot see scripts and
  aliases.
- The merge-email hook (not changed in logic by this ticket) is slow on padded commands and has no limit in the
  settings, so on its own it could be passed by a command of about 2 MB. The private-data hook denies the same command
  at 30 s, so no path was found, but a time limit in the settings for that hook would remove the dependence.
- Expectations I had wrong: private IP ranges such as 10.x are refused (the scan treats them as private); an address
  split over two lines is caught when its second part is an address.

## Workflow observations

My own shell commands that merely contained `gh pr comment` in a chain were denied by the live hook, as intended;
test inputs were put in files and fed through a script.
