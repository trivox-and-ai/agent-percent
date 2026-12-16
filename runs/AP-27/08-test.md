---
ticket: AP-27
stage: test
role: tester
result: pass
commit: 29536018a49bf63fcb4ebd3d34bbf96c089bcf1d
model: sonnet
tokens_out: total 70185
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Pass: 38 cases run, 0 failed. Every Definition-of-Done item holds in a real headless Chrome served by the page server alone; every condition of the plan decision that the tester owns was run. Two notes, none a failure.

## What was done

Served `services/web/live/serve.py` alone from the clone on 8028 with a JPEG written twice a second-ish (alternating frames, one per second, loop kept by pid file) and a story and level written to the clone's own results folder. One headless Chrome on 9228 under its own process group, driven over DevTools by a node script under `timeout`. No show, no container, no use of port 8018. A second page server (the `base` page) ran on 8029 for the comparison picture only. Ended in the order of condition 5; nothing of mine is left (ports 8028, 8029, 9228 free, process group empty, profile folder removed).

## Evidence

Before and after: the user service `agent-percent-show` was `active` both times (system-level unit `inactive` both times); port 8018 still listening. `df -h /`: 4.8G free before and after; `/tmp` 1.6G then 1.7G free. `free -m` available: 1808 then 1866.

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | Whole suite `services/runner/test_show.py` under nice | OK | Ran 110 tests, OK (33 s) |
| 2 | `/`, `/lab`, `/cv`, `/lab?x=1`, `/lab?`, `/lab#x` by curl | 200, same page bytes | 200, 17821 bytes each |
| 3 | Refused: `/LAB /Lab /lab/ /cv/ /labs /lab/x /cv.html /index.html /serve.py /check.py /lab/../serve.py /%2e%2e/serve.py /lab%2f..%2fserve.py /lab/.. /.. /./lab /lab/. /story/../lab /lab;a /lab%00 /%6cab /lab%2F /nope` | 404 | all 404 (455 bytes) |
| 4 | Unknown, near-miss and empty Host on `/lab` and `/cv` (`example.org`, `127.0.0.1.evil.com`, `LOCALHOST`, empty) | 403 | all 403; `localhost:8028` 200 |
| 5 | POST, HEAD, PUT, DELETE, OPTIONS on `/lab` | refused | 501 each |
| 6 | Absolute-URI request line with a foreign host; duplicate Host header | foreign host refused | foreign host 403; duplicate header: first value decides, 200 (as before the change) |
| 7 | `check.py` against the running server | PASS | PASS; 5 known paths, 6/6 unknown-host refused, 13/13 other paths 404 |
| 8 | `check.py` against a copy with a lower-case and trailing-slash break | FAIL | FAIL, other paths 404: 10 of 13, "a path other than the five known ones answers" |
| 9 | Break: lower-case plus trailing-slash match in `serve.py` | server test fails | fails for `/LAB`, `/lab/`, `/cv/` (4 failures) |
| 10 | Break: email address in the CV section | CV test fails | fails (cv) |
| 11 | Break: a made-up 14-digit phone number in a CV attribute | fails | fails (cv) |
| 12 | Break: `listen()` called at load | static test fails | fails |
| 13 | Break: `src="/picture"` in the markup | fails | fails |
| 14 | Break: `<img>` on the CV | fails | fails (cv and live-part tests) |
| 15 | Break: `mailto:` link on the CV | fails | fails (no-personal and two-links tests) |
| 16 | Break: third link in the footer | fails | fails |
| 17 | Break: `/cv` dropped from `PAGES` | fails | fails |
| 18 | Break: `if (started) return;` removed | fails | fails |
| 19 | Break: CV link removed from the nav | fails | fails |
| 20 | Condition 3: fresh tab straight on `/lab`, `results/watched` deleted, 6 s | 0 `/picture`, 0 `/story`, no `watched` | 0, 0 (also 0 `/level`), no file; picture `src` unset |
| 21 | Same on `/cv` | same | 0, 0, no file |
| 22 | From `/cv`, click Live | picture and story appear | 1 `/picture`, 6 `/story`, `watched` written, 2 ideas listed |
| 23 | Condition 6: live, Lab, CV, live, back, back, forward, forward, go(-1), go(1) | exactly 1 `/picture` request, address and screen follow each step | 1 `/picture` over the whole run, 1 `/level`; each step showed the right screen, address, title and highlighted nav link |
| 24 | Story items before and after the round trip | same, same order | identical lists (2 items) |
| 25 | New story line appended, then Lab and back | old items kept, new item added | 3 items, old ones kept, still 1 `/picture` |
| 26 | Canvas after return | map drawn (screenshot) | `live-after-return-1366.png`: map, goals and look ring drawn |
| 27 | `/lab?x=1` opened directly | Lab screen | Lab shown, nav marks Agentic Lab |
| 28 | Item 1: three screens | each shows its own heading | live, "The Agentic Lab is being built", "The CV is being built" |
| 29 | Item 2: `/` as today | same content as `base` | `live-base-1366.png` vs `live-build-1366.png`: same picture, numbers, map, story; the nav is added and the description wraps to 3 lines beside it (see notes) |
| 30 | Item 3: each screen links to the other two | nav on all three | nav of three real links on every screen |
| 31 | Item 5: Lab and CV say plainly they are being built | yes | yes (screenshots) |
| 32 | Item 6: CV content | only the two README links | two links, no email, phone or image (tests 10 to 16 prove the checks fail under breaks) |
| 33 | Item 8: phone 390x844, each screen | no sideways scroll | scrollWidth equals innerWidth on all three; screenshots kept |
| 34 | Laptop 1366x768 of each screen | readable | screenshots kept (`rest-lab`, `cv-1366`, `live-1366`) |
| 35 | `/labs` opened in the browser | error page | 404 page |
| 36 | Page exceptions during the run | none | none printed |
| 37 | Cleanup | nothing left | process group empty, three ports free, profile removed |
| 38 | Show service state before/after | same | same, 8018 untouched |

Screenshots in `runs/AP-27/`: `rest-lab.png`, `rest-cv.png`, `live-1366.png`, `cv-1366.png`, `live-after-return-1366.png`, `live-base-1366.png`, `live-build-1366.png`, `phone-live.png`, `phone-lab.png`, `phone-cv.png`. Headless, no browser frame; they show the test picture ("FRAME A/B").

## Decisions and open points

- Note: `//lab` and `//cv` answer with the page (Python's request handler folds a leading double slash into one; `//` already did the same for `/` before the change). It exposes no new content.
- Note: with the nav inside the header, the live screen's description line wraps to three lines at 1366 px, so "only the nav differs" holds for content, not for line breaks.
- Condition 8b (a hidden live screen keeps polling at 400 ms) is as decided; not tested as a defect.

## Workflow observations

- `$!` after `setsid nohup ... &` gave a pid that was not the server's; I read the real pids from `ss -ltnp` before writing the pid files.
