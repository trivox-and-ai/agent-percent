---
ticket: AP-18
stage: compliance-plan
role: compliance
result: clear
commit: 15af8752c2247031e4e593101a87593450eb0f93
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 21736
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Clear. Game data and the agent's own text go to the model's company, as in every session here; no file, path or
credential is in it. The page is reachable from this computer only. Four conditions for the build are below.

## What was done

Read the ticket, `04-plan.md`, `reference-episode.md`, the earlier first look (`02-compliance-plan.md`), the decision on
the two run modes and the answered request on unattended use.

## Evidence

1. Touches: game state as text, the agent's answers, a virtual-screen picture, a local web page. No viewer data, no web
   pages, no accounts, no money.
2. Goes to: a Git-ignored results folder (the `.gitignore` entry for the lab exists); a story file; the local page on
   127.0.0.1; the model's company (text only). Committed: one evidence file and one still.
3. Less: the agent has no tools and an empty folder; only numbers and known orders reach the lab; a limit on ideas per run;
   the text is checked by `tools/check_private.py` before it is written.
4. Failure: the page says the search stands still; engine messages go to the local log only.
5. Licences: as in `02-compliance-plan.md` (GPL engine, BSD-3 game, Debian packages, browser fonts, nothing
   redistributed). The plan adds no outside script, font or picture.
6. Terms: the request on unattended use was answered: the subscription is for prototyping from a console with the
   maintainer in control; autonomous running uses the API. The plan stays inside this ("under the maintainer's eye").

## Decisions and open points

Conditions, to be checked in the second look:

- The agent runs only when the maintainer starts it from a console and stays in control. No foreman, timer or service
  starts it, and the plan's loop must not be left running unattended on the subscription. Anything continuous waits for
  the API mode (AP-10) and a new look.
- The text sent to the model must be built from a fixed list of fields; the test of the text should also fail on a host
  name, user name, absolute path or address, and be seen to fail.
- `check_private.py` runs on the agent's text before the story is written and before the page shows it; the story and the
  page must not carry the raw model answer, the tokens log with paths, or the engine log.
- The committed still shows the game only; the committed evidence carries no host name, user name, absolute path or
  network address. The page's server must serve only the page, story and picture (a test requesting another file,
  including `..` paths, must be seen to fail on a bad server).

## Workflow observations

None.
