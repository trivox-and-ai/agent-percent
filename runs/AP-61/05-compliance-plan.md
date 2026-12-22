---
ticket: AP-61
stage: compliance-plan
role: compliance
result: clear
commit: dcadf89df922114f098d5b1642bbca08bcd36f02
model: sonnet
tokens_out: total 31155
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Clear. The plan adds only an enum per known ticket key and a source word to the public page. It calls GitHub's public
API without a login, within the published limits, and uses and shows no credential. The conditions below are for the
build; none needs the maintainer.

## What was done

Read the ticket, `runs/AP-61/04-plan.md` and the run-record template. Nothing was run.

## Evidence

**1. What does the design touch?**
- Public GitHub data: the names of pushed `agent/*` branches, file names under `board/` on those branches, and the
  state, head repository and merge time of pull requests.
- Local state: a bare partial clone and `columns.json` in a state folder outside every checkout.
- The page and the export: a column per ticket and `statuses.source`, with an age.
- No personal data, no viewer data, no credential.

**2. Where does it end up?**
- `columns.json`: `{key: in-progress | in-review}` and fixed fields, on the server's disk, not in Git.
- Journal: fixed words only.
- Page, `/board` and export: the column, `source` (`branches` or `main`) and a number.
- Branch names, pull request titles and bodies, commit messages and branch file contents never leave the fetcher. Blobs
  are not fetched (`--filter=blob:none`, lazy fetch off). Nothing goes to another company except the requests to GitHub.
- Platform terms: GitHub documents unauthenticated REST access with a limit of 60 calls an hour per address. The plan
  plans 24 an hour, and the worst case with its extra per-branch calls is about 60. It uses no scraping, no account
  and no workaround of the limit. A 403 or 429 falls back to `main`'s columns. I see no terms doubt, so no request to
  the maintainer. The plan's question 4 is answered: no doubt.
- Licences: nothing is added that carries one. The code is standard library and `git`. Money: none.

**3. Less or shorter?** It already takes the least: names only, closed vocabulary, titles dropped at parse, a 64 KB cap,
and a staleness of 12 minutes after which the file is ignored. Nothing is kept beyond the last answer.

**4. Failure.** Any failure writes `ok: false` at once, and the page then shows `main`'s columns with a fixed sentence.
Messages are fixed words, so git's stderr, which can carry a URL, is not passed on. A deadline of 120 s ends a hung run.

**Credential.** There is no credential: `credential.helper=` is empty, `GIT_TERMINAL_PROMPT=0`, `GIT_ASKPASS` is
`/bin/false`, the environment is cleared of `GIT_*`, `GH_*` and `GITHUB_*`, urllib sends no `Authorization` header, and
`gh` is never called. The unit runs under a timer, not in a terminal.

## Decisions and open points

Conditions for the build and the second look:

1. The remote URL given to git and to urllib is the one **rebuilt** from the parsed owner and repository
   (`https://github.com/<owner>/<repo>`), never the raw `remote.origin.url`. The file is copied nowhere. A test with an
   origin URL carrying a user-info part (assembled at run time) must show the fetcher refuses it and prints nothing of
   it.
2. File names read from a branch are matched against a strict full pattern, `board/<column>/NNN-<KEY>.md`, before
   they are used. Anything else is dropped without being echoed.
3. The state folder is created with mode 700, and `columns.json` and the log carry nothing from a pull request or a
   branch other than the fixed vocabulary (check D covers this; also add the journal output of the unit to it).
4. The worst case is about 60 calls an hour, which is the whole limit. Cap the extra per-branch calls so that a run
   makes at most 5 calls, and after a 403 or 429 skip the API for the rest of the hour (read `Retry-After` or
   `X-RateLimit-Reset`) and show `main`'s columns. Do not retry in a loop.
5. The page's sentence is a fixed string set with `textContent`, as planned.
6. The static check in G (no `push`, no `gh`, no `Authorization`) should also cover `token` and `credential` outside
   the clearing flags.

Notes, not blocks:
- Question 1 (show restart at the merge) and questions 2, 3 and 5 are the decider's. None of them touches privacy.
- An abandoned pushed branch with no pull request shows its ticket in progress. It is public information (the branch
  exists in public), so it is not a privacy matter.
- The shared-address limit of 60 calls an hour is the plan's own caveat and is covered by the fallback.
- The workflow observation (push the branch when the ticket moves to in-progress) is for the supervisor.

## Workflow observations

None for compliance.
