---
ticket: AP-14
stage: review
role: reviewer
result: merge
commit: e1bb3529ce901586cb2c34688a54440450b5d2f8
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 44002
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Merge. Every Definition-of-Done item has proof, and I found no way round the hook or the scan that is not named as a
limit in their files. Notes: the compliance record is for an earlier commit, and two changed files belong to no item.

## What was done

Read the ticket, the diff `base...HEAD` without `runs/`, and build records 05 and 09. Ran the unit tests (67 ok) and
`check_private.py --self-test` (26 ok). Fed 35 commands to the hook as JSON on standard input. Ran the scan in
throwaway repositories with the list location redirected and a throwaway extra list. No real GitHub command ran.

## Definition of Done

- Compliance agent, two looks: `.claude/agents/compliance.md`, the `finish` skill, `docs/workflow.md`; records 02, 04 and 06 exist.
- Plan questions (touches, ends up, do without): in the agent file, first look.
- `block` stops the merge; the board refuses to close without `clear` on present code: `tools/board.py` (`latest`,
  `check_plan`, `check_records`), tests in `test_board.py`; `evidence/gate-tests-before.txt` shows them failing first.
- Never repeats a private value: agent file; scan and hook output named place and kind only (seen below).
- One scan for files, messages and authors, taking in AP-15: `tools/check_private.py`; `check_emails.py` is removed
  with no leftover reference; `install` sets the pre-commit, commit-msg, pre-merge-commit and pre-push hooks; CI job
  `private` runs the self-test, `files` and `commits`.
- Private list outside the repository, a match reported without its value: seen below.
- Text of a pull request or comment scanned before sending; text that cannot be read is denied:
  `.claude/hooks/private_data.py`, seen below.
- Each kind of finding has a test seen to fail first: `evidence/each-check-off.txt`, `evidence/round-2-tests-before.txt`.

## Evidence

- Hook, 35 commands. Denied: a missing body file, `$(...)` in a body, standard input, a GitHub API host in upper case or
  with a trailing dot (curl), `--no-verify`, `-n`, `hooksPath` through `-c` and `config`, pattern and variable paths
  leading to the private folder, an email or a phone number in a body, a send chained behind `&&` or `;`.
  Allowed: a clean body, read-only commands, `git commit -m`, `git push`.
- Scan with a throwaway list. Found: the entry with two spaces, with a zero-width character, with a tab, split over two
  lines, in UTF-16 without a mark, and as a file name; also a token, a home path, an IP and an email. No output held a value.
- A private name in a commit message, and in a commit author with a non-no-reply address: refused, kind named only.
- `install` in a throwaway repository: four hooks installed, list created with mode 600. A commit with an email in a
  file was refused by the installed hook; a clean commit and a push passed. `--no-verify` is denied by the hook of this
  repository, not by git itself (stated limit).
- Tests passed on the reviewed commit.

## Findings

- Note: `runs/AP-14/06-compliance.md` is for b03f03f. The reviewed commit changed code after it, so the board will
  refuse to close until a compliance record exists for the present commit. The gate works as designed; do that look next.
- Note: `STATUS.md` and `board/backlog/010-AP-4.md` (name check, coming server) belong to no Definition-of-Done item.
- Note: `--fill` on a pull request is allowed because its text comes from commits, which the commit scan covers.
  Scripts that call GitHub and aliases are not seen; the hook's file names these limits.

No blocking findings.
