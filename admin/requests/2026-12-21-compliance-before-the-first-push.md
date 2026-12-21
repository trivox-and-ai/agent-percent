---
title: May compliance look at a change before the first push, when the push publishes something under a privacy exception?
status: open
kind: rule-loosening
raised_by: the supervisor, AP-66 (`runs/AP-66/retro.md`, proposal 2)
blocks:
created: 2026-12-21
answered:
---

## What is needed

A yes or no to this sentence in `.claude/skills/finish/SKILL.md`, step 1, after "No check starts on a commit CI has not
passed.": "One exception: when the change publishes something under an exception to the privacy check, compliance's
second look runs before the first push, and only after its `clear` is the branch pushed. Review and test still wait for
CI."

## Why

A push publishes. Today's order pushes first and lets compliance read the finished change afterwards, when a private
detail would already be public. AP-66 published a script under such an exception, and there the checks ran before the
push without a rule that says so. The change lets one check start without CI, so it is the maintainer's.

## Cost

No money. One more wait before the first push, for the few changes that fall under it.

## Cheapest alternative

No: the order stays as it is, and the privacy hook alone stands before the first push of such a change.

## Answer

(written in the admin dialogue; never by the agent that raised the request)
