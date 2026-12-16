---
ticket: AP-43
stage: compliance-plan
role: compliance
result: clear
commit: ddf5db8361e98a508fef1750f41728b14f57277d
model: sonnet
tokens_out: total 22448
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. The plan adds scripts that read the server's private settings file and print only a status code, a duration or
a verdict; it spends no money and adds no licence, new service or outside data.
Four things for the second look to check, listed under Decisions.

## What was done

Read the ticket, `runs/AP-43/01-plan.md`, the fault list of `runs/AP-42/01-plan.md`, the README's cutover section and
the private-value check (its private list is empty on this clone, so names and addresses are not checked by
pattern).

1. Touches: the page's public name (read from `~/show.env`), home paths in tool hints, the probe log of the downtime
   count, and the results folder of the show (story events, best run).
2. Ends up: public-check prints a code only; downtime prints seconds; results-check prints a verdict and file names or
   counts. All go to the terminal, which is the broadcast desktop when run on the production server, and to CI logs for
   the tests, where only test values exist. Nothing is written to a file, sent out or kept.
3. Less: the plan already uses the least: only the code, no name, `--lines=0` for hints, and a check on the whole
   results file instead of copying it. Nothing to cut.
4. Failure: the weak spot is error text. A failing `curl` prints the host name unless told not to, and a failing
   `source`/`read` of the env file can echo a line. See the points below.

No money, no new dependency, no licence issue; the stand-in uses `python3 -m http.server` from the standard library.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: no finding (it warns that the private list is empty, so it
  checked patterns only).
- README line 119 today names `https://<the public name>/` as a placeholder, and no README text carries the name; the
  plan keeps it that way.

## Decisions and open points

For the second look, the build must show:

1. `public-check` hides curl's own error text (stderr to nowhere and no verbose flag) and the test includes a failing
   curl stub that would print the test name, with the test seen to fail without the hiding. The plan's broken versions
   cover echo and `--lines=0` only.
2. `public-check` reads the env file without `set -x`, without echoing a line on a parse error, and without exporting
   the whole file to children. Its failure messages say "name not set", never the value.
3. `results-check` and `downtime` print file names and counts only, never an event's content, on failure too (a
   diff of two story files would print events; use a comparison that prints a verdict).
4. The test values are obviously fake (a reserved example name and a fake home), and the README keeps no absolute
   home path and no real name.

The plan's own open points are sound: the hardcoded lab name is not run for real, nothing touches the live show.

## Workflow observations

The private list is missing on this clone, so the pattern check is weaker than it reads; the second look must use the
maintainer's list where it exists.
