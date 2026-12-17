---
ticket: AP-46
stage: compliance
role: compliance
result: clear
commit: a7a9190c2c2ed96082695148486527496e2e9e93
model: sonnet
tokens_out: total 30609
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The change adds only a record, six evidence files and the ticket's move; no code, no new licence, no spending.
The evidence holds no host name, public name, home path, address or secret. The private evidence folder stays outside
the repository and has a deletion step.

## What was done

Read the ticket, the plan's compliance record (`06-compliance-plan.md`), the build record (`11-build.md`) and
`git diff base...HEAD` (8 files, 9 commits, one author identity: the public account). Ran
`python3 tools/check_private.py commits base..HEAD`: it ran, and warned that the maintainer's private list is missing, so
names and the like were not checked by it. I therefore counted by hand, without printing values: the show's public name
(from the repository's own `public-name` helper), the host name and the home path, over `runs/AP-46/` and the ticket.
Each count was 0.

## Evidence

- **Private-value counts** over every file in the diff: public name 0, host name 0, home path 0. A search for `/home/`,
  `@word` and dotted addresses found only the build record's own line about `127.0.0.1` (loopback, public in the
  repository). Words token, secret, password, bearer: only prose in the build record, the field `tokens_out`, and the
  statement that `first-deploy.jsonl` holds three 40-hex commits.
- **New places where data is written:** `poll.log` (time and HTTP code), `first-deploy-probe.log` (time and code),
  `f1-monitor.txt` (time and CPU ns), `step0-6.out`, `step1.out` (tool lists; "~" in place of the home path),
  `first-deploy.jsonl` (the deploy's own record: commits, health, MB, seconds; ticket `null`). None names a person, a
  viewer or a machine.
- **Kept out of the repository:** `show-log.txt`, `step2.out`, journal extracts, page and `/deploys` fetches. They sit
  in `~/.local/state/agent-percent-AP-46/` (mode 700); the build names their deletion at close.
- **Plan conditions checked:** counts scanned and seen to fail (build step 0); `show-log` read off air with counts
  (step 4); evidence folder created before use (0.9); `config --local --get-regexp credential` printed nothing, no
  value read (0.8); no secret passed as an argument; the monitor has no model client and sends nothing out unless the
  optional push is set.
- **Licences, terms, money:** nothing added, nothing spent, no outside service. The request file for F4 (wording of a
  gate) is already filed and the ticket is `blocked_by` it: correct under rule 4.
- **Failure paths:** the evidence shows a 5 s outage, an honest `000` count, and a changed F1 method disclosed rather
  than hidden. No error text with private values is committed.

## Decisions and open points

- Notes, no block: (1) The private list is missing on this machine, so `check_private.py` cannot find names; the
  maintainer fills it with `tools/check_private.py install`. (2) The private folder must be deleted at close, as the
  build says; the closer should record that it was. (3) `first-deploy.jsonl` and `f1-monitor.txt` are small public
  measurements and are fine to keep.

## Workflow observations

- A scan whose list is empty reports a warning but exits as if clear; hand counts were needed for the second look.
