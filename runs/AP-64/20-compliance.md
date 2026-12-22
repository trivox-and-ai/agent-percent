---
ticket: AP-64
stage: compliance
role: compliance
result: clear
commit: 6e0c337fd51eca5f3a0f0eaa3e5cfbc5d07b5d11
model: sonnet
tokens_out: total 19530
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. The change is one wording edit in the finish skill (a pre-push test failure is the build's to fix even when a
rerun passes; keep each failed test's name and message in the build record). Nothing private, no licence, no money.

## What was done

Read `git diff base...HEAD`: one file, `.claude/skills/finish/SKILL.md`, four lines added and three removed. Ran
`python3 tools/check_private.py commits base..HEAD`: no hit; it printed only the warning that the maintainer's private
list is empty, so names and streets are not checked by it. No new place where data is written, sent or shown.

One point for the notes: the new rule asks that failed test names and messages go into a public build record. That is
data from the build's own tests, but a message can carry a path or an address; the existing rule that records are
checked with `check_private.py files` before hand-over covers it.

## Evidence

- CI on commit 6e0c337fd51eca5f3a0f0eaa3e5cfbc5d07b5d11: success.
- Diff: one skill file, wording only; no tool, guard or gate loosened (it tightens one).

## Decisions and open points

None blocking.

## Workflow observations

The private list is still empty on this server, so the checker cannot find names; the maintainer fills it.
