---
ticket: AP-18
stage: compliance
role: compliance
result: clear
commit: fa2d9f93f54762ee02df475fc43e04197d63707d
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 41103
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. Nothing private is in the diff, the records or the committed still; the four conditions of `05-compliance-plan.md`
are kept; the public page is the maintainer's own decision of 2026-12-15 and serves only known files. Notes below.

## What was done

Read the ticket, `02` and `05` compliance records, `06-build.md`, the decision on the first server and the diff
`base...HEAD`. Read `agent.py`, `serve.py`, `show`, the Dockerfile, the evidence text and looked at the still.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: it warned that the private list is missing or empty, so names,
  streets and the like were NOT checked by the tool. No pattern hit. I therefore also searched the added lines by hand for
  absolute paths, network addresses (only 127.0.0.1), mail addresses, VPN or host names, tokens and keys: nothing.
- `runs/AP-18/evidence/ideas.txt`: read in full; game talk, numbers and tool versions only. No host, user, path, address.
- `runs/AP-18/evidence/still.jpg`: viewed; the game and its status bar only, no window frame, no desktop, no text of ours.
- Conditions of the first look:
  1. Only started by the maintainer in a console: `show think` runs the agent in the terminal and rests on SIGHUP/SIGTERM;
     `show start` calls the agent with `--ideas 0`, which makes no model call (`agent.py`, `run`). The user service named in
     the build record therefore starts nothing that thinks. Kept.
  2. Prompt from fixed fields; `unsafe()` refuses a prompt with a user name, host name, absolute path, address or mail
     address, and `test_an_unsafe_prompt_is_never_sent` covers it. Kept.
  3. `shown()` scans every text with `Scan` before story and ideas file; the raw answer, token log and engine log are
     not served. Kept.
  4. `serve.py` has four routes, all else 404; `test_no_other_file`, `test_this_computer_only`, host check 403.
     Kept. (The build record says that "seen to fail" is not recorded for the host and picture checks; that is the test
     stage's, not a leak.)
- New places data goes: model company (text of the game and the agent's answers, no files or paths); the public page
  through the VPN's public-address service (game picture, story text, level data); results folder, Git-ignored by the new
  `.gitignore` entry. Nothing new is written to history except the evidence file and still.
- Licences: engine (GPL) and Freedoom (BSD-3) come as Debian packages in a container, nothing redistributed; the page
  carries the Freedoom notice, its title does not say "Doom", no sound (ADR-003). No outside script, font or picture.
- Money: none spent in the diff.

## Decisions and open points

Notes, none a block:

- The private list is missing on this server, so `check_private.py` cannot find names. The maintainer should run
  `tools/check_private.py install` and fill it. Until then each compliance look relies on patterns and reading.
- The page is public and unauthenticated. Only the stored, scanned text is shown. The public hostname is read from
  the environment, not from the repository. Good. Viewer load: `story` re-reads the file from the offset and the picture
  loop polls every 20 ms for up to 40 viewers; that belongs to AP-26 and AP-22.
- The user service `agent-percent-show` is not in the repository; AP-23 (setup by script) should bring it in and a
  new look should check it still makes no model call.
- The page must stay unannounced until AP-21, as the decision says; announcing it needs a look at what the page shows then.
- The DoD line "this computer only" is superseded by the decision of 2026-12-15; the pm should rewrite it, as the build
  record says.
- Unattended use of the subscription: nothing in the diff starts the model without a terminal. If a later change does,
  it needs the API mode and a new look.

## Workflow observations

The check tool's silent-looking degrade (a warning, exit without failure) is easy to miss; the finish skill could name it.
