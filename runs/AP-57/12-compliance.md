---
ticket: AP-57
stage: compliance
role: compliance
result: clear
commit: 717b7a1d2c3dddfc14e895e849409e6f83096040
model: sonnet
tokens_out: total 27867
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The change narrows what the monitor's clean-up may take: images only by the project's label, no build cache,
scratch only in folders named for this project's checkout. Nothing private is written, shown or sent; no money, licence or
platform-terms question.

## What was done

Read the ticket, the first looks (`02`, `06`, `10`) and `git diff base...HEAD` (monitor, deploy, show, units, config, tests,
documents, records). Ran the private check. Searched added lines for absolute home paths, addresses, secrets, and every
prune command. Nothing was run; no heavy slot was used.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: no finding, exit 0. It warned that the private list is missing or
  empty, so names are not matched by the tool; I read the added lines for names, addresses and paths by hand.
- Search of added lines: no absolute home path, no address, no credential. The one checkout path in `thresholds.toml` is
  written with `~`. The test e-mail in a test fixture is a reserved example address.
- Prune commands: the only one in code is `image prune --force --filter label=agent-percent.project=1`. `prune_build_cache`
  is removed, and the make-room step list is `(self.prune_images,)`. `-a`, `system prune` and volumes appear only in
  comments, documents and seen-to-fail rows that must catch them. This answers the first look's request to check that no
  path still runs a cache prune.
- Scratch: `clean_scratch` skips a first-level folder unless its name equals `scratch_name()` of a listed checkout that
  exists (exact name, no wildcard; `WILDCARD` refused in the config check; an empty list removes nothing). Each skipped
  folder is only counted. The `cleanup.log` entry holds kinds, counts, bytes and the reason, no folder name. The room
  clean-up messages (`room`, `make-room`) print sizes and counts only.
- Where data goes: hold state, `cleanup.log`, `monitor.log`, alarm text and the `room` command output on the local host.
  Nothing reaches the website, the stream or another company. The deploy asks the monitor once and answers "deploy room"
  without detail.
- Failure: unreadable disk or an error in the need calculation keeps the hold; the critical level stays first and alone; a
  step that cannot run is logged as a kind ("the room clean-up could not run"), never a path.
- Seen-to-fail rows for labels, `-a`, cache, hold end and scratch names are in `seen_to_fail.py` and the test files.
- Licences, terms, money: nothing added; no spend. The shortfall of disk room stays in the maintainer's request R2.

## Decisions and open points

Result `clear`. Notes, not blocks:

- The scratch step can still remove an old folder of this project's own session folder that a long-lived session uses; the
  age test (newest file) limits it. This was there before and is not made worse.
- The check tool's private list is empty on this server, so name matching by the tool is not in force; the maintainer fills
  it (`tools/check_private.py install`).

## Workflow observations

None.
