---
title: May the public page count visits and clicks as AP-86 describes, and should it tell people apart?
status: answered
kind: legal
raised_by: the pm (AP-86, the maintainer's idea of 2026-12-23)
blocks: AP-86
created: 2026-12-23
answered: 2026-12-23
---

## What is needed

Two answers, each one word or one line:

1. **The default design, yes or no.** The page server counts, on this server only, which screens are opened, what is
   clicked and for how long a screen is watched, as AP-86 lists. It stores **no visitor address in any form** (not
   whole, not shortened, not hashed), no cookie, nothing in the browser's storage, no browser identification string and
   no fingerprint; only counts per hour and per day. The footer tells every visitor so in one sentence and links to a
   public page that lists every field. Is that enough for the country the site is run from, or does it need a consent
   banner or other wording?
2. **Telling people apart, yes or no.** Without an identifier the page can say "120 visits today" but not "80 different
   people today": a reload is a new visit. Telling people apart needs one of these, and each is a legal question:
   - (a) a hash of the visitor's address and browser string with a secret that is held only in memory and replaced
     every day at midnight UTC, so that yesterday's counts cannot be joined to today's; the address itself is never
     written; or
   - (b) a random identifier kept in the visitor's browser storage, which in the EU usually needs consent first; or
   - (c) neither (the default).

## Why

The maintainer asked on 2026-12-23 for visitor counts and site activity, "only locally, no 3rd party resources". Counting
without any identifier is very likely free of personal data; any form of the address, even hashed, is personal data in
the EU's reading, and storing anything in a visitor's browser is governed by consent rules. Those are legal judgements,
which `RULES.md` §4 leaves to a person.

## Cost

No money. Two answers. Option (a) adds roughly a fifth to AP-86's build; (b) adds a consent prompt on the page.

## Cheapest alternative

If there is no answer, AP-86 waits (it is ranked behind other work, so nothing stops). If the answer to 1 is no, AP-86
is rewritten to whatever wording or prompt the answer names. If the answer to 2 is (c), the report counts visits and
peak simultaneous viewers, never people.

## Answer

"yes, deal with consent dialog" (the maintainer, admin session 2026-12-23). Read as:

1. Yes: the default design stands for every visitor, with no identifier, counts only and the footer sentence.
2. People are told apart only by option (b), a random identifier in the visitor's browser storage, set only after the
   visitor agrees in a consent dialog. Declining, or not answering, means default counting with nothing stored in the
   browser. The choice can be changed from the footer at any time, and withdrawing deletes the identifier.

Recorded in `docs/decisions/2026-12-23-visitor-counting-with-consent.md`.
