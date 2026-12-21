---
ticket: AP-61
stage: compliance
role: compliance
result: clear
commit: 5547bc3c3254b63d7e9d4c39c2633bad22d9e39b
model: sonnet
tokens_out: total 34561
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Clear. The change adds one fetcher that reads public GitHub data without a login and writes only fixed words (a ticket
key and one of two columns) to a state folder. The page gets the column and a source word. Nothing private is added, and
the conditions of the first look were done.

## What was done

Read the ticket, `runs/AP-61/05-compliance-plan.md`, and `git diff base...HEAD` (26 files), mainly the fetcher
`infra/prod-server/board-status`, its unit and timer, `infra/prod-server/deploy`, `tools/board.py`,
`services/web/live/board.py` and `index.html`, the new admin request and the decision file. Ran the private check.

## Evidence

- CI run 50266417454 on this commit: success.
- `python3 tools/check_private.py commits base..HEAD`: exit 0, with a warning that the private list is missing or empty,
  so names and the like are not checked by it. I therefore searched the AP-61 records, the request and the decision by
  hand for token shapes, addresses and long numbers: nothing found.
- Credentials: git runs with an empty `credential.helper`, `GIT_TERMINAL_PROMPT=0`, askpass set to `/bin/false`, and
  `GIT_*`, `GH_*`, `GITHUB_*` removed from the environment. The request to GitHub's API sends only a `User-Agent` and an
  `Accept` header, with no `Authorization`. No secret goes in any argument.
- First look, condition 1: the remote is rebuilt from the parsed owner and repository (`repository()`); anything that
  is not a plain `https://github.com/<owner>/<repo>` is refused.
- Condition 2: file names must fully match `board/<column>/NNN-AP-n.md` and the ticket's own key; others are dropped.
- Condition 3: the state folder is created with mode 700 and the files with 600. Messages are fixed words (`busy`,
  `unreadable (origin)`, and so on), and stdout and stderr are swallowed around the scan.
- Condition 4: at most 3 calls a run. After a 403 or 429 a `wait.json` stops calls until the reset, at most one hour,
  with no retry loop. A test covers both codes.
- Condition 5: the page sentence is a constant in `index.html`.
- Condition 6: a static test (check G) in `services/runner/test_show.py` covers the wire.
- From a pull request only the head branch, the repository, the state and the merge time are kept; titles and bodies
  are dropped when parsed. Blobs are not fetched.
- On reading: `tools/board.py` takes from the file only two words and keys of the form `AP-n`; a file over 64 KB, stale,
  from the future or holding anything else is ignored.
- Licences and terms: the code is standard library and `git`, so nothing is added that carries a licence. Use of the
  public REST interface without a login is within its documented limit, and the code stays well under it. Money: none.
- New places where data is written: the state folder (outside any checkout) and the unit's journal, both fixed words
  only. Shown: the column and `source` on the page and in `/board`, which are public ticket facts.
- The unit files are installed by the deploy from the commit, as the project's user without administrator rights.
  `NOT_YET_INSTALLED` names the devstate units and their ticket, so nothing is installed silently.
- The admin request asks the maintainer whether to push at in progress. It holds no private value and nothing waits
  on it.

## Decisions and open points

Notes, not blocks:
- Branches pushed earlier make the ticket's plan public earlier. That is the maintainer's question in
  `admin/requests/2026-12-18-push-at-in-progress.md`, and nothing is pushed earlier by this change.
- The private list is missing on this machine, so `check_private.py` cannot check names. The maintainer fills it with
  `tools/check_private.py install`. This was so before this ticket.
- An abandoned pushed branch with no pull request shows its ticket for 7 days. That is public information.

## Workflow observations

None for compliance.
