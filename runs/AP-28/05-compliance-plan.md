---
ticket: AP-28
stage: compliance-plan
role: compliance
result: clear
commit: 893e245c657919edec3c776d1580f4deb6bb8f53
model: sonnet
tokens_out: total 27585
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. The design shows the board's own export fields, which are public in the repository already. It adds no personal
data, no credential, no outside service, no licence and no spending. Four notes for the build, none of them a block.

## What was done

Read the ticket, `runs/AP-28/04-plan.md` and the four questions below.

1. **What does it touch?** Board tickets (title, type, priority, texts, comments, blockers), the existence of
   `runs/<KEY>/`, and the page server's one new path. No viewer data, no chat, no web pages, no credentials. The tool
   reads `board/` only; `admin/` and `credentials/` are not read.
2. **Where does it end up?** In the answer of `/board` and on the Lab screen (website, and so the stream when shown).
   Fields are picked by name; the epic descriptions, machine paths and error texts do not leave the server. Nothing is
   written to a file, a log or history; the export goes to stdout (`--out -`). No other company receives anything; links
   go to the project's own GitHub pages.
3. **Less?** Yes, already done: lines without texts, texts only per ticket on open, a 20 s cache, no polling unless the
   Lab screen is shown, no `presence.story()` call.
4. **Failure?** A failed tool run or an invalid board gives the last good answer with `stale: true`, or 503 with no text.
   A bad or unknown key is 400 or 404 with no echo of the input.

Licence and terms: nothing added except `node` (already on the server and runner, used for a test only). Money: none.
The optional real-browser run uses a local headless browser on a test port; no account, no cost.

## Evidence

- Plan sections "What stays private", "Design of the change", the DoD table (rows 4 and 5: key regex, no write, text
  only, banned sinks) and "What this plan cannot prove".
- Ticket comments are public text on GitHub already; the plan says the build scans the served texts with the
  `check_private` rules.

## Decisions and open points

Notes for the build and the second look (not blocks):

1. **Subprocess output.** The tool's stderr and exit text must not go to the page server's log or the answer unless it
   is short and known; the log is on the screen of the production desktop when shown. Log "board export failed" with the
   exit code only.
2. **Key check.** Use a full match on `AP-\d+` (a `$` anchor lets a trailing newline through), and build the file path
   only from the keys the export knows, never from the query. The second look will look for this.
3. **Scan of the real board.** The build record should show the output of the private-value check over the whole `/board`
   answer and a few `?key=` answers on the real board, not only on the fixture, and over the new screenshots if the
   tester takes them (no address, no token in the browser window).
4. **Open point 5 (all comments shown to a stranger).** Fine as the board is public by rule; a comment that names a
   private value would already be a leak on GitHub. Not a new risk.
5. The `side` field on epics and the dash for tickets without an epic reveal nothing; no objection to either choice.

## Workflow observations

None.
