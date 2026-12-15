---
ticket: AP-41
stage: compliance-plan
role: compliance
result: clear
commit: 4ca4f101418bdcb66e8fdda861709e0d94b803f2
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 22262
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. The design moves where the show runs from and adds a guard; it creates no new place where personal data, credentials or outside data are written or shown. No licence, platform terms or money are involved.

## What was done

Read the ticket and `01-plan.md`; looked at the structure of the user unit as installed today (no secret in it; the secrets sit in the environment file it references, which was not opened).

## Evidence

1. **What the design touches.** The show's working location, a new clone of the public repository, one hook, one guard script, a unit file kept in `infra/`, and a copy of `services/runner/results/` (gitignored, 2.8 MB now, films later). No credential is read or written: the clone is anonymous over HTTPS, and the unit refers to the environment file by `%h`, not by value. No viewer or web data is touched.
2. **Where it ends up.** Clone and results stay in the same user's home, outside Git. The unit file goes into the public repository: it holds only paths with `%h`, a description and timeouts. Guard refusals print to the terminal or journal and name a checkout kind and a path relative to home, not a secret. Nothing goes to another company.
3. **Less of it.** Results are copied, not moved, and nothing is deleted; the copy is a one-time step. The plan keeps the old folder, which holds the same data twice on one disk. That is acceptable and the plan says removing it is a separate decision.
4. **Failure.** A refused start prints a reason and starts nothing; `stop` and `status` stay unguarded. A failed cutover returns to the old unit, kept as a backup file. The backup unit and any `diff -r` output must not be committed with the environment file path content beyond `%h/show.env` (the name of the file is fine; its content is never to be printed).

Test-show exception: requires both a non-public port and a non-public lab name, so it cannot remove the public lab. Sound.

## Decisions and open points

Conditions for the second look, none blocking:
- The deploy record and the infra README must not show the content of `show.env`, and the script must not take a secret as an argument or echo the environment.
- Test fixtures use throw-away repositories with no real remote URLs or credentials; the script's `git clone` URL must carry no token.
- The cutover record must show only paths and the measured downtime, not unit content with secret values.
- Note: the guard is advisory against the same Unix user; the plan says so honestly, and the separate operational user is AP-23's.

## Workflow observations

None.
