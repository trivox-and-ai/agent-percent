---
ticket: AP-63
stage: compliance-plan
role: compliance
result: clear
commit: 49c3669d698d1b55905187f65964c839515883aa
model: sonnet
tokens_out: total 29386
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. The design reads only loopback, writes nothing, prints a closed set of words, numbers and a commit hash, and
spends nothing. Three notes for the build (a crash path, node's error text, the quoted live record); none changes the design.

## What was done

Read the ticket, `runs/AP-63/02-plan.md` and the run-record template. No code was run.

1. What the design touches: the live page's HTML and `/board` on loopback, the timer's state in the user manager
   (read-only), `services/runner/test_show.py` (read, by `ast`), and one push of AP-63's own branch. `/board` carries
   ticket titles and blockers, which are already public on the board. No credential, no viewer data, no personal data.
2. Where it ends up: stdout only, then a quote in `runs/AP-63/NN-lag.md` (public, by design). The plan limits the output to
   closed words, numbers, column words and a hash, and tests that a marker placed in a title or page text never
   appears. No host name, no network call to another company except the push to the repository's own remote.
3. Less: the check keeps nothing, caches nothing, writes no file, takes the port only by `--port` for tests, and caps
   every read at 1 MiB with a deadline. Nothing to reduce.
4. Failure: a stand-in, bad JSON, a hung `node`, a pipe or a link in place of the harness file all end in a counted
   "not shown" or exit 2 with a fixed phrase. Nothing is left behind by a crash.

Licences and platform terms: nothing added (standard library and `node`, already used by CI). Money: none.
The plan asks for no new rule loosening and no human step.

## Evidence

- Plan checked: sections "design" items 1 to 6, the input table, and "Checked against the finish skill".
- `python3 tools/check_private.py commits base..HEAD` is for the second look; at this stage the diff holds records only.
- No CI run was named in the prompt.

## Decisions and open points

Result `clear`. Notes for the build and the second look, not blocks:

1. **Crash and node text.** The plan says what is printed on the normal paths. The build must also catch any other
   exception at the top and print a fixed phrase, with exit 2, never a traceback (absolute paths of the machine). The
   stderr and stdout of `node` and of `systemctl` must never be echoed on failure, because node's error text can quote
   the page's text. The marker test should cover a `node` that fails after reading the page, not only the state cell.
2. **The live record.** `NN-lag.md` is public. It should quote the check's output and the commit hash and nothing more
   from the page (no `/board` body, no `/deploys` body beyond the deploy's `result`, `target` and `started`).
   `check_private.py files` is run on it before it is committed.
3. **Wrong branch name.** The branch is pushed only as `agent/AP-63-board-lag`; the check never receives a
   credential, a token or a URL with one in its arguments.

## Workflow observations

None for compliance.
