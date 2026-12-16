# `admin/` — the administration pipeline

The one place where a person meets the workflow. It runs as a free-text dialogue (`/admin`, AP-7) in the
maintainer's own session.

- **`requests/`** — things only a person can do: rent a server, create an account, answer a licence doubt,
  approve a loosened rule. One file per request, `YYYY-MM-DD-<slug>.md`, from
  `docs/templates/human-request.md`. An agent writes the request and blocks the ticket; only the dialogue
  writes the answer.
- **`sessions/`** — one record per dialogue, `YYYY-MM-DD-<slug>.md`: what was asked, what was found, which
  rules changed and why, which tickets were opened.

What the dialogue is for: asking how and why a ticket went the way it did; adding, tuning or deleting rules;
discussing real-world needs and suggestions; opening tickets. A rule changed here names the session in its
reason line.

**Server alarms come first.** Every session in this repository starts with the resource monitor's brief (a
`SessionStart` hook, `docs/monitoring.md`): request texts waiting in its outbox, then the open alarms. It prints
nothing when all is well. The session files the waiting texts with `python3 infra/monitor/monitor.py file-requests .`
on a branch, and commits them to `requests/` through a pull request; the monitor itself never writes into a checkout.
