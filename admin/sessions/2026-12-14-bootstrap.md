---
title: "Bootstrap session"
status: active
owner: the maintainer
last_updated: 2026-12-14
---

# Bootstrap session, 2026-12-14

The maintainer's first working session, held before `/admin` exists.

- **Asked:** how to reach autonomous work soon, with the admin dialogue running beside it, and whether the workflow
  can pause near a usage limit.
- **Decided:** the files dated 2026-12-14 in `docs/decisions/`.
- **Rule added:** `RULES.md` §3, review and retro run automatically after every build. Reason: until the stage
  skills exist, nobody but the maintainer checked a build or learned from it.
- **Rule changed:** the same line now adds the test and merging without asking. Reason: the maintainer does not want
  to be asked about merges that reviewer and tester agree on.
- **Rule changed:** the retro opens tickets sparingly: fix now, else extend a related open ticket, else a new one
  (`finish` skill, `supervisor` agent). Reason: the maintainer wants no flood of small tickets.
- **Opened:** AP-8 to AP-13. **Moved up:** AP-7.
- **Direction given:** popular games without legal obligations (AP-1).
- **Direction given:** the operational agent runs separately and is ready once it streams (AP-5); two spaces (ADR-002).
- **Direction given:** product and support share the work 50:50, obvious bugs go first, and a first prototype is built
  now (AP-1, AP-18). Reason: everything finished so far was support.
- **Direction given:** the website explains the development workflow and the operational agent beside the backlog, at a
  very high level (AP-19); a technical writer step after every build keeps documents and screens true (AP-6).
- **Direction given:** a video is published when a run reaches the best published one, on the project's own website;
  then the next game can start (AP-20).
- **Accepted:** the test levels and time limits of AP-12.
- **Asked of the maintainer, open:** `admin/requests/2026-12-14-foreman-github-login.md`.
- **Answered:** `admin/requests/2026-12-14-unattended-use-terms.md`.
- **Asked:** why the checks of AP-14 failed round after round, and what to fix in general. Answer: each fix closed the
  case that was found, not its kind. **Rule added:** fix the kind of fault; a guard lists what is allowed (`finish` skill,
  `tester` agent). One more round after the third was approved.
- **Rule loosened:** the hook on commands has to stop mistakes, not deliberate bypass
  (`docs/decisions/2026-12-14-what-the-command-hook-is-for.md`). **Rule changed:** a ticket whose checks do not agree
  after three rounds no longer waits for the maintainer. Reason: the maintainer expects this to go on by itself.
- **Decided:** the CI job that looks for private data is required for a merge into `main`, once AP-14 is merged. The
  first game is Freedoom (AP-1).
- **Decided:** the foreman (AP-8) is postponed. `/admin` (AP-7) waits for it and is defined then: until agents run by
  themselves, this session is the admin dialogue.
- **Corrected:** the product is the platform that streams how speedruns are searched for and invented, not the runs. AP-18
  ignored that and is rewritten (`docs/decisions/2026-12-14-the-show-is-the-search.md`).
- **Direction given:** the way the development agent searched for a route through E1M2 is what the stream should show. It
  is written down as the model for the operational agent: `runs/AP-18/reference-episode.md`.
- **Rule added:** feedback never stops the work; a `pm` agent reranks, comments, rewrites or cancels tickets and picks the
  next one meanwhile (`RULES.md` §3, `.claude/agents/pm.md`). Reason: the session stopped after every correction.
- **Direction given:** a frontend that runs locally, so that the maintainer can judge the show as a viewer. It is the screen
  of AP-18.
- **Decided:** the operational agent keeps thinking through the command line tool on the maintainer's subscription, as built
  in AP-18. It stops at the usage limit of AP-17.
