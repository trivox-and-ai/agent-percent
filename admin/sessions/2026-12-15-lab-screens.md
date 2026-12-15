---
title: Admin session 2026-12-15, the screens of the page
status: active
owner: the maintainer
last_updated: 2026-12-15
---

# Admin session 2026-12-15: the screens of the page

- **Direction given:** the page gets three screens. The live search with commentary stays the main one and opens first.
  The second, the Agentic Lab, holds the backlog in order of priority, a 2x2 matrix of impact against complexity with a
  rule for choosing among the quadrants, and the agents of the project, with those at work highlighted: what they do,
  which ticket, and the possible next steps. The third is a placeholder for the maintainer's digital CV. Split into as
  many tickets as needed; the architecture stage may open further sub-tasks.
- **Opened:** EPIC-07, the Agentic Lab. AP-27 (the three screens and the CV placeholder), AP-28 (the backlog in order),
  AP-29 (decide how impact and complexity choose the next ticket), AP-30 (the two fields in the board tool), AP-31 (the
  matrix), AP-32 (the agents at work), AP-33 (the CV). **Rewritten:** AP-19 now explains the workflow and the operational
  agent on the Agentic Lab. **Extended:** AP-25 exports the state that AP-32 shows. Record: `runs/AP-27/01-pm.md`.
- **Waiting for the maintainer:** accepting the rule of AP-29 once it is proposed, because it changes how the next ticket
  is chosen; the design of the CV screen, `admin/requests/2026-12-15-cv-design.md`.
- **Decided:** the CV screen may show the maintainer's email address, phone number and LinkedIn link; email and phone as
  images drawn by the server from its private configuration, never as text and never in the repository; the images stop
  simple scrapers, not text recognition (`docs/decisions/2026-12-15-cv-contact-details.md`).
- **Rule changed:** `RULES.md` §1 and `CLAUDE.md` name this exception to "no personal data". Reason: the maintainer's
  decision above. `docs/adr/ADR-001-one-public-repository.md` and `docs/decisions/2026-12-14-compliance-and-security.md`
  are left as written; the new decision names itself as the exception to them.
- **Decided:** everything the CV screen shows, and the specification the maintainer sent, stays on the server outside
  every repository; the repository holds only the code that reads it (`docs/decisions/2026-12-15-cv-content-stays-local.md`).
  The request for the design is answered, and AP-33 is no longer blocked on it.
- **Decided:** the README links the live page; announcing it elsewhere still waits for AP-21
  (`docs/decisions/2026-12-15-the-readme-links-the-live-page.md`).
- **Direction given:** releases. One or several tickets form a release; a release candidate appears once all of them are
  done and must pass the full regression suite before it goes out; every ticket still merges to `main` (rolling);
  regression bugs are high-priority bugs. Releases are shown on the backlog screen and on the matrix. The workflow change
  is a ticket, not done now.
- **Opened:** AP-35 (decide the release model; the maintainer accepts it), AP-36 (the full regression suite), AP-37
  (releases in the board tool), AP-38 (releases on the backlog list and the matrix). Comments on AP-8, AP-12, AP-16,
  AP-23, AP-24, AP-28, AP-29, AP-31, AP-32. Record: `runs/AP-35/01-pm.md`.
- **Waiting for the maintainer:** accepting the release model of AP-35 once it is proposed.
- **Rule changed:** `docs/workflow.md`, "Choosing the next ticket": a regression is always a P1 Bug and is taken first.
  The maintainer's words: "Regression bugs should be treated as high prio bugs", and simple parts may go in right away.
- **Opened:** AP-39, the operational agent draws ideas from published guides, route write-ups, demo files and videos of
  runs; the terms of each source are read before use, outside text stays data, reading is by script, and the viewer sees
  the source of an idea. The maintainer's words: "where to get ideas? I think agent may want to analyse 3rd barty guides
  and/or speedruns to try to repeat them". P3 and last in the backlog until AP-29 and AP-30 score it ("prio to be
  estimated"). Comments on AP-20 and AP-29. Record: `runs/AP-39/01-pm.md`.
- **Opened:** AP-40, a resource monitor for the shared server, by script and cheap: disk free and the project's own use
  by part, memory, load, the lab's processor, the show and the page answering; a warning and a critical level for the
  disk, and at critical the project stops writing films and images and cleans what it owns and may delete, never the
  other project's files and never published content; alarms at the start of the admin session, as a line on the page
  and as a request; a small capped history. The maintainer's words: "tech dept task: monitoring of resources and
  notifications/alarms (especially about free storage space)". P1, ranked second after AP-22 because the disk went from
  78 % to 84 % used in one day. Comments on AP-4, AP-22, AP-23, AP-24, AP-25, AP-26, AP-32. Record: `runs/AP-40/01-pm.md`.
- **Waiting for the maintainer:** whether alarms are also pushed to their devices, and by which channel,
  `admin/requests/2026-12-15-alarm-push-channel.md`.
- **Decided:** alarms are also pushed through ntfy.sh, with a secret topic name kept outside the repository
  (`docs/decisions/2026-12-15-alarms-through-ntfy.md`); AP-40 wires it.
- **Amended:** the ntfy topic may be public; alarms must disclose nothing that helps an attack (the maintainer: "I'm fine
  with public notifications unless it disclose anything that allows to hack the system").
- **Decided:** the CV screen shows no phone number and, for now, no pictures; it lives at this page's address, has no
  analytics and is in English (`docs/decisions/2026-12-15-cv-no-phone-no-images.md`, superseding the phone part of the
  contact decision). The maintainer: "Skip images for now for digital CV and portfolio. Maybe I add them later". AP-33's
  DoD follows.
