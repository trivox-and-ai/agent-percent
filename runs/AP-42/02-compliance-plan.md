---
ticket: AP-42
stage: compliance-plan
role: compliance
result: clear
commit: 7054d65e971a62078c04270c8634296a1cd4a8fd
model: claude-sonnet-5-5
tokens_out: total 30726
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. The cutover touches the show's own service, checkout and results, and a local probe that reads the public name from the environment file. It prints status codes only. No new place sends, stores or shows personal data, a credential or the public name. No licence, platform term or money is involved.

## What was done

Read the ticket, `runs/AP-42/01-plan.md`, `infra/prod-server/show-checkout` and `services/runner/show`. Checked every command in the plan that prints to the screen against what those scripts print. Ran `tools/check_private.py commits base..HEAD`: the private list is missing on this clone, so only pattern checks ran. The diff is the plan file only.

The four questions:

1. **What it touches.** The environment file (read only by the probe, for the host name), the show's journal, `results/` (3.3 MB of the show's own state and films), the user unit, and the other project's containers (listed read-only for a snapshot).
2. **Where it ends up.** The probe's output is a time and two codes in a temporary folder outside the repository, removed at the end. The deploy record gets paths with the home folder replaced by `~`. The snapshot is printed as a count and a hash, never as names. The other project's data goes nowhere.
3. **Less of it.** The name is not written to any file or command line. `systemctl status`, `journalctl` and `show open` are not run unfiltered. `show think 0` calls no model. Nothing is deleted. This is as little as the job allows.
4. **Failure.** The plan names the lines that print the public name, and its failure advice avoids them (filtered journal, `is-active`). `show-checkout`'s own failure hints are printed text, not run commands. A probe error prints only its class. A half-done move has a rollback. A failed permission check ends in an admin request.

## Evidence

- `show status` prints only running or not running and docker stats. `show think` prints a fixed line and the agent's output, and not the address (only `show start` and `show open` print it). So `cat think.log` and `move.log` do not show the name, as long as `show-checkout` never runs `show start` itself (systemd does).
- `show.env` is matched by `.gitignore`.
- `check_private.py`: no findings, with the warning above.

## Decisions and open points

Notes, not blocks:

- **Probe and logs.** The probe puts the name in an f-string URL, in memory only. Keep `$W` out of the repository and the screen. Do not `cat` `page.log` before the `awk` filter. It holds codes only, so this is a precaution.
- **Deploy record.** After the run, grep it for the public name and the home folder before commit. The private list is not installed here, so the check is by hand against the name the deploy agent knows from the environment, without printing it.
- **`agent.log` and `page.log`** in `results/` are copied or rewritten by the show. The agent redacts the name, the login and the host. This was there before and is not made worse.
- **F6** (the journal printing the address) is rightly deferred to the follow-up README ticket. The follow-up should also say that the follow-up record never quotes the name.
- Restarting the project's own user service is not a case of `RULES.md` section 4. If the permission check refuses it, the plan's request path is right.

## Workflow observations

The first look is useful when it comes with the list of what each command prints. This plan gave it, so the check was quick.
