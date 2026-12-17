---
ticket: AP-57
stage: compliance-plan
role: compliance
result: clear
commit: ca0b401b2724b73bf8034a95f2e01d221cf3e6af
model: sonnet
tokens_out: total 27244
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear for the addendum `05-plan.md` (hold-end rule, and clean-ups only of what is provably this project's).
Nothing private is touched; the addendum narrows what the clean-ups may take. Two notes for the builder, no block.

## What was done

Read `05-plan.md`, the ticket, and in `infra/monitor/` the current `prune_images()`, `scratch_roots()`, `safe()` and
`clean_scratch()`, and the scratch levels in `thresholds.toml`. Nothing was run; no heavy slot was used.

## Evidence

The four questions, for the addendum.

1. **What it touches.** Disk figures (free space, used percent), the monitor's hold marker and brief, the project's
   labelled dangling images, and folders under the agent tool's scratch root. No personal data, credential or outside
   data (viewers, web pages) is read or written.
2. **Where it ends up.** Hold state and `cleanup.log` (kinds, counts, bytes), as now. The plan says explicitly that no
   scratch folder name is printed, because it contains a home path. That is right and must stay so. Nothing goes to the
   website, the stream or another company.
3. **Less of it.**
   - Build cache: pruned by no step. The code confirms it (`prune_images()` runs only `image prune --force --filter
     label=...`, with a comment against `-a`, `system prune` and volumes). Ruling 3, which allowed a whole-cache
     prune, is withdrawn, so another project's cache cannot be taken.
   - Images: only dangling ones with the project's label; a look-alike of the other project is tested as never taken.
   - Scratch: the current code selects by owner, mode, device and age only. The root is the whole user's
     `/tmp/claude-<uid>`, which holds this project's session folders and, as seen on this server, also entries of the
     agent tool itself (not the project's). The plan's name filter (`scratch_names` in `[cleanup]`, skip whole and
     count when no pattern matches, key required in `CONFIG_SHAPE`) closes that gap. The fallback (take the step out
     if the name cannot be relied on) is a tightening and is acceptable.
   - The hold-end rule only ever keeps a hold longer than before: the critical test stays first and alone, any
     failure (unreadable disk, `build_need()` raising) leaves the hold, and the unknown image size is taken as the
     larger 1 GB. Failures fail closed.
4. **On failure.** Errors are counted and logged as kinds, never paths. A half-finished clean-up removes only items
   that passed the name, owner, link, device and age tests one by one. No delete is possible on a failed read.

Seen-to-fail coverage planned: rows M to Q for the hold, case R for scratch (name filter removed; `*` pattern in the
file), and the existing mutations for labels and cache. Adequate.

Licences, platform terms, money: none added. No spend. R2 (room on the disk) is already filed and stays with the
maintainer; the addendum does not depend on it for building.

## Decisions and open points

Result `clear`. Notes, not blocks:

- Scratch patterns. "Carries `-agent-percent-`" would also match a folder of another project whose path happens to
  contain that string (for example a fork or a differently named sibling checkout). Prefer anchoring to the full
  working-directory prefix of this project's clones, and have case R include such a near-miss name that must be
  skipped. If the pattern cannot be made exact, drop the scratch step as the plan allows.
- A pattern list that the config check accepts as `*` or empty must be refused (an empty list should remove nothing;
  `*` should be a configuration error). The plan names the `*` test; add the empty list.
- The builder must keep the log free of folder names in the new skipped counter too.
- The one-off `make-room` (step 3) stays heavy and unchanged; it now frees only labelled dangling images. The
  second look must check that no code path still runs a cache prune.

## Workflow observations

None.
