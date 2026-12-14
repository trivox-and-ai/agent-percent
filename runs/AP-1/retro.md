---
ticket: AP-1
stage: retro
role: supervisor
result: done
model: claude-opus-5-5
tokens_in:
tokens_out: total 62850
started: 2026-12-14
ended: 2026-12-14
---

## Summary

One round was enough, and the proof in a container made the main claim cheap to repeat. The weak side is what came from
outside: no stage compared the comparison table with its sources, and one row is wrong. The doubt about the
leaderboard's terms is said to be AP-20's, but AP-20 does not mention it.

| Stage | Assessment |
|---|---|
| Plan | Short and useful; licences, sound and trademark were settled before the build. |
| Compliance at the plan | Good value for 18631 tokens: its notes on package licences and clean evidence were followed. |
| Build | Strong proof with a negative case (half of the inputs give no time). Outside facts came from a research agent, and what it read was not kept. The versions are typed in the record, not printed by the proof. |
| Compliance at the change | `clear`, 25824 tokens. It says the leaderboard is not read by script, but the build record names its "public interface" as a source. It also says the ADR states that the terms need settling; the ADR does not. |
| Review | `merge`, 31088 tokens. Repeated the proof itself. Called the comparison proven because the table and links are there. Its scope note treats `103f55a` as part of the build commit; only the AP-14 line in `CHANGELOG.md` really was. |
| Test | `pass`. Good failing cases (exit switch removed, step limit, missing game file). Says openly that outside figures and links were not checked, as its instructions forbid outside calls. |

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `docs/adr/ADR-003-first-game.md`, before it is merged: in the Neverball row replace "not stated" with what its `LICENSE.md` says (GPL-2 or later, with listed exceptions), and replace "Neverball is out: a licence that stays unclear rules a candidate out" with the reason that holds: it is the least popular, and whether a script can play it was not checked. Link "Approved by the maintainer" to `admin/sessions/2026-12-14-bootstrap.md`. | Neverball's `LICENSE.md`, read for this retro: "released under the terms of the GNU General Public License version 2 or a later version", then exceptions. The choice of Freedoom does not change. `04-compliance.md` could not tie the approval to a record; the session record has it. | fix | applied; the licence file was read again by the session |
| 2 | `board/backlog/007-AP-20.md`, new Definition-of-Done item: "Before any script or agent reads the leaderboard, its terms have been read and the permitted way is written down; if they cannot be read or leave a doubt, a request in `admin/requests/` asks the maintainer, and the result is looked up by hand until it is answered". | `01-plan.md`, `03-build.md` and `04-compliance.md` all hand this to AP-20. AP-20 has no word about terms, and its first item asks for a script that looks the result up. `03-build.md` says both that the public interface was read by an agent and that nothing reads the site by script. | ticket (AP-20) | added to AP-20 |
| 3 | `.claude/agents/reviewer.md`, end of step 2, add: "When an item rests on an outside page, open the page and compare what it says; a link that exists is not proof. Name each page you could not read." | `05-review.md` items 1 and 3 count rows and links, and `06-test.md` cases 8, 11 and 15 are by reading only. Proposal 1 is the error that got through. The tester may not call outside services, so the reviewer is the only one who can. | fix | applied |
| 4 | `board/backlog/002-AP-18.md`, third Definition-of-Done item: replace "the version of the route" with "the versions of the route, the engine and the game data", and add "the container installs fixed versions". | ADR-003 promises that an attempt "replays exactly, so a record can be proven and filmed again later". `services/runner/proof/Dockerfile` takes whatever `trixie-slim` and its packages are that day, and `evidence/proof.txt` shows no version. A replay was only tried within one image. | ticket (AP-18) | added to AP-18 |

## What was done

Read the ticket, its six records and evidence, the log and diff of `base..HEAD`, the proof, ADR-003, the rules, the
`finish` skill, the four agents, the open tickets concerned, and the retros of AP-14, AP-15 and AP-17. Read some of the
ADR's outside sources. The leaderboard was not opened, because its terms are not settled. The proof was not run again;
review and test both did that.

## Evidence

- GitHub, read with `gh`: Freedoom 1400 stars, Neverball 459, SuperTuxKart 5527. Flathub: SuperTuxKart 352757 installs.
  All four agree with the ADR.
- Freedoom's `COPYING.adoc`: "Copyright 2001-2024 Contributors to the Freedoom project", as in the ADR's notice.
- The title of the bar's video names Freedoom Phase One, map 2, PdKM-Speed and 55.490 s, as in the ADR.
- `python3 tools/check_private.py commits base..HEAD`: exit 0, with the warning about the missing private list.
- A search of ADR-003 and AP-20 for `terms`, `automat` and `interface`: nothing about the leaderboard's terms.

Not checked: the installs and stars of the other games, their art licences, the run lengths, and the run pages.

## Decisions and open points

- Proposals 1 and 3 change files that the checks cover, so together they cost one more round, at least 57000 tokens by
  this round's compliance and review. Proposal 1 is worth it: an ADR is not edited after it is accepted, and this one
  says something wrong about another project in public. Proposals 2 and 4 change only the board.
- The missing private list already has a request, `admin/requests/2026-12-14-private-list.md`; nothing new is proposed.

## Workflow observations

- Known cost: 75543 tokens for both compliance looks and the review. The test record in this clone has no count, and
  plan, build and the research agent are not counted.
- Came back: other work in a ticket's commit, now down to one changelog line.
- Did not come back: lost records, and a review that merges what the test fails.
- The reviewer did not find the form of `check_private.py` that it needed. Compliance runs it on the same commit, so
  nothing is proposed.
- No deletion is proposed: this ticket showed no rule to be useless.
