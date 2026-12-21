---
ticket: AP-61
stage: review
role: reviewer
result: merge
commit: c886e12cd1cd4aa7d2c5a886b88f7bebbb5b1c5a
model: sonnet
tokens_in:
tokens_out: total 48308
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Merge. The earlier review and test (`09-review.md`, `10-test.md`) were on 5547bc3; c3d3155 then changed `tools/board.py`
and `infra/prod-server/board-status` (regular-file reads), so I re-ran what that touches. All pass. No blocking finding.
CI run 50320290738 on this commit: success.

## Definition of Done

| # | Item | Proof |
|---|---|---|
| 1 | Reproduction seen to fail on `main` | `BoardStatus` check A in `services/runner/test_show.py`, fail on `main` recorded in `07-build.md` and `10-test.md` case 8 (tester ran it against `main`). Passes here (230 tests OK). Not re-run against `main` by me; the code it exercises is unchanged since the tester's run except the file-read hardening. |
| 2 | Done-but-unmerged is in review; closed PR or deleted branch falls back within 15 minutes | Cases in `BoardStatus` / `BoardStatusRule`, pass here; bound is timer + deadline + cache, asserted by the deploy test (not re-run, see Evidence). Live clock measurement moved to AP-63 by the retro; the item is ticked on the bound. |
| 3 | Only column comes from outside `main` | `BoardStatusPrivate` (title changed on a branch), pass here; tester case 22. |
| 4 | Unreadable source shows `main`'s columns and the lag sentence | `BoardStatusFallback`, `BoardStatusInputs`, `LabPage` pass here; my own hostile-input runs below. |
| 5 | `dist/board.json` agrees with `/board` | `BoardStatusAgree` passes here. |
| 6 | PR with CI green, board read-only, AP-28 checks pass, no gate loosened | CI 50320290738 success; `test_show.py` includes the AP-28 cases and passes; no guard file changed in the diff (`git diff base...HEAD` excluding `runs/` lists no hook, rule or CI file). |

## Evidence

Run by me in the clone, at this commit:

- `python3 services/runner/test_show.py`: 230 tests OK (128 s). It includes the cases added by c3d3155.
- `python3 tools/board.py --self-test`: 42 tests OK. `python3 tools/board.py validate`: 65 tickets valid.
- Not re-run: `infra/prod-server/test_deploy.py` (about 8.5 minutes; the deploy script and units are unchanged since the tester's run of it at 5547bc3, 113 OK) and `check_private --self-test`. CI ran them on this commit and passed.

Step 3, tried by me:

- `board.py export --out - --statuses <path>` with a named pipe with no writer, a link to nowhere and a folder: each returned at once with `statuses: {source: main, age: None}`. No hang.
- The fetcher (`infra/prod-server/board-status`) with `XDG_STATE_HOME` set so that the lock file is a pipe: `unreadable (lock)`, exit 1, no hang. With the state folder itself a pipe: `unreadable (state)`, exit 1. With `wait.json` a pipe: no hang (reached `unreadable (origin)`, since the clone has no GitHub origin).
- Mutation: in `tools/board.py` `read_regular`, dropped `O_NONBLOCK | O_NOFOLLOW`. `BoardStatusInputs` then failed (6 failures, a 503 where 200 and `main` are expected; it hangs until the page's timeout, 150 s). Restored, file identical to the committed one (`git status` clean). The test therefore catches the pipe wait.
- Same mutation under `BoardStatusFallback` alone passes, which is fine: the pipe cases live in `BoardStatusInputs`.

## Findings

1. Note, `runs/AP-61/10-test.md` and `09-review.md` carry results for 5547bc3, not for this head. This record covers the c3d3155 changes; the deploy suite was not repeated by me.
2. Note, item 2 and the retro's "step 2 repeated" depend on the live measurement in AP-63 after deploy; nothing here can prove it before the merge.
