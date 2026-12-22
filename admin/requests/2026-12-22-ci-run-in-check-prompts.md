---
title: May only the reviewer be told the CI run, not compliance and the tester?
status: open
kind: rule-loosening
raised_by: the supervisor (`runs/AP-72/retro.md`, proposal 5)
blocks:
created: 2026-12-22
answered:
---

## What is needed

Say yes or no: may `.claude/skills/finish/SKILL.md` step 1 replace

> The prompt of each of the three agents in step 2 names the CI run and its conclusion, and each record quotes them under
> Evidence.

with

> The reviewer's prompt names the CI run and its conclusion, and its record quotes them under Evidence.

Merging still needs CI green (step 6), and "No check starts on a commit CI has not passed" stays.

## Why

The sentence is paid for in every finish and has not been followed in five tickets in a row: compliance or the tester
gave no CI run in AP-60, AP-63, AP-67, AP-52 and AP-72. In AP-72, compliance wrote "CI run: not named in the prompt"
(`runs/AP-72/06-compliance.md`, Evidence) and the tester wrote that CI "was running and is not part of this record"
(`runs/AP-72/08-test.md`). The AP-67 and AP-52 retros recorded the same and proposed nothing. The reviewer quoted the run
each time (`runs/AP-72/07-review.md`: run 51158318485). Dropping a record requirement for two of the three checkers
loosens a gate, so it is the maintainer's to decide.

## Cost

No money. One answer.

## Cheapest alternative

If the answer is no, the sentence stays and the coordinator names the CI run in all three prompts; a missing quote is then
a fault of the record that the next retro counts.

## Answer

