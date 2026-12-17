---
ticket: AP-24
stage: compliance-plan
role: compliance
result: clear
commit: 75ca5ae87c2ab8a7a65b3de6c384e00b0529b629
model: claude-sonnet-5-5
tokens_out: total 26827
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. The design reads a public repository without a credential, writes a public deploy record from fixed fields only,
spends no money and adds no licence or platform-terms doubt. Four conditions for the build are listed below; none needs
a change to the plan.

## What was done

Read the ticket, `runs/AP-24/02-plan.md` and the run-record template. Answered the four questions for each kind of data.

1. **What it touches.** The public repository (read by `git ls-remote` and `git fetch`, no login); the server's host name
   (from the environment, for the health check); commit hashes and the ticket key; the lab container's labels; a state
   folder; `results/` files (`updating`, `deploys.json`) served by the page. No personal data, no viewer data, no
   credential is read or written.
2. **Where it ends up.** Deploy record: state folder (capped log) and `results/deploys.json` on the page, built from
   fixed fields (times, hashes, ticket key, closed lists, seconds, pass or fail per part). Alarm text: the admin
   session's start brief, plain words, hashes and key only. Cut idea: `ideas.jsonl` and the story with a fixed reason.
   `/version` answers with a commit hash, already public. Nothing goes to another company except unauthenticated git
   reads of GitHub (one request per five minutes, normal use) and the lab image's base layers as today.
3. **Less.** The record carries no error text, which is the right choice. The polling needs no token. One point where
   less is possible: see condition 1.
4. **Failure.** Failed checks, a held build, a refused target and a failed rollback all go to the record as a result
   from a closed list. The risk is not the record but the terminal and the journal: see condition 2.
   A crash mid-deploy leaves the marker `results/updating` and the stand-in serving; the plan says a later run clears
   it or leaves a critical alarm. See condition 3.

Licences and terms: no new dependency; the stand-in uses the standard library. Polling `git ls-remote` every five
minutes over unauthenticated git is within normal GitHub use. No money, no account, nothing for the maintainer
(the plan's own conclusion is right).

## Evidence

- The plan states `EnvironmentFile=%h/show.env` for the deploy service (line 34). The file's content was not opened.
- `.gitignore` covers `credentials/`, `*.env`; the state folder is outside the repository.
- The plan's privacy check uses known test values for host name, address, login and path, and says it will be seen to
  fail with the error text put into the record.

## Decisions and open points

Conditions the build must meet (the second look will check each):

1. **Pass the deploy only what it needs.** The deploy runs `git`, `docker` and health requests; it needs the host name,
   not the whole show environment file. Give the service only the host variable (or a small file of its own), so no
   other secret in that file reaches the build's child processes or the journal.
2. **Output never shows the host name, address, login or path.** The command's stdout and stderr (which can be on the
   stream desktop or in the journal when run by hand) name the health part (a to d) and the result, not the URL, the
   response body or a subprocess's raw error. The test for the record should also scan the command's captured output
   with the same known values.
3. **A half-finished deploy cannot hide.** A deploy that died after writing `results/updating` must not leave the page
   saying "updating" forever or the agent holding: the next run (or the timer) clears or resolves it, with an alarm.
   Add a case for it.
4. **`/deploys` and `/version` serve only the fixed-field files** (no directory listing, no state folder, no path
   parameter), and `results/` stays outside git as it is today. Check that the ticket key is taken only with the
   pattern `AP-\d+` from the merge subject, since a branch name is outside text.

Note, not a block: the alarm line in the admin brief and any later `runs/` record per deploy follow the same fixed-field
rule; the plan already says so.

## Workflow observations

The plan answered the privacy questions inside its own design (closed lists, fixed fields); only the environment
file and the console output were left open.
