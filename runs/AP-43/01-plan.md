---
ticket: AP-43
stage: plan
role: developer
result: done
commit:
model: sonnet
tokens_out: total 65418
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Nine README faults (F1 to F9 of `runs/AP-42/01-plan.md`): two are fixed in `show-checkout` (F4, F5), four by small
scripts with unit tests (F2, F3, F6, F7), three by README text only (F1, F8, F9). Every proof is a stub or stand-in
test on this machine; nothing starts a show, a container or an image build, and nothing touches the live show. The
steps that stop the live service are proven by the next real deploy (AP-24), not here.

## What was done

Read the ticket, the AP-42 plan, plan decision, deploy record and retro, the AP-22 deploy record, the README,
`show-checkout` and its tests. Measured: `~/show/agent-percent/services/runner/results/story.jsonl` has 1678 lines now
(read only), so the page's window of 400 events already hides most of it; `infra/prod-server/test_show_checkout.py`
(stub `docker` and `systemctl`, 303 lines, runs in CI) is the harness to extend. The server has 2 cores and 3 GB.

Not a fault of the live show, but a trap found: `show-checkout` hardcodes the image tag and container name
`agent-percent-lab` (`build_lab`, `docker rm --force`). A real run of it, even in a scratch clone, would rebuild the
live image tag or remove the live lab. So it is never run for real in this ticket, only against the stubs.

## Plan by Definition-of-Done item

Every check below is written first as a broken version that must fail, then fixed.

### 1. F1 to F9 fixed or recorded as not a fault

| Fault | Change | Proof |
|---|---|---|
| F1 | README: the proof of `show think` is `show think 0` and the `agent.pid` command line, no model call, no terminal needed | text; the command is run in the stand-in below |
| F2, F6 | item 3 below | item 3 below |
| F3, F7 | item 4 below | item 4 below |
| F4, F5 | item 2 below | item 2 below |
| F8 | README: add the command `.claude/settings.json` runs for the hook, with its expected exit codes (0 before the pull, 2 after) | text; the hook's own tests stay in CI. Whether the loaded hook refuses is seen at AP-24's deploy |
| F9 | README: `ROLLBACK` is written as the literal commit `31feace` with the remark that the computed form is right only straight after AP-41's merge | text; `git rev-parse 31feace^{commit}` and `merge-base --is-ancestor` checked against `main` in the plan stage's check |

Anything found not to be a fault while building is recorded in the build record with its reason.

### 2. F4, F5 in `show-checkout`

- F4: with no `--move-from`, when the clone exists and `services/runner/results` is absent in the clone but another
  results folder is found (the old checkout named by the README, or `SHOW_OLD_CHECKOUT`), refuse before any stop:
  "run with --move-from". Test: stub clone without results plus a sibling with results; asserts exit 2, no `systemctl`
  call, no docker call. Broken version: the new check deleted; the test must fail by seeing `stop` called.
- F5: the failure hint names the commit to go back to. Today it names `$before`, which in the cutover is the commit
  just started. Fix: after `--move-from` the hint says to use the README's rollback commit; otherwise `$before`.
  Test: stub `systemctl start` failing in both cases, asserts the hint text. Broken version: the old line.
- Proof: stub tests in `test_show_checkout.py`, seconds, run in CI. Heavy: nothing.

### 3. F2, F6: nothing prints the public name or a home path

- New `infra/prod-server/public-check`: reads the public name from `~/show.env` and prints only the HTTP code. The
  README calls it instead of naming the page. The hints become `systemctl --user status --lines=0 ...` and
  `journalctl --user -u ... --lines=0` (F6).
- New test `infra/prod-server/test_readme_commands.py`: sets a test name and a test home in a temp env file and temp
  `HOME`, stubs `curl`, `systemctl`, `journalctl`, runs `public-check` and every README command that prints, and fails
  when the test name or the test home appears in stdout or stderr. It also fails when the README text itself carries
  `/home/` or a URL other than github. Broken versions: `public-check` echoing the URL; the hint without
  `--lines=0` against a stub journal that holds the name. Each must fail.
- Proof before merge: the test, seconds, in CI. The README's `~` paths remain; only absolute home paths are refused.

### 4. F3, F7: downtime and results checks measure what they say

- New `infra/prod-server/downtime`: reads the probe log (`HH:MM:SS code`) and prints seconds between the first
  failed sample and the next good one, any code other than `200` counting as down. Test: a synthetic log with a
  2 s hanging sample, a `502` and a `000`. Broken version: `grep -c ' 000$'`; must fail on the `502` and hang cases.
- New `infra/prod-server/results-check <old> <new>`: each old file present in the new folder and unchanged, each
  `.jsonl` kept as a prefix, `best.json` equal to the old one, and the best of before found in the whole
  `story.jsonl` of the new folder, not in `/story?after=0`. Test: folders with 1678 events where the best event is
  not in the last 400, run twice with 0 and with 500 appended events: same answer. Broken versions: the best
  compared against the last 400 events (fails once events pass 400); a changed old file; a `.jsonl` not a prefix.
- Proof before merge: both tests, seconds, in CI. The README's old `diff -r` with exclusions is removed.

### Proof of the README in order

The cutover itself ran once in AP-42 and its steps 1 to 3 stop the live service, so they are never rerun here. The new
commands (`public-check`, `downtime`, `results-check`, the hook command, `show think 0`) are run in README order
against a stand-in: a scratch clone in the scratch directory, a stub unit, a stand-in page (`python3 -m http.server`
on a test port, not 8018) with a copied `results` folder, `LAB_NAME=agent-percent-lab-t43` for anything that reads
it. No docker, no image build, no test show; it holds the server for under 10 seconds. The same sequence against
the live show runs at AP-24's deploy, which is where these README steps are first proven on the real service; the
build record says so and AP-24 is named in the ticket's Related line already.

## Decisions and open points

- `show-checkout` is changed only for F4 and F5; the hardcoded lab name is a separate trap, reported to the decider
  as a candidate ticket, not fixed here.
- If the decider wants a real test show (LAB_NAME `agent-percent-lab-t43`, its own port), `show-checkout` must first
  take the image tag from the environment; that is an image build of a few minutes and up to 420 s for the first film.
  Not planned.

## Workflow observations

- A plan item "the README works in order" cannot be proven without stopping the live service; the honest scope is
  the commands that do not.
