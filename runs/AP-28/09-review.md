---
ticket: AP-28
stage: review
role: reviewer
result: merge
commit: b24965fd5f45961ca13248ad97fb535ce1b12a3b
model: sonnet
tokens_out: total 34732
started: 2026-12-17
ended: 2026-12-17
---

## Summary

All seven Definition-of-Done items are proven, and I re-ran the checks myself. There are no blocking findings.
Board tool 38 tests, show 149 tests, `validate` clean (52 tickets), all OK. Two of my own mutations failed as they should.

## What was done

Definition-of-Done items and proof:

1. One line per open ticket (key, title, type, side, priority, blocker): `board.py` export fields plus the `_line` function in `services/web/live/board.py`. The renderer cases in `LabPage` pass.
2. Order: `Board.queue()` uses `QUEUE_COLUMNS` then rank. A test compares it with a hand-written list and with the workflow sentence. The builder's broken versions (swapped columns, sort by priority) fail it. I ran `board_answer("")` on the real board and the order came out as expected (AP-28, AP-45, AP-21, AP-25 ...).
3. In-work mark and blocker names: the page marks `in-progress` and `in-review` as "in work". `blocked by AP-n` or `blocked by a request` is shown, and a request's name never leaves the server (tested).
4. Each line opens the ticket text through `/board?key=` and builds the GitHub file and kitchen links only from fully matching shapes.
5. Read-only and markup as text: the export runs with `--out -`, which writes nothing, and the test patches git to raise. I changed `textContent` to `innerHTML` in `index.html`, and `Screens.test_no_html_sink_anywhere_in_the_page` and `LabPage.test_a_title_with_markup_is_text...` failed. I then restored the file.
6. Change within a minute with no reload: server cache 20 s, poll 30 s, so at most 50 s. A test pins the poll at 30 s or less, and a cache test fails if the cache is 60 s.
7. Done and cancelled tickets only on request: `done=1` is the only accepted value, and the switch is unchecked in the markup. Tested.

## Evidence

- Suites run by me in the clone: `tools/tests/test_board.py` 38 OK, `services/runner/test_show.py` 149 OK (node present, the renderer cases ran), `board.py validate` valid.
- I did not re-run `infra/prod-server/test_deploy.py`. The builder reports 92 OK, and `serve.py` only gained the `/board` branch and the module load.
- Break attempts on `board_answer`: `key=AP-1&key=AP-2` gave 400, `key=../x` gave 400, `key=AP-999999` gave 404, a valid key gave 200. The page and the checks show no echo of the request.
- The `/board` branch sits after the host check and does not call `presence.story()`. Tests cover both.
- `git status` after my mutation and restore shows a clean tree apart from this record.
- Files with no DoD need: the seven epic files get a `side:` line, and `board.py validate` now requires it for the product/support split. This is small and is used by the "product or support" field. `STATUS.md`, `docs/architecture.md` and `services/web/README.md` are the propagation rule 7 asks for.
- The page was not run in a real browser, and the ticket does not demand it. The renderer was exercised under node with a hand-made DOM.

## Decisions and open points

None blocking.

Notes:
- "In work" shows nothing on `main` today, because tickets are in `in-progress` only on their branch. The builder says this. Tickets in review do show it.
- `runs/AP-28/seen_to_fail_part_b.py` is a script in the kitchen. It is evidence and holds no private data.

## Workflow observations

The light and heavy split worked: the part B tests started no browser or service.
