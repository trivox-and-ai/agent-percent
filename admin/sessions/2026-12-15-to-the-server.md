---
title: Admin session 2026-12-15, moving to the server
status: active
owner: the maintainer
last_updated: 2026-12-15
---

# Admin session 2026-12-15: moving to the server

- **Direction given:** the agent thinks on the subscription only while the maintainer is connected in a terminal, from
  any device. Otherwise the page says that it rests and waits for a human decision, and at the usage limit that it waits
  for some tokens. The development system shows the same (AP-25).
- **Direction given:** a free public name through the maintainer's VPN, and the server joins that VPN with a tag so that
  it can reach none of the maintainer's other devices. The rules were changed by the maintainer's request and tested,
  and a refused connection was seen.
- **Decided:** use the shared server now, before the other project moves out; see
  `docs/decisions/2026-12-15-the-first-server.md`.
- **Direction given:** move the whole project there, with a command on the maintainer's computer that opens the
  development session on the server, and the work continues from that session. Open work becomes tickets with
  priorities: AP-21 to AP-26.
- **Waiting:** the maintainer's notes on the page, for AP-21.
