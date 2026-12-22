---
ticket: AP-55
stage: compliance
role: compliance
result: clear
commit: 083b7a8ec3dbb7c1b36f2ff3542f5be1cfc641f8
model: sonnet
tokens_out: total 34069
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Clear. The change moves one number (`left`) and adds a script that runs the lab in a throwaway container without network.
No personal data, credential, outside data, licence or money is involved, and what the script and the record print is
group numbers, lengths, seconds and memory. Three notes.

## What was done

Read the ticket, `07-compliance-plan.md`, `09-build.md` and `git diff base...HEAD` (lab.py, ways.py,
seen_to_fail_judge.py, test_show.py, README, CHANGELOG, STATUS, the records). Ran the commit check and searched the added
lines for home or temporary paths, network addresses, mail addresses, images, logs and environment files: none.

The four notes of the first look were done:

- `ways.py` prints fixed words only for a missing image, a failed Git export or a crash (stderr goes to nowhere, exit 2 or
  3); no temporary folder or home path is printed. The build record quotes no traceback.
- `groups` and `check` print numbers only; places are map coordinates of the game level.
- The disk figure in the record is megabytes only, no checkout path.
- Container: `--rm`, `--network none`, `--cap-drop ALL`, `no-new-privileges`, `--read-only`, the lab mounted `:ro`, memory,
  process and time limits, its own name (never the public lab); it removes itself by name on interrupt. The temporary Git
  export is deleted by the context manager.

## Evidence

- CI run 50902883066: green on this commit.
- `python3 tools/check_private.py commits base..HEAD`: no finding; the warning that the private list is missing is the normal one.
- `python3 tools/check_private.py files`: run after writing this record; result in the final message.
- New places where data is written, sent or shown: none. The number goes where 99999 went already (`out/<n>.json`,
  `story.jsonl`, `best.json`, the agent's prompt as an integer). No new file is kept.

## Decisions and open points

- Notes, not blocks: the ticket's last condition (room check on the day of the merge, estimate above the monitor's
  critical level) is still open; the build record says about 4852 MB were free against 4934 MB needed, so at that moment
  the merge must wait. That is the ticket's own rule and a matter for the reviewer and the merger, not a leak.
- `ways.py` reads Git history of this repository (`git archive` of a public commit): nothing private.
- Nothing is added that needs a licence; no money is spent.

## Workflow observations

None for compliance.
