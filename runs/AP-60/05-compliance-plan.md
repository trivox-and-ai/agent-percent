---
ticket: AP-60
stage: compliance-plan
role: compliance
result: clear
commit: 08c626d767f3f68273cbd2d9f5a9cebcfef21a9b
model: sonnet
tokens_out: total 32641
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The plan redraws a list of public board data as a table and adds one read of AP-25's state file, which that
ticket already publishes. No new place where data is written, sent or shown, and no new licence, platform term or cost.
Three notes for the build.

## What was done

Read `board/backlog/008-AP-60.md` and `runs/AP-60/04-plan.md` (earlier records 01-03 are the board's own look).
Nothing was run beyond reading.

## Evidence

The four questions, for personal data, credentials and outside data.

1. **What the design touches.**
   - Ticket fields from the public board export (key, title, type, priority, status, links).
   - The `/dev-state` answer of AP-25: stage, role-named agent, ticket key.
   - Colour values and layout.
   - Made-up fixture tickets for the screenshots.
   - No credential, no viewer data, no third-party service.
2. **Where it ends up.**
   - Rendered in the visitor's browser on the website, which is the board's existing publication.
   - Screenshots and the fixture check result go to `runs/AP-60/` (public history), made only from invented titles.
   - No new file written at run time, no log, no new route (`serve.py` is untouched), no other company.
3. **Less is possible?** It already is the minimum.
   - It reuses AP-25's poll instead of a second `/dev-state` read.
   - It shows an agent name only when fresh (under 90 s), only when role-shaped, and otherwise shows none and invents none.
   - It keeps nothing, since there is no storage.
4. **On failure.**
   - Missing, stale, `updating` or hostile state leaves the status without an agent. Cases H(2) to H(8) cover it.
   - All strings are set as text and links come from the checked `file` and `kitchen` fields. The existing HTML-sink test stays.
   - The page never says "nothing is in work".
   - The heavy run starts a local server and headless Chrome on loopback and stops them by pid. Only `/lab` is opened.

Licences and money: the type colours and shapes are the project's own, with no font, icon set or library added. Nothing is
rented or bought. No platform terms are touched.

`python3 tools/check_private.py` is for the finished change and was not run here.

## Decisions and open points

Notes, not blocks:

- **Role-shaped is not the same as a role.** The page filter `^[a-z][a-z0-9-]{0,39}$` also lets through a lower-case first
  name. The plan trusts AP-25's allow-list for the mapping and says so ("what this plan cannot prove"). The build should
  keep check H(6) and also test one plain lower-case word that is not a role, then record that AP-25's writer is the real
  gate. AP-25's own compliance record covers it, so this is not a block here.
- **Screenshots.** Before commit, as planned, scan the fixture texts and the PNG folder. Capture the page only, never the
  desktop, and show no real dev-state file. Use the fixture file in the scratch clone. The plan already says this.
- **Fixture board.** It must have no real ticket text, key text or person's name. The plan says the same.
- **Width change.** Widening the Lab section shifts AP-25's `#dev` block too. It is not a private-data matter, and the
  decider has it as open choice 1.

## Workflow observations

None.
