#!/usr/bin/env python3
"""CI accounts for every committed test file (AP-62).

A test file is any path Git tracks whose last part matches `test_*.py`; that name is the only way this tool finds tests.
Each one must be positively accounted for, on an allow-list:

- run by `.github/workflows/ci.yml` on a line of exactly one of these forms, once the leading `- `, `run:`, `|` and
  spaces are taken off: `python3 <path>`, `python3 -B <path>`, `python3 -m unittest discover -s <folder> -p <name>`
  (no glob character in either), or one of the self-test commands below, whose tool must still name the file in its
  own source; or
- listed with a reason of at least 20 characters in `.github/ci-not-run.txt`, one exact tracked path per entry.

Anything else on a run line (`echo`, `|| true`, `;`, `&`, a trailing `#`, a longer path) disqualifies it; comment and
`name:` lines never count, nor a line that continues the one before it (a trailing backslash). A workflow with a
`continue-on-error:`, `if:` or `shell:` key, or a folded `run: >` block, fails outright, as each can leave a red step
unseen. A list entry that does not exist, is not tracked, is a folder or a pattern, has a short reason
or is also run fails as well. A file that cannot be read (missing, not UTF-8, not a regular file, a link, a pipe) is a
failure, never a wait: the list is this guard's own policy, so missing means deny.

Not in scope: test code under other names, among them the `seen_to_fail*.py` scripts, which prove that tests can fail
and are run by hand (AP-62's plan decision, ruling 5; AP-36 owns where a full regression runs), and a test function that
is never collected.

Prints repository paths of test files and fixed sentences only, never a line of the workflow or the list, an
environment value or an exception's text: CI's log is public.

Usage: python3 tools/check_ci_tests.py [--table] [--root FOLDER]
Exit 0 when every test file is run or listed, 1 when not, 2 on a usage error.
"""
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

WORKFLOW = ".github/workflows/ci.yml"
NOT_RUN = ".github/ci-not-run.txt"
USAGE = "usage: python3 tools/check_ci_tests.py [--table] [--root FOLDER]"
READ_MOST = 1 << 20
REASON_LEAST = 20
GIT_SECONDS = 60
# The self-tested files: the command that runs each, the tool it runs, and the text by which that tool names the file.
SELF_TESTS = {
    "tools/tests/test_board.py": ("python3 tools/board.py --self-test", "tools/board.py", '"-p", "test_board.py"'),
    "tools/tests/test_check_private.py": ("python3 tools/check_private.py --self-test", "tools/check_private.py",
                                          '"-p", "test_check_private.py"'),
}
TEST_NAME = re.compile(r"test_[^/]*\.py")
PLAIN_PATH = re.compile(r"[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*")
GLOB = re.compile(r"[*?\[\]]")
FOLDED = re.compile(r"^\s*(?:-\s+)?run\s*:\s*>")
HIDING_KEY = re.compile(r"^\s*(?:-\s+)?[\"']?(continue-on-error|if|shell)[\"']?\s*:")
NAME_KEY = re.compile(r"^\s*(?:-\s+)?name\s*:")
JOB = re.compile(r"^  ([A-Za-z0-9_-]+):\s*$")
STEP = re.compile(r"^(\s*)- ")
DIRECT = re.compile(r"python3(?: -B)? (\S+)")
DISCOVER = re.compile(r"python3 -m unittest discover -s (\S+) -p (\S+)")


class Unreadable(Exception):
    """A file this tool must read could not be read; the message is a fixed sentence."""


def say(path):
    """A path as it may be printed: a plain repository path, else a fixed stand-in."""
    return path if PLAIN_PATH.fullmatch(path) else "(a path that is not plain)"


def read(root, relative):
    """The text of a regular file, never following a link and never waiting on a pipe."""
    try:
        handle = os.open(root / relative, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    except OSError:
        raise Unreadable(f"{relative}: cannot be read (missing, a link or not allowed)") from None
    try:
        if not stat.S_ISREG(os.fstat(handle).st_mode):
            raise Unreadable(f"{relative}: is not a regular file")
        data = os.read(handle, READ_MOST + 1)
    except OSError:
        raise Unreadable(f"{relative}: cannot be read") from None
    finally:
        os.close(handle)
    if len(data) > READ_MOST:
        raise Unreadable(f"{relative}: is larger than 1 MiB")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise Unreadable(f"{relative}: is not UTF-8 text") from None
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", text):
        raise Unreadable(f"{relative}: is not text lines")
    return text


def tracked(root):
    """Every path Git tracks under root."""
    try:
        done = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, timeout=GIT_SECONDS,
                              stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        raise Unreadable("git could not list the tracked files") from None
    if done.returncode != 0:
        raise Unreadable("git could not list the tracked files")
    return {os.fsdecode(path) for path in done.stdout.split(b"\0") if path}


def is_test(path):
    return bool(TEST_NAME.fullmatch(path.rsplit("/", 1)[-1]))


def runs(workflow, files, problems):
    """{test file: where the workflow runs it} from the lines of exact form; the hiding keys go to problems."""
    found = {}
    job, step, indent, joined = "", 0, None, False
    for number, raw in enumerate(workflow.splitlines(), 1):
        continued, joined = joined, raw.rstrip().endswith("\\")
        if FOLDED.match(raw):
            problems.append(f"{WORKFLOW} line {number}: has a folded run: block, whose lines join into one command")
            continue
        if HIDING_KEY.match(raw):
            key = HIDING_KEY.match(raw)[1]
            problems.append(f"{WORKFLOW} line {number}: has a {key}: key, which can leave a red step unseen")
            continue
        if JOB.match(raw):
            job, step, indent = JOB.match(raw)[1], 0, None
            continue
        bullet = STEP.match(raw)
        if bullet and job and (indent is None or len(bullet[1]) == indent):
            indent, step = len(bullet[1]), step + 1
        line = raw.strip()
        if not line or line.startswith("#") or NAME_KEY.match(raw) or continued:
            continue
        if line.startswith("- "):
            line = line[2:].strip()
        if line.startswith("run:"):
            line = line[4:].strip()
        line = line.strip("| ")
        where = f"job {job or '(none)'}, step {step}"
        direct, discover = DIRECT.fullmatch(line), DISCOVER.fullmatch(line)
        if direct and direct[1] in files:
            found.setdefault(direct[1], f"{where}: python3 {direct[1]}")
        elif discover and not GLOB.search(discover[1] + discover[2]):
            path = f"{discover[1].rstrip('/')}/{discover[2]}"
            if path in files and "/" not in discover[2]:
                found.setdefault(path, f"{where}: unittest discover of {path}")
        for test, (command, tool, naming) in SELF_TESTS.items():
            if line == command and test in files:
                found.setdefault(test, f"{where}: {command}")
    return found


def not_run(text, files, problems):
    """{listed file: True} from the list; every entry that is not one exact tracked test file with a reason goes to
    problems."""
    listed = {}
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        place = f"{NOT_RUN} line {number}"
        if ": " not in line:
            problems.append(f"{place}: is not of the shape 'path: reason'")
            continue
        path, reason = (part.strip() for part in line.split(": ", 1))
        if GLOB.search(path):
            problems.append(f"{place}: names a pattern, not one file")
        elif path.endswith("/") or (path not in files and any(name.startswith(path + "/") for name in files)):
            problems.append(f"{place}: names a folder, not one file")
        elif path not in files:
            problems.append(f"{place}: {say(path)} is not a tracked file")
        elif not is_test(path):
            problems.append(f"{place}: {say(path)} is not a test_*.py file")
        elif len(reason) < REASON_LEAST:
            problems.append(f"{place}: {say(path)} has no reason, or one under {REASON_LEAST} characters")
        elif path in listed:
            problems.append(f"{place}: {say(path)} is listed twice")
        else:
            listed[path] = True
    return listed


def check(root):
    """(problems, table): the fixed sentences of every failure, and {test file: how it is run or listed}."""
    problems = []
    files = tracked(root)
    workflow = read(root, WORKFLOW)
    listing = read(root, NOT_RUN)
    if not re.search(r"^jobs:\s*$", workflow, re.M):
        raise Unreadable(f"{WORKFLOW}: is not a workflow with jobs")
    found = runs(workflow, files, problems)
    listed = not_run(listing, files, problems)
    table = {}
    for test in sorted(path for path in files if is_test(path)):
        command, tool, naming = SELF_TESTS.get(test, ("", "", ""))
        unnamed = False
        if test in found and tool:
            try:
                unnamed = naming not in read(root, tool)
            except Unreadable:
                unnamed = True
            if unnamed:
                del found[test]
        if test in found and test in listed:
            problems.append(f"{say(test)}: listed as not run, but the workflow runs it")
        elif test in found:
            table[test] = found[test]
        elif test in listed:
            table[test] = f"not run: listed in {NOT_RUN}"
        elif unnamed:
            problems.append(f"{say(test)}: {tool} no longer names it in its self-test, and it is not listed")
        elif command and command not in workflow:
            problems.append(f"{say(test)}: its self-test command is missing from the workflow, and it is not listed")
        else:
            problems.append(f"{say(test)}: is neither run by the workflow nor listed in {NOT_RUN}")
    return problems, table


def main(argv):
    root = Path(__file__).resolve().parents[1]
    table_wanted = False
    arguments = list(argv)
    while arguments:
        argument = arguments.pop(0)
        if argument == "--table":
            table_wanted = True
        elif argument == "--root" and arguments:
            root = Path(arguments.pop(0))
        else:
            print(USAGE, file=sys.stderr)
            return 2
    try:
        problems, table = check(root)
    except Unreadable as error:
        print(str(error))
        return 1
    for problem in problems:
        print(problem)
    if problems:
        return 1
    if table_wanted:
        for test, how in table.items():
            print(f"{test}\t{how}")
        return 0
    listed = sum(how.startswith("not run") for how in table.values())
    print(f"every test file is run or listed: {len(table) - listed} run, {listed} listed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
