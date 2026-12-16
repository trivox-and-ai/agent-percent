---
ticket: AP-24
stage: compliance-plan
role: compliance
result: clear
commit: 2d5ca1442bbb37aab7eb43f5d92c78be9135675c
model: claude-sonnet-5-5
tokens_out: total 37620
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. Plan 05 keeps the data minimum of plan 02, meets the four conditions of `03-compliance-plan.md`, and adds no
credential, money, account, licence or platform-terms doubt. Three conditions for the build (below); none needs a plan change.

## What was done

Read the ticket, `runs/AP-24/05-plan.md`, `03-compliance-plan.md`, `04-plan-decision.md` and the run-record template.

1. **What the design touches.** The public repository (unauthenticated `ls-remote` and `fetch`); the host name, lab name and
   port (three variables copied to the deploy's own settings file); commit hashes and the ticket key; lab image labels; a
   snapshot of `results/`; the probe log; the public deploy record.
2. **Where each ends up.** Host, lab name and port: a mode 600 file in the user's home, read by `EnvironmentFile`, never
   printed. Record and `/deploys`, `/version`: fixed fields only (UTC times, 40-hex commits, `AP-\d+`, closed lists,
   integers). Console and journal: fixed words, a part letter and a result; refusals print `~`. Admin brief: alarm with
   hashes and the key. Nothing goes to another company beyond git reads of GitHub every 5 minutes. A record in `runs/`
   waits for the foreman's login request.
3. **Less.** The plan narrowed 02: three variables instead of the whole show settings file (condition 1 of 03), the host
   name is used in-process only, `public-check` gets no name as an argument, and the poll with no change writes no record.
4. **Failure.** Errors become a result from a closed list, never raw text. A dead deploy is found by the lock and the
   marker is resolved with an alarm. A failed rollback leaves a stand-in that says so and a critical alarm. Holds and
   refusals change nothing.

All four conditions of 03 are met: deploy-only settings (step 0, condition 8), output from fixed words (condition 9, L6),
a half-finished deploy recovered (condition 5), served files fixed-field and key by regular expression (condition 9, L6).
Licences and terms: standard library only; test runs use test names on the shared machine, listed as [S] steps, and touch
no public name. Nothing for the maintainer.

## Evidence

- Plan steps 0, 10 and the "Recorded and described" row; the limits table L6, L8, L10; "To the maintainer".
- `docker image prune` is limited to dangling images carrying the project's label; it deletes no public content.
- No secret, host, address or home path is written in the plan itself.

## Decisions and open points

Conditions for the build (the second look will check them):

1. **The snapshot of `results/`** (step 6) is a copy of files that may hold viewer-derived text. Put it in a mode 700
   folder under the state folder, not a shared scratch root, and remove it on every exit path including a crash (the next
   run removes a leftover). Never publish or log it.
2. **The deploy settings file** must be created with mode 600 before the values are written, and `deploy install` must not
   echo the `sed` result or the variables on any failure path. The privacy test covers the install output too.
3. **Probe log and stand-in text** carry no host name, URL or body. The stand-in's failed-update page says so in fixed words.

Notes, not blocks: the disk is at 87 % and the headroom check may hold the first live deploy; AP-45 is not in this clone and
the plan already uses `public-check`, `downtime` and `results-check` as evidence, not as the only gate.

## Workflow observations

Plan 05 answered the data questions inside its own design again. The "limits and what feeds them" table is worth keeping.
