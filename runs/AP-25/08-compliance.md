---
ticket: AP-25
stage: compliance
role: compliance
result: clear
commit: 29b0205e636abf6b18379f7f3b22ac7d5edaa658
model: claude-sonnet-5-5
tokens_out: total 40526
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The change publishes one new file, `dev-state.json`, made of enums, ticket keys, times, fixed sentences and
checked text, and serves it read-only at `/dev-state`. No host name, path, address, account or viewer text reaches it
or the records. No new licence, no money. Notes below.

## What was done

Read the ticket, `05-compliance-plan.md`, `06-plan-decision.md`, the whole diff `base...HEAD` (records, evidence files
and two screenshots included) and `tools/devstate.py` (header, constants, helpers). Ran the pattern scan.

1. **New places where data is written, sent or shown.** (a) `dev-state.json` in the ignored results folder, rewritten
   every 20 s, present state only, no history; (b) `/dev-state` in `serve.py`: opens with no-follow, regular file only,
   size cap 64 KiB, answers the file and its age, never wakes the lab; (c) the "Development now" block on the page, all
   strings set with `textContent`, at most 10 alarm lines; (d) stage markers in a private folder outside Git, dropped
   after 6 hours; (e) the unit and timer in `infra/prod-server/`, with the development repository, the sessions' folder
   and the checkout left as settings given at install and never committed with a value. No other company, no model call.
2. **What the first look asked for.** Alarm lines come only from the monitor's own sentences (docstring and docs say so;
   the tests list the broken versions); the monitor folder's path is never read into a value; output on the terminal is
   fixed words; the whole file is scanned before publication and any finding gives "not known"; the exporter runs from
   the show's checkout, not the development repository; the import of the monitor's code is tested. Condition 3 of the
   first look (keep the import test) is met according to the build record's broken-version list.
3. **Pattern scan.** `python3 tools/check_private.py commits base..HEAD` ended with exit code 0. It warned that the
   maintainer's private list is missing or empty, so names and the like were not checked by it. This is a standing
   condition of the clone, not of this change. I also searched the diff, the evidence outputs and the build record for
   home paths, temp paths, addresses, mail forms, token prefixes and this computer's host name: no hit beyond
   `127.0.0.1` with a random port and a made-up test address in the evidence scripts.
4. **Pictures.** `lab-dev-1440.png` shows made-up tickets (AP-900 to AP-902), the fixed disk alarm sentence and the
   page's own text; no path, host or person. `lab-dev-390.png` is the same state at phone width (same run, same source);
   I read the 1440 one only.
5. **Data kept.** Present state only; markers expire; no log of who watched. The page shows that development works or
   rests and, through "the maintainer's session is open", an implied presence; accepted at the first look, unchanged.
6. **Secrets as arguments.** `begin KEY STAGE ROLE` takes only enum-checked values; no secret passes as an argument.
7. **Licences, terms, money.** Standard library only; the headless browser used in the evidence was already used by
   earlier tickets; no new dependency or service. A user timer on the project's computer costs nothing.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: exit 0, warning that the private list is empty.
- Grep of the diff for the computer's name: 0 hits.
- `git diff base...HEAD --stat`: 32 files; the only runtime files are `tools/devstate.py`, `serve.py`, `index.html`
  and two unit files; the rest are documents, tests and evidence.

## Decisions and open points

Notes, none a block:

- The scan's private list is missing in this clone; the maintainer fills it with `tools/check_private.py install`.
  Names and streets were therefore only checked by my own reading. The exporter itself runs the same scan on every text
  it takes in, so its own list will matter once installed (AP-47 proves the installed run).
- I did not read all 4,500 lines of the tests and evidence scripts line by line; I searched them for private-looking
  values and read the outputs the build record quotes. The two output files that hold failing runs (`mutations-output.txt`,
  `page_check-output.txt`) had no hit.
- `lab-dev-390.png` was not opened by me; the page source and the 1440 picture come from the same fixed state.
- The installed timer, a real alarm and a real session are AP-47's, not claimed here (STATUS.md says so).

## Workflow observations

The build record's summary named the conditions and the count of broken versions, which let the second look go straight
to the new places data is shown. A pattern scan that only warns when the private list is missing is easy to read past;
the retro may want it to be louder.
