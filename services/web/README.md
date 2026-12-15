# Web

**Runs on:** the production server. **Status:** not started, but for `live/`, the prototype of the live page (AP-18), which runs locally.

The public site: stream widget, viewer chat (moderated), the read-only board with priorities and what is in flight, CI/CD status, the project description, and links to the maintainer's GitHub and LinkedIn (both are in the root `README.md`). The page has three screens: the live search, the Agentic Lab and the maintainer's CV (AP-27); the CV may show an email address and a phone number only as images drawn from the server's private configuration (`docs/decisions/2026-12-15-cv-contact-details.md`). It reads exports; it never writes to the system.
