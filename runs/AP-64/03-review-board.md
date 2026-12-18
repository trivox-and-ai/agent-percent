---
ticket: AP-64
stage: review
role: reviewer
result: change
commit: 4b5b605a1fc10c986d1612038d8b06992e2fcc95
model: sonnet
tokens_in:
tokens_out: total 42823
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Verdict: change, one blocking finding. The decision file records, as the maintainer's, three things the session does
not say, one of which a later agent could read as an answer to two open requests. The tickets, ranks, request and board
moves are sound.

## Definition-of-Done items (the review questions)

| Item | Result | Proof |
|---|---|---|
| Decision records what the session says, no more | NOT MET | see finding 1 |
| Supersession done as `docs/decisions/README.md` requires | Partly | the old file links the new one, with a "Superseded in part" line (the same form as the old file's earlier partial supersession). Its `status` stays `decided` and `last_updated` is not bumped; the README says the old one "only gets `status: superseded`". Note 1 |
| AP-64 DoD checkable without a real worker | Met | the Problem section says every item runs against a stand-in; all 11 items are about the mechanism with stubs, each "seen to fail"; no item needs a worker, address or VPN |
| AP-65 DoD needs a real worker, said so | Met | `blocked_by: AP-64,request/2026-12-18-first-worker.md`, same form as AP-49's block |
| Ranks justified | Met | AP-64 P1 at 008, after AP-60 (007), because it is light and runs beside AP-60's heavy build; AP-65 P2 at 009 and blocked. The ticket and `runs/AP-64/01-pm.md` give the reasoning; higher ranks (AP-57, 46, 62, 55, 61, 58, 60) are blocked, obvious bugs, or the heavy build |
| Nothing else on the board changed wrongly | Met | `git diff --name-status`: all other backlog changes are pure renames (R100) 008..037 to 010..039; only AP-36 and AP-49 renames carry edits, and those are append-only pm comments plus `updated`. AP-57, AP-55 and AP-60 also gained only comments. `board/README.md` next key AP-66 is correct |

## Evidence

- `python3 tools/board.py validate` in the clone: "board is valid: 64 tickets". CI run 50312102056 on this commit:
  success (named by the caller; not rerun).
- Compared the decision against `admin/sessions/2026-12-18-worker-pcs.md` line by line (finding 1).
- Searched the new files and `runs/AP-64` for private IPv4 ranges and host names: none. No address in the repository.
- Checked the first-server file: the sentence it supersedes is "let it reach nothing", and the new line sits under the
  earlier "Superseded in part" line.
- Checked AP-49's comment: the forge request asks for at least 4 cores, 8 GB and 60 GB; the worker's 6 cores, 16 GB and
  200 GB meet it. The comment's claim of podman instead of Docker matches the session. The forge request asks for Docker.
- Tried to find a way the tickets could be built only with a real worker: none; the address item even covers SSH and
  rsync error text.
- I did not run the pool (there is none yet); this change is documents and board only.

## Findings

1. **Blocking.** `docs/decisions/2026-12-18-worker-pcs.md`, "Follow-ups" (last paragraph) and "Decision" bullets. The file
   says "Decided by: the maintainer" and "owner: the maintainer", but includes statements the session does not contain:
   (a) "AP-57's request R2 and the forge request may be answered by the pool". The maintainer did not say this. It is the
   author's inference, and the pm's own record (`runs/AP-64/01-pm.md`, Workflow observations) and the comments on AP-49
   and AP-57 say the phrase invites an agent to treat open requests as answered; answering them is the maintainer's
   (`RULES.md` section 4). (b) "The maintainer keeps those rules" (the VPN rules). The session says only that the
   rule names worker hosts and its tests keep everything else refused. (c) "Its private half never leaves the server":
   the session says the key was made and only the public half shown, which is not the same promise. The "Why" section's
   reasoning (shared server short of disk, AP-57 R2) is also the author's, not the maintainer's, under a "Decided by the
   maintainer" header. Seen by reading the two files side by side. Fix: remove (a), (b) and (c), or move the author's
   reasoning into a clearly labelled section that is not credited to the maintainer, and leave the answering of R2 and
   the forge request to the maintainer. A decision is never rewritten once decided, so this should be corrected before
   merge.

2. **Note.** `docs/decisions/2026-12-15-the-first-server.md`: the README of the folder says the old file "only gets
   `status: superseded`" when replaced. Here the replacement is partial and the old file keeps `status: decided`, matching
   the earlier partial-supersession line in the same file, so this is consistent with practice. Its `last_updated`
   (2026-12-15) was not bumped though content was added (`CLAUDE.md`, living documents). Not blocking.

3. **Note.** `board/backlog/009-AP-65.md` is ranked above AP-32 and AP-56 while blocked; the pm's record says it is
   picked once its block lifts. Matches AP-55 and AP-49 practice. No action.

## Files changed that no item needs

None found. `STATUS.md`, the session record, the request, the decision, the two tickets, the comments on AP-57, AP-55,
AP-60, AP-36 and AP-49 and the renames all serve the pm's request or propagation (`RULES.md` section 7).
