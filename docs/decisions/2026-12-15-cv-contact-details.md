---
title: The CV screen may show the maintainer's email address, phone number and LinkedIn link
status: superseded
owner: the maintainer
last_updated: 2026-12-15
---

# The CV screen may show the maintainer's email address, phone number and LinkedIn link

**Superseded in part** by [no phone number and, for now, no pictures](2026-12-15-cv-no-phone-no-images.md): the phone
number is not shown.

**Decided by:** the maintainer, admin session 2026-12-15 (`admin/sessions/2026-12-15-lab-screens.md`).

The maintainer's words: "Yes, my CV is okay to show my email and LinkedIn link and phone number - would it be possible
to generate images instead of text? It will be easier then to avoid simple scrapers to get them"

## Decision

The CV screen of the public page (AP-33) may show three contact details of the maintainer: the email address, the phone
number and the link to the LinkedIn profile. This is a narrow exception to "no personal data" in `RULES.md` §1,
`CLAUDE.md` and [compliance has a veto](2026-12-14-compliance-and-security.md), for that screen only. Everything else
those say stands, and no other personal fact is allowed by this decision.

## Conditions

1. **The values never enter the repository.** Not in files, commits, commit messages, run records, logs or any terminal
   output, and not in this file. They live only in the server's private configuration, outside every repository, and
   are read when the page is served or deployed. The LinkedIn link that `README.md` already carries is the one exception
   that was there before.
2. **Email and phone are images, never text.** The server draws them as pictures; the page holds no email or phone
   number as text, in its markup, its scripts or its data. Their alt text says what they are ("email address, shown as
   an image") and never the value.
3. **What the images are for, said plainly.** They stop simple scrapers that read text from pages. They do not stop
   text recognition (OCR): anybody who wants the values can still read them from the picture. The maintainer accepts
   that.
4. **The private list catches a leak.** Once the private list exists (`admin/requests/2026-12-14-private-list.md`), the
   email address and the phone number belong in it, so that the scan flags them anywhere they appear in the repository
   or its history.

## Not decided here

The design of the CV screen and any further content of the CV wait for the maintainer's separate message; another
personal fact needs another decision of the maintainer.
