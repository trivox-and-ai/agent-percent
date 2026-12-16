---
ticket: AP-27
stage: plan
role: developer
result: done
commit:
model: claude-sonnet-5-5
tokens_out: total 72908
started: 2026-12-16
ended: 2026-12-16
---

## Summary

One HTML file holds the three screens; the server answers `/`, `/lab` and `/cv` with it and nothing new besides.
A few lines of script switch screens without a reload, so the live picture and the story are never touched. The Lab
and the CV are static "being built" texts with a mounting point each for AP-32 and AP-33. Nothing goes to the maintainer.

## What was done

Plan only; no code. Read: the ticket, `01-pm.md`, `services/web/live/{serve.py,index.html,check.py}`, `services/runner/show`
and `test_show.py` (class `Server`, the page's tests), AP-25, AP-32, the CV decision, the finish skill.

### Design

- **No framework.** The page is one file with no build step (AP-4 chooses the stack later). `index.html` gets three
  `<section data-screen="live|lab|cv">` and one `<nav>` of three real links (`/`, `/lab`, `/cv`) on top of every screen.
- **Addresses.** The server answers `/`, `/lab` and `/cv` with the same file. A click on a nav link does
  `history.pushState`, shows the one section and hides the others (`hidden`); back and forward work through `popstate`.
  Without script the links still work as ordinary page loads, so each address can be shared and opened directly.
- **The picture and the story survive a switch** because the live section is never removed or reloaded: it is only
  hidden, so the `<img src="/picture">`, the `listen()` loop, the idea list and the map's state stay as they are. The
  map's canvas is hidden with `display: none`, which gives it size 0, so `draw()` skips drawing while hidden and
  redraws on return (one guard line).
- **A page opened at `/lab` or `/cv` starts the live part on first view of the live screen**, not at load: the
  picture request and the story polling begin in a function `startLive()` called once when the live screen is first
  shown (at load when the address is `/`). Once started it is never stopped, so coming back loses nothing. A visitor who
  only reads the CV therefore does not wake the lab.
- **Placeholders.** Lab: "The Agentic Lab is being built" plus one line naming what comes (backlog, matrix, agents), and
  an empty `<div id="lab-agents">` and `<div id="lab-backlog">` where AP-32, AP-28 and AP-31 mount. CV: "The CV is being
  built", the two links of `README.md` (`https://github.com/trivox-and-ai`, `https://www.linkedin.com/in/alex-tikh/`)
  and nothing else; no email, phone, image or address of a domain. A `<div id="cv-body">` is left for AP-33. The shared
  state file of AP-25 is not read by this ticket; AP-32 adds its own read-only path (`/state`) to the same allow-list
  and its own check.
- **Layout.** The nav sits in the header (`flex-wrap`); the existing 900 px breakpoint already stacks the live screen
  for a phone, and the Lab and the CV are one column of text.
- **The page title** changes with the screen (`Agent% live`, `Agent% Lab`, `Agent% CV`); `<noscript>` is not needed.

### The server's allow-list

`serve.py` gets `PAGES = {"/": "live", "/lab": "lab", "/cv": "cv"}` beside the other named paths; one branch
`address.path in PAGES` serves `index.html`. The host check stays first for every path. Everything else, including
`/lab/`, `/LAB`, `/labs`, `/cv.html`, `/index.html`, `/lab/../serve.py`, is 404 (exact match on the path part; the
query is ignored as before). `check.py` adds `/lab` and `/cv` to `KNOWN_PATHS` and `/lab/`, `/cv/`, `/LAB`, `/labs`,
`/index.html`, `/lab%2f..%2fserve.py` to `OTHER_PATHS`.

Tests, in `test_show.py` class `Server` (the CI step already runs this file). One test per refused case, each with the
broken version of `serve.py` that lets exactly that case through; the build applies each break in a scratch copy, shows
the test fail, restores, shows it pass, and records the three outputs.

| Case that must be refused | Test | Broken version that lets it through |
|---|---|---|
| a prefix of a named path: `/labs`, `/lab/x`, `/cv.html` | 404 for each | `path.startswith(("/lab", "/cv"))` instead of exact match |
| another case or a trailing slash: `/LAB`, `/Cv`, `/lab/` | 404 for each | `path.lower().rstrip("/") in PAGES` |
| a file next to the page: `/serve.py`, `/index.html`, `/lab/../serve.py`, `/%2e%2e/serve.py` | 404 for each | serve `HERE / path.lstrip("/")` when it exists |
| the new paths under an unknown host: `/lab`, `/cv` | 403 for each | answer the new paths before the host check |
| the CV page carrying a personal fact | the served `/cv` body has only the two README links as `href`s, no `@`, no `tel:`, no digits run of 7+, no `<img>` | add an email or `tel:` to the CV section |
| a known path answered | 200 for `/`, `/lab`, `/cv`, same bytes, headers as before (`nosniff`, CSP, `no-store`) | drop `/cv` from `PAGES` |

The two README links are read from `README.md` in the test, so the page and the README cannot drift apart.

A static test also reads `index.html`: three screens, a nav with the three hrefs in each, "being built" text in the Lab
and the CV, `startLive` called once, and the picture's `src` not set before it (a broken version sets `src` in the
markup, and the test fails). `check.py` is run against the test show by the tester (its own PASS/FAIL, as in AP-18).

### Definition of Done: how each item is proven, and by whom

| Item | Proof | By |
|---|---|---|
| three screens | static test of `index.html`; screenshots | developer (unit), tester (screens) |
| `/` shows the live search as today | the live section is unchanged in the diff apart from the wrapper (diff shown in the build record); `/` test; screenshot | developer, tester |
| own address, every screen links to the others | served-page tests for the three addresses; the nav test; Chrome run opens each address directly | developer, tester |
| no restart, story kept | a Chrome run on the test show (below) counts `/picture` requests and compares the story list before and after live to lab to cv to live | tester |
| Lab and CV say "being built" | static test | developer |
| CV carries only the two public links | served-page test above, plus `tools/check_private.py` on the diff | developer, compliance |
| only named paths, known host; seen to fail | the table above; `check.py` against the test show | developer, tester |
| laptop and phone, a screenshot of each | six screenshots in `runs/AP-27/` | tester |

**Screenshots and the no-restart run.** The tool on this server is `google-chrome` 154 (`command -v` finds
`/usr/bin/google-chrome`); no playwright or websocket module, but `node` 22 has a built-in `WebSocket`, so a short
script drives Chrome through `--headless --remote-debugging-port` (loopback, a free port) to click the nav, read the
page and call `Page.captureScreenshot`. Sizes: laptop 1366x768, phone 390x844 with mobile emulation. The script is a
tool for the test record and lives in `/tmp` scratch, not in the repository, unless the tester finds it worth keeping.
Known risk from AP-18's test: the picture stream keeps a headless run from ending; the script closes the browser
itself after the capture and the run has a `timeout`. The test show is the tester's own: `show start` with
`LAB_NAME`, `AGENT_PERCENT_PORT` and a results folder of its own, never the live one on port 8018, stopped by its own
`show stop`. The developer starts no show or container in this stage; for the build's own checks the unit tests use a
temporary results folder, as the existing tests do.

### Cost at rest

- Pages are static bytes read from disk; no new request path, no new thread, no polling added.
- Presence is unchanged: the lab is woken only by an open `/picture` or a `/story` request in the last 3 s. After this
  change a visitor on `/lab` or `/cv` who never opened the live screen makes neither request, so the page does not wake
  the lab (a gain over today, where every page load wakes it). A test checks it: GET `/lab` and `/cv`, wait past
  `story_for`, assert `results/watched` is not touched; the broken version calls `presence.story()` in the page branch.
- A visitor who has opened the live screen and then moves to the Lab keeps the picture and polling going, so the lab
  stays awake for that visitor; stopping them would break "does not restart". Accepted; the 40-viewer cap still holds.
- Tokens: none; no model is called.

### To the maintainer

Nothing expected: no money, account, licence or deletion. The CV screen shows only the public links already in the
repository (`docs/decisions/2026-12-15-cv-no-phone-no-images.md`: no phone, no pictures, email only as an image, which
is AP-33's and not here).

## Evidence

- `command -v google-chrome` gives `/usr/bin/google-chrome`, version 154.0.8037.92; `node --version` is v22.23.3;
  `python3 -c "import websockets"` and `import playwright` fail (not installed).
- Pages and refusals today: `serve.py` answers `/`, `/level`, `/story`, `/picture`, 404 for the rest, 403 for an unknown
  Host; `check.py` lists 3 known paths and 6 other paths.
- Figures to be measured in the build record, not estimated: files changed and lines of `index.html`/`serve.py`
  (now 244 and 230), count of `/picture` requests across the switch (expected 1), number of broken versions shown failing
  (expected 6 of the table).

## Decisions and open points

- Open: whether `/state` for AP-32 is added to `PAGES` or to a separate table is for AP-25 and AP-32; this plan leaves
  the allow-list a plain dict so that either fits.
- Open: the hidden live section keeps its story polling at 400 ms in a background tab; browsers slow that, and a lower
  rate for a hidden screen is left to AP-26 (viewer limits) rather than added here.

## Workflow observations

- Headless Chrome did not finish against the picture stream in AP-18's test; this plan avoids the wait by closing the
  browser from the script.
