"""Tests of tools/check_ci_tests.py (AP-62): every committed test_*.py is run by CI or listed with a reason.

Each case builds a throwaway Git repository in a temporary folder (test files, a workflow, a not-run list; `git init`
and `git add` only, no commit and so no Git identity needed) and runs the checker on it as CI does, in a process of its
own. Every run is also checked for what it must never print: a traceback, a line of the workflow or the list, or a
made-up value placed in the environment, the workflow and the list. The last class runs the checker on this repository.

Run: python3 -B tools/tests/test_check_ci_tests.py
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CHECKER = REPO / "tools" / "check_ci_tests.py"
CANARY = "ap62canary" + "qzx7"  # made when the test runs, so this file holds no whole copy of it
SECONDS = 30
# What the checker may print: a plain path or a place, then its own words; nothing of the workflow's commands.
FIXED = re.compile(r"(?:[A-Za-z0-9._/-]+(?: line [0-9]+)?|\(a path that is not plain\)): [a-z][A-Za-z0-9 ,.:;'_*/()>\[\]-]*"
                   r"|every test file is run or listed: [0-9]+ run, [0-9]+ listed|git could not list the tracked files"
                   r"|usage: python3 tools/check_ci_tests\.py \[--table\] \[--root FOLDER\]")

WORKFLOW = f"""name: CI

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  board:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
      - name: Board tool tests
        run: python3 tools/board.py --self-test
      - name: A
        run: python3 tools/tests/test_a.py
      - name: B
        run: python3 -m unittest discover -s tools/tests -p test_b.py
      - name: C
        run: python3 -B infra/test_c.py
  other:
    runs-on: ubuntu-latest
    steps:
      - name: A made-up value that must never be printed
        run: |
          echo {CANARY}
          if true; then echo; fi
  private:
    runs-on: ubuntu-latest
    steps:
      - run: python3 tools/check_private.py --self-test
"""
LIST = f"""# Test files CI does not run.
infra/test_live.py: needs a real machine that CI does not have, {CANARY}
"""
FILES = {
    "tools/board.py": 'args = ["discover", "-s", "tests", "-p", "test_board.py"]\n',
    "tools/check_private.py": 'args = ["discover", "-s", "tests", "-p", "test_check_private.py"]\n',
    "tools/tests/test_board.py": "", "tools/tests/test_check_private.py": "", "tools/tests/test_a.py": "",
    "tools/tests/test_b.py": "", "infra/test_c.py": "", "infra/test_live.py": "",
    "infra/seen_to_fail.py": "",
}


class Fixture:
    def __init__(self, test, workflow=WORKFLOW, listing=LIST, files=None, git=True):
        self.root = Path(tempfile.mkdtemp())
        test.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.test = test
        if git:
            subprocess.run(["git", "init", "-q", str(self.root)], check=True, capture_output=True)
        for name, text in {**FILES, **(files or {})}.items():
            if text is not None:
                self.write(name, text)
        if workflow is not None:
            self.write(".github/workflows/ci.yml", workflow)
        if listing is not None:
            self.write(".github/ci-not-run.txt", listing)
        if git:
            self.add()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(text, bytes):
            path.write_bytes(text)
        else:
            path.write_text(text)

    def add(self, *names):
        subprocess.run(["git", "-C", str(self.root), "add", "-A", *names], check=True, capture_output=True)

    def run(self, *arguments):
        """(exit code, printed lines), after checking that nothing it must not print was printed."""
        env = {**os.environ, "AP62_CANARY": CANARY, "PYTHONDONTWRITEBYTECODE": "1"}
        done = subprocess.run([sys.executable, "-B", str(CHECKER), "--root", str(self.root), *arguments], env=env,
                              capture_output=True, text=True, timeout=SECONDS, stdin=subprocess.DEVNULL)
        said = done.stdout + done.stderr
        self.test.assertNotIn(CANARY, said, "a made-up value of the workflow, the list or the environment was printed")
        self.test.assertNotIn("Traceback", said)
        self.test.assertNotIn(str(self.root), said, "the folder's path was printed")
        if "--table" not in arguments:
            for line in said.splitlines():
                self.test.assertRegex(line, f"^(?:{FIXED.pattern})$")
        return done.returncode, said.splitlines()


def line_of(text, fragment):
    """The number of the one line of text that holds fragment."""
    numbers = [number for number, line in enumerate(text.splitlines(), 1) if fragment in line]
    if len(numbers) != 1:
        raise AssertionError("the fragment is not on one line")
    return numbers[0]


def changed(old, new, text=WORKFLOW):
    if text.count(old) != 1:
        raise AssertionError("the fixture text to change is not there once")
    return text.replace(old, new)


A = "        run: python3 tools/tests/test_a.py\n"
B = "        run: python3 -m unittest discover -s tools/tests -p test_b.py\n"
NOT_RUN = "is neither run by the workflow nor listed in .github/ci-not-run.txt"
MULTI_LINE = ("a multi-line run: block names a test, and a test counts only as the whole one-line run: value of its own "
              "step")
ON_SHAPE = ("the on: block is not exactly a bare pull_request:, push: to branches [main] and at most a bare "
            "workflow_dispatch:, so a test may not run on every pull request and every push to main")


class Accounts(unittest.TestCase):
    """Every way a file is accounted for, and the table."""

    def test_the_fixture_passes(self):
        self.assertEqual(Fixture(self).run(), (0, ["every test file is run or listed: 5 run, 1 listed"]))

    def test_the_table_has_one_row_per_test_file_and_how_it_is_run(self):
        code, lines = Fixture(self).run("--table")
        self.assertEqual(code, 0)
        rows = dict(line.split("\t") for line in lines)
        self.assertEqual(rows, {
            "infra/test_c.py": "job board, step 5: python3 infra/test_c.py",
            "infra/test_live.py": "not run: listed in .github/ci-not-run.txt",
            "tools/tests/test_a.py": "job board, step 3: python3 tools/tests/test_a.py",
            "tools/tests/test_b.py": "job board, step 4: unittest discover of tools/tests/test_b.py",
            "tools/tests/test_board.py": "job board, step 2: python3 tools/board.py --self-test",
            "tools/tests/test_check_private.py": "job private, step 1: python3 tools/check_private.py --self-test",
        })
        self.assertEqual(sorted(rows), sorted(n for n in FILES if n.rsplit("/", 1)[-1].startswith("test_")))
        self.assertEqual(rows["infra/test_live.py"], "not run: listed in .github/ci-not-run.txt")
        self.assertEqual(rows["tools/tests/test_board.py"], "job board, step 2: python3 tools/board.py --self-test")
        self.assertEqual(rows["tools/tests/test_b.py"], "job board, step 4: unittest discover of tools/tests/test_b.py")
        self.assertEqual(rows["tools/tests/test_check_private.py"],
                         "job private, step 1: python3 tools/check_private.py --self-test")

    def test_python3_dash_b_counts(self):
        fixture = Fixture(self, workflow=changed(A, "        run: python3 -B tools/tests/test_a.py\n"))
        self.assertEqual(fixture.run()[0], 0)

    def test_an_untracked_test_file_is_not_counted_a_tracked_one_is(self):
        fixture = Fixture(self)
        fixture.write("tools/tests/test_zzz_new.py", "")
        self.assertEqual(fixture.run()[0], 0)
        fixture.add()
        self.assertEqual(fixture.run(), (1, [f"tools/tests/test_zzz_new.py: {NOT_RUN}"]))

    def test_an_untracked_test_file_named_by_the_workflow_is_named_first(self):
        # AP-63 retro, proposal 4: the job goes uncounted as before, and a fixed sentence first names the cause.
        fixture = Fixture(self, workflow=changed(A, A + "      - run: python3 -B tools/tests/test_new.py\n"))
        fixture.write("tools/tests/test_new.py", "")
        code, lines = fixture.run()
        self.assertEqual(code, 1, lines)
        self.assertEqual(lines[0], "tools/tests/test_new.py: named by ci.yml but not tracked by Git; stage it")
        self.assertIn(f"tools/tests/test_a.py: {NOT_RUN}", lines[1:])
        fixture.add()
        self.assertEqual(fixture.run()[0], 0)

    def test_a_test_file_in_any_folder_is_found(self):
        fixture = Fixture(self, files={"services/x/deep/test_far.py": ""})
        self.assertEqual(fixture.run(), (1, [f"services/x/deep/test_far.py: {NOT_RUN}"]))

    def test_only_test_names_count_a_seen_to_fail_script_is_out_of_scope(self):
        self.assertEqual(Fixture(self, files={"tools/tests/helper_test.py": ""}).run()[0], 0)


class Refuses(unittest.TestCase):
    """One case per row of the guard (runs/AP-62/06-plan-decision.md, conditions 4 to 9)."""

    def fails_on(self, fixture, expected):
        code, lines = fixture.run()
        self.assertEqual(code, 1, lines)
        self.assertIn(expected, lines)

    def test_an_unrun_test_file(self):
        self.fails_on(Fixture(self, workflow=changed(A, "")), f"tools/tests/test_a.py: {NOT_RUN}")

    def test_a_listed_file_that_does_not_exist(self):
        fixture = Fixture(self, listing=LIST + "infra/test_gone.py: a file that is not there any more\n")
        self.fails_on(fixture, ".github/ci-not-run.txt line 3: infra/test_gone.py is not a tracked file")

    def test_a_listed_file_that_is_not_tracked(self):
        fixture = Fixture(self, listing=LIST + "infra/test_loose.py: a file on disk that Git does not track\n")
        fixture.write("infra/test_loose.py", "")
        self.fails_on(fixture, ".github/ci-not-run.txt line 3: infra/test_loose.py is not a tracked file")

    def test_a_listed_file_that_is_not_a_test_file(self):
        fixture = Fixture(self, listing=LIST + "tools/board.py: a tool, not a test, so it has no place here\n")
        self.fails_on(fixture, ".github/ci-not-run.txt line 3: tools/board.py is not a test_*.py file")

    def test_a_listed_file_that_the_workflow_also_runs(self):
        fixture = Fixture(self, listing=LIST + "tools/tests/test_a.py: said not to run, but it does run\n")
        self.fails_on(fixture, "tools/tests/test_a.py: listed as not run, but the workflow runs it")

    def test_an_entry_listed_twice(self):
        fixture = Fixture(self, listing=LIST + f"infra/test_live.py: the same file once more, {CANARY}\n")
        self.fails_on(fixture, ".github/ci-not-run.txt line 3: infra/test_live.py is listed twice")

    def test_an_entry_with_a_short_reason(self):
        fixture = Fixture(self, listing="infra/test_live.py: too short\n")
        self.fails_on(fixture, ".github/ci-not-run.txt line 1: infra/test_live.py has no reason, or one under 20 "
                               "characters")
        fixture = Fixture(self, listing="infra/test_live.py: " + "x" * 19 + "\n")
        self.fails_on(fixture, ".github/ci-not-run.txt line 1: infra/test_live.py has no reason, or one under 20 "
                               "characters")
        self.assertEqual(Fixture(self, listing="infra/test_live.py: " + "x" * 20 + "\n").run()[0], 0)

    def test_an_entry_with_no_reason(self):
        for line in ("infra/test_live.py:", "infra/test_live.py: ", "infra/test_live.py", "infra/test_live.py:reason "
                     "without the space after the colon"):
            with self.subTest(line=line):
                self.fails_on(Fixture(self, listing=line + "\n"),
                              ".github/ci-not-run.txt line 1: is not of the shape 'path: reason'")

    def test_an_entry_with_a_glob_character(self):
        for path in ("infra/test_*.py", "infra/test_l?ve.py", "infra/test_[l]ive.py"):
            with self.subTest(path=path):
                fixture = Fixture(self, listing=f"{path}: a pattern that would hide every new file\n")
                self.fails_on(fixture, ".github/ci-not-run.txt line 1: names a pattern, not one file")

    def test_an_entry_that_is_a_folder(self):
        for path in ("infra", "infra/"):
            with self.subTest(path=path):
                fixture = Fixture(self, listing=f"{path}: a folder that would hide every new file\n")
                self.fails_on(fixture, ".github/ci-not-run.txt line 1: names a folder, not one file")

    def test_a_self_test_command_missing_from_the_workflow(self):
        fixture = Fixture(self, workflow=changed("        run: python3 tools/board.py --self-test\n", ""))
        self.fails_on(fixture, "tools/tests/test_board.py: its self-test command is missing from the workflow, and it "
                               "is not listed")

    def test_a_self_test_whose_tool_no_longer_names_the_file(self):
        fixture = Fixture(self, files={"tools/board.py": 'args = ["discover", "-p", "test_board2.py"]\n'})
        self.fails_on(fixture, "tools/tests/test_board.py: tools/board.py no longer names it in its self-test, and it "
                               "is not listed")
        fixture = Fixture(self, files={"tools/check_private.py": None})
        self.fails_on(fixture, "tools/tests/test_check_private.py: tools/check_private.py no longer names it in its "
                               "self-test, and it is not listed")

    def test_a_glob_discover_pattern(self):
        for pattern in ('"test_*.py"', "test_*.py", "test_?.py", "test_[b].py"):
            with self.subTest(pattern=pattern):
                fixture = Fixture(self, workflow=changed(B, B.replace("test_b.py", pattern)))
                self.fails_on(fixture, f"tools/tests/test_b.py: {NOT_RUN}")

    def test_a_discover_of_another_folder(self):
        fixture = Fixture(self, workflow=changed(B, B.replace("-s tools/tests", "-s tools")))
        self.fails_on(fixture, f"tools/tests/test_b.py: {NOT_RUN}")

    def test_a_path_only_in_a_comment_line(self):
        fixture = Fixture(self, workflow=changed(A, "        # run: python3 tools/tests/test_a.py\n"))
        self.fails_on(fixture, f"tools/tests/test_a.py: {NOT_RUN}")

    def test_a_path_only_in_a_name_line(self):
        fixture = Fixture(self, workflow=changed("      - name: A\n" + A, "      - name: python3 tools/tests/test_a.py\n"
                                                 "        run: true\n"))
        self.fails_on(fixture, f"tools/tests/test_a.py: {NOT_RUN}")

    def test_each_disqualifier_on_the_run_line(self):
        for line in ("echo python3 tools/tests/test_a.py", "python3 tools/tests/test_a.py || true",
                     "python3 tools/tests/test_a.py; true", "python3 tools/tests/test_a.py &",
                     "python3 tools/tests/test_a.py # a note", "python3 tools/tests/test_a.py.bak",
                     "python3 x/tools/tests/test_a.py", "python3 ./tools/tests/test_a.py",
                     "python3 tools/tests/test_a.py arg", "true && python3 tools/tests/test_a.py"):
            with self.subTest(line=line):
                self.fails_on(Fixture(self, workflow=changed(A, f"        run: {line}\n")),
                              f"tools/tests/test_a.py: {NOT_RUN}")

    def test_a_line_that_continues_the_one_before(self):
        workflow = changed(B, "        run: |\n          echo \\\n  " + B.replace("run: ", ""))
        self.fails_on(Fixture(self, workflow=workflow),
                      f".github/workflows/ci.yml line {line_of(workflow, 'echo \\') - 1}: {MULTI_LINE}")
        self.fails_on(Fixture(self, workflow=workflow), f"tools/tests/test_b.py: {NOT_RUN}")

    def test_a_plain_run_value_continued_on_the_next_line(self):
        workflow = changed(A, A + "          || true\n")
        self.fails_on(Fixture(self, workflow=workflow),
                      f".github/workflows/ci.yml line {line_of(workflow, '|| true')}: job board names a test, but a line "
                      "of it is not a step key of one plain line")
        self.fails_on(Fixture(self, workflow=workflow), f"tools/tests/test_a.py: {NOT_RUN}")

    def test_a_folded_run_block(self):
        workflow = changed(B, "        run: >\n  " + B.replace("run: ", ""))
        self.fails_on(Fixture(self, workflow=workflow),
                      f".github/workflows/ci.yml line {line_of(workflow, 'run: >')}: {MULTI_LINE}")

    def test_a_step_before_the_test_that_can_change_what_runs(self):
        for line in ("echo /tmp/fake >> $GITHUB_PATH", "python3 -c pass", "date"):
            with self.subTest(line=line):
                workflow = changed("      - name: A\n", f"      - run: {line}\n      - name: A\n")
                self.fails_on(Fixture(self, workflow=workflow),
                              f".github/workflows/ci.yml line {line_of(workflow, line)}: job board names a test, but a "
                              "step is not a checkout or one plain line that runs python3")
        workflow = changed("      - uses: actions/checkout@v4\n", "      - uses: actions/checkout@v4\n        with:\n"
                           "          ref: an-older-commit\n")
        self.fails_on(Fixture(self, workflow=workflow), f"tools/tests/test_a.py: {NOT_RUN}")

    def test_each_key_that_can_hide_a_red_step(self):
        for key, value in (("continue-on-error", "true"), ("if", "false"), ("shell", "bash {0}")):
            for indent in ("        ", "    "):
                with self.subTest(key=key, indent=len(indent)):
                    workflow = changed(A, A + f"{indent}{key}: {value}  # {CANARY}\n")
                    self.fails_on(Fixture(self, workflow=workflow),
                                  f".github/workflows/ci.yml line {line_of(workflow, key + ':')}: has a {key}: key, "
                                  "which can leave a red step unseen")

    def test_a_shell_if_inside_a_script_is_not_a_key(self):
        self.assertIn("          if true; then echo; fi\n", WORKFLOW)
        self.assertEqual(Fixture(self).run()[0], 0)


def block(*shell):
    """The fixture with step A's run: made a multi-line block of these shell lines."""
    return changed(A, "        run: |\n" + "".join(f"          {line}\n" for line in shell))


A_LINE = "python3 tools/tests/test_a.py"


class RefusesWhatCannotRun(unittest.TestCase):
    """Round 2 (runs/AP-62/13-test.md rows B1 to B10, 12-review.md finding 1): a test line the shell never runs or
    cannot fail on. Each was let through by the round-1 checker (tools/tests/seen_to_fail_ci_tests.py)."""

    def refused_block(self, *shell):
        workflow = block(*shell)
        code, lines = Fixture(self, workflow=workflow).run()
        self.assertEqual(code, 1, lines)
        self.assertIn(f".github/workflows/ci.yml line {line_of(workflow, shell[0]) - 1}: {MULTI_LINE}", lines)
        self.assertIn(f"tools/tests/test_a.py: {NOT_RUN}", lines)

    def test_b1_exit_0_before_the_line(self):
        self.refused_block("exit 0", A_LINE)

    def test_b2_set_plus_e_before_the_line(self):
        self.refused_block("set +e", A_LINE, "true")

    def test_b3_false_before_the_line(self):
        self.refused_block("false", A_LINE)

    def test_b4_a_heredoc_around_the_line(self):
        self.refused_block("cat <<EOF", A_LINE, "EOF")

    def test_b5_a_quoted_string_around_the_line(self):
        self.refused_block('echo "', A_LINE, '"')
        self.refused_block(": <<'X'", A_LINE, "X")

    def test_b6_if_false_around_the_line_the_reviews_case(self):
        self.refused_block("if false; then", A_LINE, "fi")
        self.refused_block("if false", "then", "  python3 -B tools/tests/test_a.py", "fi")

    def test_b7_the_line_as_an_env_value(self):
        workflow = changed(A, "        env:\n          X: |\n            python3 tools/tests/test_a.py\n"
                              "        run: echo\n")
        code, lines = Fixture(self, workflow=workflow).run()
        self.assertEqual(code, 1, lines)
        self.assertIn(f".github/workflows/ci.yml line {line_of(workflow, 'X: |')}: job board names a test, but a line "
                      "of it is not a step key of one plain line", lines)
        self.assertIn(f"tools/tests/test_a.py: {NOT_RUN}", lines)

    def test_b8_triggers_without_pull_request_or_push_to_main(self):
        on = "on:\n  pull_request:\n  push:\n    branches: [main]\n"
        for triggers in ("on:\n  workflow_dispatch:\n", "on:\n  push:\n    branches: [main]\n",
                         "on:\n  pull_request:\n", "on:\n  pull_request:\n  push:\n    branches: [other]\n",
                         "on:\n  pull_request:\n    paths: [docs/x]\n  push:\n    branches: [main]\n",
                         "on: [pull_request, push]\n", ""):
            with self.subTest(triggers=triggers):
                code, lines = Fixture(self, workflow=changed(on, triggers)).run()
                self.assertEqual(code, 1, lines)
                self.assertIn(f".github/workflows/ci.yml: {ON_SHAPE}", lines)
        self.assertEqual(Fixture(self, workflow=changed(on, on + "  workflow_dispatch:\n")).run()[0], 0)

    def test_b9_needs_on_the_job(self):
        workflow = changed("    timeout-minutes: 5\n", "    timeout-minutes: 5\n    needs: private\n")
        code, lines = Fixture(self, workflow=workflow).run()
        self.assertEqual(code, 1, lines)
        self.assertIn(f".github/workflows/ci.yml line {line_of(workflow, 'needs:')}: job board names a test, but it has "
                      "a needs: key, which skips it when another job fails", lines)
        self.assertIn(f"tools/tests/test_a.py: {NOT_RUN}", lines)

    def test_b10_a_function_or_alias_named_python3(self):
        self.refused_block("python3() { :; }", A_LINE)
        self.refused_block("shopt -s expand_aliases", "alias python3=true", A_LINE)


class BadInput(unittest.TestCase):
    """Condition 8: each file the checker reads, fed what it must not trust; exit 1 and a fixed sentence, never a wait."""

    PLACES = {"workflow": ".github/workflows/ci.yml", "list": ".github/ci-not-run.txt"}

    def fails_with(self, fixture, sentence):
        self.assertEqual(fixture.run(), (1, [sentence]))

    def test_bytes_that_do_not_decode(self):
        for kind, place in self.PLACES.items():
            with self.subTest(kind=kind):
                fixture = Fixture(self)
                fixture.write(place, b"jobs:\n\xff\xfe broken\n")
                self.fails_with(fixture, f"{place}: is not UTF-8 text")

    def test_content_of_another_shape(self):
        code, lines = Fixture(self, listing="just some words\n").run()
        self.assertEqual(code, 1)
        self.assertIn(".github/ci-not-run.txt line 1: is not of the shape 'path: reason'", lines)
        fixture = Fixture(self, workflow=WORKFLOW.replace("\n", "\0"))
        self.fails_with(fixture, ".github/workflows/ci.yml: is not text lines")
        fixture = Fixture(self, workflow="- a\n- list\n")
        self.fails_with(fixture, ".github/workflows/ci.yml: is not a workflow with jobs")

    def test_a_folder(self):
        for kind, place in self.PLACES.items():
            with self.subTest(kind=kind):
                fixture = Fixture(self, **{"workflow" if kind == "workflow" else "listing": None})
                (fixture.root / place).mkdir(parents=True)
                self.fails_with(fixture, f"{place}: is not a regular file")

    def test_a_named_pipe(self):
        for kind, place in self.PLACES.items():
            with self.subTest(kind=kind):
                fixture = Fixture(self, **{"workflow" if kind == "workflow" else "listing": None})
                (fixture.root / place).parent.mkdir(parents=True, exist_ok=True)
                os.mkfifo(fixture.root / place)
                self.fails_with(fixture, f"{place}: is not a regular file")

    def test_a_link_to_nowhere_and_a_link_at_all(self):
        for kind, place in self.PLACES.items():
            for target in ("nowhere", "../.github/real.txt"):
                with self.subTest(kind=kind, target=target):
                    fixture = Fixture(self, **{"workflow" if kind == "workflow" else "listing": None})
                    fixture.write(".github/real.txt", WORKFLOW if kind == "workflow" else LIST)
                    (fixture.root / place).parent.mkdir(parents=True, exist_ok=True)
                    os.symlink(target, fixture.root / place)
                    self.fails_with(fixture, f"{place}: cannot be read (missing, a link or not allowed)")

    def test_a_missing_file_means_deny(self):
        for kind, place in self.PLACES.items():
            with self.subTest(kind=kind):
                fixture = Fixture(self, **{"workflow" if kind == "workflow" else "listing": None})
                self.fails_with(fixture, f"{place}: cannot be read (missing, a link or not allowed)")

    def test_a_folder_that_is_not_a_repository(self):
        self.fails_with(Fixture(self, git=False), "git could not list the tracked files")

    def test_a_tracked_test_path_that_is_not_plain_is_not_repeated(self):
        fixture = Fixture(self, files={f"tools/tests/test_{CANARY} x.py": ""})
        self.fails_with(fixture, f"(a path that is not plain): {NOT_RUN}")

    def test_a_usage_error(self):
        code, lines = Fixture(self).run("--nonsense")
        self.assertEqual((code, lines), (2, ["usage: python3 tools/check_ci_tests.py [--table] [--root FOLDER]"]))


class ThisRepository(unittest.TestCase):
    """Condition 12: on this repository the checker passes, and its table has exactly one row per tracked test file."""

    def tracked_tests(self):
        out = subprocess.run(["git", "-C", str(REPO), "ls-files", "-z"], check=True, capture_output=True).stdout
        return sorted(p for p in os.fsdecode(out).split("\0") if re.fullmatch(r"test_[^/]*\.py", p.rsplit("/", 1)[-1]))

    def run_checker(self, *arguments):
        return subprocess.run([sys.executable, "-B", str(CHECKER), *arguments], capture_output=True, text=True,
                              timeout=SECONDS, stdin=subprocess.DEVNULL)

    def test_it_passes(self):
        done = self.run_checker()
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertRegex(done.stdout, r"^every test file is run or listed: [0-9]+ run, 1 listed\n$")

    def test_the_table_is_exactly_the_tracked_test_files(self):
        done = self.run_checker("--table")
        self.assertEqual(done.returncode, 0, done.stdout)
        rows = dict(line.split("\t") for line in done.stdout.splitlines())
        self.assertEqual(sorted(rows), self.tracked_tests())
        self.assertEqual(rows["infra/prod-server/test_deploy_live.py"], "not run: listed in .github/ci-not-run.txt")
        self.assertRegex(rows["tools/tests/test_devstate.py"], r"^job board, step [0-9]+: python3 tools/tests/")
        self.assertRegex(rows["tools/tests/test_check_ci_tests.py"], r"^job board, step [0-9]+: python3 tools/tests/")


if __name__ == "__main__":
    unittest.main()
