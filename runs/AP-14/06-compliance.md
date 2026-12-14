---
ticket: AP-14
stage: compliance
role: compliance
result: clear
commit: b03f03f48c287e256030b3f2ca93e31d54c8898b
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 35137
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Verdict: `clear`. The change does what both plans asked. It sends nothing, adds no dependency and costs nothing. Its
output names place and kind only. One condition stays open for the maintainer: the private list was **missing** when
the scan ran, so the check for names was off in this look.

## What was done

Read the ticket, `02-compliance-plan.md`, `04-compliance-plan.md`, `05-build.md` and the diff `base...HEAD`
(`tools/check_private.py`, `.claude/hooks/private_data.py`, `.claude/settings.json`, the CI file, the agent, the AP-15
records). Ran `python3 tools/check_private.py commits base..HEAD` and `files`. The `install` command was not run.

## Evidence

- Scan of the commits: exit 0, no finding. Scan of the files: exit 0, no finding. Both printed the warning that the
  private list is missing or empty. **So no name, street or the like was checked in this look.**
- No pictures or archives in the diff. Commit identities: no address that is not a no-reply address.
- Block of the first look (the shell could print the list): closed. The hook denies any tool call that names the
  list's directory, including glob and variable forms; the deny rules cover `Read` and `Edit`. Seen working: a command
  of this look that merely named the directory was denied. Tests exist and each is shown to fail with its check off
  (`evidence/each-check-off.txt`, "reading the private list": 1 test fails).
- Condition 2 (no value in a message): findings are "place, line, kind"; a file name that is private is not printed;
  list entries are escaped plain text, never patterns; unexpected errors print only the error class; the hook's denial
  does not repeat the command.
- Condition 3: a finding says "a value from the private list", never which entry.
- Condition 4: every run outside CI warns when the list is missing or empty (seen above).
- Short entries: refused under 4 letters or digits, and the list's own help text says so.
- The list is created with mode 0600 in a directory with mode 0700 (read in code; `install` not run).
- New places where data goes: none. Findings go to the terminal and the CI log as place and kind. No network call, no
  third-party code, no account, no money. Licences: standard library only.
- The AP-15 records changed only by replacing six made-up addresses with reserved example domains: nothing real.

## Decisions and open points

No block. Notes:

- **For the maintainer:** the private list is empty or missing. Until it is filled, names and streets are not checked
  by any hook or in this look. The ticket's "private values are not published" holds only for the other kinds until then.
  This is already named in the build record and STATUS.
- Limits that remain, named in the tool's text: CI cannot check the list; text inside pictures, archives or base64;
  a script that sends text by itself; the hook is a stop for mistakes, not a wall (a command put together from
  pieces can still reach the list or `gh`).
- `Grep` is checked by its path argument only, not by its pattern. A search that names no path cannot reach the list
  through the hook unless the search root includes it; accepted as the same class of limit.

## Workflow observations

My own check of the list's presence used a command that named the directory; the hook denied it. That confirmed the
guard, but a future look should learn the list's presence from the scan's warning, as done here.
