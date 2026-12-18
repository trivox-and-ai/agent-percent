---
ticket: AP-64
stage: review
role: reviewer
result: merge
commit: 7b91780c560471eda589f7b60e76262c916cd81e
model: sonnet
tokens_in:
tokens_out: total 47039
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Verdict: merge, no blocking finding. The decision now records the maintainer's words and labels the rest as the
project's notes. The tickets are checkable against a stand-in, the ranks are justified, and the other board changes are
renames and append-only comments. CI run 50313190714 on this commit: success.

## Definition-of-Done items (the review questions)

| Item | Result | Proof |
|---|---|---|
| Decision records what the session says, no more; the rest labelled | Met | Each bullet under "Decision" matches the session's words (lent PCs, 200 GB, SSH to named hosts only, user setup, `ap-worker-info`, one key with public half shown, no address in the repository, vanishing workers). The key's existence was checked on this server (private half mode 600, public half present). Everything else sits under "The project's notes (not the maintainer's words)": AP-57 and R2 left open, key practice, protection reasoning, follow-ups. The decision does not claim the VPN rule is in |
| Supersession as `docs/decisions/README.md` requires | Met | The new file names what it supersedes and where. The old file links it with a "Superseded in part" line and has `last_updated` bumped. Its status stays `decided` because the older part still stands; same form as its earlier partial supersession. Note 1 |
| AP-64 DoD checkable without a real worker | Met | The Problem says every item runs against a stand-in; all 11 items are mechanism checks with stubs, each "seen to fail"; no item needs an address or the VPN |
| AP-65 needs a real worker and says so | Met | `blocked_by: AP-64,request/2026-12-18-first-worker.md`; items need real `ap-worker-info`, a real cut connection and the scripts |
| Ranks justified | Met | AP-64 P1 at 008 behind blocked, bug and heavy-slot tickets, because it is light and runs beside AP-60; AP-65 P2 at 009, blocked. Reasoning is in the ticket comment and `runs/AP-64/01-pm.md` |
| Nothing else on the board changed wrongly | Met | `git diff -M --summary`: 30 pure renames (008..037 to 010..039) with no edit; only AP-57, AP-55, AP-60, AP-36 and AP-49 gained an append-only pm comment and `updated`; `board/README.md` next key AP-66 is right; `board.py validate`: valid, 64 tickets |

## Evidence

- Read the session, the decision, both tickets, the request, the old decision's diff and the five comment diffs.
- `python3 tools/board.py validate` in the clone: "board is valid: 64 tickets".
- Searched the added lines for IP addresses, public-key text and host names: none. The request tells the maintainer to
  give the address in the dialogue, never in a file.
- Searched `STATUS.md`, `docs/architecture.md`, `infra/README.md` and `docs/workflow.md` for a statement that the server
  reaches nothing: none outside the superseded decision; `STATUS.md` was updated.
- Could not read any outside page; none is cited.
- Not run: the pool itself (it is not built; this ticket is board and decision work only).

## Findings

None blocking.

- Note 1, `docs/decisions/2026-12-15-the-first-server.md` line 41: the status stays `decided` while the README says a
  replaced decision gets `superseded`. A partial supersession leaves the rest in force, so this is the sensible
  reading and has precedent in the same file; a one-line wording in `docs/decisions/README.md` would remove the doubt.
- Note 2, `docs/decisions/2026-12-18-worker-pcs.md`: "keep it below the maintainer's own use" paraphrases the session's
  "low priority against the maintainer's desktop"; harmless.
- Note 3, `runs/AP-64/` also holds `02-compliance-board.md` and `03-review-board.md` (the earlier review, verdict change,
  fixed in this commit); they are the record, not extra files.
