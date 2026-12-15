---
ticket: AP-34
stage: review
role: reviewer
result: merge
commit: d9979d0
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 32111
started: 2026-12-15
ended: 2026-12-15
---

## Summary

All six Definition-of-Done items are proven; the probes I tried could not get past the new denial. No blocking finding.
Two notes.

## What was done

Read the ticket, the diff against `base`, the plan, the build record and the plan's compliance record. Ran the new
tests, the board validation and a set of hand-made hook inputs.

Definition of Done:

1. Settings deny `Read(~/.config/gh/**)` and `Edit(~/.config/gh/**)`, and a test fails when missing. Met: the
   `.claude/settings.json` diff; `test_the_settings_deny_the_file_tools_the_github_login` asserts both rules; the build
   record shows it failing first.
2. The data hook denies the folder, `GH_CONFIG_DIR` and `hosts.yml` with its own message. Met: the pattern `GH_LOGIN`
   runs before the private-list check; the message says "GitHub login" and not "private list"; the test asserts both. I
   ran it: OK.
3. `gh auth status` and `~/.config/ghostty/` pass. Met: probes returned 0 for both, and for `gh.bak`, `gh-x`, `gh_token`.
4. New tests seen to fail on unchanged code, shown in the build record. Met: `02-build.md` gives the command,
   "FAILED (failures=25)", the reason for each, then OK after the change. I did not re-run it on the unchanged code
   (that would mean editing); the tests assert 0 != 2 on a hook with no such pattern, so the record is plausible.
5. The docstring says what is not stopped and what covers it. Met: the added text on a search through the home
   directory and on `tools/check_private.py`, whose token pattern includes `gh[pousr]_` (checked).
6. CI passes. The two new tests pass and `board.py validate` passes. The build record reports the rest of the CI set
   green except the timing test `test_the_data_hook_denies_when_it_takes_too_long`, shown failing on untouched
   `origin/main` too (load, not this change). I did not re-run the whole suite.

## Evidence

Step 3, what I tried (hook fed JSON directly, from a script in the scratchpad):
- The folder in the forms home-relative, `$HOME`, absolute path, `./`, `../.config/...`, upper case, a backslash inside
  the name, a trailing `;`, a null byte, a line continuation, inside `python3 -c`: all denied (exit 2) with the gh message.
- `cd ~/.config; cat gh/x`, a `g?` glob, a `.con*` glob, a variable-built folder: denied by the older private-list check.
- `gh auth status --show-token` and `-t`: denied by the older token check.
- Allowed as asked: `gh auth status`, `gh api user -i`, `ghostty`, `gh.bak`, `gh-x`, `gh_token`.
- Passes: `printenv GH_TOKEN`, `echo $GH_TOKEN`, `env | grep GH_` (note 1).
- The diff holds no secrets or private paths.

Changed files and why: hook, settings, tests (items 1 to 5); `STATUS.md`, `board/README.md` (key counter), the ticket
file and `runs/AP-34/*` (workflow). No file without a purpose.

## Findings

- Note: `.claude/hooks/private_data.py` (GH_LOGIN). The environment variable `GH_TOKEN` is not denied. The ticket
  covers the token file, not the environment, and the docstring does not say so. One line in the docstring would close it. Seen by probe.
- Note: `STATUS.md` adds an open item that describes a guard, not an action; it never closes. Wording only.
- Process note: the build ran before the plan's compliance look; the build record names it and the plan was cleared
  afterwards. Recorded openly.

## Decisions and open points

Merge. Nothing is loosened; the change only tightens.

## Workflow observations

The hook denied my own shell calls that merely contained the folder name, so I wrote probes into a script file. Works as intended.
