---
ticket: AP-55
stage: compliance-plan
role: compliance
result: clear
commit: b8b93d19402612094dda983c0b2c8d63b7556557
model: sonnet
tokens_out: total 28556
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Clear. The design touches no personal data, no credentials and no outside data. It adds one throwaway container with no
network and a read-only mount, and it prints group numbers, lengths and seconds only. No licence, platform term or money
is involved. Four notes for the build.

## What was done

Read the ticket and `runs/AP-55/06-plan.md`, and put the four questions to it.

1. **What does it touch?** `Lab.judge` (a number), the README, tests, one new script `ways.py`, a Git export of an old
   lab into a temporary folder, and a read of the show's checkout for the disk figure. No viewer chat, web page,
   credential or person. Game output enters only as a path length.
2. **Where does it end up?** The number goes to `out/<n>.json`, `story.jsonl`, `best.json` and `ideas.jsonl`, as 99999
   does today, and to the model's prompt as an integer (a wrong meaning, not a leak). Script output goes into the build
   record: group numbers, lengths, seconds, peak memory; no paths. The disk command prints free, image and critical MB only.
3. **Less?** Yes, and the plan does it: no migration of `best.json`, no new file kept, the container is `--rm`, the old
   lab folder is temporary and deleted, the image is never built or pulled.
4. **On failure?** A missing image ends with a plain sentence and exit 2. The script removes its container by name on
   error or Ctrl-C, deletes its temporary folder, and `timeout 1200` plus `--rm` cover a kill. A failed deploy build
   switches nothing. The ticket's wording that the lab is never the public container is honoured (own name, own run).

Licences and terms: nothing is added. Money: none; the disk command only reads.

## Evidence

- `python3 tools/check_private.py files`: run after writing this record; result in the final message.
- The disk command in the plan reads the show's checkout and writes nothing; it prints figures, not the home path.
- Container flags in the plan: `--network none`, `--cap-drop ALL`, `no-new-privileges`, `--read-only`, `:ro` mount,
  memory and process limits; the guards C1 to C3 test the argument list.

## Decisions and open points

Notes for the build, not blocks:

- Error text of `ways.py` (a missing image, a failed Git export, an exception from the walker) must not print the
  temporary folder, the home path or the clone path, because the build record and the stream show it. A traceback
  copied into the record needs the same care.
- `groups` and `check` print only numbers; keep it so if a leg is added, and describe the places by coordinates only,
  as the ticket does.
- The disk command's output goes into a run record: quote the figures, not the checkout path.
- The offset and caps are the plan's open question 1; no compliance view beyond that they keep 99999 reserved.

## Workflow observations

None for compliance.
