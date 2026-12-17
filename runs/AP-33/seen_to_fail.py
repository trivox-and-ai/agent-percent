"""Seen to fail (RULES.md section 3) for the checks of AP-33, the CV screen: each broken version puts one fault into a copy
of the tree in a temporary folder, after asserting that the text it replaces occurs exactly once in its file, and the
test named with it must fail. The same tests run first on the unchanged copy and must pass there. One broken version per
row of the plan's table (runs/AP-33/01-plan.md), the five phone refusals of condition 3, the example address of
condition 4, the glyph-free fault lines of condition 9 and the hang of condition 6 of runs/AP-33/03-plan-decision.md.

No contact value is written whole in this file: the made-up address is put together when the script runs.

Run: python3 runs/AP-33/seen_to_fail.py [name ...]   (a few minutes; it changes nothing in the checkout).
Exit 1 when a broken version is not caught or the unchanged copy fails. Row 12 (a `min-width` rule at 390 px) needs a
browser and is run by the tester in the heavy slot, not here."""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CV, SERVE, PAGE, CHECK = ("services/web/live/" + name for name in ("cv.py", "serve.py", "index.html", "check.py"))
SCAN = "tools/check_private.py"
EMAIL = "ada" + ".made" + "@" + "nowhere" + ".zz"
R = "CvReader."
P = "CvPath."
S = "Screens."
N = "CvPage."
C = "CvCommits."
NOT_A_REFUSAL = r"    if scan.PHONE.search(value):" + "\n" + r"        return True" + "\n"


def accepts(case):
    """The phone rule with one hole: exactly this refused text is let through."""
    return (CV, NOT_A_REFUSAL, f'    if value == "{case}":\n        return False\n' + NOT_A_REFUSAL)


# (name, [(file, old text, new text) or (file, None, content of a new file)], test)
MUTATIONS = [
    ("1a: the CV is read once and kept", [(CV, 'def content(where):\n    """(the CV, None) or (None, a fault line)."""\n',
      '_KEPT = []\n\n\ndef content(where):\n    if not _KEPT:\n        _KEPT.append(content_once(where))\n    return _KEPT[0]\n\n\n'
      'def content_once(where):\n    """(the CV, None) or (None, a fault line)."""\n')],
     R + "test_a_good_folder_is_read_whole_and_an_edit_shows_on_the_next_request"),
    ("1b: a default folder from the home directory", [(CV, r'os.path.isabs(text) else None', 'os.path.isabs(text) else os.path.expanduser("~/cv")')],
     R + "test_no_path_is_written_in_the_code"),
    ("1c: a missing cv.json answers with an empty CV", [(CV, '    if fault:\n        return None, f"cv.json: {fault}"\n    try:\n        raw',
                                                         '    if fault:\n        return {}, None\n    try:\n        raw')],
     R + "test_an_empty_folder_gives_the_neutral_answer"),
    ("1d-i: links are followed", [(CV, "os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW", "os.O_RDONLY | os.O_NONBLOCK")],
     R + "test_every_bad_cv_file_gives_the_neutral_answer_and_never_hangs"),
    ("1d-ii: a pipe blocks the reader (O_NONBLOCK dropped)", [(CV, "os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW", "os.O_RDONLY | os.O_NOFOLLOW")],
     R + "test_a_pipe_in_place_of_the_cv_file_is_refused_at_once"),
    ("1d-ii: the same for email.txt", [(CV, "os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW", "os.O_RDONLY | os.O_NOFOLLOW")],
     R + "test_a_missing_email_file_gives_no_address_and_a_pipe_never_hangs"),
    ("1d-iii: no size cap", [(CV, '        return (None, "too large") if len(data) > cap else (data, None)\n', "        return data, None\n")],
     R + "test_every_bad_cv_file_gives_the_neutral_answer_and_never_hangs"),
    ("1d-iv: unknown keys ignored", [(CV, '    if any(key not in allowed for key in obj):\n        raise Bad(f"unknown field in {place}")\n', "")],
     R + "test_every_bad_cv_file_gives_the_neutral_answer_and_never_hangs"),
    ("1d-v: no contact-form test", [(CV, '    if scan.ADDRESS.search(value) or re.search(r"mailto:|tel:", value, re.I):\n'
                                         '        raise Bad(f"email form at {place}")\n    if phone_form(value):\n'
                                         '        raise Bad(f"phone form at {place}")\n', "")],
     R + "test_every_bad_cv_file_gives_the_neutral_answer_and_never_hangs"),
    ("1d-vi: the 7-digit rule removed", [(CV, "        if sum(map(len, groups)) < 7:\n            continue\n", "        continue\n")],
     R + "test_dates_and_versions_get_through_and_phone_forms_do_not"),
    ("3: the plan's own digit rule (7 digits once separators are dropped)",
     [(CV, NOT_A_REFUSAL, NOT_A_REFUSAL + '    if len(re.findall(r"\\d", value)) >= 7:\n        return True\n')],
     R + "test_dates_and_versions_get_through_and_phone_forms_do_not"),
    ("3: '123 45 67' let through", [accepts("123 45 67")], R + "test_dates_and_versions_get_through_and_phone_forms_do_not"),
    ("3: '(030) 123-4567' let through", [accepts("(030) 123-4567")], R + "test_dates_and_versions_get_through_and_phone_forms_do_not"),
    ("3: '030.123.4567' let through", [accepts("030.123.4567")], R + "test_dates_and_versions_get_through_and_phone_forms_do_not"),
    ("3: '0301234567' let through", [accepts("0301234567")], R + "test_dates_and_versions_get_through_and_phone_forms_do_not"),
    ("3: '8 800 555 35 35' let through", [accepts("8 800 555 35 35")], R + "test_dates_and_versions_get_through_and_phone_forms_do_not"),
    ("4: example addresses let through (HARMLESS applied)",
     [(CV, '    if scan.ADDRESS.search(value) or re.search(r"mailto:|tel:", value, re.I):\n',
       '    if any(not scan.HARMLESS.fullmatch(found[0]) for found in scan.ADDRESS.finditer(value)) or re.search(r"mailto:|tel:", value, re.I):\n')],
     R + "test_every_bad_cv_file_gives_the_neutral_answer_and_never_hangs"),
    ("1e: a title set with innerHTML", [(PAGE, "  if (text !== undefined) part.textContent = text;\n", "  if (text !== undefined) part.innerHTML = text;\n")],
     N + "test_markup_in_the_file_is_text_and_makes_no_element"),
    ("1e: the same, seen by the page-wide sink check", [(PAGE, "  if (text !== undefined) part.textContent = text;\n", "  if (text !== undefined) part.innerHTML = text;\n")],
     S + "test_no_html_sink_anywhere_in_the_page"),
    ("1f: the sections sorted by title", [(PAGE, "  cvList(found.sections).forEach(item => {\n",
                                          "  cvList(found.sections).slice().sort((a, b) => cvText(a.title).localeCompare(cvText(b.title))).forEach(item => {\n")],
     N + "test_the_screen_is_in_the_order_of_the_design"),
    ("1f: the line about the lab before the approach", [(PAGE, '  const body = [cvMake("p", cvText(found.headline), "cv-line")];\n',
                                                        '  const body = [cvMake("p", cvText(found.headline), "cv-line"), cvId("cv-lab")];\n')],
     N + "test_the_screen_is_in_the_order_of_the_design"),
    ("1f: the placeholder replaced by a ready screen for any answer",
     [(PAGE, '  const found = answer && answer.state === "ready" && answer.cv && typeof answer.cv === "object" ? answer.cv : null;\n',
       '  const found = answer && answer.cv && typeof answer.cv === "object" ? answer.cv : answer ? {} : null;\n')],
     N + "test_the_placeholder_stays_for_every_answer_but_a_good_one"),
    ("2/7: a fixture with the made-up address written whole under services/", [("services/runner/leaked_fixture.txt", None, "write to " + EMAIL + "\n")],
     "CvTree.test_no_file_of_the_services_or_of_this_tickets_records_holds_a_made_up_contact_value"),
    ("3: a phone key accepted", [(CV, '("format", "name", "headline", "approach", "summary", "sections"),',
                                  '("format", "name", "headline", "approach", "summary", "sections", "phone"),')],
     R + "test_every_bad_cv_file_gives_the_neutral_answer_and_never_hangs"),
    ("3: the script makes an img from a field", [(PAGE, "  cvLines(article, item);\n  return article;\n",
                                                  '  cvLines(article, item);\n  if (item.picture) { const shot = cvMake("img"); shot.src = item.picture; article.append(shot); }\n  return article;\n')],
     S + "test_the_only_picture_the_cv_makes_is_the_email_with_a_fixed_alt_text_and_the_markup_has_none"),
    ("4a: a cookie sent", [(SERVE, '        self.send_header("Cache-Control", "no-store")\n        self.send_header("X-Content-Type-Options", "nosniff")',
                           '        self.send_header("Cache-Control", "no-store")\n        self.send_header("Set-Cookie", "seen=1")\n        self.send_header("X-Content-Type-Options", "nosniff")')],
     P + "test_the_cv_and_the_picture_come_from_the_folder_with_the_page_servers_headers"),
    ("4a: a cookie set by the script", [(PAGE, "  cv.started = true;\n", '  cv.started = true;\n  document.cookie = "seen=1";\n')],
     S + "test_the_cv_sets_no_cookie_and_loads_nothing_from_another_site"),
    ("4b-i: the script reads a font from another site", [(PAGE, '  cvId("cv-wait").textContent = "Reading the CV...";\n',
                                                          '  cvId("cv-wait").textContent = "Reading the CV...";\n  fetch("https://fonts.example.org/x.css");\n')],
     S + "test_the_cv_sets_no_cookie_and_loads_nothing_from_another_site"),
    ("4b-ii: the picture sent without the security headers",
     [(SERVE, '                self.answer(picture, "image/png")\n',
       '                self.send_response(200)\n                self.send_header("Content-Type", "image/png")\n'
       '                self.send_header("Content-Length", str(len(picture)))\n                self.end_headers()\n                self.wfile.write(picture)\n')],
     P + "test_the_cv_and_the_picture_come_from_the_folder_with_the_page_servers_headers"),
    ("5a-i: a text chunk with the address", [(CV, '            + chunk(b"IDAT", zlib.compress(raw, 9))',
                                              '            + chunk(b"tEXt", b"a\\0" + address.encode()) + chunk(b"IDAT", zlib.compress(raw, 9))')],
     R + "test_the_picture_is_a_png_of_three_chunks_that_follows_the_address_and_holds_no_text"),
    ("5a-ii: a fixed picture whatever the address", [(CV, "    for place, char in enumerate(address):\n        start, *shape", '    for place, char in enumerate("abc.zz"):\n        start, *shape')],
     R + "test_the_picture_is_a_png_of_three_chunks_that_follows_the_address_and_holds_no_text"),
    ("5b: the script makes the img whatever the answer says", [(PAGE, "  cvEmail(answer.email === true);\n", "  cvEmail(true);\n")],
     N + "test_the_picture_is_made_only_when_the_server_says_there_is_an_address_and_its_alt_names_what_it_shows"),
    ("6-i: /cv/text carries the address", [(CV, '    return {"state": "ready", "cv": cv, "email": address is not None}',
                                           '    return {"state": "ready", "cv": cv, "email": address is not None, "address": address}')],
     P + "test_the_page_as_served_holds_no_email_and_no_phone_and_a_page_that_has_one_is_refused"),
    ("6-ii / 8: the alt text is the address", [(PAGE, '  picture.alt = "email address, shown as an image";\n', f'  picture.alt = "{EMAIL}";\n')],
     S + "test_the_only_picture_the_cv_makes_is_the_email_with_a_fixed_alt_text_and_the_markup_has_none"),
    ("6-ii: the alt text is the address, seen in the page as served", [(PAGE, '  picture.alt = "email address, shown as an image";\n', f'  picture.alt = "{EMAIL}";\n')],
     P + "test_the_page_as_served_holds_no_email_and_no_phone_and_a_page_that_has_one_is_refused"),
    ("7: the scan lets the made-up domain through", [(SCAN, r"|invalid|test)|git@github\.com)", r"|invalid|test|zz)|git@github\.com)")],
     C + "test_a_commit_of_the_made_up_email_is_refused"),
    ("7: the scan finds no phone", [(SCAN, r"\d(?:[ ().-]{0,2}\d){8,14}(?!\w)", r"\d(?:[ ().-]{0,2}\d){18,20}(?!\w)")],
     C + "test_a_commit_of_the_made_up_phone_is_refused"),
    ("7: the scan ignores the extra list", [(SCAN, "for path in filter(None, (LIST, os.environ.get(MORE) and Path(os.environ[MORE]))):",
                                            "for path in filter(None, (LIST,)):")],
     C + "test_a_commit_of_a_value_on_the_list_is_refused_and_the_same_text_without_the_list_is_not"),
    ("9-i: a fault line that holds the rejected value", [(CV, 'raise Bad(f"email form at {place}")', 'raise Bad(f"email form at {place}: {value}")')],
     R + "test_the_fault_lines_and_the_checker_print_no_value_and_no_path"),
    ("9-ii: a fault line that names the folder", [(CV, '        say(f"cv: {fault}")\n        return dict(NONE)\n', '        say(f"cv: {fault} in {where}")\n        return dict(NONE)\n')],
     R + "test_the_fault_lines_and_the_checker_print_no_value_and_no_path"),
    ("9 / condition 9: an exception's text in a fault line", [(CV, '        return None, "not a file" if error.errno == errno.ELOOP else "unreadable"',
                                                               '        return None, "not a file" if error.errno == errno.ELOOP else f"unreadable ({error})"')],
     R + "test_an_unreadable_folder_prints_no_path_and_no_error_text"),
    ("9: the server prints the folder", [(CV, '        say(f"cv: {fault}")\n        return dict(NONE)\n', '        say(f"cv: {fault} in {where}")\n        return dict(NONE)\n')],
     P + "test_the_server_prints_no_value_and_no_path_for_good_and_bad_folders"),
    ("11: 'to protect it' in the alt text", [(PAGE, '  picture.alt = "email address, shown as an image";\n', '  picture.alt = "email address, shown as an image to protect it";\n')],
     S + "test_the_page_says_nowhere_that_the_picture_protects_the_address"),
    ("11: 'safe' beside the contact heading", [(PAGE, '<h3 id="cv-contact" hidden>Contact</h3>', '<h3 id="cv-contact" hidden>Contact (the email is an image, to keep it safe)</h3>')],
     S + "test_the_page_says_nowhere_that_the_picture_protects_the_address"),
    ("css: a CV rule outside #cv", [(PAGE, "  #cv .cv-meta { font-size: 14px; margin-bottom: 4px; }\n", "  .cv-meta { font-size: 14px; margin-bottom: 4px; }\n")],
     S + "test_the_cvs_css_is_scoped_under_cv"),
    ("cross: reading the CV wakes the lab", [(SERVE, '            self.answer(json.dumps(cv_page.answer()).encode(), "application/json")',
                                              '            self.presence.story()\n            self.answer(json.dumps(cv_page.answer()).encode(), "application/json")')],
     P + "test_other_spellings_stay_404_unknown_hosts_get_403_and_reading_never_wakes_the_lab"),
    ("cross: /cv/ paths answered before the host check", [(SERVE, '.rsplit(":", 1)[0] not in HOSTS:', '.rsplit(":", 1)[0] not in HOSTS and not self.path.startswith("/cv/"):')],
     P + "test_other_spellings_stay_404_unknown_hosts_get_403_and_reading_never_wakes_the_lab"),
    ("cross: the deploy's check does not ask for /cv/text", [(CHECK, '"/cv", "/board", "/cv/text")', '"/cv", "/board")')],
     P + "test_the_outside_check_asks_for_the_cv_text_and_the_look_alikes"),
]


def copy_tree(into):
    shutil.copytree(REPO, into, ignore=shutil.ignore_patterns(".git", "results*", "__pycache__", "node_modules", "tmp-cv-*"),
                    symlinks=True)


def run(root, tests):
    done = subprocess.run([sys.executable, str(root / "services/runner/test_show.py"), *tests], capture_output=True, text=True,
                          timeout=300, cwd=root)
    return done.returncode, done.stderr


def failing_line(output):
    lines = [line for line in output.splitlines() if re.match(r"\w*(Error|Exception)\b|no answer within", line)]
    return (lines[0] if lines else output.strip().splitlines()[-1])[:200]


def main(names):
    chosen = [m for m in MUTATIONS if not names or m[0] in names]
    caught = 0
    with tempfile.TemporaryDirectory() as scratch:
        base = Path(scratch) / "base"
        copy_tree(base)
        code, output = run(base, sorted({m[2] for m in chosen}))
        base_ok = code == 0
        print(f"unchanged copy: {'pass' if base_ok else 'FAIL'} ({output.strip().splitlines()[-1]})", flush=True)
        for name, edits, test in chosen:
            root = Path(scratch) / "mutant"
            if root.exists():
                shutil.rmtree(root)
            copy_tree(root)
            for path, old, new in edits:
                target = root / path
                if old is None:
                    assert not target.exists(), path
                    target.write_text(new)
                    continue
                text = target.read_text()
                assert text.count(old) == 1, f"{name}: {old!r} occurs {text.count(old)} times in {path}"
                target.write_text(text.replace(old, new))
            code, output = run(root, [test])
            caught += code != 0
            print(f"{'fails' if code else 'PASSES'}  {name}  [{test}]  {failing_line(output) if code else ''}", flush=True)
    print(f"{caught} of {len(chosen)} broken versions fail")
    return 0 if caught == len(chosen) and base_ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
