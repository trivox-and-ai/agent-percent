---
ticket: AP-44
stage: compliance
role: compliance
result: clear
commit: ec1f9b71a39a19630dfeb68e83692f011230200c
model: sonnet
tokens_out: total 30400
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. The change is wording in rules and READMEs, one backlog ticket line, and the AP-22 deploy record. Nothing private,
no licence or money, no new place that data is written or sent. One note on `tester.md`.

## What was done

Read `git diff base...HEAD` (six files) and ran `python3 tools/check_private.py commits base..HEAD`: exit 0, but it warns
that the private list is missing, so names and streets were not checked by the tool. The open request
`admin/requests/2026-12-14-private-list.md` covers that. I checked by hand instead.

## Evidence

- `runs/AP-22/25-deploy.md` (the one large addition): searched for home paths, addresses, IPs, emails, tokens, key
  assignments. Only `~/`-relative paths and the loopback address appear. The public name is never printed: the
  probe script reads it from the environment file at run time and prints status codes only, and the record says so.
  Hashes shown are of `best.json` and of a count/hash of the other project's containers, not names or content.
  No viewer data (only "nobody came"). The record also says its scratch folder was removed.
- `.claude/skills/finish/SKILL.md`: adds a rule that server plans use literals, run detached, find processes by pid file
  and mark foreign checkouts. This reduces secrets in arguments and shared-state risk; nothing new is sent or stored.
- `.claude/agents/tester.md`: allows read-only looks at a live service the ticket is about. Nothing is written or sent.
  It also forbids any command there that could start, stop or write. Note below.
- `board/README.md`, `tools/README.md`, `board/backlog/033-AP-43.md`: text only; no personal data.
- No absolute paths added (grep of added lines for `/home/` and `/tmp/`: none).

## Decisions and open points

Note, not a block: the tester change gives a role a view of live files, which can include the page's private
configuration. The text limits it to the service, its checkout and its files, read-only, and the ticket's own items. It
comes from AP-42's retro (proposal 2), where the supervisor applies wording fixes. I read it as a net tightening (it bans
even refused write attempts). If the maintainer sees it as a loosening, it should be confirmed in an admin session. A
tester should also never open an environment file; the line does not say so. Suggest adding that wording next time.

## Workflow observations

The private-list warning is again present; the existing request covers it.
