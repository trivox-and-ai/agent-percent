---
ticket: AP-63
stage: compliance
role: compliance
result: clear
commit: 508b91bbc86dcde1d66bef08a53149a55b419d6a
model: sonnet
tokens_out: total 32734
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. `board-lag` reads loopback and the user manager's timer state, writes nothing, prints closed words, numbers, the key and a commit hash. The live record quotes nothing else. The first look's three notes were done.

## What was done

Read the ticket, `03-compliance-plan.md`, `git diff base...HEAD` (script, tests, README, CI step, `06-lag.md`, `seen_to_fail.py`, board moves and the new AP-70) and the script in full.

1. Touches: the page's HTML and `/board` on loopback (port 8018), `systemctl --user is-active` and `is-enabled`, and `services/runner/test_show.py` (read by `ast`, never imported). No credential, no viewer data, no personal data.
2. Ends up: stdout, then the quote in `06-lag.md`: the timer words, the commit hash of the page, the column word, source word, ages in seconds. No title, no page text, no host name, no path. The stderr of `node` and `systemctl` goes to DEVNULL. The page reaches `node` through an inherited pipe, so no file is written. No network call apart from loopback.
3. Less: nothing kept, 1 MiB cap on every read, deadlines on every call, test settings can only be lowered.
4. Failure: the top-level `except Exception` prints the fixed phrase "cannot measure: error" with exit 2, never a traceback, so no path of the machine. This was the first look's note 1. `SystemExit` with a string prints only the script's own fixed phrases. `node` output is never echoed.

First look's notes: 1 done (above). 2 done: `06-lag.md` holds the check's output and the hash and no page body. 3 done: no credential or URL in any argument; the script has no push code.

Licences and platform terms: standard library and `node`, which CI already uses; nothing added. Money: none. No rule loosened, no human step.

## Evidence

- CI on 508b91b: success (named in the prompt).
- `python3 tools/check_private.py commits base..HEAD`: printed only the warning that the maintainer's private list is missing or empty, so names and streets were not checked; no finding. `python3 tools/check_private.py files`: the same warning only.
- A grep of the added lines for home paths, temp paths, addresses and secrets found only `tokens_out` fields. The only IP in the script and tests is loopback.
- `06-lag.md` read by eye: no private value. Its hash is the public head.

## Decisions and open points

Result `clear`. Notes, not blocks:

1. The private list is not installed on this machine, so the pattern check is weaker than it should be. This is the maintainer's to fill and was so before this ticket.
2. The new ticket AP-70 and the README text describe the project's own jobs and name no person or private address.

## Workflow observations

The pattern check warns on every run that the private list is empty; a check that cannot see names cannot be fully relied on, and the record says so each time.
