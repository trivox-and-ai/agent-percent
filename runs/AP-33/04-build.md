---
ticket: AP-33
stage: build
role: developer
result: done
commit:
model: sonnet
tokens_out: total 224872
started: 2026-12-17
ended: 2026-12-17
---

## Summary

The CV screen is built. The page server answers two new read-only paths, `/cv/text` (the CV as plain fields) and
`/cv/email.png` (the email address drawn as a PNG by the server's own code), both from the folder that the setting
`AGENT_PERCENT_CV` names, read on every request. The screen shows the name, the headline, "How I work" (the agentic
approach, first) with a line and a link to the Lab, the summary, the sections as the file gives them, and the contact (the two
public links and the address picture). Every bad state of the setting or the files gives one neutral placeholder; a bad or missing
`email.txt` keeps the CV and says "Email address not available just now". `python3 services/web/live/cv.py check` names a
wrong file or field by its place, never by a value, and prints counts for the good one. The build is committed
(`1697dc0`, then this record, the broken-version script and two README lines) and light: no browser, container or show was started. The
screenshots are for the tester in the heavy slot (section "What the screenshots must show").

Tests: `services/runner/test_show.py` 199, all pass (162 before, 37 new; 3 existing `Screens` tests changed for the new
markup). `runs/AP-33/seen_to_fail.py` applies 48 broken versions, each after asserting that its text occurs exactly once:
48 fail, and the unchanged copy passes first. Board tool: `board.py validate` clean (55 tickets). `check_private.py files`
exits 0 (it warns that the private list does not exist, so names and streets are not checked by it).

## What was done

- `services/web/live/cv.py` (new): `folder()`, `read()` (opens with `O_RDONLY | O_NONBLOCK | O_NOFOLLOW`, `fstat`
  must say a regular file, reads at most cap + 1 bytes), `build()` (the allow-list, rebuilt field by field; an unknown key
  anywhere makes the whole file count as bad), `email()`, `answer()`, `picture()` / `png()`, `main()` for the checker.
  The patterns `ADDRESS`, `PHONE` and `INVISIBLE` are imported from `tools/check_private.py` by its path, not copied;
  `HARMLESS` is not applied (an `example.com` address is refused too, condition 4).
- `services/web/live/serve.py`: two branches beside `/board`, both through `answer()` (so `no-store`, `nosniff`, a CSP of
  `default-src 'self'`, no cookie) and after the host check; neither wakes the lab. `check.py`: `/cv/text` is in
  `KNOWN_PATHS`, six look-alikes in `OTHER_PATHS`.
- `services/web/live/index.html`: inside the CV section only, plus one CSS block scoped under `#cv`, one script block with
  `startCv()` (called from `show()`; it reads `/cv/text` once, sets every string as text) and one line in `show()`. AP-21's
  header and nav and everything outside the CV section are untouched.
- `infra/prod-server/README.md` and `services/web/README.md`: one paragraph and one clause naming the setting. `STATUS.md`
  is not changed: its lines 46-47 still name the private list as open (DoD item 10, compliance note 4).

### How the plan was kept, and where it was changed

- **The digit rule (condition 3).** A run of digits and separators (space, dot, dash, slash, brackets, en and em dash) is a phone
  number when it has 7 or more digits and is not a date: every group is a year (1900 to 2099) or one or two digits, never
  three small groups in a row. Accepted, each its own sub-test: `2021 - 2026`, `2021-2026`, `1998 - 2003, 2019 - 2026`,
  `03.2021 - 05.2026`, `03/2021`, `2026-12-15`, `Python 3.12`, and with an en dash. Refused: `123 45 67`, `(030) 123-4567`,
  `030.123.4567`, `0301234567`, `8 800 555 35 35`, the made-up `+` number and `12 34 56 78`. The plan's own example file
  passes `cv.py check`. A cost the maintainer should know: a version string such as `1.2.3.4.5.6.7` or an IPv4 address in a
  text is refused too; the checker names its place.
- **Link to the Lab.** The fixed line "This site is part of it ..." is in the markup (hidden until the CV is shown) with an
  ordinary `/lab` link, so it loads the Lab page; the plan said the nav's click rule would handle it, but that rule is for
  `nav a` and AP-21's header is not to be touched.
- **The checker's good line** also says counts (`good (3 sections, 2 entries)`), for the follow-up's record (counts only).
- **A fault is logged on every refused read** (one line each, fixed words and a place). Not de-duplicated; journald rate-limits.
- **Fault lines never format an exception** (condition 9): `read()` maps `ENOENT` and `ENOTDIR` to "missing", `ELOOP` to
  "not a file" and any other `OSError` to "unreadable". An unknown key is reported by the place of its object, never by its name.

## Evidence

### Private data, how it was checked

- Built and tested only with made-up content in temporary folders; the maintainer's private folder, its setting and every
  environment file were never read, listed or named. The only contact values are `ada` `.made` `@` `nowhere` `.zz` and
  a made-up number in the fiction range, put together at run time (condition 5; the domain is not delegated, `HARMLESS` does not match it,
  the number is in the fiction range). `CvTree` fails if any file under `services/` or this ticket's `runs/` holds them
  whole or in part; it was seen to fail (row 2/7 below), and the pass after it is the 199.
- `python3 tools/check_private.py files`: exit 0. `python3 tools/check_private.py commits main..HEAD`: exit 0 (no output
  but the warning above). **Not run:** condition 7's variant with the made-up values in the extra list. The shell hook of
  this session refuses any command that names that setting, so it was not worked around; the unit test
  `CvCommits.test_a_commit_of_a_value_on_the_list_is_refused_and_the_same_text_without_the_list_is_not` proves the mechanism,
  and the tester runs the command.
- No default path: the test greps `cv.py` and `serve.py` for `expanduser`, `Path.home`, `/home`, `getpwuid`; the one read of
  the setting is `os.environ.get(SETTING, "")`.
- Fault lines and the checker's output were captured (stdout and stderr) for every bad shape in the table (35 `cv.json`
  shapes, 12 `email.txt` shapes, the unreadable folder, the dangling link, the pipe) and hold no value, no folder path, no folder
  name and no exception text.
- Glyph table: written fresh for this project (a 5 by 7 shape for each of `a-z 0-9 . _ + - @`, as strings in
  `cv.py`); no font file or outside table was used (condition 11).
- **Text recognition can still read the address from the image.** The picture is for the casual visitor's eye and the
  maintainer's wish, not a protection; the page says nowhere that it protects anything (the words `protect`, `scraper`,
  `safe`, `hidden from`, `spam` and `bot` are tested for, row 11).

### Sizes and times on this server (condition 6)

- `/cv/text` answer on a 60 KB file (10 paragraphs of 1500 characters in the summary and 3 entries of 10): 23 ms; the PNG of
  a 50-character address: 9 ms (in-process, 50 runs each).
- A pipe in place of `cv.json`: 0.02 ms, answered with the placeholder. The test limit is 2 s, more than ten times the
  slower of the two (86 times), so it is not raised.
- The PNG of the made-up address is 856 bytes, 702 by 78 pixels (shown at 351 by 39).

### Broken versions seen to fail

`python3 runs/AP-33/seen_to_fail.py` ("unchanged copy: pass (OK)" first, then each broken version; last line "48 of 48
broken versions fail", exit 0). Each row: the broken version, the test that failed, the first assertion line (cut at 110
characters). The pass after each is the unchanged copy's 199. Row 12 (the `min-width` rule at 390 px) needs a browser and is the
tester's.

| Broken version | Test | Failure |
|---|---|---|
| 1a: the CV is read once and kept | `test_a_good_folder_is_read_whole_and_an_edit_shows_on_the_ne` | `AssertionError: 'Ada Example' != 'Ben Example'` |
| 1b: a default folder from the home directory | `test_no_path_is_written_in_the_code` | `AssertionError: 'expanduser' unexpectedly found in '"""The CV screen\'s data (AP-33): the CV as plain fields a` |
| 1c: a missing cv.json answers with an empty CV | `test_an_empty_folder_gives_the_neutral_answer` | `AssertionError: {'state': 'ready', 'cv': {}, 'email': False} != {'state': 'none', 'email': False}` |
| 1d-i: links are followed | `test_every_bad_cv_file_gives_the_neutral_answer_and_never_ha` | `AssertionError: {'state': 'ready', 'cv': {'name': 'Ada Example', 'he[746 chars]True} != {'state': 'none', 'ema` |
| 1d-ii: a pipe blocks the reader (O_NONBLOCK dropped) | `test_a_pipe_in_place_of_the_cv_file_is_refused_at_once` | `AssertionError: True is not false : no answer within 2 s` |
| 1d-ii: the same for email.txt | `test_a_missing_email_file_gives_no_address_and_a_pipe_never_` | `AssertionError: True is not false : no answer within 2 s` |
| 1d-iii: no size cap | `test_every_bad_cv_file_gives_the_neutral_answer_and_never_ha` | `AssertionError: {'state': 'ready', 'cv': {'name': 'Ada Example', 'he[746 chars]True} != {'state': 'none', 'ema` |
| 1d-iv: unknown keys ignored | `test_every_bad_cv_file_gives_the_neutral_answer_and_never_ha` | `AssertionError: {'state': 'ready', 'cv': {'name': 'Ada Example', 'he[746 chars]True} != {'state': 'none', 'ema` |
| 1d-v: no contact-form test | `test_every_bad_cv_file_gives_the_neutral_answer_and_never_ha` | `AssertionError: {'state': 'ready', 'cv': {'name': 'Ada Example', 'he[742 chars]True} != {'state': 'none', 'ema` |
| 1d-vi: the 7-digit rule removed | `test_dates_and_versions_get_through_and_phone_forms_do_not` | `AssertionError: 'ready' != 'none'` |
| 3: the plan's own digit rule (7 digits once separators are dropped) | `test_dates_and_versions_get_through_and_phone_forms_do_not` | `AssertionError: 'none' != 'ready'` |
| 3: '123 45 67' let through | `test_dates_and_versions_get_through_and_phone_forms_do_not` | `AssertionError: 'ready' != 'none'` |
| 3: '(030) 123-4567' let through | `test_dates_and_versions_get_through_and_phone_forms_do_not` | `AssertionError: 'ready' != 'none'` |
| 3: '030.123.4567' let through | `test_dates_and_versions_get_through_and_phone_forms_do_not` | `AssertionError: 'ready' != 'none'` |
| 3: '0301234567' let through | `test_dates_and_versions_get_through_and_phone_forms_do_not` | `AssertionError: 'ready' != 'none'` |
| 3: '8 800 555 35 35' let through | `test_dates_and_versions_get_through_and_phone_forms_do_not` | `AssertionError: 'ready' != 'none'` |
| 4: example addresses let through (HARMLESS applied) | `test_every_bad_cv_file_gives_the_neutral_answer_and_never_ha` | `AssertionError: {'state': 'ready', 'cv': {'name': 'Ada Example', 'he[727 chars]True} != {'state': 'none', 'ema` |
| 1e: a title set with innerHTML | `test_markup_in_the_file_is_text_and_makes_no_element` | `AssertionError: '<img src=x onerror=alert(1)>' not found in ['', '', '', '', '', '', '', '', '', '', '', '', '` |
| 1e: the same, seen by the page-wide sink check | `test_no_html_sink_anywhere_in_the_page` | `AssertionError: 'innerHTML' unexpectedly found in '<!DOCTYPE html> <html lang="en"> <meta charset="utf-8"> <me` |
| 1f: the sections sorted by title | `test_the_screen_is_in_the_order_of_the_design` | `AssertionError: Lists differ: [1, 4, 5, 9, 11, 7] != [1, 4, 5, 7, 9, 11]` |
| 1f: the line about the lab before the approach | `test_the_screen_is_in_the_order_of_the_design` | `AssertionError: Lists differ: [('p'[18 chars]ilds software with a team of AI agents'), ('cv-lab', '')] != [('p` |
| 1f: the placeholder replaced by a ready screen for any answer | `test_the_placeholder_stays_for_every_answer_but_a_good_one` | `AssertionError: Tuples differ: ('', 'Reading the CV...') != ('CV', 'The CV is being prepared.')` |
| 2/7: a fixture with the made-up address written whole under services/ | `test_no_file_of_the_services_or_of_this_tickets_records_hold` | `AssertionError: '<the made-up address>' unexpectedly found in 'write to <the made-up address> ' : leaked_fixture.t` |
| 3: a phone key accepted | `test_every_bad_cv_file_gives_the_neutral_answer_and_never_ha` | `AssertionError: {'state': 'ready', 'cv': {'name': 'Ada Example', 'he[746 chars]True} != {'state': 'none', 'ema` |
| 3: the script makes an img from a field | `test_the_only_picture_the_cv_makes_is_the_email_with_a_fixed` | `AssertionError: 2 != 1` |
| 4a: a cookie sent | `test_the_cv_and_the_picture_come_from_the_folder_with_the_pa` | `AssertionError: 'seen=1' is not None` |
| 4a: a cookie set by the script | `test_the_cv_sets_no_cookie_and_loads_nothing_from_another_si` | `AssertionError: 'document.cookie' unexpectedly found in '<!DOCTYPE html> <html lang="en"> <meta charset="utf-8` |
| 4b-i: the script reads a font from another site | `test_the_cv_sets_no_cookie_and_loads_nothing_from_another_si` | `AssertionError: 'http' unexpectedly found in ' "use strict"; // The CV screen (AP-33). Its one entry is startC` |
| 4b-ii: the picture sent without the security headers | `test_the_cv_and_the_picture_come_from_the_folder_with_the_pa` | `AttributeError: 'NoneType' object has no attribute 'startswith'` |
| 5a-i: a text chunk with the address | `test_the_picture_is_a_png_of_three_chunks_that_follows_the_a` | `AssertionError: Lists differ: [b'IHDR', b'tEXt', b'IDAT', b'IEND'] != [b'IHDR', b'IDAT', b'IEND']` |
| 5a-ii: a fixed picture whatever the address | `test_the_picture_is_a_png_of_three_chunks_that_follows_the_a` | `AssertionError: b"\x89PNG\r \x1a \x00\x00\x00\rIHDR\x00\x00\x02\xbe\x00\x00\x00N\x08\x02\x00\x00\x00I\xe8\x82\` |
| 5b: the script makes the img whatever the answer says | `test_the_picture_is_made_only_when_the_server_says_there_is_` | `AssertionError: 'img' unexpectedly found in ['p', 'h3', 'div', 'p', 'ul', 'li', 'li', 'p', 'p', 'h3', 'div', '` |
| 6-i: /cv/text carries the address | `test_the_page_as_served_holds_no_email_and_no_phone_and_a_pa` | `AssertionError: Lists differ: [(1, 'an email address')] != []` |
| 6-ii / 8: the alt text is the address | `test_the_only_picture_the_cv_makes_is_the_email_with_a_fixed` | `AssertionError: Lists differ: ['"<the made-up address>"'] != ['"email address, shown as an image"']` |
| 6-ii: the alt text is the address, seen in the page as served | `test_the_page_as_served_holds_no_email_and_no_phone_and_a_pa` | `AssertionError: Lists differ: [(331, 'an email address')] != []` |
| 7: the scan lets the made-up domain through | `test_a_commit_of_the_made_up_email_is_refused` | `AssertionError: 0 != 1` |
| 7: the scan finds no phone | `test_a_commit_of_the_made_up_phone_is_refused` | `AssertionError: 0 != 1` |
| 7: the scan ignores the extra list | `test_a_commit_of_a_value_on_the_list_is_refused_and_the_same` | `AssertionError: 0 != 1` |
| 9-i: a fault line that holds the rejected value | `test_the_fault_lines_and_the_checker_print_no_value_and_no_p` | `AssertionError: '<the made-up address>' unexpectedly found in 'cv: cv.json: email form at sections[1].points[0]:` |
| 9-ii: a fault line that names the folder | `test_the_fault_lines_and_the_checker_print_no_value_and_no_p` | `AssertionError: '/tmp/tmpydslu69g/scratch-files' unexpectedly found in 'cv: cv.json: missing in /tmp/tmpydslu6` |
| 9 / condition 9: an exception's text in a fault line | `test_an_unreadable_folder_prints_no_path_and_no_error_text` | `AssertionError: "cv: cv.json: unreadable ([Errno 13] Perm[54 chars]') " != 'cv: cv.json: unreadable '` |
| 9: the server prints the folder | `test_the_server_prints_no_value_and_no_path_for_good_and_bad` | `AssertionError: '/tmp/tmpi3vsks9w/scratch-files' unexpectedly found in 'cv: cv.json: not utf-8 in /tmp/tmpi3vs` |
| 11: 'to protect it' in the alt text | `test_the_page_says_nowhere_that_the_picture_protects_the_add` | `AssertionError: Regex matched: 'protect' matches '(?i)\\bprotect\\b' in '<!DOCTYPE html> <html lang="en"> <met` |
| 11: 'safe' beside the contact heading | `test_the_page_says_nowhere_that_the_picture_protects_the_add` | `AssertionError: Regex matched: 'safe' matches '(?i)\\bsafe\\b' in '<!DOCTYPE html> <html lang="en"> <meta char` |
| css: a CV rule outside #cv | `test_the_cvs_css_is_scoped_under_cv` | `AssertionError: False is not true : .cv-meta ` |
| cross: reading the CV wakes the lab | `test_other_spellings_stay_404_unknown_hosts_get_403_and_read` | `AssertionError: True is not false` |
| cross: /cv/ paths answered before the host check | `test_other_spellings_stay_404_unknown_hosts_get_403_and_read` | `AssertionError: 200 != 403 : /cv/text` |
| cross: the deploy's check does not ask for /cv/text | `test_the_outside_check_asks_for_the_cv_text_and_the_look_ali` | `AssertionError: '/cv/text' not found in ('/', '/level', '/story', '/lab', '/cv', '/board')` |

## What the screenshots must show (heavy slot, the tester; conditions 8 and 12)

A page server of its own on its own port (never 8018), started with `AGENT_PERCENT_CV` naming a scratch folder outside every
clone that holds the made-up file of `GOOD_CV` in `services/runner/test_show.py` (plus a point of 120 characters with no
space, and an address of about 25 characters) and the made-up `email.txt`. Headless Chrome, scale 3 on the phone.

1. `cv-1366.png`, `/cv` at 1366 px: the name as the one `h2` ("Ada Example") and the headline under it; "How I work" with
   its paragraph and its two points, then the line "This site is part of it: the Agentic Lab shows the agents building it,
   ticket by ticket." with a working link; the two summary paragraphs; "Experience" with its entry (bold "Lead engineer", a quiet
   line "Example Works · 2021 - 2026", paragraph, two points), "Skills", "Education"; then "Contact" with the GitHub and
   LinkedIn links and the address as a picture that reads whole, with no `mailto:` link and no text of the address anywhere
   (select-all shows none).
2. `cv-390.png`, `/cv` at 390 px: the same, in one column; `document.documentElement.scrollWidth <= innerWidth`; the picture's
   width no larger than the column (it shrinks, `max-width: 100%`) and still legible for the 25-character address; the
   120-character word wraps; every heading visible. A 64-character address shrinks to about a third on a phone: say if it
   is unreadable there (it is the format's limit).
3. Three more captures at 390 px, to see each state: the setting unset (heading "CV", "The CV is being prepared.", the two
   links, no picture, no "Contact" heading); the folder without `email.txt` (the CV and "Email address not available just
   now", no broken-image icon); a `cv.json` with one bad field (the same placeholder).
4. The broken version `#cv article { min-width: 600px }` must make the 390 px check fail (`scrollWidth > innerWidth`), then
   pass when removed.
5. Reading the CV with a stopped lab does not start it (`results/watched` not created), and `/cv/text`, `/cv/email.png` set no
   cookie (`curl -i`).
The tester also re-runs `python3 tools/check_private.py commits main..HEAD` with the made-up values in the extra list
(condition 7) and checks that no screenshot or record holds a contact value (condition 12).

## Decisions and open points

- Nothing here loosens a guard. The three existing `Screens` tests that named the old placeholder were rewritten for the new
  markup (the placeholder says "The CV is being prepared.", the script blocks are three, the CV's links are the two public
  ones and `/lab`); each still checks what it checked.
- Noted for review: `cv.py check` says "1 entries" for one (a wording nit). The page script reads `/cv/text` once per page load; a CV edited later shows on reload.
- The heavy screenshots, the follow-up ticket AP-54 (the real content, run on the server) and the setting on the live server
  are not part of this record.

## Workflow observations

- The plan's table made every check obvious; the broken-version script is the longest part and found two flaws in the tests
  before it ran clean: a fixture folder called `cv` made a "no folder name in the output" check fire on the word "cv", and
  the tree check caught the script's own copy of the local part of the made-up address. The build record's rule "join values from parts" needs one more line:
  the local part is a value too.

## Round 2 (coordinator)

Review `06-review.md` found `CvTree` red: this record quoted the local part of the made-up address, and the review
record did the same when it reported it. The kind of fault: a record quoting a test value, which the tree check reads in
every file of `runs/AP-33/`. Fixed in both records by naming the value instead of quoting it; the other members of the
kind (compliance `05`, the plan, the decision, `seen_to_fail.py`) were searched and hold none. Every later checker is
told not to quote a made-up value. The review's second finding, the screenshots of item 12, is the tester's in the
heavy slot.
