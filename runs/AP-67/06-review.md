---
ticket: AP-67
stage: review
role: reviewer
result: merge
commit: 6990793bb482bc22d3c8c2738ba5c49d32e0c163
model: sonnet
tokens_in:
tokens_out: total 33456
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Merge. Every Definition-of-Done item has proof; no blocking finding. CI on the checked commit: run 51108200014, workflow
CI, branch agent/AP-67-ipv6-shortform, pull_request, conclusion success (5m13s).

## Definition of Done

1. Short forms refused, each seen to fail on the old pattern: build record lists 59 broken versions and version 0; the
   check refuses alone, prefix, brackets with port, zone, upper case. I ran those forms by hand: refused. The rows rest
   on the builder's seen-to-fail script, which I did not rerun; the self-test (the same tests) passed.
2. Every mode: tests r15 to r19 cover files, staged, commits, message, pre-push, branch name, tag, gh body. Self-test passes.
3. Passes by rule: loopback, unspecified, documentation, a slice with a step, a time of day, a C++ or Rust name: all pass by hand.
4. No new exception: the path rule is untouched in the diff; test data is joined at run time.
5. Worker script: eleven values; the maintainer's answer ("Yes and yes", admin/sessions/2026-12-22-worker-script-ipv6-ranges.md)
   matches the answer given in this session; the decision and request files exist.
6. Whole repository: `check_private.py files` exit 0; `commits base..HEAD` exit 0; CI green.

Plan-decision "What would make me revisit": none came true (no answer of b, c or no; no ordinary text refused in the
suite; the hook still scans only `gh`).

## Evidence

- `python3 -B tools/check_private.py --self-test`: OK.
- A throwaway git repo with 13 lines (scratchpad): the five refusal forms, a global address and an address followed by a
  colon were refused; a slice with a step, a time, a `::` name, the documentation range, loopback and unspecified passed.
- Not run by me: the seen-to-fail script, test_show, the other suites (CI ran them).

## Findings

- Note: tools/check_private.py docstring and build record: an address directly after a colon is not stopped and an older
  installed copy fails open; both are documented, and the build asks for a `pm` ticket and an `install` after merge.
- Note: merge order. Open branches of AP-64 and AP-52 carry the old page test and will fail `commits` until replayed
  onto main (build record, "Merge order").
- No file in the diff is unneeded for a Definition-of-Done item.
