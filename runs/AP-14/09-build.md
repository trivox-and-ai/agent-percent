---
ticket: AP-14
stage: build
role: developer
result: done
model: claude-opus-5-5
tokens_in:
tokens_out:
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Fixes the two failures of `08-test.md` and four of its notes.

## What was done

- The hook denies a direct call of GitHub's API however its address is written (cases H8d, A14).
- The hook denies a pattern or a variable in the part of a path that leads to the private list (case P8c). A path put
  together in other ways stays open, and the hook's file now names that limit.
- The hook denies the call when its helper stops in any way; before, one way let the call through.
- The scan finds values with invisible characters inside and UTF-16 without a mark, and counts lines in linear time.
- Named as a limit in the scan's file: a value split over two lines.

## Evidence

- `evidence/round-2-tests-before.txt`: the new cases fail on the version that was tested.
- `evidence/tests-after.txt`: all tests pass.

## Decisions and open points

- A `gh` alias stays a named limit.
