---
ticket: AP-18
stage: review
role: reviewer
result: change
commit: 59af298f35a30dc19c74acdc6d35424802258905
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 31635
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Change. Eleven of thirteen items are proven and ticked. The two open items are proven in `19-test.md` except one part:
"opens the page in an ordinary web browser" was run only with a stand-in, and the ticket still shows both boxes unticked.

## What was done

Read the ticket, the diff since `base` outside `runs/`, `19-test.md`, `18-test.md` and `retro.md`. The diff since the tested
commit 555090c touches only agent and skill wording, the run-record template and records, no code the test ran. Ran the 51
unit checks of `services/runner/test_show.py`: all pass. Did not start the show, a lab container or a browser.

## Evidence

Definition of Done:
- Eleven items (agent, viewer, safety of page and picture, load): ticked; proofs in `15-build.md`, `17-review.md`, `18-test.md`; code unchanged since.
- One command starts, one opens, one stops: start and stop proven in `19-test.md` rows 3, 8, 16, 17, 18 on the real container. Open: row 9 (no browser, fails clearly) and row 10 (stand-in; "a real browser was NOT run"). Box unticked. Unproven for a real browser.
- Every attempt timed by the ADR-003 rule, versions recorded, container pins: `19-test.md` rows 19 to 25 (18.89 s on E1M1, same twice, equal to the engine's own file; versions and pins equal). Proven by that run, which was on the same code. The box is still unticked. It is E1M1, not the bar level E1M2; the ticket only asks for a time by the rule.

Tried:
- Unit checks of the commit: 51 of 51 pass.
- Looked for a guard loosened: the diff since the last test changes only agent, skill and template wording, and the retro text calls them tightening. Nothing found that loosens.
- Looked for stale text: `services/runner/README.md` no longer says "from this computer only"; the only remaining mention is the ticket's own comment about the fix.

## Findings

- BLOCKING, `board/in-review/001-AP-18.md` lines 38 and 42: two Definition-of-Done boxes are unticked while the ticket goes to merge, and the part "opens in an ordinary web browser" has no run with a real browser (none is installed on the server). Either run `show open` where a browser exists, or have the pm reword the item to what can be proven (the command hands the page address to `xdg-open`) and record that as a decision; then tick both boxes with a pointer to `19-test.md`.
- Note, `runs/AP-18/19-test.md` last paragraph: the rule itself (a hand-stopped clock) was not seen to fail; the time is read only from the engine's file, so this is a limit, not a defect.
- Note: the best E1M1 time is 18.89 s against the 7.83 s bar; no claim of a better time is made.

## Decisions and open points

After the ticket is fixed as above, no new run is needed for the code; a merge by the next reviewer is expected.
