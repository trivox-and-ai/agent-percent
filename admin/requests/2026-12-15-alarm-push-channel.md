---
title: Choose how an alarm of the server reaches your own devices
status: answered
kind: account
raised_by: pm, AP-40
blocks: nothing; AP-40 goes on with the channels that need no account
created: 2026-12-15
answered: 2026-12-15
---

## What is needed

In an admin session, say whether an alarm of the server (disk nearly full, the page down) should also be pushed to
your devices, and if so by which channel: for example a message from a chat bot, a push service for phones, or email.
Most of them need an account or a token; create it yourself and put the token into the server's private configuration,
never into this file or the session. Say only which channel; no address or number goes here.

## Why

AP-40 shows open alarms at the start of an admin session, as a line on the page and as a request in this folder. All of
them are seen only when you look. A disk that fills overnight is found only in the morning. A push channel needs an
account or a choice of yours (`RULES.md` §4), so the ticket does not decide it.

## Cost

Usually no money for a few messages a day; the time to create an account and store a token. Some push services charge
beyond a free tier.

## Cheapest alternative

No push channel: alarms are seen at the next admin session and on the page, and at disk critical the project stops
writing large things and cleans up its own files by itself.

## Answer

(written in the admin dialogue; never by the agent that raised the request)

2026-12-15, admin session: ntfy.sh (`docs/decisions/2026-12-15-alarms-through-ntfy.md`). Wired by AP-40.
