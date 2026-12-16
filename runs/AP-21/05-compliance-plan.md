---
ticket: AP-21
stage: compliance-plan
role: compliance
result: clear
commit: 15510687268927fad89741b1d09aa0cd4cbec784
model: sonnet
tokens_out: total 24691
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear, with four conditions the second look will check. The design adds static text and CSS to one page: no new data,
request, cookie, image or secret. The one real exposure is the record of the two human tests (who watched).

## What was done

Read the ticket, `04-plan.md` and the Definition of Done. Answers to the four questions:

1. **What does the design touch?** Header CSS and markup and a static three-point statement in
   `services/web/live/index.html`; tests in `services/runner/test_show.py`; six evidence screenshots and two
   test records in `runs/AP-21/`. No personal data, no credential, no outside data (no viewer text, no new request).
2. **Where does each end up?** Page text and screenshots: repository, website. Test answers of a stranger and the
   maintainer: `runs/AP-21/`, public and permanent. Nothing goes to another company; no log is added.
3. **Less?** Yes, already minimal: no script change, no `<img>`, no `<link>`, no cookie or storage; the plan's tests
   forbid them. The statement says "the author", with no name.
4. **Failure.** A static page; the browser run is a loopback fixture server and a headless browser closed under
   `timeout`, so a crash leaves no output beyond screenshots. The risk is the screenshots and the test records, below.

Licences and terms: no new asset, font, library or service; no money. The words avoid "Doom" (ADR-003). Nothing to
name for the maintainer.

## Decisions and open points

Conditions (build must meet them; the second look checks them):

1. **Records of the people tests (items 3, 6, 7).** The plan says "who, when and what they said". Public and permanent:
   write the watcher as a role or a pseudonym ("a friend of the maintainer, not a developer"), never a name, handle,
   workplace or contact, and only with the person's consent to quote their words. No voice or screen recording of the
   person; no quoted detail that identifies them.
2. **Screenshots.** Taken from the fixture server only, of the page alone: no browser chrome, no window title, user
   name, path, private address or tab. The `/cv` shot must show no email image or address (fixture has no server
   configuration); the second look looks at all six.
3. **Fixture picture.** Must be a neutral generated image, not game footage or a third-party image, so that no
   footage without the project's notice and no unlicensed asset is committed.
4. **Ticket comment (item 5)** quotes the maintainer's notes only as already written in the ticket, adds no new personal
   fact, and names no person.

The plan's other open questions (landing screen, wording, closing without people) are for the decider, not compliance.
Note, not a block: question 3 is right to be asked; a ticket that closes with items 6 and 7 unticked must say so.

## Workflow observations

None.
