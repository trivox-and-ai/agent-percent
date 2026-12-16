---
ticket: AP-43
stage: review
role: reviewer
result: merge
commit: c1ca4b6782bd3e03082e0b6129d61e19f7da8b62
model: sonnet
tokens_out: total 39944
started: 2026-12-16
ended: 2026-12-16
---

## Summary

All four Definition-of-Done items are proven. I ran the three test files myself and they pass. I made one break of the README check and it failed. No blocking finding, two notes.

## Definition of Done

1. F1 to F9 fixed or answered: the build record's table matches the diff (show-checkout, public-check, downtime, show-log, results-check, README literal ROLLBACK=31feace, hook command, show think 0). 31feace exists and is on main. Proven by the diff and the tests.
2. F4 and F5 in show-checkout: the refusal sits before fetch, build and systemctl. The test_show_checkout.py file runs 24 tests, OK (nice). The builder's record lists each test seen to fail on a broken copy. The F4 rule is stricter than the item: it refuses on any clone with no results unless --move-from or --fresh is given, and the item asks only for the case with another results folder.
3. No public name or home path: test_readme_commands.py (4 tests, OK) runs each README command against test values, keeps them inside a temporary home, and fails on an unlisted command. Seen to fail by me (below).
4. downtime and results-check measure what they say: test_checks.py (24 tests, OK). results-check reads the whole story.jsonl and the builder's record shows the same verdict with 0, 500 and 3000 appended events.

## Evidence

- Ran test_checks.py, test_readme_commands.py and test_show_checkout.py with nice on c1ca4b6: all OK. They include the later downtime and HOME fixes, so the earlier test run at 7f47eac is covered by this rerun.
- Put an extra "echo ~" in front of a README command: test_readme_commands fails ("a command of the README that is neither run nor listed with a reason"). The file was restored.
- downtime on a log with a blank line and a CRLF line: "4 seconds down in 1 outages, 3 samples". On a log that ends down: "still down" and exit 1.
- No /home/ path or public name in the diff or in runs/AP-43 (the grep hits are only the rule texts). CI adds both new test files.
- Changed files outside the DoD: board/backlog/006-AP-24.md (adds items for AP-24 that reference this ticket's tools, fair), the ticket move and the runs records. Nothing else.

## Findings

- note: infra/prod-server/downtime, last line of the awk script, prints "1 outages" when there was one outage. Only the still-down message has the plural fix.
- note: infra/prod-server/README.md says the cutover procedure on a live service is not proven again, as the README itself states. This is honest, and the ticket does not claim it.

No blocking findings.
