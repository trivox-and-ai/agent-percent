---
title: Alarms of the server are pushed through ntfy.sh
status: decided
owner: the maintainer
last_updated: 2026-12-15
---

# Alarms of the server are pushed through ntfy.sh

**Decided by:** the maintainer, admin session 2026-12-15 (`admin/sessions/2026-12-15-lab-screens.md`), answering
`admin/requests/2026-12-15-alarm-push-channel.md`. The maintainer's words: "ntfy.sh is good to use for notifications".

## Decision

Warnings and critical alarms of the monitor (AP-40), and their clearing, are also pushed to the maintainer's devices
through the public ntfy.sh service. The maintainer subscribes to the topic in the ntfy app. The channels that need no
account (the admin session, the page's state line, request files) stay as they are.

## Conditions

1. **The topic name is a secret.** On the public service anybody who knows a topic's name can read and post to it. The
   name is long and random, lives only in the server's private configuration, and never appears in the repository, a
   log, a run record or terminal output. The maintainer sets it and subscribes to it.
2. **A message holds no private data.** Only the kind of alarm, its level, a number and the time: no host name, address,
   path, account or token. A message that would leak is not sent.
3. **Push is extra, never required.** Without the topic, or when ntfy.sh fails, the monitor and the other channels go on.
4. **No account and no cost** for now. A reserved topic or an own ntfy server is a later choice of the maintainer.

## What would make us revisit

Messages posted to the topic by somebody else, the service changing its terms, or the project moving to a server that
runs its own notification service (AP-4).
