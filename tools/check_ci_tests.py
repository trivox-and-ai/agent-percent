#!/usr/bin/env python3
"""CI accounts for every committed test file (AP-62).

A test file is any path Git tracks whose last part matches `test_*.py`; that name is the only way this tool finds tests.
Each one must be positively accounted for, on an allow-list of shapes known to be good, and everything else is denied:

- run by `.github/workflows/ci.yml`, where it counts only when all of these hold:
  - the workflow's top-level keys are only `name:`, `on:`, `permissions:` and `jobs:`, and `on:` is exactly
    `pull_request:` (bare), `push:` with `branches: [main]` and, if wanted, a bare `workflow_dispatch:`, so the test
    runs on every pull request and every push to main;
  - its job has only the keys `runs-on: ubuntu-...`, `timeout-minutes: N` and `steps:`, and no other (`if:`, `env:`,
    `strategy:`, `container:`, ...). No `needs:` either, not even on a test job: a job that needs another is skipped
    when that one fails or is skipped, and allowing it would make this guard check every needed job's shape as well,
    for an order that `ci.yml` does not need;
  - every step of that job, before and after the test, is known: `uses: actions/checkout@v4` with no `with:`, or a
    `run:` whose whole value is one plain line `python3 [-B] <tracked .py path> [plain words]` or the discover form
    below; a step may have a `name:` of one plain line and no other key (no `env:`, no `shell:`, no `if:`);
  - its own step's whole `run:` value is exactly one of `python3 <path>`, `python3 -B <path>`,
    `python3 -m unittest discover -s <folder> -p <name>` (no glob character in either), or one of the self-test commands
    below, whose tool must still name the file in its own source; or
- listed with a reason of at least 20 characters in `.github/ci-not-run.txt`, one exact tracked path per entry.

So a test line inside a multi-line `run: |` or `run: >` block never counts, whatever the shell around it does
(`exit 0`, `false`, `set +e`, a function or alias named `python3`, a heredoc, a quoted string, `if false`): a block that
names a test file fails outright with a fixed sentence, and so does a job that names a test but is not of the shape
above. Anything else on a run line (`echo`, `|| true`, `;`, `&`, a trailing `#`, a longer path) leaves the step unknown
and the job uncounted. A `continue-on-error:`, `if:` or `shell:` key anywhere in the workflow fails outright. A list
entry that does not exist, is not tracked, is a folder or a pattern, has a short reason or is also run fails as well. A
file that cannot be read (missing, not UTF-8, not a regular file, a link, a pipe) is a failure, never a wait: the list
is this guard's own policy, so missing means deny. When a job goes uncounted and one of its steps is `python3 [-B] <path>`
for a path that exists in the tree but is not tracked, a fixed sentence says to stage it before the job's files are
named (AP-63 retro, proposal 4); the check stays as strict.

Not in scope: what the repository's own code does when a counted step runs it (a tool run before a test could change the
tree; that code is reviewed like any other), test code under other names, among them the `seen_to_fail*.py` scripts,
which prove that tests can fail and are run by hand (AP-62's plan decision, ruling 5; AP-36 owns where a full regression
runs), a test function that is never collected, and whether GitHub requires the job's check before a merge.

Prints repository paths of test files, job names and fixed sentences only, never a line of the workflow or the list, an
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
HIDING_KEY = re.compile(r"^\s*(?:-\s+)?[\"']?(continue-on-error|if|shell)[\"']?\s*:")
KEY = re.compile(r"(- )?([A-Za-z][A-Za-z0-9_-]*):(?: (.*))?")
BLOCK = re.compile(r"^( *)(?:- )?run:\s*[|>]")
TOP_KEYS = ("name", "on", "permissions", "jobs")
JOB = re.compile(r"[A-Za-z0-9_-]+")
RUNNER = re.compile(r"ubuntu-[a-z0-9.]+")
MINUTES = re.compile(r"[0-9]+")
NAME_VALUE = re.compile(r"[A-Za-z0-9(][^#:]*")
CHECKOUT = "actions/checkout@v4"
PERMISSION = re.compile(r"[a-z-]+: (?:read|write|none)")
TRIGGERS = {"pull_request": [], "push": ["branches: [main]"]}
RUN = re.compile(r"python3(?: -B)? ([A-Za-z0-9._/-]+\.py)((?: [A-Za-z0-9_-]+)*)")
DISCOVER = re.compile(r"python3 -m unittest discover -s (\S+) -p (\S+)")
SHAPE = f"{WORKFLOW}: is not of the shape this guard reads"
UNTRACKED = "named by ci.yml but not tracked by Git; stage it"
MULTI_LINE = ("a multi-line run: block names a test, and a test counts only as the whole one-line run: value of its "
              "own step")
ON_SHAPE = ("the on: block is not exactly a bare pull_request:, push: to branches [main] and at most a bare "
            "workflow_dispatch:, so a test may not run on every pull request and every push to main")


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


def lines(workflow):
    """[(number, indent, text)] of the lines that are neither blank nor a comment."""
    kept = []
    for number, raw in enumerate(workflow.splitlines(), 1):
        text = raw.rstrip()
        body = text.lstrip(" ")
        if body and not body.startswith("#"):
            kept.append((number, len(text) - len(body), body))
    return kept


def sections(rows, problems):
    """{top-level key: (its value, [(number, indent, text)] under it)}; any other top-level line goes to problems."""
    found, current = {}, None
    for number, indent, text in rows:
        key = KEY.fullmatch(text)
        if text.startswith("\t"):
            problems.append(f"{WORKFLOW} line {number}: is indented with a tab")
            current = None
        elif indent == 0 and key and not key[1] and key[2] in TOP_KEYS and key[2] not in found:
            current = found[key[2]] = (key[3] or "", [])
        elif indent == 0:
            problems.append(f"{WORKFLOW} line {number}: is not one of the top-level keys name, on, permissions and "
                            "jobs, each once")
            current = None
        elif current is not None:
            current[1].append((number, indent, text))
    return found


def triggers(value, rows):
    """True when on: is exactly a bare pull_request:, a push: to branches [main], at most a bare workflow_dispatch:."""
    if value:
        return False
    seen, under = {}, None
    for number, indent, text in rows:
        key = KEY.fullmatch(text)
        if indent == 2 and key and not key[1] and not key[3] and key[2] in (*TRIGGERS, "workflow_dispatch"):
            if key[2] in seen:
                return False
            under = seen[key[2]] = []
        elif indent == 4 and under is not None:
            under.append(text)
        else:
            return False
    return all(seen.get(name) == children for name, children in TRIGGERS.items()) and not seen.get("workflow_dispatch")


def forms(value):
    """(run, discover): the match of each known form, None unless the whole run: value has that form."""
    return RUN.fullmatch(value), DISCOVER.fullmatch(value)


def tracked_path(path, files):
    """The tracked path a run: value names, or None."""
    return path if path in files else None


def known_run(value, files):
    """True when a run: value is one plain line of a known form: a self-test command, a tracked .py file run by python3,
    or discover."""
    run, discover = forms(value)
    if any(value == command for command, _, _ in SELF_TESTS.values()):
        return True
    return bool((run and tracked_path(run[1], files)) or (discover and not GLOB.search(discover[1] + discover[2])))


def untracked_runs(rows, files, root):
    """The paths that a step's run: value `python3 [-B] <path>` names, that exist in the tree but are not tracked."""
    named = []
    for _, _, text in rows:
        key = KEY.fullmatch(text)
        run = RUN.fullmatch(key[3] or "") if key and key[2] == "run" else None
        if not run or run[2] or run[1] in files or run[1] in named:
            continue
        path = run[1]
        if PLAIN_PATH.fullmatch(path) and ".." not in path.split("/") and os.path.lexists(root / path):
            named.append(path)
    return named


def job_steps(rows, files):
    """(None, [(step number, run value)]) for a job of the counted shape, else ((line number, why), [])."""
    keys, steps, in_steps = set(), [], False
    for number, indent, text in rows:
        key = KEY.fullmatch(text)
        if indent == 4:
            in_steps = False
            if not key or key[1] or key[2] in keys:
                return (number, "a line of it is not a job key"), []
            name, value = key[2], key[3] or ""
            keys.add(name)
            if name == "needs":
                return (number, "it has a needs: key, which skips it when another job fails"), []
            if name == "steps" and not value:
                in_steps = True
            elif not ((name == "runs-on" and RUNNER.fullmatch(value)) or
                      (name == "timeout-minutes" and MINUTES.fullmatch(value))):
                return (number, "it has a key other than runs-on, timeout-minutes and steps, or another value"), []
        elif in_steps and indent == 6 and key and key[1]:
            steps.append((number, {key[2]: key[3] or ""}))
        elif in_steps and indent == 8 and key and not key[1] and steps and key[2] not in steps[-1][1]:
            steps[-1][1][key[2]] = key[3] or ""
        else:
            return (number, "a line of it is not a step key of one plain line"), []
    counted = []
    for place, (number, step) in enumerate(steps, 1):
        rest = {key: value for key, value in step.items() if key != "name"}
        if "name" in step and not NAME_VALUE.fullmatch(step["name"]):
            return (number, "a step name is not one plain line"), []
        if rest == {"uses": CHECKOUT}:
            continue
        if list(rest) != ["run"] or not known_run(rest["run"], files):
            return (number, "a step is not a checkout or one plain line that runs python3"), []
        counted.append((place, rest["run"]))
    return None, counted


def names_a_test(texts, files):
    """True when the texts name a tracked test file (by its file name) or a self-test command."""
    names = {path.rsplit("/", 1)[-1] for path in files if is_test(path)} | {c for c, _, _ in SELF_TESTS.values()}
    return any(name in text for text in texts for name in names)


def blocks(workflow, files, problems):
    """Every multi-line run: block (| or >) that names a test file goes to problems."""
    raws = workflow.splitlines()
    for number, raw in enumerate(raws, 1):
        start = BLOCK.match(raw)
        if not start:
            continue
        inside = []
        for line in raws[number:]:
            if line.strip() and len(line) - len(line.lstrip(" ")) <= len(start[1]):
                break
            inside.append(line)
        if names_a_test(inside, files):
            problems.append(f"{WORKFLOW} line {number}: {MULTI_LINE}")


def runs(workflow, files, problems, root):
    """{test file: where the workflow runs it}, from the steps of the counted shape only; the rest goes to problems."""
    for number, raw in enumerate(workflow.splitlines(), 1):
        if HIDING_KEY.match(raw):
            key = HIDING_KEY.match(raw)[1]
            problems.append(f"{WORKFLOW} line {number}: has a {key}: key, which can leave a red step unseen")
    blocks(workflow, files, problems)
    top = sections(lines(workflow), problems)
    if "on" not in top or not triggers(*top["on"]):
        problems.append(f"{WORKFLOW}: {ON_SHAPE}")
    value, rows = top.get("permissions", ("", []))
    if value or not all(indent == 2 and PERMISSION.fullmatch(text) for _, indent, text in rows):
        if value not in ("read-all", "write-all") or rows:
            problems.append(f"{WORKFLOW}: the permissions: block is not of a known shape")
    if top.get("name", ("", []))[1]:
        problems.append(f"{WORKFLOW}: the name: key is not one plain line")
    value, rows = top.get("jobs", ("", []))
    jobs, job = {}, None
    for number, indent, text in rows:
        key = KEY.fullmatch(text)
        if indent == 2 and key and not key[1] and not key[3] and JOB.fullmatch(key[2]) and key[2] not in jobs:
            job = jobs[key[2]] = []
        elif indent == 2 or job is None:
            problems.append(f"{WORKFLOW} line {number}: is not a job of the shape this guard reads")
            job = None
        else:
            job.append((number, indent, text))
    if value:
        problems.append(SHAPE)
    found = {}
    for name, rows in jobs.items():
        why, counted = job_steps(rows, files)
        if why:
            for path in untracked_runs(rows, files, root):
                problems.append(f"{say(path)}: {UNTRACKED}")
            if names_a_test([text for _, _, text in rows], files):
                problems.append(f"{WORKFLOW} line {why[0]}: job {name} names a test, but {why[1]}")
            continue
        for step, command in counted:
            where = f"job {name}, step {step}"
            run, discover = forms(command)
            path = tracked_path(run[1], files) if run and not run[2] else None
            if path:
                found.setdefault(path, f"{where}: python3 {path}")
            elif discover and not GLOB.search(discover[1] + discover[2]):
                path = f"{discover[1].rstrip('/')}/{discover[2]}"
                if path in files and "/" not in discover[2]:
                    found.setdefault(path, f"{where}: unittest discover of {path}")
            for test, (self_test, tool, naming) in SELF_TESTS.items():
                if command == self_test and test in files:
                    found.setdefault(test, f"{where}: {self_test}")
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
    found = runs(workflow, files, problems, root)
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
