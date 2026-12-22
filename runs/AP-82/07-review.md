---
ticket: AP-82
stage: review
role: reviewer
result: merge
commit: e1466207692eef6dbdd0c4f4740d4246c4ec3050
model: sonnet
tokens_in:
tokens_out: total 35079
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The exporter writes dev-state.json into its markers folder, the page reads it from the same rule, the sweep is narrowed, and the five documents are updated. No blocking finding.

## Definition of Done

1. Export writes into the markers folder, results untouched: proven by the build's `Item1Place` tests and seen-to-fail script (mutation 1). I ran `tools/tests/test_devstate.py`: 92 OK.
2. Page reads the markers folder, not results: `RouteMarkers` tests (mutation 3), `O_NOFOLLOW` unchanged in `dev_state`. Test suite passes.
3. Page and exporter name the same file in the three environments: `Item3SameFile`, in the same suite run.
4. Sweep removes only `.dev-state.json.devstate-*`: I broke it by hand (`glob("*")`); `Limits` failed (1 failure). Restored.
5. Five documents name the markers folder: read the diff of all five; `FiveDocuments` test passes. The remaining "results folder" hits are other topics.

## Evidence

- CI on e1466207 (pull request 83): board, deploy, private, show and worker-pool all pass.
- Hand mutation of the sweep: caught. `python3 tools/check_private.py files`: exit 0 with its fixed warning that the private list is empty here; it refuses no input.
- Plan-decision "What would make me revisit": none came true; the deploy record of the merge is not yet made (coordinator's condition 5).
- I did not rerun the 23-mutation script (minutes of load on a shared 2-core machine); I trust it only for those mutations I did not try.

## Findings

- Note: `serve.py` takes the home folder from `HOME` only (AP-33's check forbids `Path.home`); the page and exporter differ only where `HOME` is unset, and the page then shows nothing. Acceptable and recorded.
- Note: `begin`/`end` no longer export (decision condition 1); stated in the docstring and README. A mark shows up to 20 s later.
- Note: `agent-percent-devstate.service` has one stale comment; deferred in `STATUS.md` with reason.
- Note: `test_cv_live` failed once during the build with the message lost; it passed afterwards and in CI.
