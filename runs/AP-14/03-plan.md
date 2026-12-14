---
ticket: AP-14
stage: plan
role: developer
result: done
model: claude-opus-5-5
tokens_in:
tokens_out:
started: 2026-12-14
ended: 2026-12-14
---

## Summary

One scan, `tools/check_private.py`, replaces `tools/check_emails.py` and is used by the git hooks, by CI and by a hook
on shell commands. A `compliance` agent looks at the plan and at the change; the board tool needs both its `clear`s.
Second version of the plan: takes in what `02-compliance-plan.md` asked for.

## What will be built

**The scan.** Kinds: email address that is not a no-reply or an example address; credential (known token forms,
private keys, passwords in an address, a value assigned to a name like password or token); home directory path; IP
address that is not loopback or reserved for documentation; international phone number; a value from the private list.

- `commits <range>`: author, committer and message of each commit, and the full content and name of every file
  version the range adds, so a value that a later commit removes is still found. Used before a push and in CI.
- `staged` and `message`: the same before a commit, for its files, its identity and its text.
- `files`: every file of the checkout.
- A finding names the file, the line and the kind, never the value. A file name that is itself private is not printed.
- There is no way to mark a finding as allowed inside a file. Tests put their examples together at run time.

**The private list.** A text file in the maintainer's configuration directory, outside every repository, readable by
its owner only, one value on each line. `install` creates it empty with an explanation; only the maintainer fills it.
The scan reads it locally and compares without regard to case, spaces and punctuation. It is never copied, hashed
into the repository or sent to CI, so CI cannot check it: the git hooks and the hook on shell commands do.

- Agents cannot read it: the file tools (Read, Grep, Glob) are denied its directory in the settings, and the hook on
  shell commands denies any command that names the directory or the file. A test tries `cat`, `grep -f` and a `cd`.
- Entries are plain text, never patterns. An entry too short to be useful is refused by its line number.
- A finding says "a value from the private list", not which one. No message and no traceback shows an entry, a match
  or the text of a command.
- When the list is missing or empty, every run of the scan outside CI warns about it. The second look notes whether
  the list was there.

**Text for GitHub.** A hook on shell commands. `gh` commands known only to read pass. Any other `gh` command must be
alone and fully written out; its text and every file it names are scanned. It is denied when text comes from a
variable, another command, standard input, an editor or a file that cannot be read. A `git commit` or `git push` that
switches the git hooks off is denied as well.

**The gate.** `tools/board.py` refuses to move a ticket to in-progress, in-review or done without a
`NN-compliance-plan.md` that says `clear`, and to done without a `NN-compliance.md` that says `clear` for the present
code, under the same rules as review and test.

**Kept from AP-15.** Its tests move to the new scan, so that no kind it finds is lost.

## Data this touches

- Reads: the files and commits of this repository, the text of `gh` commands, the maintainer's private list.
- Writes: nothing but findings without values, on the terminal and in the CI log, and the empty private list.
- Sends: nothing. Standard library only, no service, no account, no cost, no third-party code.
- On failure: input it cannot read is refused with the kind of error only, never the content.

## Limits, to be named in the files

- A pattern finds forms, not meaning: a name that is not on the list, or text inside a picture or an archive, is not
  found. That is what the agent's second look is for.
- CI checks every kind but the private list.
- The hooks stop mistakes. A script can still send what it likes.
