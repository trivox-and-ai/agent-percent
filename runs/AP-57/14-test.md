---
ticket: AP-57
stage: test
role: tester
result: fail
commit: 717b7a1d2c3dddfc14e895e849409e6f83096040
model: sonnet
tokens_out: total 72551
started: 2026-12-17
ended: 2026-12-17
---

## Summary

All light cases pass (4 suites, 3 seen-to-fail scripts, 9 cases of my own). The result is `fail` only because DoD items
1, 2 and 5 (and the live half of item 3) are not run: they need the live server, measurement 2 (24 h after
measurement 1) and the maintainer's answer to request R2. The heavy slot was not held, so nothing heavy ran.

## What was done

Ran the conditions for the tester of `07-plan-decision.md` (1, 2, 3, 4, 6) and of `03-plan-decision.md` (1, 2, 3, 4, 6,
8, 11) as far as a light case reaches. Own cases were written before the runs, in a file outside the clone, on top of the
builder's test world (fake daemon, temporary folders). No docker command, browser, container or show; the live checkout
was not touched.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | `unittest infra/monitor/test_monitor.py` | all pass | 110 tests, OK |
| 2 | `unittest infra/prod-server/test_deploy.py` | all pass | 120 tests, OK (462 s) |
| 3 | `unittest services/runner/test_show.py` | all pass | 203 tests, OK |
| 4 | `unittest infra/prod-server/test_readme_commands.py` | all pass | 8 tests, OK |
| 5 | `infra/monitor/seen_to_fail.py AP-57` (cases M, N, O, P, Q, S, T, R and the room rows) | every mutation fails its named case | 45 mutations, 0 not caught, exit 0 |
| 6 | `infra/prod-server/seen_to_fail_deploy.py AP-57` | unchanged copy passes, each mutation caught | unchanged copy OK; 15 mutations, 0 not caught |
| 7 | `services/runner/seen_to_fail_show.py AP-57` (cond. 1 of 03: skip build only on matching tree label) | caught | 4 mutations, 0 not caught |
| 8 | Own: hold, free = target - 1 byte, then = target (not critical) | held, then lifted | held, then lifted |
| 9 | Own: state file without the `room` key; then a corrupt state file | no crash; lifts when room is plentiful | no crash, lifted |
| 10 | Own: main disk reads 0 total / 0 free during a hold | hold stays | held |
| 11 | Own: 93 % used with 70 TB free (critical by percent, free far above target) | never lifted while critical | held |
| 12 | Own: scratch folder with the exact own name replaced by a symlink to another tree with an old session | not followed, not deleted | kept |
| 13 | Own: `scratch_checkouts` = `["~"]`, a list with an integer, a nested list | refused by `load_config()` | all three refused |
| 14 | Own: `scratch_checkouts` with an embedded NUL character | refused, or harmless | accepted by `load_config()`; `os.path.isdir` is False for it so it matches nothing (note) |
| 15 | Own: scratch names of `.../agent.percent` and `.../agent-percent` | differ | equal (the rule maps every non-alphanumeric to `-`); a listed path cannot be told from a punctuation-twin checkout of another project (note, see below) |
| 16 | Condition 6 / 9: grep of the committed diff (outside `runs/`) and of the build records for home path, user number | none | only a negative test string in `test_readme_commands.py` (`assertNotIn("/home/")`) and a fixture path `/home/someone/...`; no real path or number |
| 17 | Condition 8: the clean-up code names no other path or daemon call | images by label only; no cache prune; no `-a` | one `image prune --force --filter label=...`; the cache prune and `-a` are covered by seen-to-fail rows that fail when put back |
| 18 | DoD item 1: the record holds free space and build need, before and after, with commands | present | not run: "after" figures need the live clean-up (heavy step 3) |
| 19 | DoD item 2: growth per day from two dated measurements, margin days | present | not run: measurement 2 is due 24 h after 2026-12-17T14:18Z |
| 20 | DoD item 5: `held()` on the server reports no hold for a lab target | no hold | not run: free space is 4.4 GB, below the target of about 5.6 GB, until R2 is answered; running it live is outside my light slot |
| 21 | DoD item 3 live half: the monitor frees room by itself and the `room` alarm fires | seen live | the fakes show it (cases 1, 5, 6); not seen on the server |

## Decisions and open points

- Not run (they fail the ticket as it stands): DoD items 1, 2, 5 and the live part of 3. Running them needs measurement 2
  after 24 h, the answer to R2 (`admin/requests/2026-12-17-disk-room-for-lab-builds.md`) and the heavy slot for the
  one-off `make-room` and the live deploy. This matches condition 7 of `07-plan-decision.md`: no close and no merge
  before that. The code and light checks of the change are sound; the ticket stays in review until the figures exist.
- Note (case 15): two checkouts whose paths differ only by punctuation have the same scratch name. The listed path
  must exist as a folder, so the other project would need a checkout beside the project's at a punctuation-twin path
  and a session started there. Fails closed in every other case. Not a failure.
- Note (case 14): a NUL in a listed path is accepted but matches nothing.

## Workflow observations

`test_deploy.py` takes about 8 minutes and exceeds a tool call's limit; it needs a background run. The monitor's
`seen_to_fail.py AP-57` takes a few minutes and prints "FAILS" for a mutation that is caught, which reads like a
failure at first sight.
