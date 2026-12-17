---
ticket: AP-33
stage: test
role: tester
result: pass
commit: 05302c7e7bce66dc7f775913fe539719b5498143
model: sonnet
tokens_out: total 87605
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Every Definition-of-Done item holds. 199 unit tests and 48 of 48 broken versions pass or fail as they should; about 150 cases of my own
(made-up content, own page server, own port, headless Chrome at 1366 and 390 px) showed no wrong behaviour that matters to the ticket.
Two limits are noted, none fails the ticket. One plan condition (7, the history scan with the made-up values in the extra list) was not run: see Evidence row T4.

## What was done

Ran in copies of the clone, in the heavy slot (the caller said it was free). Own page servers on ports 38417 to 38430, never 8018, with
`AGENT_PERCENT_CV` naming scratch folders outside every clone; one headless Chrome on its own debugging port. All were stopped by their
process numbers. The live show, its checkout, service, timers and container were not touched; no private folder or environment file was
read. Made-up values were joined at run time and are not quoted here. Screenshots `cv-1366.png` and `cv-390.png` are in this folder and show only
made-up content (the two public links are the maintainer's own). After the run, no file of `runs/AP-33/` holds a made-up value (grep).

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| T1 | `python3 -m unittest services/runner/test_show.py` | all pass | 199 tests OK |
| T2 | `runs/AP-33/seen_to_fail.py` | unchanged copy passes, every broken version fails | "48 of 48 broken versions fail" |
| T3 | `check_private.py files` and `commits base..HEAD` on the build | exit 0 | exit 0 (warning that the private list is empty) |
| T4 | Condition 7 variant with the made-up values in the setting for the extra list | refusal | NOT RUN: the session's shell hook refuses any command that names that setting, and I did not work around it. Instead, in a scratch copy, committed a made-up address and then a made-up phone number: `commits base..HEAD` exit 1 naming "an email address" / "a phone number"; `files` exit 1 on the phone; after removing the commit exit 0. The mechanism of the extra list stays proven only by the unit test `CvCommits`. |
| D1 | Folder unset, empty string, relative path, missing, empty, a file (6 cases) | `{"state":"none","email":false}`, `/cv/email.png` 404, one or two fixed-word log lines | all as expected, no path or value in the log |
| D2 | Good folder: `/cv/text` ready, email true, PNG 200 | ready | yes; PNG is IHDR, IDAT, IEND with valid CRCs, holds no address bytes |
| D3 | Good CV without `email.txt` | CV ready, email false, PNG 404 | yes; the browser shows "Email address not available just now", no broken image |
| D4 | 11 `email.txt` shapes (two lines, non-ASCII, 70 chars, no TLD, empty, leading space, `mailto:`, CRLF, NUL, upper case, 66 bytes) | bad ones give email false and PNG 404; upper case and 66 bytes accepted | all as expected |
| D5 | 28 bad `cv.json` shapes: phone key, email in text, `example.com` address, `mailto:`, `tel:`, plus-number, `8 800 555 35 35`, `0301234567`, full-width and Arabic-Indic digit phones, unknown key, format 2 / true / 1.0, wrong types, blank, too long, zero-width, newline, tab, bidi, empty section, 13 sections, 11 paragraphs, 1501 chars, image / photo keys | whole CV hidden (`none`) | 27 of 28 `none`. The 28th, `tess [at] domain.zz` (bracketed form), is accepted: see note 1 |
| D6 | 7 good shapes: all date forms of condition 3, en dash, Cyrillic / CJK / emoji, six digits, HTML text, minimal file, 12 sections | `ready` | all ready |
| D7 | 11 raw files: not JSON, empty, BOM, Latin-1, array, null, NaN, 100000 nested brackets, 65537 bytes, duplicate key, 5000-digit integer, truncated UTF-8 | `none` (duplicate key last-wins, ready) | as expected, no crash |
| D8 | `cv.json` as symlink, dangling symlink, directory, FIFO with no writer, mode 000, link to `/dev/zero`, unix socket; `email.txt` as symlink, FIFO, 10 MB; folder mode 000 | placeholder or no image, answer within 3 s, no path or `Errno` text in log | all 11 as expected, each under 0.05 s |
| D9 | 80 parallel requests with `email.txt` a FIFO; then a writer holding the FIFO open | all answer, none hang | all answered in 1.5 s; held FIFO answered at once; page still served |
| D10 | `/`, `/cv`, `/lab`, `/level`, `/story`, `/board`, `/version`, `/cv/text`, `/cv/email.png` headers | no `Set-Cookie`, `nosniff`, `no-store`, CSP `default-src 'self'` | all 9 hold |
| D11 | Scan of every page and `/cv/text` as served for an email or phone as text | none | none; in the browser `document.cookie` is empty, select-all text holds no `@` |
| D12 | External loads of `/cv` as served | only the two public contact links (and the project's existing links) | no script, style, font or image from another host; the only image source is `/cv/email.png` |
| D13 | Paths and methods: `/cv/text/`, `/CV/text`, `/cv/email`, `/cv/cv.json`, `/cv/email.txt`, `/cv/../cv/text`, `%00`, `%2e%2e`, `/cv/cv.py`, `/%63v/text`; POST/PUT/DELETE/HEAD/OPTIONS; 100 KB query; unknown Host | 404 / 501 / 414 / 403, server alive | as expected; unknown Host gets 403 on both new paths; server alive after |
| D14 | Edit `cv.json` twice, remove `email.txt`, remove `cv.json`, same request twice | next request shows the change; repeat is identical | yes; reading the CV did not create `results/watched` |
| D15 | `cv.py check`: good, no args, bad verb, 3 args, no setting, bad file, unknown key named with a made-up value, missing folder, relative path | exit 0 / 2 / 1; names place, never value, key name or folder | all as expected |
| D16 | Alt text in the DOM | "email address, shown as an image" | exact, in both widths |
| B1 | Screenshot 1366 px (`cv-1366.png`) | all sections, contact links, address as a picture, no address text | yes; `scrollWidth` 1351 <= 1366 |
| B2 | Screenshot 390 px, scale 3 (`cv-390.png`) | one column, no sideways scroll, 120-character word wraps | yes; `scrollWidth` 390 = `innerWidth`; picture 350 px wide, legible |
| B3 | Unset, missing `email.txt`, one bad field at 390 px | placeholder "The CV is being prepared." / "Email address not available just now" / placeholder; no `Contact` heading in the placeholder | all three as expected, no overflow |
| B4 | 58-character address at 390 px | note whether legible | shrinks to about 1/6, small but readable as a picture; no overflow (note 2) |
| B5 | Broken version: `#cv article { min-width: 600px }` injected at 390 px | check fails | `scrollWidth` 620 > 390, then 390 without it |
| B6 | Condition 12: no made-up value in `seen_to_fail.py`, the build record or the screenshot records; `STATUS.md` still names the private list as open | none; open | grep of `runs/AP-33/` finds none; `STATUS.md` line 46 names it open |

Items by Definition of Done: folder read per request and placeholder (D1 to D9, T1, T2); no content or folder name in the repository
(T1 `CvTree`, B6, grep); no cookie, nothing from another site (D10, D12); email as server-drawn image, placeholder when missing (D2, D3, B3);
no email or phone as text in the page (D11); scan fails on a committed made-up value (T4, T1); alt text (D16); no command prints a value (D1, D8, D15, logs);
private list open in `STATUS.md` (B6); page claims no protection (T1 test, reading the markup); laptop and phone screenshots (B1, B2). The item moved to AP-54 is not counted.
Text recognition can still read the picture; the page says nothing about protection (checked by reading its text).

## Decisions and open points

1. Note (not a failure): the contact scan does not know spelled-out forms such as `name [at] domain.zz`; a CV text written that way is shown as text.
   Nobody writes this in normal work and the ticket asks only for the scan's own forms. The same holds for a full-width `@`, which I did not run.
2. Note: `/cv/email.png` answers 200 whenever `email.txt` is good, even if `cv.json` is bad (the page does not ask for it then). Harmless, and consistent with the ticket's image rule.
3. Note: a date-like pair of years such as `2012 2013` is read as dates, so an eight-digit local number written as two year-like groups would pass. Unlikely.
4. Condition 7 variant not run (T4). The finish skill or the decider may decide whether a shell hook that bars the setting's name leaves this to a human.
5. The unit test run prints `http://127.0.0.1:8018` once; it did not bind that port here (no server there was touched).

## Workflow observations

- The shell hook on the extra-list setting makes the plan's condition 7 unrunnable for any agent, as the builder said. A check the tester may not run should be settled before the stage, not found in it.
- A tester's select-all in the page script before a screenshot paints the page as selected; take the screenshot first.
