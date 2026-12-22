---
ticket: AP-82
stage: compliance-plan
role: compliance
result: clear
commit: 3a1554d43e8d3880c87432a2c450309542ab87e2
model: sonnet
tokens_out: total 31949
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. The design moves one public-by-design file (`{age, state}` answer) from the show's results folder to the
exporter's own folder. It adds no new data, no new outbound place, no dependency, no licence and no spend.

## What was done

Read the ticket, `02-plan.md` and `01-test-intent.md`. The four questions:

1. **Touches.** The exporter's output file `dev-state.json` and its temporaries, the markers folder, and the page's
   `/dev-state` read. No credentials, no viewer or web data, no personal data.
2. **Where it ends.** The file goes to the user's state folder (outside the repository, outside the results folder).
   The page serves only `{age, state}` and the empty answer on every failure. Nothing is logged, committed or sent to
   another company. The folder path never leaves the process.
3. **Less.** Nothing is added; the page's folder rule is a copy of the exporter's, with no import of the exporter
   (which would load `check_private` into the page). Fewer files appear in the show's results folder than today.
   Same 64 KB cap, `O_NOFOLLOW`, regular-file check kept.
4. **Failure.** Missing, unwritable, odd or oversized files give the fixed words of `main` or the empty answer. The
   sweep removes only the exporter's own temporary prefix, so markers and lock survive. Tests feed FIFO, link,
   directory and bad bytes. A test asserts the default file is outside the repository.

Money and licences: none. The deploy is the timer's own page restart; no new account or rental.

## Evidence

- `python3 tools/check_private.py` has no `files` form for paths here (it takes none); the plan and the test intent
  were read in full and hold no private value, address or personal fact.
- No CI run was named in the prompt.

## Decisions and open points

Notes, not blocks:
- Second look: confirm no unit or `show.env` sets `AGENT_PERCENT_DEV_STATE` live, and run `check_private.py commits`.
- Check that the five documents say "markers folder" and that the new test and `seen_to_fail` script print no path
  of the user's home in committed output.
- The stale unit comment is deferred to `STATUS.md`; the second look should find that line.

## Workflow observations

The plan's pre-merge deploy placement (after a thinking run ends) is a coordinator matter, not compliance.
