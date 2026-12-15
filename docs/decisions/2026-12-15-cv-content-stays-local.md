---
title: Everything the CV screen shows stays on the server, outside every repository
status: decided
owner: the maintainer
last_updated: 2026-12-15
---

# Everything the CV screen shows stays on the server, outside every repository

**Decided by:** the maintainer, admin session 2026-12-15 (`admin/sessions/2026-12-15-lab-screens.md`). Extends
[the contact details decision](2026-12-15-cv-contact-details.md), which stands.

The maintainer's words: "Please don't put it as the code in history tracking, let's set it up only locally here. Also
fine to have them in session history, only avoid putting them in git."

## Decision

The maintainer sent the specification of the CV screen. Its content — the text of the CV, the facts, the pictures, the
open questions and the specification itself — is kept only on the server, in a private folder outside every repository.
Nothing of it is committed, not even in a run record, a ticket, a test or an evidence file.

The repository holds only the code of the screen. That code reads the content from the private folder when the page is
served, and shows a neutral placeholder when the folder is empty or missing.

## Conditions

1. **Not in Git.** No file, commit, commit message, ticket, run record or evidence holds CV content or the name of the
   private folder. Tests and screenshots use made-up content.
2. **Sessions may read it.** A development session may read the private folder to build the screen, as the maintainer
   allowed. It does not print the content to a terminal that may be broadcast, and it does not copy it into the
   repository's working tree.
3. **The contact conditions still hold.** Email and phone are images drawn by the server, as decided before.
4. **The private list catches a leak.** Once it exists, the maintainer's name, email address and phone number are in it.

## Not decided here

The specification's own open questions (where it is hosted, analytics, photo, screenshots and the rest) are kept and
answered with it in the private folder. Where they touch this project — hosting outside this page, a domain, analytics —
they come back to an admin session.
