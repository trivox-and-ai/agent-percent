---
title: Alarms of the server are pushed through ntfy.sh
status: decided
owner: the maintainer
last_updated: 2026-12-15
---

# Alarms of the server are pushed through ntfy.sh

**Decided by:** the maintainer, admin session 2026-12-15 (amended the same day before any use) (`admin/sessions/2026-12-15-lab-screens.md`), answering
`admin/requests/2026-12-15-alarm-push-channel.md`. The maintainer's words: "ntfy.sh is good to use for notifications".

## Decision

Warnings and critical alarms of the monitor (AP-40), and their clearing, are also pushed to the maintainer's devices
through the public ntfy.sh service. The maintainer subscribes to the topic in the ntfy app. The channels that need no
account (the admin session, the page's state line, request files) stay as they are.

## Conditions

1. **The topic may be public.** The maintainer's words: "I'm fine with public notifications unless it disclose anything
   that allows to hack the system". The topic name may be in the repository and shown on the page, so that viewers can
   follow the alarms too. Because anybody who knows it can also post to it, a pushed message is a hint, not proof: the
   admin session and the page show the true state.
2. **A message holds nothing that helps an attack.** Only the kind of alarm, its level, a number and the time. Never a
   host name, address, port, login or account name, path, internal service or container name, software version beyond
   what the repository already publishes, error text or trace, token, or which guard or check failed and how. A message
   that would carry any of these is not sent; a check with a known test value of each kind fails when it would be.
3. **Push is extra, never required.** Without the topic, or when ntfy.sh fails, the monitor and the other channels go on.
4. **No account and no cost** for now. A reserved topic or an own ntfy server is a later choice of the maintainer.

## What would make us revisit

Messages posted to the topic by somebody else, the service changing its terms, or the project moving to a server that
runs its own notification service (AP-4).
