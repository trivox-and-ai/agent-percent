---
ticket: AP-52
stage: compliance-plan
role: compliance
result: clear
commit: 176b9ba5b9e5b855e289d2b9b5df6eb2ce1b3179
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 29297
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The design reads the agent's own history, adds code and one line on the page, and sends nothing to anyone. No
money, no account, no new licence. The fixture of runs 4 to 7 may be committed under the conditions below.

## What was done

Read the ticket and `01-plan.md`; looked at `shown()` and its uses in `services/runner/agent/agent.py` and at the
runner README for any viewer-chat input. The other checkout's results were not opened by this look.

## Evidence

1. Touches: the agent's own `ideas.jsonl`, `story.jsonl`, `best.json`, the lab's answers; the model prompt (a `STUCK`
   block of at most 600 characters); one story event and one line and ring on the live page. No viewer chat or web page
   is read by the agent (no chat path found in the runner code); no personal data, no credential.
2. Ends up: results folder (git-ignored, as before), the page (texts made from fixed words by code, passed through
   `shown()`, written with `textContent`), the model's prompt (the same service as today). The only new committed data
   is the fixture. Nothing goes to another company beyond the model calls that already exist; the replay uses a
   stand-in model, so none.
3. Less: the fixture keeps only the listed fields, the stuck block is size-capped, and the replay runs `--network none`
   with its own lab name and port. Fine.
4. Failure: bad files are skipped or counted as missing, folders and pipes never block or crash; error text stays in
   the local log. Fine.
5. Licence and money: no new package, asset or service; the fixture holds routes (move orders) and the agent's texts,
   not the game's data files; the Freedoom notice rule is unchanged. No spend (0 model tokens in the replay).

## Decisions and open points

Question 4, the fixture: it may be committed. It is the agent's own text and moves, and the same fields are already on
the public page. Conditions for the build, checked in the second look:

- Only the fields the plan lists (`number`, `end`, `result`, `route`, `reached`, `left`, `better`, `died`, `tokens`,
  `idea`) plus `best.json`; no other field of the lines is copied (so no `reason`, `place` text, raw model answers,
  paths, host or container names).
- The copy is made by a script that selects fields (not a plain file copy), reads from the other checkout read only,
  and `python3 tools/check_private.py` runs on the fixture. The record shows the field list, not content.
- Texts in the fixture are the already-filtered ones (`shown()` output); no line from a log, stderr or the lab's raw
  answer files.
- The new `stuck` text and any ideas numbers shown on the page go through `shown()` as the plan says.
- Do not commit `level.json`, WAD data or lab output files; routes only.

Notes (not blocks): question 1, 2, 3 and 5 are the decider's. A real-model run, if wanted later, spends tokens and
needs no new approval beyond the existing budget.

## Workflow observations

None.
