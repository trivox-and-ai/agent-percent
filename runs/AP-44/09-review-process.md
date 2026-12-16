---
ticket: AP-44
stage: review
role: reviewer
result: change
commit: ec1f9b71a39a19630dfeb68e83692f011230200c
model: claude-sonnet-5-5
tokens_out: total 29731
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The process change applies every proposal of the two retros as worded, and AP-22's deploy record holds nothing
private. One sentence in `board/README.md` is false: it says the revisit clause of the decision names the two new ways
around the ready check, and it does not. One blocking finding.

## Items (the proposals, no Definition of Done)

| Proposal | Proof |
|---|---|
| AP-44 retro 1: `finish` skill, broken version per refusal case | `.claude/skills/finish/SKILL.md` diff has the two added sentences, word for word |
| AP-44 retro 2: suite time in `tools/README.md` | `tools/README.md` diff, word for word (130 to 260 s, run in background) |
| AP-42 retro 1: server plans written for the agent shell | `SKILL.md` diff, same text as the proposal |
| AP-42 retro 2: tester may read a live service, never write | `.claude/agents/tester.md` diff, same text |
| AP-42 retro 3: AP-43 checks the whole `story.jsonl` | `board/backlog/033-AP-43.md` diff, same text |
| AP-42 retro 4: `model:` filled when empty | `SKILL.md` diff, same text |
| AP-22 deploy record | `runs/AP-22/25-deploy.md` added; commit and times consistent |

The tester change and the skill changes tighten; none loosens a gate. The README change on the ready check is the
only one not listed in a retro table (see the finding).

## Evidence

- Read `git diff base...HEAD` in full and compared each added sentence with the retro tables: all match.
- Scanned `runs/AP-22/25-deploy.md` for addresses, tokens, emails, home folders and public names: only `~/` paths
  and loopback; the public name is read from configuration and not printed in the record.
- Checked the revisit clause of `docs/decisions/2026-12-16-ready-ignores-files-from-main.md` against the new README
  text. It reads only: "A ticket merged with a change that its checks never saw, or a way found to make a file equal to
  `main` that `main`'s checks did not cover." It does not name `skip-worktree` or a hand-moved `origin/main`, nor did it
  name the two older residuals.
- Ran no code: every changed file is text and nothing is executed.
- Changed files no proposal needs: none (all six map to a proposal, the README sentence to AP-44's test notes).
- Not read: no outside pages were needed.

## Findings

1. **Blocking** `board/README.md`, lines 47 to 50: "All of these are named in the revisit clause of
   `docs/decisions/2026-12-16-ready-ignores-files-from-main.md`." The clause names none of them, so the change
   extends a false statement. The decision cannot be rewritten; reword the README to say the residuals are listed
   here (or record a new dated decision that names them).
2. Note: the same README text was already inaccurate for the older "Both" before this change.
3. Note: `runs/AP-44/retro.md` and `runs/AP-42/retro.md` say the fixes are "applied"; the README change is not
   among their proposals, but it follows from `07-test.md` notes 22 and the `update-ref` residual in `06-review.md`.
