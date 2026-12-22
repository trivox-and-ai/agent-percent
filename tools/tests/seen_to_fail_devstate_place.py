"""Seen to fail (RULES.md section 3) for AP-82: the development state's file moves from the show's results folder into
the exporter's markers folder, and the page reads it there.

Each mutation puts one broken version into a copy of the tracked files in a temporary folder, after asserting that
each text it replaces occurs exactly once, and the tests named with it must fail. One mutation per case of
runs/AP-82/02-plan.md (versions 1 to 10) and runs/AP-82/04-plan-decision.md (version 11), never one for a group, plus
one for each further new check of the build. The base rows put one of the five documents back as it is on the ref
`base` (`git show base:<path>`, never `main`), and the documents test must fail on each. The tests run with
`python3 -B` and PYTHONDONTWRITEBYTECODE=1, so no stale byte code can let a broken version pass. The unchanged copy must
pass every test named first. The tests set their own markers folder; nothing outside the temporary copies is written.

Run: python3 -B tools/tests/seen_to_fail_devstate_place.py [name ...]   (a few minutes; it changes nothing here).
It prints fixed words, the mutation's name and the test's last line only. Exit 1 when a mutation is not caught, 2 when
the unchanged copy fails.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DS, SV, README = "tools/devstate.py", "services/web/live/serve.py", "tools/README.md"
PAGE_UNIT = "infra/prod-server/agent-percent-page.service"
SECONDS = 300
BASE = "base"
WHOLE = None  # in a replacement: the whole file, taken from the ref `base`
D = "test_devstate."
P1, RM, I3, LI = D + "Item1Place.", D + "RouteMarkers.", D + "Item3SameFile.", D + "Limits."
DOCS = D + "FiveDocuments.test_the_five_documents_name_the_markers_folder"

PAGE_RULE = '''    given = os.environ.get("AGENT_PERCENT_DEV_STATE")
    if given:
        return Path(given)
    home = os.environ.get("HOME")
    state = os.environ.get("XDG_STATE_HOME") or (home and str(Path(home) / ".local" / "state"))
    return Path(state) / "agent-percent-dev" if state else None
'''

# (name, [(file, old text, new text), ...], tests)
MUTATIONS = [
    ("1: export hands the results folder to publish",
     [(DS, 'return publish(state(results=results, check=check, **given), folder, check, given.get("now"))',
       'return publish(state(results=results, check=check, **given), results, check, given.get("now"))')],
     P1 + "test_an_export_leaves_the_results_as_they_were " + P1 + "test_a_leftover_in_the_results_from_the_old_layout"
     "_is_left_alone " + P1 + "test_no_story_still_writes_and_says_the_agent_is_not_known " + P1 +
     "test_a_markers_folder_with_spaces_and_other_letters"),
    ("2: the story is read from the markers folder",
     [(DS, "    op_state, op_line = operational(results)\n", "    op_state, op_line = operational(marks)\n")],
     P1 + "test_the_story_is_read_with_the_folder_from_the_setting"),
    ("3: the page reads the file from the results folder",
     [(SV, 'dev_state(folder / "dev-state.json") if folder', 'dev_state(self.results / "dev-state.json") if folder')],
     RM + "test_the_route_reads_the_markers_folder_not_the_results"),
    ("4: the page follows a link",
     [(SV, "os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK", "os.O_RDONLY | os.O_NONBLOCK")],
     RM + "test_every_odd_file_in_the_markers_folder_gives_nothing"),
    ("5: the page's folder is named agent-percent-devstate",
     [(SV, PAGE_RULE, PAGE_RULE.replace('/ "agent-percent-dev"', '/ "agent-percent-devstate"'))],
     I3 + "test_the_page_and_the_exporter_name_the_same_file"),
    ("6: the page ignores AGENT_PERCENT_DEV_STATE",
     [(SV, PAGE_RULE, PAGE_RULE.split("\n", 3)[3])], I3 + "test_the_page_and_the_exporter_name_the_same_file"),
    ("7: the page ignores XDG_STATE_HOME",
     [(SV, PAGE_RULE, PAGE_RULE.replace('os.environ.get("XDG_STATE_HOME") or ', ""))],
     I3 + "test_the_page_and_the_exporter_name_the_same_file"),
    ("8: the sweep removes every name in the markers folder",
     [(DS, "for leftover in sorted(folder.glob(TEMPORARY + \"*\"))", "for leftover in sorted(folder.glob(\"*\"))")],
     LI + "test_the_sweep_removes_only_the_exporters_temporaries"),
    ("9: the exporter's own file is read as a marker",
     [(DS, 'if entry.name.endswith(".json") and not own_file(entry.name))', 'if entry.name.endswith(".json"))')],
     P1 + "test_the_exporters_own_file_is_not_a_marker"),
    ("10: tools/README.md names the results folder again",
     [(README, "`export` writes `dev-state.json` into its markers folder (the",
       "`export` writes `services/runner/results/dev-state.json` (the")], DOCS),
    ("11: begin still exports at once",
     [(DS, "                return 2\n            return 0\n        elif command == \"end\"",
       "                return 2\n        elif command == \"end\"")], D + "Commands.test_begin_and_end_only_mark"),
    ("build: the page takes a set but empty AGENT_PERCENT_DEV_STATE as a folder",
     [(SV, PAGE_RULE, PAGE_RULE.replace("    if given:\n", "    if given is not None:\n"))],
     I3 + "test_the_page_and_the_exporter_name_the_same_file"),
    ("build: the page falls back to a folder of its own when HOME is not set",
     [(SV, '    home = os.environ.get("HOME")\n', '    home = os.environ.get("HOME") or "/"\n')],
     I3 + "test_without_home_or_a_setting_the_page_names_no_file"),
    ("build: the page waits on a pipe",
     [(SV, "os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK", "os.O_RDONLY | os.O_NOFOLLOW")],
     RM + "test_every_odd_file_in_the_markers_folder_gives_nothing"),
    ("build: the markers folder is made readable by others",
     [(DS, '    folder.mkdir(parents=True, exist_ok=True, mode=0o700)\n    with open(folder / "export.lock", "w")',
       '    folder.mkdir(parents=True, exist_ok=True, mode=0o755)\n    with open(folder / "export.lock", "w")')],
     P1 + "test_a_missing_markers_folder_is_made_for_this_user_only"),
    ("build: a failing export prints the exception's text",
     [(DS, 'print(f"the export failed ({type(error).__name__})", file=sys.stderr)',
       'print(f"the export failed ({error})", file=sys.stderr)')],
     P1 + "test_an_unwritable_markers_folder_fails_in_fixed_words_and_leaves_the_results_alone"),
    ("build: the suite leaves the markers folder to the environment",
     [("tools/tests/test_devstate.py", '    os.environ["AGENT_PERCENT_DEV_STATE"] = str(UNDER_TEST / "marks")\n', "")],
     D + "Module.test_the_suite_never_reaches_the_users_markers_folder"),
    ("build: the page unit sets the markers folder",
     [(PAGE_UNIT, "[Service]\n", "[Service]\nEnvironment=AGENT_PERCENT_DEV_STATE=/srv/marks\n")],
     I3 + "test_no_unit_sets_the_markers_folder"),
    ("base: tools/devstate.py as on base", [(DS, WHOLE, BASE)], DOCS),
    ("base: tools/README.md as on base", [(README, WHOLE, BASE)], DOCS),
    ("base: docs/monitoring.md as on base", [("docs/monitoring.md", WHOLE, BASE)], DOCS),
    ("base: infra/prod-server/README.md as on base", [("infra/prod-server/README.md", WHOLE, BASE)], DOCS),
    ("base: services/web/README.md as on base", [("services/web/README.md", WHOLE, BASE)], DOCS),
]


def copy(tree):
    """The tracked files of the checkout, as they are in the working tree."""
    listed = subprocess.run(["git", "-C", str(REPO), "ls-files", "-z"], check=True, capture_output=True).stdout
    for name in os.fsdecode(listed).split("\0"):
        source = REPO / name
        if not name or not os.path.lexists(source):
            continue
        target = tree / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_symlink():
            os.symlink(os.readlink(source), target)
        else:
            shutil.copy2(source, target)


def run(tree, tests):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "AGENT_PERCENT_DEV_STATE": str(tree / ".marks")}
    try:
        done = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "unittest", *tests.split()],
                              cwd=tree / "tools" / "tests", env=env, capture_output=True, text=True, timeout=SECONDS)
    except subprocess.TimeoutExpired:
        return True, f"ran past {SECONDS} s"
    lines = done.stderr.strip().splitlines() or ["(no output)"]
    failing = next((line.split(" (")[0] for line in lines if line.startswith(("FAIL:", "ERROR:"))), "")
    return done.returncode != 0, f"{lines[-1]} {failing}".strip()


def main(argv):
    if subprocess.run(["git", "-C", str(REPO), "rev-parse", "-q", "--verify", BASE + "^{commit}"],
                      capture_output=True).returncode != 0:
        print("the ref base is missing: make it the commit the branch starts from (the finish skill, step 2)")
        return 2
    chosen = [m for m in MUTATIONS if not argv or any(a in m[0] for a in argv)]
    tests = " ".join(sorted({t for m in chosen for t in m[2].split()}))
    with tempfile.TemporaryDirectory() as folder:
        copy(Path(folder))
        failed, tail = run(Path(folder), tests)
        print(f"unchanged copy: {len(tests.split())} tests, {tail}", flush=True)
        if failed:
            return 2
    not_caught = 0
    for name, replacements, tests in chosen:
        with tempfile.TemporaryDirectory() as folder:
            tree = Path(folder)
            copy(tree)
            for path, old, new in replacements:
                file = tree / path
                text = file.read_text()
                if old is WHOLE:
                    new = subprocess.run(["git", "-C", str(REPO), "show", f"{new}:{path}"], check=True,
                                         capture_output=True, text=True).stdout
                    assert new and new != text, name
                    file.write_text(new)
                    continue
                assert text.count(old) == 1, (name, text.count(old))
                file.write_text(text.replace(old, new))
            caught, tail = run(tree, tests)
            not_caught += not caught
            print(f"{'FAILS' if caught else 'PASSES (not caught)'} | {name} | {tail}", flush=True)
    print(f"{len(chosen)} mutations, {not_caught} not caught")
    return 1 if not_caught else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
