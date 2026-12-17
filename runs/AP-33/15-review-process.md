---
ticket: AP-33
stage: review
role: reviewer
result: merge
commit: 9842fb77df317f91d91f20eef6c99fd37cb44728
model: sonnet
tokens_out: total 29743
started: 2026-12-17
ended: 2026-12-17
---

## Summary

The change to `.claude/skills/finish/SKILL.md` (retro proposals 1 to 3) matches the retro's wording word for word. It reads clearly and it tightens.
`gh pr checks <number> --watch` exists, and its exit codes match what the skill says. No blocking finding.

## What was done

Read the diff `base...HEAD` outside `runs/` (one file, +8 -4), the retro's proposal table, `gh pr checks --help`, `gh help exit-codes`, RULES.md, `docs/workflow.md`, and the hooks list.

## Definition-of-Done items (retro proposals)

1. CI gate: step 1 now says "Wait for CI on that commit with `gh pr checks <number> --watch`. Its exit code is the gate, and the build record names the run and its conclusion before step 2." Matches the retro. `--watch` is a listed flag. `gh pr checks 49 --watch` and `45 --watch` on finished green PRs exited 0. A failing exit was not observed (no red PR is open). `gh help exit-codes` says any failure is 1, and the help lists 8 only for pending without watch, so the gate reading holds.
2. Merge `origin/main` and validate before every push: the added text matches the retro, including the rename collision and "keep the branch's file and `git rm` the other". It does not contradict the "never merge another unmerged branch" sentence just above, because `origin/main` is not an unmerged branch.
3. Hook-refused command: the added clause is the retro's exact text, placed after "its own permissions". The hooks are in `.claude/hooks/`, so the reference is valid.

Contradiction check: RULES.md 3 and 5 (CI green, guarded command alone, explicit paths), `docs/workflow.md` (stage 11 "CI green"), and `docs/decisions/` hold no text that conflicts. Each change adds a duty and loosens nothing.

## Evidence

- `gh pr checks --help`: `--watch` present, "Watch checks until they finish".
- `gh pr checks 49 --watch` and `45 --watch` (run from the main checkout, since the review clone has no remote): exit 0, all checks pass.
- `grep` for "Wait for CI", "gh pr checks" and "origin/main" across `.claude`, `docs/workflow.md` and `docs/decisions`: no other surface to update.
- Changed files: only `.claude/skills/finish/SKILL.md` plus `runs/`; each is needed by the retro.

## Decisions and open points

Notes, not blocking:
- The failing exit code of `--watch` is taken from gh's documentation, not seen.
- Proposal 3 puts the duty on the decider only through the skill's text. The decider agent file is not edited, which is acceptable because the decider reads the skill.

## Workflow observations

None.
