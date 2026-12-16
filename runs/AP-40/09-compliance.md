---
ticket: AP-40
stage: compliance
role: compliance
result: clear
commit: 3d183130799a6627937e42d98b03442f90085bee
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 38188
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. The monitor sends, writes and shows only fixed words, a kind, a level, a number and a time. It deletes no film and adds no public route.
Standard library only, no money, no account. Four notes, none stops the merge.

## What was done

Read the ticket, `02-compliance-plan.md`, `07-compliance-plan.md`, `04-build.md` and the diff `base...HEAD` (30 files).
I ran `python3 tools/check_private.py commits base..HEAD`: no finding, with the warning that the maintainer's private list is empty, so names and the like are not checked by the tool.
Because of that I read the diff by eye and searched the added lines for home paths, addresses, account names and tokens. The only hits are loopback addresses (the page check, the test server and the test stand-ins) and fixed test tokens in the tests.

Against the first look's four questions:

1. **Touches.** Totals every user may read, the project's own folders (`du` stays on one filesystem), its own rootless container daemon (`DOCKER_HOST` set to the user's own socket), the show's unit state, a loopback request. New: a `SessionStart` hook and `show start` calling `allows-build`.
2. **Ends up.** State folder outside every checkout, capped at 20 MB, logs of fixed words. Requests go to an outbox and reach `admin/requests/` only through `file-requests`, after the private check. ntfy.sh is the only outside party; the topic is read from a file in the user's own configuration folder (refused when others can write it) and is in no file of the repository, no log, no brief. The client sends title and body only, with a neutral `User-Agent`. `alarms-public.json` stays in the state folder; there is no new route in `serve.py`.
3. **Less.** The monitor deletes no film (the published-list design is gone) and it never uses `-a`, `system prune` or volume prune.
4. **Failure.** The hook ends with `|| true` and a 10 s timeout; the monitor's crash message is the exception class name only; a failed push is retried three times, counted and dropped.

Film hold (`film.py`, `show`): a marker file check only; the `show start` refusal text is plain words with no path.

Licences and money: no new dependency, no cost. ntfy.sh is the maintainer's recorded decision (`docs/decisions/2026-12-15-alarms-through-ntfy.md`).

## Evidence

- Public text read by eye: `docs/monitoring.md`, `infra/monitor/README.md`, `thresholds.toml`, the run records of the ticket, board edits, `STATUS.md`. The real reading in `04-build.md` holds figures only (percentages, GB, seconds), no host, address or path.
- `thresholds.toml` names `~/work/agent-percent*` and `/tmp/claude-{uid}`: a home-relative pattern and a scratch root, no account name. Not private.
- `test_no_private_value_reaches_any_output` puts a known value of each kind into the inputs and checks logs, readings, the public file, the outbox, filed requests, the brief, stdout and the message body and headers. `seen_to_fail.py` carries the mutations ("the probe's error text in the log", "... in the alarm") that make it fail. I did not rerun them; the review and test stages do.
- The `04-build.md` note that the push was never sent to the real ntfy.sh is consistent with the code: the tests use a loopback stand-in.

## Decisions and open points

Notes for later, none a block:

1. The private list is empty on this server, so names and the like were checked only by eye. The maintainer should fill it (`tools/check_private.py install`).
2. The first real run of the timer will push to the real ntfy.sh for the first time. The disk is already above the warning level, so a message goes out at install. The topic must be set up first by the maintainer; without it push is off.
3. The clean-up has never run for real (build note). Its first real run deletes only the project's own dangling images, build cache older than a day and scratch folders older than a day, in that order. The tester's real run must stay on a test show and a scratch state folder, as the plan said.
4. The page line waits for AP-25 and AP-32; when it is added it needs the same private-value check on the new route.

## Workflow observations

None for compliance.
