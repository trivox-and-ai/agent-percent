---
ticket: AP-45
stage: compliance-plan
role: compliance
result: clear
commit: 82869ad1965e0e0d3bfc8c93a97515df5ebcd883
model: sonnet
tokens_out: total 28126
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. The plan changes four local check scripts and their tests; it adds no data source, no network path, no
dependency, no licence or cost. It reduces what the checks can print (host name, unreadable-file error text).
Three notes for the build, none a block.

## What was done

Read the ticket and `runs/AP-45/04-plan.md`, the four questions below.

1. **What does it touch?** The public name from the settings file, the machine's host name (journal lines), home
   paths in error text, and file content (`results-check` bytes). All read on the server by the scripts; the tests use
   stubs in a temporary home and a made-up reserved-domain host name, never the real one.
2. **Where does each end up?** Terminal and, at deploy, the stream: the scripts print only a code, `name not set`,
   counted outages, relative file names, and journal lines with the host replaced by `host`. Nothing goes to a file,
   the history, the website or another company. A new helper file `infra/prod-server/public-name` holds only code,
   not a value.
3. **Less?** Yes, and that is the direction: the host name is dropped from every journal line (positionally and by
   a run-time `uname -n` replace, never written into the repository); the python error text with an absolute path
   is no longer printed; `show-log` argument is restricted to a number. A `tearDown` on the test base asserts no run
   prints the name, other name, fake host, secret, home path or content marker.
4. **On failure?** Unreadable file: one `FAILED unreadable: <relative name>` and exit 1, no traceback. Missing helper:
   `name not set`, exit 2, no path text. Refused time line is not quoted. A clock step does not stop the cutover log.

Licences, platform terms, money: none touched.

## Evidence

Plan sections "How no check prints...", "Counting that a stop fires", "What this cannot prove"; broken-version
list (i) to (v) covers each leak path being seen to fail.

## Decisions and open points

Notes for the build (not blocks):

- Row 9: guard the `uname -n` replace against an empty answer or an empty first label (a fixed-string replace of an
  empty string would mangle every line; the positional step still holds). Add one test with a `uname` stub that
  prints nothing.
- Row 9 limit stands: a journal host that is not `uname -n` and not the fourth word is not covered. The first real
  `show-log` output at AP-24's deploy must be read by the agent before it is shown on air; the plan already says so.
- Row 4 reading of "best at the start" is left to the decider, as the plan asks; it prints no content either way.
- The check that AP-24's evidence does not match the words `1 outages` is the plan's own item; keep it in the build.

## Workflow observations

None.
