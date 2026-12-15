---
ticket: AP-34
stage: plan
role: developer
result: done
model: claude-opus-5-5
tokens_in:
tokens_out:
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The GitHub command line tool keeps its login token as plain text in its configuration folder. Two layers stop an
agent from opening it by mistake: deny rules in `.claude/settings.json` for the file tools, and a new pattern in the data
hook (`.claude/hooks/private_data.py`) for every tool, the shell included, with a denial message of its own.

## What the guard must stop

Known good is allowed; only the login's folder and the names that lead to it are denied.

1. **The file tools.** `Read(~/.config/gh/**)` and `Edit(~/.config/gh/**)` join the deny list in
   `.claude/settings.json`, next to the rules for `credentials/` and the private list.
2. **Every tool the data hook sees** (Bash, Read, Grep, Glob, Edit, Write, NotebookEdit). A new pattern, checked before
   the private-list pattern, denies a call when a path it names or its shell text holds:
   - the folder `.config/gh`, however the home directory is written (`~`, `$HOME`, an absolute path), with any number
     of slashes, followed by the end of the word or a `/`; `.config/ghostty` and other folders do not match;
   - `GH_CONFIG_DIR`, the variable that moves that folder, so a command cannot point `gh` or `cat` at a copy;
   - the file name `hosts.yml` (or `hosts.yaml`) as a word of its own, so a search such as a `find` by name through the
     home directory, or a Glob for that name, is denied too. The reason for this entry on a deny list: the name is
     what a search for the token file would use, and nothing in this repository has a file of that name.
   The message is "the GitHub login's token is not read by an agent; `gh auth status` shows the login without it",
   not the private-list message.
3. **Still allowed:** `gh auth status` (it masks the token), every other `gh` read the hook already lets through,
   `cat ~/.config/other/file`, a folder whose name only starts with `gh`, and text about the folder written with the
   Write or Edit tool into a repository file (the hook checks the path of a file tool, not its content).

## What it does not stop, and what covers that

As the hook's docstring says for the private list, its job is to stop mistakes, not a deliberate way around it:

- **A path put together at run time** by a script or another program (Python's `open` on a joined path, a variable
  filled from another command). Partly covered already: the existing pattern denies a `$` or a file pattern in the part
  of a path after `~/` or `.config/`. Otherwise covered by the decision
  `docs/decisions/2026-12-14-what-the-command-hook-is-for.md`: what stops that is an agent without the access (AP-4,
  AP-8), for example one that runs as a system user who cannot read the login's folder.
- **A search for the token's content** through the whole home directory (`grep -r` for a token prefix). Not covered by
  this hook; the same decision applies. If the token were printed and then sent or committed, `tools/check_private.py`
  finds the `github_pat_` prefix in commits, pushes and text sent with `gh`.
- **`gh` itself** reads the file when it runs; that is its job and prints nothing secret except through `gh auth token`
  or `gh auth status --show-token`, which the hook already denies.

## How each check is first seen to fail

1. Add tests to `tools/tests/test_check_private.py` before changing the hook or the settings:
   - a test that the deny list of `.claude/settings.json` holds both new rules;
   - a test that the hook denies, with the new message and without the private-list message, shell commands
     (`cat`, `cd`, `ls`, `grep`, `GH_CONFIG_DIR=...`, `find ~ -name hosts.yml`, an absolute path, doubled slashes) and
     Read, Edit, Write, Grep and Glob calls naming the folder or the file name;
   - a test that `gh auth status`, `cat ~/.config/ghostty/config` and `ls ~/.config/other` still pass.
2. Run the suite against the unchanged hook and settings; record that the deny tests fail and the allow test passes.
3. Change the settings and the hook; run the suite again and record that it passes.
4. Run what CI runs: `tools/board.py --self-test`, the usage-guard tests, `board.py validate` and `export`,
   `check_private.py --self-test`, `check_private.py files`, and `check_private.py commits` on the new commits.

No test opens the real token file: the hook only reads the text of a call, and the tests feed it text.
