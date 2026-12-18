"""Seen to fail (RULES.md section 3) for AP-62: the test-file checker of CI and the stage and role words of the dev state.

Each mutation puts one broken version into a copy of the tracked files in a temporary folder (made a Git repository
with `git add`, so the checker's own Git listing works there), after asserting that each text it replaces occurs
exactly once, and the tests named with it must fail. The tests run with `python3 -B` and PYTHONDONTWRITEBYTECODE=1, so
no stale byte code can let a broken version pass. One mutation per case of runs/AP-62/06-plan-decision.md, condition 7
(never one for a group), and per bad input of condition 8. The unchanged copy must pass every test named first.

Run: python3 -B tools/tests/seen_to_fail_ci_tests.py [name ...]   (about two minutes; it changes nothing in the checkout).
Exit 1 when a mutation is not caught, 2 when the unchanged copy fails.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CK, DS, TPL, WF = "tools/check_ci_tests.py", "tools/devstate.py", "docs/templates/run-record.md", "docs/workflow.md"
SECONDS = 300
C = "test_check_ci_tests."
R, BI, AC = C + "Refuses.", C + "BadInput.", C + "Accounts."
D = "test_devstate."
I2, I4 = D + "Item2RecordsAndScan.", D + "Item4Agents."

FULL = "        direct, discover = DIRECT.fullmatch(line), DISCOVER.fullmatch(line)"
SEARCH = "        direct, discover = DIRECT.search(line), DISCOVER.search(line)"
COMMENT = '        if not line or line.startswith("#") or NAME_KEY.match(raw) or continued:'
TRACKED_CHECK = "        elif path not in files:\n"
LISTED = "        elif test in listed:\n"
IN_FILES = "        if direct and direct[1] in files:\n            found.setdefault(direct[1],"
GLOB_DISCOVER = "        elif discover and not GLOB.search(discover[1] + discover[2]):"
PATH_DISCOVER = '            if path in files and "/" not in discover[2]:'
KEYS = 'HIDING_KEY = re.compile(r"^\\s*(?:-\\s+)?[\\"\']?(continue-on-error|if|shell)[\\"\']?\\s*:")'
STEPS_NOW = '''    "test": ("tests the change with its own cases", [("retro", "pass"), ("build", "fail")], "retro"),
    "retro": ("writes the retro and proposes changes to the process", [("close", "written")], "close"),
    "close": ("moves the ticket to done once compliance, review, test and the retro agree; the merge follows",
              [("deploy", "merged")], "deploy"),
    "deploy": ("takes the merged change to the live show", [("done", "live and healthy"), ("build", "rolled back")],
               "done"),'''
STEPS_PLAN = '''    "test": ("tests the change with its own cases", [("deploy", "pass"), ("build", "fail")], "deploy"),
    "deploy": ("takes the merged change to the live show", [("close", "live and healthy"), ("build", "rolled back")],
               "close"),
    "close": ("moves the ticket to done once it is live", [("retro", "closed")], "retro"),
    "retro": ("writes the retro and proposes changes to the process", [("done", "written")], "done"),'''
STEPS_BASE = '''    "test": ("tests the change with its own cases", [("deploy", "pass"), ("build", "fail")], "deploy"),
    "deploy": ("takes the merged change to the live show", [("retro", "live and healthy"), ("build", "rolled back")],
               "retro"),
    "retro": ("writes the retro and proposes changes to the process", [("done", "written")], "done"),
    "close": ("moves the ticket to done", [("done", "closed")], "done"),'''

# (name, [(file, old text, new text), ...], tests)
MUTATIONS = [
    # ----- condition 7, the checker: one row per case
    ("an unrun test file is let through",
     [(CK, '            problems.append(f"{say(test)}: is neither run by the workflow nor listed in {NOT_RUN}")',
       "            pass")], R + "test_an_unrun_test_file"),
    ("a listed file that does not exist is let through",
     [(CK, TRACKED_CHECK, "        elif False:\n")], R + "test_a_listed_file_that_does_not_exist"),
    ("a listed file that is not tracked is let through (files from the folder, not from Git)",
     [(CK, "    files = tracked(root)\n", '    files = tracked(root) | {p.relative_to(root).as_posix() for p in '
       'root.rglob("*") if p.is_file() and ".git" not in p.parts}\n')], R + "test_a_listed_file_that_is_not_tracked"),
    ("a listed file that the workflow also runs is let through",
     [(CK, "        if test in found and test in listed:", "        if False:")],
     R + "test_a_listed_file_that_the_workflow_also_runs"),
    ("an entry with no reason is let through",
     [(CK, '        if ": " not in line:', '        if ":" not in line:'),
      (CK, 'line.split(": ", 1)', 'line.split(":", 1)'),
      (CK, "        elif len(reason) < REASON_LEAST:", "        elif 0 < len(reason) < REASON_LEAST:")],
     R + "test_an_entry_with_no_reason"),
    ("an entry with a reason under 20 characters is let through",
     [(CK, "REASON_LEAST = 20", "REASON_LEAST = 5")], R + "test_an_entry_with_a_short_reason"),
    ("an entry with a glob character is matched as a pattern",
     [(CK, "        if GLOB.search(path):", "        if False:"),
      (CK, TRACKED_CHECK, "        elif path not in files and not GLOB.search(path):\n"),
      (CK, LISTED, '        elif test in listed or any(__import__("fnmatch").fnmatch(test, p) for p in listed):\n')],
     R + "test_an_entry_with_a_glob_character"),
    ("an entry that is a folder covers what is under it",
     [(CK, '        elif path.endswith("/") or (path not in files and any(name.startswith(path + "/") for name in '
           'files)):', "        elif False:"),
      (CK, TRACKED_CHECK, '        elif path not in files and not any(n.startswith(path.rstrip("/") + "/") for n in '
                          'files):\n'),
      (CK, "        elif not is_test(path):", "        elif not is_test(path) and path in files:"),
      (CK, LISTED, '        elif test in listed or any(test.startswith(p.rstrip("/") + "/") for p in listed):\n')],
     R + "test_an_entry_that_is_a_folder"),
    ("a self-test command missing from the workflow is let through",
     [(CK, "            if line == command and test in files:", "            if test in files:")],
     R + "test_a_self_test_command_missing_from_the_workflow"),
    ("condition 6: the tool's own source is not read",
     [(CK, "                unnamed = naming not in read(root, tool)", "                unnamed = False")],
     R + "test_a_self_test_whose_tool_no_longer_names_the_file"),
    ("a glob -p pattern counts (discover matched as the runner would)",
     [(CK, GLOB_DISCOVER, "        elif discover:"),
      (CK, PATH_DISCOVER, '            for path in [f for f in files if __import__("fnmatch").fnmatch(f, '
                          'path.replace(\'"\', ""))]:')],
     R + "test_a_glob_discover_pattern"),
    ("a path only in a comment line counts (substring search, comments not skipped)",
     [(CK, FULL, SEARCH), (CK, COMMENT, "        if not line or NAME_KEY.match(raw) or continued:")],
     R + "test_a_path_only_in_a_comment_line"),
    ("a path only in a name: line counts (substring search, name: lines not skipped)",
     [(CK, FULL, SEARCH), (CK, COMMENT, '        if not line or line.startswith("#") or continued:')],
     R + "test_a_path_only_in_a_name_line"),
    ("condition 4: echo before the command is let through",
     [(CK, FULL, '        direct, discover = DIRECT.fullmatch(line.removeprefix("echo ")), DISCOVER.fullmatch(line)')],
     R + "test_each_disqualifier_on_the_run_line"),
    ("condition 4: || true after the command is let through",
     [(CK, FULL, '        direct, discover = DIRECT.fullmatch(line.removesuffix(" || true")), '
                 'DISCOVER.fullmatch(line)')], R + "test_each_disqualifier_on_the_run_line"),
    ("condition 4: a ; after the command is let through",
     [(CK, FULL, '        direct, discover = DIRECT.fullmatch(line.split(";")[0]), DISCOVER.fullmatch(line)')],
     R + "test_each_disqualifier_on_the_run_line"),
    ("condition 4: a & after the command is let through",
     [(CK, FULL, '        direct, discover = DIRECT.fullmatch(line.rstrip("& ")), DISCOVER.fullmatch(line)')],
     R + "test_each_disqualifier_on_the_run_line"),
    ("condition 4: a trailing # is let through",
     [(CK, FULL, '        direct, discover = DIRECT.fullmatch(line.split(" #")[0]), DISCOVER.fullmatch(line)')],
     R + "test_each_disqualifier_on_the_run_line"),
    ("condition 4: a longer path that starts with the test's path counts",
     [(CK, 'DIRECT = re.compile(r"python3(?: -B)? (\\S+)")', 'DIRECT = re.compile(r"python3(?: -B)? (\\S+?\\.py)")'),
      (CK, FULL, "        direct, discover = DIRECT.match(line), DISCOVER.fullmatch(line)")],
     R + "test_each_disqualifier_on_the_run_line"),
    ("condition 4: a longer path that ends with the test's path counts",
     [(CK, IN_FILES, "        if direct and any(direct[1].endswith(f) for f in files):\n"
                     "            found.setdefault(next(f for f in files if direct[1].endswith(f)),")],
     R + "test_each_disqualifier_on_the_run_line"),
    ("condition 4: a line that continues the one before counts",
     [(CK, COMMENT, '        if not line or line.startswith("#") or NAME_KEY.match(raw):')],
     R + "test_a_line_that_continues_the_one_before"),
    ("condition 4: a folded run block is let through",
     [(CK, "        if FOLDED.match(raw):", "        if False:")], R + "test_a_folded_run_block"),
    ("condition 5: continue-on-error is let through",
     [(CK, KEYS, KEYS.replace("continue-on-error|", ""))], R + "test_each_key_that_can_hide_a_red_step"),
    ("condition 5: if is let through", [(CK, KEYS, KEYS.replace("|if|", "|"))], R + "test_each_key_that_can_hide_a_red_step"),
    ("condition 5: shell is let through",
     [(CK, KEYS, KEYS.replace("|shell", ""))], R + "test_each_key_that_can_hide_a_red_step"),
    ("compliance: a line of the workflow is printed",
     [(CK, 'which can leave a red step unseen")', 'which can leave a red step unseen: " + raw)')],
     R + "test_each_key_that_can_hide_a_red_step"),
    ("compliance: a line of the list is printed",
     [(CK, 'problems.append(f"{place}: {say(path)} is listed twice")',
       'problems.append(f"{place}: {say(path)} is listed twice ({reason})")')], R + "test_an_entry_listed_twice"),
    # ----- condition 8: each bad input
    ("bytes that do not decode are read with replacements",
     [(CK, 'data.decode("utf-8")', 'data.decode("utf-8", "replace")')], BI + "test_bytes_that_do_not_decode"),
    ("content of another shape: control characters accepted",
     [(CK, '    if re.search(r"[\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f\\x7f]", text):', "    if False:")],
     BI + "test_content_of_another_shape"),
    ("content of another shape: a workflow without jobs accepted",
     [(CK, '    if not re.search(r"^jobs:\\s*$", workflow, re.M):', "    if False:")],
     BI + "test_content_of_another_shape"),
    ("a folder or a pipe is read as a file",
     [(CK, "        if not stat.S_ISREG(os.fstat(handle).st_mode):", "        if False:")],
     BI + "test_a_folder " + BI + "test_a_named_pipe"),
    ("a link is followed",
     [(CK, "os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW", "os.O_RDONLY | os.O_NONBLOCK")],
     BI + "test_a_link_to_nowhere_and_a_link_at_all"),
    ("a missing file is read as empty (missing would mean allow)",
     [(CK, "        handle = os.open(", "        if not os.path.lexists(root / relative):\n            return \"\"\n"
                                     "        handle = os.open(")], BI + "test_a_missing_file_means_deny"),
    ("Git failing is read as no tracked files",
     [(CK, "    if done.returncode != 0:\n        raise", "    if False:\n        raise")],
     BI + "test_a_folder_that_is_not_a_repository"),
    # ----- condition 7, the dev state's words
    ("close taken out of STAGES",
     [(DS, '"test", "retro", "close", "deploy")', '"test", "retro", "deploy")')],
     I2 + "test_every_stage_of_the_run_records_is_accepted " + I2 + "test_every_stage_and_role_pair_of_the_records_is_marked_by_begin"),
    ("coordinator taken out of ROLES",
     [(DS, '"foreman", "coordinator")', '"foreman")')],
     I2 + "test_every_role_of_the_run_records_is_accepted " + I2 + "test_every_stage_and_role_pair_of_the_records_is_marked_by_begin"),
    ("close taken out of the template",
     [(TPL, "deploy | close | retro", "deploy | retro")], I4 + "test_the_template_the_workflow_and_devstate_name_the_same_stages"),
    ("decision taken out of the template (as it was before)",
     [(TPL, "plan-decision | decision | build", "plan-decision | build")],
     I4 + "test_the_template_the_workflow_and_devstate_name_the_same_stages"),
    ("retro 2: the decider's verdict worded rejected, as the page had it, not sent-back",
     [(DS, '[("build", "approved"), ("plan", "sent back"), ("park", "parked")]',
       '[("build", "approved"), ("plan", "rejected"), ("park", "parked")]')],
     I4 + "test_a_verdict_the_page_shows_is_a_result_value_of_the_template"),
    ("retro 2: the other decider row worded rejected",
     [(DS, '[("build", "approved"), ("plan", "sent back")], "build"),', '[("build", "approved"), ("plan", "rejected")], "build"),')],
     I4 + "test_a_verdict_the_page_shows_is_a_result_value_of_the_template"),
    ("condition 1: the plan's order of the steps (deploy, close, retro)",
     [(DS, STEPS_NOW, STEPS_PLAN)], I4 + "test_after_the_test_come_the_retro_the_close_and_the_deploy"),
    ("condition 1: the order of the steps at dd58438 (deploy, retro), close added only to keep the table whole",
     [(DS, STEPS_NOW, STEPS_BASE)], I4 + "test_after_the_test_come_the_retro_the_close_and_the_deploy"),
    ("condition 2: the coordinator row dropped from the Roles table",
     [(WF, "| `coordinator` | the session that runs", "| `nobody` | the session that runs")],
     I4 + "test_the_roles_table_of_the_workflow_names_every_role"),
    ("condition 2: the planner row dropped from the Roles table (as at dd58438)",
     [(WF, "| `planner` | writes a ticket's plan", "| `planner-x` | writes a ticket's plan")],
     I4 + "test_the_roles_table_of_the_workflow_names_every_role"),
    ("condition 3: a record whose frontmatter has no role",
     [("runs/AP-54/14-close.md", "\nrole: coordinator\n", "\n")], I2 + "test_every_record_names_its_stage_and_role"),
]


def copy(tree):
    """The tracked files of the checkout, as they are in the working tree, made a repository of their own."""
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
    subprocess.run(["git", "init", "-q", str(tree)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(tree), "add", "-A"], check=True, capture_output=True)


def run(tree, tests):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        done = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "unittest", *tests.split()],
                              cwd=tree / "tools" / "tests", env=env, capture_output=True, text=True, timeout=SECONDS)
    except subprocess.TimeoutExpired:
        return True, f"ran past {SECONDS} s"
    lines = done.stderr.strip().splitlines() or ["(no output)"]
    failing = next((line.split(" (")[0] for line in lines if line.startswith(("FAIL:", "ERROR:"))), "")
    return done.returncode != 0, f"{lines[-1]} {failing}".strip()


def main(argv):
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
                assert text.count(old) == 1, (name, path, text.count(old))
                file.write_text(text.replace(old, new))
            caught, tail = run(tree, tests)
            not_caught += not caught
            print(f"{'FAILS' if caught else 'PASSES (not caught)'} | {name} | {tail}", flush=True)
    print(f"{len(chosen)} mutations, {not_caught} not caught")
    return 1 if not_caught else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
