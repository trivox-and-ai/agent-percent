---
title: Admin session 2026-12-16, builds beside each other, short speedrun runs, the forge
status: active
owner: the maintainer
last_updated: 2026-12-16
---

# Admin session 2026-12-16: builds beside each other, short speedrun runs, the forge

- **Asked:** whether one heavy build may run with light builds beside it, replacing "one ticket in build at a time"
  (`admin/requests/2026-12-16-heavy-and-light-builds.md`). **The maintainer:** "Yes, you can run build."
  **Decided:** `docs/decisions/2026-12-16-one-heavy-build-light-beside.md`; `docs/workflow.md` changed.
- **Asked by the maintainer:** why the page's agent rests while development goes on; it was expected to run. The
  answer: it thinks only in `show think`, which nothing in the line started. **The maintainer:** "yes, start short runs
  while I'm connected in the loop, as a separate agent on the background". **Decided:** while the maintainer is
  connected, a background agent runs `show think 15` on the live show, one run at a time, the next after the last
  ends; no run starts when the maintainer is away (`docs/workflow.md`). It is a heavy job of the live show.
- **The maintainer:** "let's put into the human-related tasks - arrange access to a separate build PC and then run heavy
  operations there (let's call it forge)". **Decided:** a request for the forge, and a ticket for moving heavy jobs onto
  it once access exists, filed by the `pm`.
- **The maintainer:** "main page layout should be reworked: navigation panel should be clearer visible and be placed
  in the more comon got the menu/navigation place, e.g. center on top. Main screen should better describe the problem
  being solved with this site [...]". **Decided by the `pm`:** these are the notes AP-21 waited for; AP-21 is rewritten
  (`runs/AP-21/01-pm.md`).
- **The usage guard paused the line** at 81% of the five-hour limit. The maintainer asked whether the speedrun agent
  paused too; the guard blocked the check, and the maintainer ran `pgrep` (nothing running: it had paused). Filed:
  `admin/requests/2026-12-16-read-only-checks-in-a-pause.md`.
