---
ticket: AP-33
stage: plan
role: planner
result: done
commit: f712902d08b3a237a1fed3638a58855b0248399d
model: opus
tokens_out: total 107402
started: 2026-12-17
ended: 2026-12-17
---

## Summary

The CV screen stops being a placeholder. The page server gets two new read-only paths: `/cv/text`, the CV as plain text
fields picked by name from one JSON file in the server's private folder, and `/cv/email.png`, the email address drawn
as a PNG by the server's own code from a second file in that folder. The repository holds only the code, the format and
made-up test content; the folder is named to the server by one setting, `AGENT_PERCENT_CV`, in the page's settings file
on the server, never in the repository. The screen shows, in order: the name and the headline, **how the maintainer works
with a team of AI agents** (the agentic approach, first, with a link to the Agentic Lab screen as its proof), the
summary, the CV's sections in the order the file gives them, and the contacts (GitHub, LinkedIn, the email image). When
the folder or the file is missing, empty or malformed, the screen shows one neutral text and the two public links; with
the email file missing or malformed it says "Email address not available just now" and shows no image. A small checker
(`python3 services/web/live/cv.py check`) tells the maintainer which field of the file is wrong, by its place, never by
its value. Everything is light except the screenshots at laptop and phone width, which need a browser and take the heavy
slot. Two items can be proven only on the server after a deploy; they move word for word into a follow-up ticket.

## What was done

Plan only; nothing built, started or committed. Read: `CLAUDE.md`, `RULES.md`, `docs/workflow.md` (stages 6 and 7), the
first paragraph of `.claude/skills/finish/SKILL.md`, the ticket and its comments, the three CV decisions of 2026-12-15,
`runs/AP-28/04-plan.md` for shape, `services/web/live/serve.py` (`do_GET`, `answer`, the `/board` branch and its module
loading), `services/web/live/index.html` (style, header, the three sections, `show()`), the start of
`services/web/live/board.py`, `services/web/live/check.py` (`KNOWN_PATHS`), `services/runner/test_show.py` (classes
`Server`, `Parts`, `Screens`), `tools/check_private.py` (patterns, `AGENT_PERCENT_PRIVATE_MORE`),
`infra/prod-server/agent-percent-page.service`, the settings part of `infra/prod-server/README.md`, the AP-21 branch's
diff of `index.html`, and `admin/requests/2026-12-14-private-list.md`. The private folder was not opened, listed or read;
every value in this plan is made up.

### Stages before the plan

- **Product review: the problem and the Definition of Done are right, with three readings fixed here.**
  - "Shows the content of the maintainer's private specification" is proven only where that content is: on the server,
    after the deploy, with the folder filled. A tester's clone has made-up content only. That item, and the check that
    the live page reads the real folder, go word for word to a follow-up ticket (below); the build proves the same
    code with made-up content.
  - The first screen (AP-21) calls the site "an extended CV" whose author "builds software with a team of AI agents".
    The CV screen keeps that promise by putting the agentic approach first, before the history, and linking to the Lab,
    where the agents' board is shown. The words are the maintainer's, from the private folder; the page adds one fixed
    line of project text and the link.
  - The phone number is not part of the format at all. A phone-like number anywhere in the CV file makes the server
    refuse the file, so it cannot reach the page by a slip.
- **Architecture: no structure changes.** Two more named paths of the page server, as AP-24 and AP-28 added theirs; one
  module beside `board.py`; one more optional setting of the page unit. The website still never writes. No ADR. The
  ticket's note that architecture may open sub-tasks: none needed, except the follow-up below, which is a check, not
  structure.
- **Design: the screen is seen, so it is specified** (section "The screen" below).
- **Test intent: each DoD item has a check and a broken version** (table below). Checks go into
  `services/runner/test_show.py` (classes `Server`, `Screens` and a new class `Cv`), which CI already runs; the broken
  versions are applied by a committed script, `runs/AP-33/seen_to_fail.py`, as the finish skill asks.

### The private folder: the format the screen expects

The server finds the folder through the setting `AGENT_PERCENT_CV` (an absolute path) in the page unit's settings file
on the server. There is no default: without the setting, the screen shows the placeholder. The repository never holds a
value of this setting. The folder holds two files; nothing else in it is read.

**`cv.json`**, UTF-8, at most 64 KiB:

```json
{
  "format": 1,
  "name": "Ada Example",
  "headline": "Engineer who builds software with a team of AI agents",
  "approach": {
    "title": "How I work",
    "paragraphs": ["Every change starts as a ticket that a stranger can read ..."],
    "points": ["An agent proposes, a different agent decides", "Checks are seen to fail before they count"]
  },
  "summary": ["One or more paragraphs about me."],
  "sections": [
    {"title": "Experience", "entries": [
      {"what": "Lead engineer", "where": "Example Works", "when": "2021 - 2026",
       "paragraphs": ["What I did there."], "points": ["A result", "Another result"]}
    ]},
    {"title": "Skills", "points": ["Python", "Agentic workflows"]},
    {"title": "Education", "entries": [{"what": "MSc Computer Science", "where": "Example University", "when": "2010"}]}
  ]
}
```

Rules (an allow-list; anything else makes the whole file count as malformed, so that a typo is noticed, not half-shown):

| Field | Kind | Required | Limit |
|---|---|---|---|
| `format` | the number 1 | yes | - |
| `name`, `headline` | string | yes | 1-120 characters |
| `approach` | object: `title` (string, 1-80), `paragraphs`, `points` | no | as below |
| `summary` | list of strings | no | at most 10, each 1-1500 |
| `sections` | list of objects: `title` (1-80) and at least one of `entries`, `paragraphs`, `points` | no | at most 12 |
| `entries` | list of objects: `what` (1-160, required), `where`, `when` (each 1-120), `paragraphs`, `points` | no | at most 40 |
| `paragraphs` | list of strings | no | at most 10, each 1-1500 |
| `points` | list of strings | no | at most 30, each 1-300 |

Every string: no control characters at all (no newlines; a paragraph is one string), no invisible
characters (the set `tools/check_private.py` calls `INVISIBLE`), no form of an email address and no form of a phone number
(the `ADDRESS` and `PHONE` patterns of `tools/check_private.py`, imported, not copied, and also any run of 7 or more
digits once spaces, dots, dashes and brackets are dropped). No key other than those above, at any level. No pictures:
there is no field for one, and the page draws no `<img>` but the email.

**`email.txt`**: one line, the address, an optional final newline, nothing else; at most 64 characters; it must match
`^[a-z0-9._+-]+@[a-z0-9-]+(\.[a-z0-9-]+)+$` after lower-casing (ASCII only, because the server draws only those glyphs).

**No phone file.** The format has no place for one (`docs/decisions/2026-12-15-cv-no-phone-no-images.md`).

**What the screen shows for each state of the folder:**

| State | `/cv/text` | Screen |
|---|---|---|
| setting missing, empty or not an absolute path | `{"state": "none", "email": false}` | placeholder |
| folder missing, not a folder, unreadable | same | placeholder |
| `cv.json` missing, a folder, a pipe, a link (any symlink), unreadable, over 64 KiB, not UTF-8, not JSON, of another shape, breaking a rule above | same | placeholder |
| `cv.json` good, `email.txt` missing or malformed in any of the same ways | `{"state": "ready", "cv": {...}, "email": false}` | the CV; contact line says "Email address not available just now", no image |
| both good | `{"state": "ready", "cv": {...}, "email": true}` | the CV with the email image |

The placeholder is the same for every bad state (heading "CV", "The CV is being prepared.", then GitHub and LinkedIn);
the visitor is not told why. The server writes one line to its error output per refused read, naming the file
(`cv.json` or `email.txt`) and the kind of fault (`missing`, `not a file`, `too large`, `not utf-8`, `not json`, `field
sections[2].entries[0].when`, `contact form in summary[1]`), never a value and never the folder's path.

**The maintainer's checker.** `python3 services/web/live/cv.py check` reads the folder named by `AGENT_PERCENT_CV` (or a
path given as its one argument) with the same code as the server and prints `cv.json: good` / `email.txt: good` or the
same fault lines, never a value. It exits 0 only when both are good.

### The screen

Inside `<section data-screen="cv">` only, top to bottom:

1. `h2`: the name (from the file). One `h2`, as today. Under it the headline as a paragraph.
2. **How I work** (the `approach` block, `h3` with its title): its paragraphs, then its points as a list. Under them one
   fixed line of project text, in the markup: "This site is part of it: the Agentic Lab shows the agents building it,
   ticket by ticket." with an internal link to `/lab` (handled by the nav's click rule, so no page load). When the file has
   no `approach`, the fixed line stands alone.
3. The summary paragraphs.
4. Each section in the file's order: `h3` title; its paragraphs; its points as a list; its entries, each an `article` with
   `what` in bold, `where` and `when` on one quiet line, then paragraphs and points.
5. **Contact** (`h3`): GitHub link, LinkedIn link (the two links of `README.md`, in the markup, as today), and the email:
   an `<img src="/cv/email.png" alt="email address, shown as an image">` made by the script only when `email` is true; if
   the image fails to load, it is removed and the line says "Email address not available just now". No `mailto:`.

Text width is the existing `max-width: 46rem` for the CV section; lists wrap; long words break (`overflow-wrap:
anywhere`); the email image is drawn at 2x and shown at its half size with `max-width: 100%`, so it shrinks on a phone
rather than scrolling. Same palette as the other screens; CSS scoped under `#cv` exactly as AP-28 scoped `#board`.

The script: one new `<script>` block with `startCv()`, called once from `show()` when the CV screen is first shown
(`if (name === "cv") startCv();`), like `startLab()`. It fetches `/cv/text` once; it does not poll (the CV changes when the
maintainer edits the file; a reload shows it). Every string is set with `textContent` / `createTextNode`; no HTML sink
(the page-wide test already bans them). Until the answer comes the section shows "Reading the CV..."; a failed fetch
shows the placeholder. Without a script the markup shows the placeholder and the two links: the markup holds no CV
content, ever.

### The server answer

`services/web/live/cv.py` (new, loaded by `serve.py` by its path, as `board.py` is):
- `folder()` -> the path from `AGENT_PERCENT_CV`, or None (unset, empty, relative).
- `read(path, cap)` -> bytes or a fault word. Opens with `O_RDONLY | O_NONBLOCK | O_NOFOLLOW`, `fstat` must say a regular
  file, reads at most `cap + 1` bytes. So a pipe never blocks, a link is refused, a folder is "not a file", and a file
  that cannot be read counts as missing; nothing raises out of it.
- `content(folder)` -> `(state, cv)`: the allow-list above; the `cv` sent is rebuilt field by field from the rules, never
  the parsed object passed through.
- `email(folder)` -> the address or None.
- `png(address)` -> PNG bytes: a built-in 5x7 bitmap glyph table for `a-z 0-9 . _ + - @`, scaled, written with `zlib`
  and `struct` (no Pillow: it is not installed here and not in CI). The PNG has only `IHDR`, `IDAT`, `IEND` chunks: no
  text chunk can carry the value.
- `main()` for `check`.

`serve.py`: two branches after the host check, beside `/board`:
- `/cv/text` -> `answer(json.dumps({"state", "cv"?, "email": bool}), "application/json")`. Read on every request (two
  files of at most 64 KiB and 1 KiB; no cache, so an edit shows on the next load).
- `/cv/email.png` -> `answer(png, "image/png")`, or 404 when `email()` is None.
- `/cv/` , `/CV/text`, `/cv/text/`, `/cv/email`, `/cv/cv.json`, `/cv/email.txt`, `/cv/../cv/text` stay 404.
Both go through `answer()`, which already sends `Cache-Control: no-store`, `nosniff` and a CSP of `default-src 'self'`,
and no cookie. Neither branch calls `presence.story()`: reading the CV never wakes the lab. `check.py`: `/cv/text` joins
`KNOWN_PATHS` (it answers 200 in every state; a missing folder is a placeholder, not a fault, so the deploy's health
check never fails on it), and the 404 variants above join `OTHER_PATHS`.

`agent-percent-page.service` already reads its settings file, so `AGENT_PERCENT_CV` needs no change of the unit; `deploy
install` copies three named values into the deploy's own file and does not need this one. The infra README gets one line
saying the setting exists, what it names, and that its value is never written down in the repository.

### Every file the code reads, and its bad shapes

| File | Bad shapes the tests feed | Expected |
|---|---|---|
| the setting `AGENT_PERCENT_CV` | unset; empty; relative path; a path to a file; a path that does not exist; a link to nowhere; a folder without read permission | placeholder, `email: false`, one fault line |
| `cv.json` | missing; a folder; a FIFO (the test asserts the answer comes within 2 s, measured below); a symlink to a good file; a dangling symlink; bytes that do not decode (`b"\xff\xfe..."`); empty; `null`; a list; a string; JSON with a trailing comma; 64 KiB + 1 of valid JSON; `format` 2; a missing `name`; a number where a string is due; an unknown key at top, in a section and in an entry; 13 sections; a 1501-character paragraph; a newline in a string; an invisible character; a made-up email form in a point; a made-up phone form in a `when`; 7 digits with spaces in a paragraph; markup (`<img src=x onerror=alert(1)>`, `</section><script>x</script>`) in a title | placeholder for all but the last; markup is accepted as text and rendered as text |
| `email.txt` | missing; a folder; a FIFO; a symlink; not UTF-8; empty; two lines; spaces around; upper case (accepted, lower-cased); 65 characters; non-ASCII letter; no `@`; two `@`; a phone number instead | `email: false` and 404 for the image, except upper case |
| `index.html` | (read as today, unchanged by this ticket) | - |

Limits and what runs against them: file size (64 KiB, fed 64 KiB + 1), list lengths (fed one over each), string lengths
(fed one over each), the email length (fed 65), and many viewers (each request reads at most 65 KiB + 65 bytes and draws
one image of at most 64 glyphs; the build record measures the time of one `/cv/text` and one `/cv/email.png` on this
server and on a 64 KiB file; the plan rests on no figure).

### Definition of Done: the change, the check, the broken version

`S` = `services/runner/test_show.py`. Made-up contact values are put together at run time from parts (as
`tools/check_private.py` asks of its own tests), never written whole in a file, and use a domain the scan does not treat
as harmless (not `example.*`, `.invalid`, `.test`), so that a scan that should find them can. Each broken version is an
exact-text replacement in `runs/AP-33/seen_to_fail.py`, asserted to occur once; the record lists each with the test that
failed, then passed again.

| # | DoD item | Check | Broken version that must fail it (one per row) |
|---|---|---|---|
| 1a | reads all content from the folder when served | S `Cv`: a temp folder with made-up `cv.json`, `AGENT_PERCENT_CV` patched; `/cv/text` returns `ready` and every field; the file is edited and the next request shows the edit | `content()` reads once at import and keeps it |
| 1b | placeholder when the folder is missing | S: setting unset -> `none` | `folder()` falls back to a default path |
| 1c | placeholder when empty | S: empty folder -> `none` | a missing `cv.json` answers `ready` with an empty `cv` |
| 1d | placeholder when malformed (each bad shape in the table is a sub-test) | S: each shape -> `none`, no exception, answer within 2 s | (i) `O_NOFOLLOW` dropped (symlink case fails); (ii) `O_NONBLOCK` dropped and the regular-file test moved after the read (FIFO case hangs, the 2 s limit fails); (iii) the size cap removed (64 KiB + 1 fails); (iv) unknown keys ignored instead of refused; (v) the contact-form test removed (email form and phone form cases fail); (vi) the 7-digit rule removed |
| 1e | markup in the file stays text | S node fake DOM (as AP-28): render a CV whose title is `<img src=x onerror=alert(1)>`; the node holds it as text and no `img` or `script` element is made; static: no HTML sink in the page | the renderer uses `innerHTML` for a title |
| 1f | the page shows the placeholder for `none` and the CV in order for `ready` | S node fake DOM: for `none`, the text "The CV is being prepared." and the two links; for `ready`, the order name, headline, approach, fixed Lab line, summary, sections as given, contact | the renderer puts sections before the approach; or sorts sections by title |
| 2 | no CV content and not the folder's name in the repository or its history | S: `cv.py` and `serve.py` hold no path default (no `os.path.expanduser`, no `Path.home`, no `/home/`); the scan of the tree and of `main..HEAD` by `tools/check_private.py` passes with the made-up values in `AGENT_PERCENT_PRIVATE_MORE`; compliance reads the diff | a test fixture written whole into `services/runner/` with the made-up email -> the scan is refused |
| 3 | shows the private specification's content, with LinkedIn, GitHub, email; no phone, no pictures | **moved to the follow-up** for the real content. Here: S static, the CV section's links are exactly the two of `README.md` plus `/lab`; the format has no phone field (a `phone` key is refused); the only `img` the CV script makes has `src="/cv/email.png"` | a `phone` key accepted; or the script makes an `img` from a field |
| 4a | no cookie | S: headers of `/cv`, `/cv/text`, `/cv/email.png` have no `Set-Cookie`; static: no `document.cookie` in the page | `answer()` sends `Set-Cookie: seen=1` |
| 4b | loads nothing from another site | S: the CSP of all three answers starts `default-src 'self'`; static: in the CV section and the CV script no `src=`, `url(`, `@import`, `fetch(` or `new Image` names `http`; the only absolute addresses are the two `href`s | (i) the CV script fetches a font from another site; (ii) the PNG is sent without the CSP (by a branch that does not use `answer()`) |
| 5a | email drawn as an image from the private configuration | S: with a made-up `email.txt`, `/cv/email.png` is a PNG (signature, `IHDR` size growing with the length of the address), its chunk list is exactly `IHDR IDAT IEND`, and its bytes and its decompressed pixel data do not contain the address or its local part | (i) a `tEXt` chunk with the address is added; (ii) `png()` ignores the address and draws a fixed picture (two different addresses give equal bytes: the test asserts they differ) |
| 5b | missing configuration: no image, "not available" | S: no `email.txt` -> `email: false`, the image path 404; node fake DOM: `email: false` makes no `img` and the text "Email address not available just now"; an `img` error event does the same | the script makes the `img` whatever `email` says |
| 6 | the page as served holds no email or phone as text, and the scan fails on a page that has one | S: fetch `/cv`, `/cv/text`, `/lab`, `/` with the made-up `cv.json` and `email.txt` in place; run the `ADDRESS` and `PHONE` patterns of `tools/check_private.py` and the made-up values over every answer and over the page's scripts; none found. The same scan over a copy of the answer with the made-up email inserted finds it (the scan itself is seen to fail) | (i) `/cv/text` adds `"address": email(folder)`; (ii) the alt text is built from the address |
| 7 | the repository and history scan finds no contact value, and fails when one is committed | S (a temp clone): `check_private.py` over `HEAD` with the made-up values listed passes; a commit of a file holding the joined made-up email, then the phone, is refused, each its own case | the test setup writes the joined values to a file in the tree (the CI scan of the tree fails) |
| 8 | alt text names what it shows, never the value | S static and fake DOM: the `alt` is exactly `email address, shown as an image` | alt set to the address |
| 9 | no build, deploy or server command prints a contact value | S: the server in-process with made-up content and with each malformed shape; its stdout and stderr captured; neither holds the made-up values or the folder's path; `cv.py check` likewise | (i) the fault line adds the rejected string (`contact form in summary[1]: <value>`); (ii) the fault line names the folder's path |
| 10 | the private list holds the email and phone once it exists; until then `STATUS.md` says it is open | `STATUS.md` keeps its line naming this as open (line 47 today); the build re-reads it and leaves it, or updates it if the request was answered. Not a test: a record line | - |
| 11 | the page says nowhere that the images protect the values; the record says OCR can read them | S: the served page and the CV script do not contain "protect", "scraper", "safe" or "hidden from" (case ignored); the build record carries the OCR sentence | the alt text or a note says "shown as an image to protect it" |
| 12 | readable on laptop and phone; a screenshot with made-up values in `runs/AP-33/` | **heavy**: the tester, in the heavy slot, runs a test page server on a port of its own with a scratch folder of made-up content, takes `cv-1366.png` and `cv-390.png` with headless Chrome, and checks no horizontal scroll at 390 px (`scrollWidth <= innerWidth`), the email image width `<=` the column, and every heading visible | a CSS rule `#cv article { min-width: 600px }` makes the 390 px check fail |
| - | cross-cutting | S: unknown host 403 for both paths; `/cv/`-style variants 404; a GET of `/cv/text` leaves the lab's `watched` file untouched | the branches placed before the host check; a branch calls `presence.story()` |

The 2 s answer limit for the FIFO case is a test timeout, not a promise of speed; the build record gives the measured time
of the good path.

### The follow-up ticket (written before the build, by the `pm`)

These two lines move word for word into a new ticket whose work runs the check on the server after the deploy:
- "The CV screen shows the content of the maintainer's private specification, as text, with the LinkedIn link, the
  GitHub link and the email address as contact; no phone number and no pictures
  (`docs/decisions/2026-12-15-cv-no-phone-no-images.md`)"
- "The live page reads the CV from the server's private folder: on the server, `/cv/text` answers `ready` and
  `cv.py check` says both files are good; the record states counts (sections, entries) only, never content."
Its work: the maintainer (or a session the maintainer allows, per `docs/decisions/2026-12-15-cv-content-stays-local.md`
condition 2) writes `cv.json` and `email.txt` from the specification into the folder and sets `AGENT_PERCENT_CV`;
the page is restarted by the deploy; a look in a browser by the maintainer confirms it.

### Heavy or light

Light under `docs/decisions/2026-12-16-one-heavy-build-light-beside.md`: the module, the two branches, the markup and
script, and every `S` check (an in-process server thread on a loopback port inside the test, as class `Server` already
does; `node` with a hand-written fake DOM; temporary folders and a temporary git clone). The fake-DOM test fails, not
skips, when `node` is missing. **Heavy**: item 12 only, one headless-Chrome run against a test page server of its own
port, never the live one. Proposal for the decider: the build runs as light work beside the heavy slot, so it is ready
when the slot frees; item 12 and the tester's own browser look take the heavy slot after AP-46 (or before AP-25, as the
`pm` ranked). The heavy slot is taken now; this plan started no browser, container or show.

### Merging with AP-21 (header and navigation, being built on `agent/AP-21-page-layout`)

AP-21 changes the `<header>` (the nav's styling, the `#statement` block "What is this site?" with "An extended CV"), the
header's CSS and media rules, and adds tests to `test_show.py`. This ticket touches, in `index.html`: only the inside of
`<section data-screen="cv">`, one CSS block scoped under `#cv` (placed after the `#board` rules), one new `<script>` block,
and one line in `show()`. In `test_show.py`: `Screens` tests that name the CV (`the_cv_says_that_it_is_being_built`,
`the_cv_carries_only_the_two_public_links`, the block count of 2 becomes 3) and a new class `Cv`. AP-21 is ahead in the
heavy slot and will be on `main` first. **The build starts from a `main` with AP-21 merged**, re-reads `index.html`,
`test_show.py` and `check.py` (diff against this plan's base `f712902`), and keeps AP-21's header untouched; if AP-21 is
not merged when the build starts, the build waits for it rather than merging its branch (finish skill: never merge an
unmerged branch into a ticket branch). The `nav` and `outside` parts of `Parts` must still hold no `@`, `tel:` or
`mailto:` after both changes; AP-21's statement text is checked by the same test.

## Evidence

- `serve.py` today: `PAGES` maps `/cv` to the page; `/board` is the pattern (module loaded by path, branch after the host
  check, `answer()` with `no-store`, `nosniff`, CSP `default-src 'self'`, no cookie anywhere).
- `index.html` today: the CV section holds "The CV is being built", the two `README.md` links and an empty `#cv-body`; two
  script blocks; `show()` starts the live part and the Lab.
- Pillow is not installed on this server (`import PIL` fails); `node` is present. Hence a stdlib PNG writer.
- The page unit reads its settings file already; adding a key there changes no unit.
- `STATUS.md` line 47 names the private list as open for the email and phone.

## Decisions and open points (for the decider)

1. **Who fills the folder?** The plan has the maintainer fill `cv.json` and `email.txt` (the format above), with the
   checker to help. The faster way, allowed by the decision's condition 2: a session the maintainer allows converts the
   specification into `cv.json` inside the folder, never into the tree and never printed, and the maintainer reads it in
   the browser. The follow-up ticket holds both.
2. **Strict file:** one unknown key hides the whole CV. Chosen for an allow-list that cannot leak a field nobody
   reviewed; the checker names the field. The other way (drop unknown keys) is friendlier and was rejected.
3. **The setting has no default.** A default path would name the folder in the repository, which the decision forbids.
4. **Build light, screenshots heavy:** the decider decides whether the build may run beside the heavy slot (proposed) or
   waits for it as the `pm`'s comment assumes.
5. **No links inside the CV text.** URLs in the file are shown as plain text. A field for project links can come later,
   with its own allow-list.

## What it does not do

- It does not show a phone number or any picture but the email image; it has no place for either.
- It does not stop text recognition: anyone can read the email from the image. The page does not claim otherwise.
- It does not prove that the real CV renders well; the follow-up ticket and the maintainer's look do.
- It does not host the CV anywhere else, add analytics, or translate (English only).
- It does not change the header, the nav or the other screens (AP-21, AP-28, AP-32).
- It does not fill the private list (`admin/requests/2026-12-14-private-list.md` stays the maintainer's).
- It does not cache, poll or watch the folder: an edit shows on the next load.
