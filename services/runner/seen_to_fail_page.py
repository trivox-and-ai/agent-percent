"""Seen to fail (RULES.md section 3) for the static checks of AP-21: each mutation puts one broken version into a copy of
the tree in a temporary folder, after asserting that the text it replaces occurs exactly once, and the test named with
it must fail. One mutation per row of condition 5 and per case of condition 8 of runs/AP-21/06-plan-decision.md, and
one for the statement's place. The same tests run first on the unchanged copy and must pass there.

Run: python3 services/runner/seen_to_fail_page.py [name ...]   (about a minute; it changes nothing in the checkout).
Exit 1 when a mutation is not caught or the unchanged copy fails."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PAGE = "services/web/live/index.html"
T = "FirstScreen."
THIRD = """      <li><b>A test of new formats.</b> Would speedrun communities watch an AI that learns and improves itself in public?
        This page is that experiment.</li>
"""
LEAD = "An AI agent invents a speedrun. It has an idea"
SHOW = "function show(path) {\n"

# (name, [(file, old text, new text) or (file, None, content of a new file)], test)
MUTATIONS = [
    ("5a: the third item deleted", [(PAGE, THIRD, "")], T + "test_the_statement_has_three_items"),
    ("5b: 'A CV you can watch'", [(PAGE, "<b>An extended CV.</b>", "<b>A CV you can watch.</b>")],
     T + "test_the_first_item_is_the_extended_cv"),
    ("5c: the word 'replays' dropped", [(PAGE, "and the replays of its best", "and the of its best")],
     T + "test_the_second_item_is_media_and_its_replays"),
    ("5d: 'speedrun fans'", [(PAGE, "Would speedrun communities watch", "Would speedrun fans watch")],
     T + "test_the_third_item_is_new_formats_for_speedrun_communities"),
    ("5e: a link to /lab in the statement", [(PAGE, "were\n        built that way.</li>",
                                              'were\n        built that way. See <a href="/lab">the Lab</a>.</li>')],
     T + "test_the_statement_has_no_link_and_no_picture"),
    ("5f: 'an agentic kitchen' in item 1", [(PAGE, "</b> Its author builds", "</b> An agentic kitchen: its author builds")],
     T + "test_the_statement_uses_no_project_jargon"),
    ("5g: the plan's old lead", [(PAGE, LEAD, "An AI agent is inventing a speedrun, live. It has an idea")],
     T + "test_neither_the_statement_nor_the_lead_claims_what_is_not_always_true"),
    ("5h: a 30-word item", [(PAGE, "This page is that experiment.</li>",
                             "This page is that experiment, and it goes on every single day.</li>")],
     T + "test_each_item_has_at_most_25_words"),
    ("3: the statement for every screen", [(PAGE, '<div id="statement" data-only="live">', '<div id="statement">')],
     T + "test_the_statement_is_one_div_for_the_live_screen_in_the_header_after_the_nav_and_the_lead"),
    ("3: the statement above the nav", [(PAGE, '  <nav aria-label="Screens">', '  <div id="statement" data-only="live"></div>\n'
                                         '  <nav aria-label="Screens">'), (PAGE, '  <div id="statement" data-only="live">\n',
                                                                          '  <div data-only="live">\n')],
     T + "test_the_statement_is_one_div_for_the_live_screen_in_the_header_after_the_nav_and_the_lead"),
    ("8: a cookie", [(PAGE, SHOW, SHOW + '  document.cookie = "seen=1";\n')], T + "test_the_page_keeps_no_cookie_and_no_storage"),
    ("8: local storage", [(PAGE, SHOW, SHOW + '  localStorage.setItem("seen", "1");\n')],
     T + "test_the_page_keeps_no_cookie_and_no_storage"),
    ("8: a script from a file", [(PAGE, "</header>\n", '</header>\n<script src="/extra.js"></script>\n')],
     T + "test_the_page_loads_no_script_or_style_from_a_file"),
    ("8: a style sheet from a file", [(PAGE, "<title>Agent% live</title>\n",
                                       '<title>Agent% live</title>\n<link rel="stylesheet" href="/extra.css">\n')],
     T + "test_the_page_loads_no_script_or_style_from_a_file"),
    ("8: a second picture", [(PAGE, "<h1>Agent<span>%</span></h1>", '<h1>Agent<span>%</span></h1><img alt="" id="logo">')],
     T + "test_the_only_picture_on_the_page_is_the_game"),
    ("8: an image file under services", [("services/web/live/extra.png", None, "not really a picture\n")],
     T + "test_no_image_file_under_services"),
]


def copy_tree(into):
    ignore = shutil.ignore_patterns(".git", "results*", "__pycache__", "node_modules")
    shutil.copytree(REPO, into, ignore=ignore, symlinks=True)


def run(root, tests):
    done = subprocess.run([sys.executable, str(root / "services/runner/test_show.py"), *tests], capture_output=True,
                          text=True, timeout=300, cwd=root)
    return done.returncode, done.stderr


def failing_line(output):
    lines = [line for line in output.splitlines() if line.startswith(("AssertionError", "IndexError", "TypeError"))]
    return lines[0] if lines else output.strip().splitlines()[-1]


def main(names):
    chosen = [m for m in MUTATIONS if not names or m[0] in names]
    caught = 0
    with tempfile.TemporaryDirectory() as scratch:
        base = Path(scratch) / "base"
        copy_tree(base)
        code, output = run(base, sorted({m[2] for m in chosen}))
        base_ok = code == 0
        print(f"unchanged copy: {'pass' if base_ok else 'FAIL'} ({output.strip().splitlines()[-1]})")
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
            print(f"{'fails' if code else 'PASSES'}  {name}  [{test}]  {failing_line(output) if code else ''}")
    print(f"{caught} of {len(chosen)} broken versions fail")
    return 0 if caught == len(chosen) and base_ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
