---
ticket: AP-14
stage: compliance-plan
role: compliance
result: block
commit: ee9fa8f698334e580533b510447574b9a66deafd
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 50524
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Verdict: `block`. One thing must change before the build: the plan protects the maintainer's private list only against
the file tools, and a shell command could still print it on the stream.
The rest of the design is sound: it sends nothing, adds no dependency, costs nothing and prints no values.

## What was done

Read `board/*/001-AP-14.md`, `runs/AP-14/01-plan.md`, the decision `docs/decisions/2026-12-14-compliance-and-security.md`,
`.claude/settings.json`, and the agent definition. No code exists yet; this look is of the design only.

## Evidence

The four questions, for each kind of data.

**Personal data (addresses, phone numbers, home paths, names on the private list)**
1. Touched: the files and commits of the repository, the text of `gh` commands, the private list.
2. Ends up: findings go to the terminal (which is on the stream) and the CI log, and name file, line and kind only.
   Nothing is written to files, history, the website or another company. File names that are themselves private are
   not printed. This is the right shape.
3. Less: the design already keeps the private list outside every repository, never hashes or copies it into CI. It
   cannot do with less, since the list is the only way to find a name.
4. On failure: the plan says unreadable input is refused with the kind of error only. Needs one added line, see
   change 2.

**Credentials (tokens, keys, passwords)**
1. Touched: the same inputs; the scan recognises token forms, keys, passwords in addresses and assigned values.
2. Ends up: only as "file, line, kind" in terminal and CI log.
3. The scan holds no credential itself and calls no service.
4. A secret in a command's arguments is already a stream risk (rule 1); the GitHub hook scans the text of `gh`
   commands, which helps. A blocked command's text must not be echoed in the denial message, see change 2.

**Data from outside (viewers, web pages, games, other services)**
1. Touched: text of `gh` commands may carry text derived from outside; the scan treats it as data and only
   matches patterns. No outside text reaches an instruction position.
2. Ends up: nowhere new.
3. Nothing to reduce.
4. Denial of text it cannot read is fail-closed. Good.

**Licences and money.** Standard library only, no account, no service, no cost, no third-party code. Nothing to
doubt.

**The gap that blocks.** Plan section "The private list" says "Agents are denied reading it with the file tools".
The existing deny rule is `Read(./credentials/**)`, and `Read` is a file tool only. `cat`, `head`, `grep -f`, `less`
or a script run through `Bash` read the file just the same, and what they print is on the stream and in the logs. The
list holds exactly the values this ticket exists to keep out. The plan names no guard for the shell.

## Decisions and open points

**Must change (block):**

1. Extend the denial of reading the private list to the shell: the hook on `Bash` commands (the same one that guards
   `gh`) denies any command that names the list's path or its directory, in addition to the file-tool deny rule on
   `Read`, `Grep` and `Glob`. The DoD line "The maintainer's private values ... are kept outside the repository"
   should be checked against this: outside the repository is not enough while a shell can print it. A test seen to
   fail first is needed for it (a `cat` of the list is denied).

**Must be written into the build (not blocking, to be checked at the second look):**

2. Messages never carry values: a denial or error message must not echo the command text, the matched text, the
   line content or a list entry; and no traceback may be shown that holds such a value (for example an error from
   compiling a list entry as a pattern, or a decoding error that quotes bytes). Treat list entries as plain text,
   never as a pattern.
3. A finding must not reveal which list entry matched beyond the kind ("private list"), so that a log does not
   become a way to read the list one entry at a time.
4. When the list is missing the scan "says so and goes on". On a machine where the list was never created (the
   development server, a fresh clone), the one check that finds names is then silently off. The hooks should say
   so loudly on every run, and the second look of each ticket should record whether the list was present when the
   scan ran.

**Notes (not blocks):**

- CI cannot check the private list by design; the local hooks do. Accepted by the decision in the plan, and the
  limits section names it. Keep that sentence in the README of the tool.
- Matching "without regard to spaces and punctuation" can give false matches for short entries; the install text
  should tell the maintainer to avoid very short values. A false match is a stop, not a leak.
- Text in pictures and archives, a name that is not on the list, and a script that sends text without `gh` remain
  outside what a pattern can find. The plan names these limits; the second look must cover pictures and logs by
  eye.
- `tools/check_emails.py` is replaced; its tests must carry over to the new scan so AP-15's kinds are not lost.

## Workflow observations

The plan states what the agent reads of the list ("file tools") in a way that matches the current deny rule, which
makes the shell gap easy to miss. Worth a line in the compliance agent's list of questions: "who and what can read
this, including through the shell".
