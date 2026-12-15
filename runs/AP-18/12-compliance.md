---
ticket: AP-18
stage: compliance
role: compliance
result: clear
commit: 6824b479b0d1410bed4f184517e63e3944dba08d
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 29282
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. The second build adds no new place where data goes and no new licence or cost. The evidence prints counts, not
names or addresses. The conditions of `05-compliance-plan.md` still hold. Notes below.

## What was done

Read the ticket, `05-compliance-plan.md`, `07-compliance.md`, `11-build.md`, the decision on the first server and the
diff `base...HEAD`. Looked closely at what changed since the first look at the change (`fa2d9f9..HEAD`): `agent.py`,
`serve.py`, `check.py`, `lab.py`, `pilot.py`, `routes/e1m1.txt`, the tests and the evidence files.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: it warned that the private list is missing or empty, so names and
  the like were NOT checked by the tool. No pattern hit. I also searched the added lines by hand for absolute paths,
  network addresses, mail addresses, tunnel or host names, tokens and keys. Only loopback and wildcard addresses in
  tests and in the page check, and fake values in tests (a made-up host name, a documentation-style address and mail
  address, written to prove the unsafe-prompt check refuses them). Nothing real.
- `evidence/round-2-checks.txt`, `page_check.py`, `mutate.py`: read. The page-server check prints counts only (sockets,
  addresses tried, names set, status codes). The public name is read from the environment and is not printed; no
  host, user, path or address of this computer appears. Paths in the record are repository-relative or `<scratch>`.
- Conditions of the first look, again:
  1. Only a maintainer's console starts the model: unchanged; the build ran no model call (stated, and the evidence shows
     the time came from the lab with a fixed route).
  2. Prompt from fixed fields, refused on user name, host name, path, address, mail: kept, and the tests now assert that
     nothing at all is started on an unsafe prompt.
  3. Texts go through the scan before story and page: kept.
  4. Four routes, others 404, unknown host 403, loopback bind only, each seen to fail on a broken copy (the host check
     removed, a fifth route, a wide bind).
- New data places in this change: none. The 10 s socket timeout and the viewer-gone check reduce what a stranger can
  hold on the shared server. `routes/e1m1.txt` is game input only. Committed: evidence text, scripts and the same still.
- Licences and terms: no new dependency, font, script, picture or sound. Engine and Freedoom stay in the container;
  nothing redistributed. Model use stays in the maintainer's terminal, inside the answer on subscription use. Money:
  none spent.

## Decisions and open points

Notes, none a block:

- The private list is still missing, so names are not checked by the tool. The maintainer should run
  `tools/check_private.py install` and fill it.
- The evidence says the public hostname set for the page process was counted but not named; keep it so.
- The page is public and unannounced until AP-21; announcing it needs a look at what the page then shows.
- The user service `agent-percent-show` is outside the repository; AP-23 should bring it in and be looked at again for
  "no model call without a terminal".
- Viewer load (40 picture slots, polling) belongs to AP-26 and AP-22.
- The CI private self-test error (a 10 s timeout on a loaded server) is in a file this branch does not touch.

## Workflow observations

None new; the quiet degrade of `check_private.py` without a list is still easy to miss.
