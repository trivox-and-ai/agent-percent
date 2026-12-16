---
ticket: AP-42
stage: compliance
role: compliance
result: clear
commit: c869954540ddd0d62681e0921f64ba7ad52b5ad5
model: claude-sonnet-5-5
tokens_out: total 32644
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. The change is records and board files only: the plan, its two checks, the deploy record, a new backlog ticket (AP-43) and the move of AP-42 to in-review. No code, unit or hook is in the diff. Nothing private, no licence and no money is involved.

## What was done

Read the ticket, the first look (`02-compliance-plan.md`), the decision (`03-plan-decision.md`), the deploy record (`04-deploy.md`) and `git diff base...HEAD` (7 files, all under `board/` and `runs/AP-42/`). Ran `tools/check_private.py commits base..HEAD`: exit 0, no findings. The private list is missing on this clone, so names, streets and the like were not checked by the tool. Searched the records by pattern for home paths, addresses, IP numbers, tokens and public host suffixes: nothing.

## Evidence

- Home folder: 0 occurrences of an absolute home path in all four records. The record shows `~` throughout.
- Public name: not printed. The probe prints codes only. `systemctl status`, `journalctl` and `show open` were not run. The record only says "the public name" and "the VPN's funnel".
- The one hash in the record is a count and sha256 of the other project's container list, not names. It reveals nothing about content.
- Helper scripts quoted in the record read the host from the environment file in memory only, and print neither it nor the file.
- Condition 4 of the decision (grep the record for the name and home) is reported as done, with counts of 0. I could not repeat the name check, because I do not open the environment file or hold the name.
- The first look's notes were followed: the probe log was filtered, the record was grepped, F6 went to AP-43, and AP-43's DoD asks for a check that no README command prints the name or a home path.
- Money, licence, platform terms: none. No account, no model call (`show think 0` only), nothing deleted. The other project's snapshot was equal before and after.

## Decisions and open points

Notes, not blocks:

- The deploy record says the scratch folder W is removed after commit. The maintainer or the deploy agent should confirm it is gone. It holds `page.log` (codes only) and `move.log`, and it lives outside the repository.
- `agent.log` and `page.log` inside the show's `results/` were already copied by the show. This is unchanged from the first look.
- The development checkout is still at the old commit, with no guard. This is an operational risk the record names, not a privacy one. Pulling it is for its owner.
- Not checked: the public name against the maintainer's private list, which is absent from this clone.

## Workflow observations

The deploy record's habit of running every output that could hold a home path through `sed`, and then counting, made this check quick.
