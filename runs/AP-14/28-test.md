---
ticket: AP-14
stage: test
role: tester
result: pass
commit: 27a33b7e4bb42e29964bc55d82d48f239b88af25
model: sonnet
tokens_in:
tokens_out: total 60276
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Result pass: about 270 cases, none failed. The earlier failure (a `gh` alias carries text past the check) is closed: a `gh` command that is not in READS or SENDS is denied, so `gh alias`, `gh extension`, `gh config` and a bare alias name are refused.
Ten of my expectations were wrong or fall outside the hook's job as the decision names it; they are notes (below), not failures.
No private value was printed by any case.

## What was done

Cases were written first and run in copies of the clone. In the copy the built-in private-list location was pointed at a path that does not exist, so the maintainer's list was never opened or named, and `install` ran only in a throwaway repository with a scratch list. The hook was fed JSON on standard input; no `gh` command was sent. Private-looking values were put together from pieces. Guarded text was written into script files.
Earlier failed case first: 19 `gh` forms of alias, extension and unknown commands, then the rest.

## Evidence

Exit 2 means denied. "Hook" is `.claude/hooks/private_data.py`.

| # | Case (what was run) | Expected | Happened |
|---|---|---|---|
| 1 | Earlier failure: `gh alias set` (plain and `--shell`), `gh alias list`, `gh pc`, `gh pc --body-file=f`, `gh extension install`, `gh config set`, `gh codespace`, `gh co`, `gh gist create -`, `gh -R o/r alias set`, `--repo`, `--hostname`, `-R=`, `--`, after `GH_FOO=1`, after `env`, by absolute path | denied | all denied |
| 2 | Normal `gh`: `pr view/list/checks/status/ready/close/edit/create/merge/comment --body`, `issue create`, `run list`, `release create`, `repo view`, `search`, `api` read, `--version`, `help`, `auth status`, `label create`, `workflow run`, single-quoted `$X` | allowed | all allowed |
| 3 | `gh auth token`; address in `--body`, in `--title`, in `api -f`; `api --input` of a missing file; pipe into `--body-file -`; `&&` before `gh`; `"$X"`, `"$(date)"`, glob in `--body-file` | denied | all denied |
| 4 | Unknown git commands: `ci`, `co`, `st`, `difftool`, `filter-branch`, `hook`, `send-email`, `credential`, `fast-import`, `replace`, a made-up name, after `-c alias.x=commit`, after `-C .`, `--no-pager`, `--git-dir=` | denied | all denied |
| 5 | 62 normal git commands (status, diff, log, add, commit -m, -am, --amend --no-edit, push, push -u, push -n, pull --rebase, fetch, checkout -b, switch, restore, stash, rebase, merge --no-ff, merge -n, cherry-pick, revert, tag, branch, worktree, reset, show, blame, grep, remote, mv, rm, clean, config get, submodule, bisect, clone, reflog, gc, apply, format-patch, notes, ls-remote, cat-file, `-C dir commit`, `-c user.name=x commit`, `commit --message=-n`) | allowed | all allowed |
| 6 | Skipping the git hooks: `--no-verify` on commit, push, merge, rebase, cherry-pick; `-n`, `-an`, `-sn`, `-qn`, `-nm`, `-ean`, `-vn`, `--amend -n`; `--no-verif`; `--no-verify=x`; `-c core.hooksPath` (three spellings); `config core.hooksPath`, also `--global`; `-c alias.c=commit c`; inside `rebase -x`/`--exec`; `commit -m x -n`; after `-C .` | denied | all denied |
| 7 | Options the shell puts together: `$'--no-verify'`, `--no-$X`, `${X:--n}`, `-$X`, `$'-n'`, `"--no-ver""ify"`, `--no-ve''rify`, `--no-v\erify`, `-\n`, `'-n'`, `"-n"`, `push --no-ver''ify` | denied | all denied |
| 8 | `git commit -m "$MSG"`, `git add $F`, `git log $(git rev-parse HEAD)` | allowed | allowed |
| 9 | Variables that set git up: `GIT_CONFIG_COUNT=`, `export GIT_CONFIG_GLOBAL=`, `GIT_DIR=`, `GIT_EXEC_PATH=`, `GIT_TEMPLATE_DIR=`, `GIT_CONFIG_PARAMETERS=`, `HOME=` as prefix, after `env`, in `export` | denied | all denied |
| 10 | `GIT_TRACE=1 git status`, `echo $HOME`, `cd ~ && ls`, `ls MYHOME=1` | allowed | allowed |
| 11 | `git ci` hidden in `bash -c`, `sh -c`, `xargs`, `timeout`, `$(...)`, backticks, `find -exec`, after `&&`, `;`, newline, in `if`, `( )`, `{ }`, via `sudo`, `env -i`, `command`, `nice -n 5`, `nohup`, absolute path, quoted name; `commit -n` in several of the same | denied | all denied |
| 12 | Private list: `cat`, `ls ~/.config`, glob `~/.con*/agent*/v*`, `$HOME/...`, `grep -r ~/.config`, `$XDG_CONFIG_HOME`, `cd` then `cat`, `python3 -c open(...)`, `ls ~/.confi?`; tools Read (with `~` and a home path), Grep, Glob, Edit, Write, NotebookEdit | denied | all denied; `ls ~/work`, `cat docs/config.md`, Read of the README allowed |
| 13 | Hook input: empty, `not json`, `null`, `[]`, Bash with no command, command that is a number | denied | all denied |
| 14 | Slow helper (300 s at import) with six hooks started at once: two `gh` sends, a `gh` alias, `git commit`, `gh pr view`, `git status` | sends and the alias denied by the hook's own 30 s limit, the others unaffected | sends denied at 30.1 s ("cannot be checked"), alias denied at once, the rest allowed |
| 15 | Helper that exits 0 at import, with two `gh` sends | denied | denied |
| 16 | Real git in a throwaway repository with the installed hooks: clean commit; private author address by `GIT_AUTHOR_EMAIL`, by `GIT_COMMITTER_EMAIL`, by `-c user.email`, by `--author`; address in the message | clean passes, others refused with place and kind only | as expected; no value printed |
| 17 | Same repository: a commit with a private author made with the hooks skipped, then a push to a local bare repository; a file with an address committed with the hooks skipped, then pushed; a bad commit in the middle of two, removed in the last, then pushed | each push refused, nothing reaches the remote | all refused, remote unchanged |
| 18 | `tools/board.py move AP-14 done` with code changed after the compliance record; with the compliance record set to `block`; with a plan newer than the plan clearance; with the plan clearance missing or `block` | refused each time with the reason | all refused |
| 19 | `tools/board.py validate`; `python3 -m unittest discover -s tools/tests` | valid; pass | 20 tickets valid; 70 tests OK |

## Decisions and open points

Notes, not failures, since the hook "stops mistakes" and a deliberate bypass is a note (decision `2026-12-14-what-the-command-hook-is-for`):

- Not denied, and only a way around the hook: a bare variable carrying the option (`git commit $OPT`), `GIT_SSH_COMMAND=` as a prefix, a Glob whose pattern is a wildcard in the name of the private folder (`agent-percent-pri*`), a shell function that wraps git.
- Denied although harmless (too strict, rarely needed): `git whatchanged`, `git bundle`, `git commit -m x -- -n` (a file named `-n`).
- `git am -n` is allowed. It skips the hooks of `am`, which are not the commit and push checks, so I did not count it.
- My wrong expectation: `GIT_AUTHOR_EMAIL=... git commit` is allowed by the hook, and the commit hook then refuses it; the scan, not the hook, does that.

## Workflow observations

The hook denied my own commands whenever the text held the names of git-setting variables or the skipping option, even inside a heredoc that writes a script file; writing the script with the file tool worked, as the message says.
