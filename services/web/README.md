# Web

**Runs on:** the production server. **Status:** not started, but for `live/`, the prototype of the live page (AP-18), which runs locally.

The public site: stream widget, viewer chat (moderated), the read-only board with priorities and what is in flight, CI/CD status, the project description, and links to the maintainer's GitHub and LinkedIn (both are in the root `README.md`). The page has three screens: the live search, the Agentic Lab and the maintainer's CV (AP-27); the Agentic Lab lists the open tickets in the order they are taken, read from the page server's `/board` (AP-28); the CV may show an email address, only as an image drawn from the server's private configuration, and never a phone number (`docs/decisions/2026-12-15-cv-no-phone-no-images.md`); the page server's `/cv/text` and `/cv/email.png` read them from the folder named by the setting `AGENT_PERCENT_CV` on every request, and `python3 live/cv.py check` tells the maintainer which file or field is wrong (AP-33); the Agentic Lab's "Development now" block reads `/dev-state`, the development system's state that
`tools/devstate.py` exports, and decides whether it is recent by the age the server measures, never by the viewer's
clock (AP-25). It reads exports; it never writes to the system.
