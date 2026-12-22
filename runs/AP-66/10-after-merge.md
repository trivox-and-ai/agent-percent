---
ticket: AP-66
stage: close
role: coordinator
result: done
commit: 8ba4d62e085c29f849641dc2b1ed3b386031a304
model: opus
tokens_in:
tokens_out:
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Condition 4 of `03-plan-decision.md` was met right after the merge (8ba4d62): the main checkout was updated,
`python3 tools/check_private.py install` was run there, and `cmp` found the installed copy equal to `main`'s tool.
`check_private.py files` on `main` ends with 0, and the script on `main` is still the maintainer's byte for byte.
To undo: run `install` from a checkout of 1d985de.

This branch applies proposals 3 and 4 of `retro.md`: one sentence in `docs/templates/run-record.md` and the named limits in
the description of `tools/check_private.py`. Words only; no code changes. After this branch's merge `install` is run once
more, so that the installed copy stays equal to the tool.
