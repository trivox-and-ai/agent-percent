---
ticket: AP-40
stage: review
role: reviewer
result: change
commit: b9e76722e3f25b73da0898b8113c5c65c0019d67
model: sonnet
tokens_out: total 39382
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Reviewed `runs/AP-40/19-deploy.md` and the AP-45 row against the method of `runs/AP-27/13-deploy.md` and the deploy
steps of `infra/prod-server/README.md`. The numbers that can be checked inside the record agree. Four things that
method asks for are missing, and two claims have no evidence in the record. Verdict: change.

## What was done

Read the diff `base...HEAD` (two files: the record and one AP-45 row), the AP-27 record, the README sections "Bringing
the show to a newer main", "Checks that print no public name" and "Proof of each item of AP-42", and the code diffs
`93bb9b0..12aa399` for `services/runner/show` and `lab/film.py`. The live show, port 8018 and the container were not touched.

## Evidence

Definition of the review: each claim of the record, with its proof in the record.

| Claim | Proof in the record | Verdict |
|---|---|---|
| Show at 12aa399, before 93bb9b0, exit 0 | update.log, `rev-parse`, `show check` | proven (as written) |
| 5 s down, 1 outage, 110 samples = 106 + 4 | down samples 08:50:01, :03, :04, :05; `downtime` output | arithmetic holds; outage 01 to 06 = 5 s |
| 1 min 44 s | 08:49:58 to 08:51:42 | holds |
| Pre-flight: disk, memory, docker, clone, service, films, best, image | table | proven |
| Diff 20 files | table; matches `git diff --stat 93bb9b0 12aa399 -- services infra` (20 files) | proven |
| AP-43 checks usable | outputs of public-check, results-check, show-log | proven |
| No rollback needed, rollback prepared | stated; the script is not shown | claim only |
| Monitor "reached the clone as files but is not installed" and AP-40's build refusal "did not trigger" | none: no `list-timers`, no unit listing, no `allows-build` output | unproven |
| `show-log` prints the host name on every line | none (output not shown, which is right on air, but nothing shows the line shape with the name masked) | unproven; the AP-45 row rests on it |
| Nothing private printed | stated; method as AP-27 | accepted |

What the AP-27 method asks and this record lacks:

1. No "seen to fail" before the update (AP-27 showed `/lab` and `/cv` 404 before). Here nothing shows the old state
   failing what the new one passes. The changed code (`show start` build hold, film.py `HOLD`) has no before/after line.
2. The README's "Proof of each item" is mostly absent: unit `Exec` lines, the page process command line from
   `page.pid`, `agent-percent.checkout` mark, `merge-base --is-ancestor HEAD origin/main`, `rev-parse --git-dir`, and
   the unit and its backup listing. Only HEAD, `status --porcelain` and `show check` are given.
3. The other-project snapshot (AP-42's `other()`, count and sha256 before and after) is absent. AP-27 had it, and the
   record says "only agent-percent-lab was named to docker" without showing the other project unchanged.
4. The "nobody watching, no picture file is written" check is absent although `lab/film.py` changed (the projector
   gained the `HOLD` test in `render_turn`). Also no film or `/story` best-event check after the deploy (only the
   best.json hash and the entry count of films; AP-27 gave the last `better` event and the file count under films).
5. No statement of what was not run (AP-27 listed `show think`, the live tests, `journalctl`). The README's proof 2
   (`unittest test_show.py`, `test_show_checkout.py`) is neither run nor named as skipped, and `services/runner/test_show.py`
   changed in this range.
6. Prepared rollback script is named but not shown, and its trigger conditions are not written.

AP-45 row: one line, matches the style of the table and the claim of the record. It is the only change outside `runs/`,
and it is needed only if the host-name claim is proven (see above). No private path, secret or name found in either
file. No other changed file.

Step 3 (breaking it): there is nothing to run against; the show may not be touched. Checked by reading that the
record's own counts add up (110 = 106 + 4; 1:44; 20 files) and that `show-log`'s source (`infra/prod-server/show-log`)
does filter only the public name and `$HOME`, so the host-name claim is plausible by the code.

## Decisions and open points

Blocking findings: 3.

1. Blocking, `runs/AP-40/19-deploy.md` (Pre-flight and Evidence): the README's proof items and AP-27's method items
   (list items 1 to 3 above: no seen-to-fail, no unit/cmdline/mark/ancestor proofs, no other-project snapshot) are missing.
2. Blocking, same file, "What was done" and "Evidence": claims without evidence: monitor not installed and the build
   refusal not triggered; the rollback prepared; the host name on every `show-log` line. The new AP-45 row stands on
   the last one.
3. Blocking, same file: the changed code (`show start`, `film.py` hold) is not shown working after the deploy: no
   picture-file/no-viewer check, no last best event, and no list of what was not run (items 4 and 5).

Notes: none beyond the above. The record's own arithmetic is correct and its handling of private output is good.

To merge: add the missing evidence from a second run of the read-only checks on the live show (they print no secret),
or state in the record what was not run and why, and show the monitor-not-installed and host-name lines.

## Workflow observations

The record follows AP-27's structure but is shorter by about the proofs above; a deploy template listing the
README's proof items would make the omission visible to the builder.
