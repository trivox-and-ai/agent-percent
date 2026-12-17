---
ticket: AP-24
stage: compliance
role: compliance
result: clear
commit: f811f37ff3d655059c5da56499a1824a57043407
model: claude-sonnet-5-5
tokens_out: total 44909
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. The change writes, sends and shows only fixed fields; the three conditions of `06-compliance-plan.md` are met.
No new credential, money, account, licence or platform-terms doubt (standard library only). The scan of the commits found nothing.

## What was done

Read the ticket, `06-compliance-plan.md`, and `git diff base...HEAD` (deploy, units, stand-in, page, show script, agent,
docs, records). Ran `python3 tools/check_private.py commits base..HEAD`: exit 0, with a warning that the private list is
missing here, so names and streets were not checked by the tool. A grep of the added lines for home paths, addresses, e-mail
shapes and token words found only test fixtures (planted fake values in `test_deploy.py`).

Conditions of the first look:
1. Snapshot of `results/`: made in a mode 700 folder under the deploy's state folder (`private_folder`), removed in `finally`
   and again at the start of every run (`remove_tree`). Never logged or published. Met.
2. Settings file: opened with mode 600 and `fchmod` before the values are written, then renamed; install prints fixed words,
   and the privacy test covers its output. Met.
3. Probe log and stand-in: the probe writes `HH:MM:SS code` only; the stand-in's pages are fixed text, the path never reaches
   an answer or a log, and its error handler prints only an exception class. Met.

New places data goes: `/deploys` and `/version` of the page (40-hex commits, `AP-n`, closed words, integers; the record is
built field by field with regular expressions); the admin brief (hashes and key); the stand-in page; `X-Agent-Percent`
headers. All errors become fixed words ("a trace could show a path"). Git reads of the public repository need no
credential; a remote address with a login is refused without printing it. Records of the deploy wait for the foreman's login,
not written to `runs/` here.

## Evidence

- `check_private.py commits base..HEAD`: exit 0 (list missing, warning above).
- Code read: `record`, `alarm`, `snapshot`, `private_folder`, install, `main` error paths in `infra/prod-server/deploy`;
  `services/web/live/updating.py`; `serve.py` additions; `services/runner/show`.

## Decisions and open points

Notes, not blocks:
- The private list is missing in this clone, so the name check did not run; the maintainer's list should be checked by the
  CI `private` job.
- `/deploys` is public by design and carries only fixed fields; a future field must keep that.
- The disk was at 87 %; the deploy's disk hold may delay the first live deploy (known, AP-46).

## Workflow observations

The plan's limits table (L6) turned into a test that plants known values in every input; that made this look short.
