---
title: Visitors are counted without an identifier; different people are told apart only after consent
status: decided
owner: the maintainer
last_updated: 2026-12-23
---

# Visitors are counted without an identifier; different people are told apart only after consent

**Decided by:** the maintainer, 2026-12-23, answering
[the request](../../admin/requests/2026-12-23-visitor-counting.md) with "yes, deal with consent dialog"
(`admin/sessions/2026-12-23-visitor-counting.md`).
**Supersedes in part** item 5 of [the CV screen's decision](2026-12-15-cv-no-phone-no-images.md), "No analytics. The CV
screen sets no cookies and loads no tracker, like the rest of the page": the page, the CV screen included, now counts
visits on this server as below. What stays: no cookie and no tracker or other third party, on any screen.

## The decision

- **For every visitor:** the page server counts on this server only, with no third party, what AP-86 lists. Those are
  counts per hour and per day, with no visitor address in any form, no cookie, no browser identification string and no
  fingerprint. One sentence in the footer says so and links to a public page that lists every field.
- **Telling people apart:** a random identifier is kept in the visitor's browser storage, and only after the visitor
  agrees in a consent dialog.
  - Declining, or not answering, means the default counting, with nothing stored in the browser.
  - The choice can be changed from the footer at any time, and withdrawing deletes the identifier.
  - The dialog does not block the page or the live picture.
  - The server never stores the identifier next to an address.
- **What is shown:** the metrics view, on the Agentic Lab screen as well, shows only aggregates. A count of different
  people comes from consenting visitors only and is labelled that way.
- **Storage stays bounded** as AP-86 sets out: hours fold into days, days are dropped after 400, and the file has a size
  ceiling.

## Why

The maintainer wants to know how many people visit and what they do, kept locally. Counting with no identifier needs no
consent. Telling people apart needs one, and storing one in a browser needs the visitor's agreement first. The consent
dialog gives both, and a visitor who says no loses nothing.

## Revisit when

A visitor or an authority questions the dialog or the footer wording, or the site is run from another country.
