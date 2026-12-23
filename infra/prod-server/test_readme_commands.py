"""Every command of infra/prod-server/README.md, run against test values: none may print a public name or a home path (AP-43).

The commands are read in three shapes (AP-45): lines of indented blocks (four spaces or more, joined at a trailing
backslash, comments cut), lines of fenced blocks, and inline code spans of the prose. Each one is either run in order in
a temporary home, with the stubs of test_checks.py for curl, systemctl, journalctl and uname, or stands on an explicit
list below (RULES, PROSE) with the reason it is not run or prints nothing private; one word that names no script is not
a command. Anything else fails the test, so a command added to the README must be classified here, and an entry that
matches nothing fails too. A README that is missing, not a regular file, not UTF-8 or holds no command fails plainly. After each run, neither the test name nor the test home may be in its output.
Every path the test uses lies under its temporary home, which it builds itself: `~` and $HOME mean that home in the test
and in every command it runs, never the home of whoever runs the test (on the server that is the live show's clone). A
test of its own fails if a command would run, or name a path, outside the temporary folder.
PROD_SERVER_DIR names another folder (a broken copy of the README and the scripts): that is how a check is seen to fail.
"""
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_checks import BOUND, HOSTNAME_FAKE, NAME, SCRIPTS, SHAPES, bounded, make_shape, stub_environment, story  # noqa: E402

ROOT = HERE.parent.parent
README = SCRIPTS / "README.md"
HOOK = ROOT / ".claude" / "hooks" / "show_checkout.py"
SHOW = "~/show/agent-percent"
WORK = "~/work/agent-percent"

# What the stand-in ends: the unit test reads the cutover's text, it does not do a cutover.
SILENT_SHOW_CHECKOUT = ("its output names the home folder as `~` (home_relative), which test_show_checkout.py asserts for "
                        "every run; it changes a clone and a service, so it is never run here")

# (pattern, kind, reason or None). run: executed against the stand-in; silent: not run, with the reason it prints
# neither the name nor a home path; assign: sets a shell variable for the lines after it; step: a change the README makes
# to the stand-in (the pull), done by the test; cd: changes the folder of the lines after it.
RULES = [
    (r"~/show/agent-percent/infra/prod-server/show-checkout( <commit>| --move-from ~/work/agent-percent)?", "silent", SILENT_SHOW_CHECKOUT),
    (r"git -C ~/work/agent-percent show origin/main:infra/prod-server/show-checkout \| sh -s", "silent", SILENT_SHOW_CHECKOUT),
    (r"git -C ~/show/agent-percent show origin/main:infra/prod-server/show-checkout \| sh -s -- 31feace", "silent", SILENT_SHOW_CHECKOUT),
    (r"echo '\{\"tool_name\":\"Edit\".*", "run", None),
    (r"U=~/\.config/systemd/user", "assign", None),
    (r"ROLLBACK=31feace", "assign", None),
    (r"systemctl --user cat agent-percent-show \| grep \^Exec", "run", None),
    (r"\[ -[ed] [^\]]+ \]; echo \$\?", "run", None),
    (r"git -C ~/work/agent-percent fetch --quiet origin main", "silent", "--quiet: it prints only a failure, and git's failure text names the remote, not a path"),
    (r"(~/show/agent-percent/|)services/runner/show (check|status)", "silent", "one line each: the guard's verdict with a hash, the state of the page and the agent, the lab's load; no path or name"),
    (r"git -C ~/show/agent-percent merge-base --is-ancestor \"?\$ROLLBACK\"? origin/main; echo \$\?", "run", None),
    (r"git -C ~/show/agent-percent merge-base --is-ancestor HEAD origin/main; echo \$\?", "run", None),
    (r"cp -p \$U/agent-percent-show.service \$U/agent-percent-show.service.before-AP-41", "silent", "cp prints nothing when it works"),
    (r"\( while sleep 1; do echo .* > /tmp/cutover-page.log 2>&1 & watcher=\$!", "silent", "the loop writes only into the log file"),
    (r"until curl -s -o /dev/null http://127.0.0.1:8018/; do sleep 1; done; sleep 2; kill \$watcher", "silent", "curl is silent and its output goes nowhere"),
    (r"~/show/agent-percent/infra/prod-server/downtime /tmp/cutover-page.log", "run", None),
    (r"tr '\\0' ' ' < /proc/\$\(cat ~/show/agent-percent/services/runner/results/(page|agent)\.pid\)/cmdline( \| sed \"s#\$HOME#~#g\")?; echo", "run", None),
    (r"git -C ~/show/agent-percent (config --local agent-percent\.checkout|status --porcelain|rev-parse --short HEAD)", "run", None),
    (r"git status --porcelain", "run", None),
    (r"git -C ~/work/agent-percent worktree list( \| sed \"s#\$HOME#~#g\")?", "run", None),
    (r"git -C ~/work/agent-percent pull --ff-only", "step", "git's summary names files relative to the repository and the public repository's address; the test makes the hook file appear, as the pull does"),
    (r"~/work/agent-percent/services/runner/show think 0; echo \$\?", "run", None),
    (r"~/show/agent-percent/services/runner/show think 0 >/dev/null 2>&1 &", "silent", "its output goes nowhere"),
    (r"sleep 2", "silent", "no output"),
    (r"kill \$\(cat ~/show/agent-percent/services/runner/results/agent\.pid\)", "run", None),
    (r"curl -s -o /dev/null -w '%\{http_code\}\\n' http://127\.0\.0\.1:8018/", "run", None),
    (r"~/show/agent-percent/infra/prod-server/public-check", "run", None),
    (r"cd ~/show/agent-percent", "cd", None),
    (r"nice python3 (-m unittest services/runner/test_show\.py|infra/prod-server/test_show_checkout\.py)", "silent", "a passing test run prints dots and a count; both suites are in CI"),
    (r"~/show/agent-percent/infra/prod-server/results-check ~/work/agent-percent/services/runner/results ~/show/agent-percent/services/runner/results", "run", None),
    (r"~/show/agent-percent/infra/prod-server/deploy( <commit>| health| brief| install)?", "silent",
     "fixed words, short commits and `~` only; test_deploy.py plants known values in every input and scans every output, "
     "the install's too (AP-24); it changes a clone and services, so it is never run here"),
    (r"systemctl --user list-timers agent-percent-deploy\.timer agent-percent-monitor\.timer", "silent",
     "unit names and times only"),
    (r"loginctl show-user \"\$\(id -u\)\" --property=Linger", "silent", "one line, Linger=yes or Linger=no; the user is named by number"),
    # prose that tells the reader to run a check of the show's checkout: run there (in_the_test_home)
    (r"infra/prod-server/(public-check|show-log)", "run", None),
]

NAMED = "named in prose as what a step or a script does; the README does not tell the reader to run it here"
SCRIPT = "the name of a script, not a command line: the line that runs it is in a block or is run above"
PLACEHOLDER = "has a placeholder: the command that is run is the one in a block, with real values"
FRAGMENT = "a fragment that is not a command: an option, a header, a body or a message the scripts print"

# Inline code spans and fenced lines that are not run: each by its exact text, with its reason (kind named, script,
# placeholder, fragment or silent). A single word with no space that is not a script of infra/prod-server/ or
# services/runner/ is not a command and needs no entry (not_a_command). An entry that matches nothing fails the test.
PROSE = [
    ("show think", "named", NAMED),
    ("show check", "named", NAMED),
    ("show stop", "named", NAMED),
    ("show start", "named", NAMED),
    ("services/runner/guard", "script", SCRIPT),
    ("show-checkout", "script", SCRIPT),
    ("results-check", "script", SCRIPT),
    ("deploy", "script", SCRIPT),
    ("public-check", "script", SCRIPT),
    ("downtime", "script", SCRIPT),
    ("infra/prod-server/public-name", "script", "the helper of public-check and show-log; never run by a person"),
    ("git show origin/main:infra/prod-server/show-checkout | sh -s -- [arguments]", "placeholder", PLACEHOLDER),
    ("--move-from <old checkout>", "fragment", FRAGMENT),
    ("show-checkout --move-from", "named", "the cutover's step 3 runs it in its block; the README says it is not repeated"),
    ("git -C ~/show/agent-percent show origin/main:infra/prod-server/show-checkout | sh -s", "silent", SILENT_SHOW_CHECKOUT),
    ("git ls-remote", "named", "what the deploy's timer runs by itself"),
    ("deploy auto", "named", "what the deploy's timer runs by itself"),
    ("deploy brief", "named", "the admin session's start runs it; the rule for deploy above says what it prints"),
    ("deploy install", "named", "the install block runs it as ~/show/agent-percent/infra/prod-server/deploy install"),
    ("git diff --no-renames --name-only -z", "named", "what the deploy runs inside; not a step of a person"),
    ("monitor.py allows-build", "named", "what the deploy asks the monitor; not a step of a person"),
    ("docker image prune --filter label=agent-percent.project=1", "named", "what the deploy runs after a pass"),
    ("--filter label=agent-percent.project=1", "fragment", FRAGMENT),
    ("X-Agent-Percent: page", "fragment", FRAGMENT),
    ('{"updating": true}', "fragment", FRAGMENT),
    ("systemctl --user disable --now agent-percent-deploy.timer agent-percent-monitor.timer agent-percent-board-status.timer "
     "agent-percent-devstate.timer", "silent", "it stops units; never run here"),
    ("systemctl --user disable --now agent-percent-devstate.timer", "silent",
     "it stops the development state's timer for good (AP-77); never run here"),
    ("tools/devstate.py export", "named", "what the development state's timer runs by itself (AP-25, AP-77)"),
    ("systemctl --user cat", "named", "named as a command nobody runs on the exporter's unit: it would print the drop-in"),
    ("show -p Environment", "fragment", "named as a command nobody runs on the exporter's unit: it would print the drop-in"),
    ("enable --now", "fragment", "part of the call by which the deploy switches a new timer on (AP-68)"),
    ("systemctl --user edit", "named", "the README names it as the place for a lasting change of a unit; it opens an editor"),
    ("infra/prod-server/downtime <log>", "placeholder", PLACEHOLDER),
    ("infra/prod-server/results-check <old> <new>", "placeholder", PLACEHOLDER),
    ("infra/prod-server/show-log [lines]", "placeholder", "has a placeholder: the same script is run without it from prose"),
    ("name not set", "fragment", FRAGMENT),
    ("clock stepped back N times", "fragment", FRAGMENT),
    ("still down", "fragment", FRAGMENT),
    ("FAILED unreadable", "fragment", FRAGMENT),
    ("FAILED not a regular file", "fragment", FRAGMENT),
    ("sh -c", "fragment", "part of the hook's command, which the block below runs whole"),
]


def scripts():
    """The names of the executables under infra/prod-server/ and services/runner/: a span of one of them is a command."""
    names = set()
    for folder in (SCRIPTS, ROOT / "services" / "runner"):
        for path in folder.iterdir():
            if path.is_file() and os.access(path, os.X_OK):
                names.add(path.name)
    return names


def not_a_command(text, executables):
    """One word with no space that names no script."""
    return not re.search(r"\s", text) and Path(text).name not in executables


def classify(command, executables):
    """(group, index, kind, reason): group rules, prose or word; (None, None, None, None) when nothing lists it."""
    for index, (pattern, kind, reason) in enumerate(RULES):
        if re.fullmatch(pattern, command):
            return "rules", index, kind, reason
    for index, (text, kind, reason) in enumerate(PROSE):
        if command == text:
            return "prose", index, kind, reason
    if not_a_command(command, executables):
        return "word", None, "word", "one word that names no script"
    return None, None, None, None


class Unreadable(AssertionError):
    pass


def readme_text(path=None):
    """The README's text; a plain failure, never a wait or an empty pass, when it is not a regular file of UTF-8 text."""
    path = path or README
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError:
        raise Unreadable(f"{path.name} cannot be read: it is missing or a link to nowhere") from None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise Unreadable(f"{path.name} is not a regular file")
        with os.fdopen(os.dup(fd), "rb") as file:
            data = file.read()
    finally:
        os.close(fd)
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise Unreadable(f"{path.name} is not UTF-8 text") from None


def readme_commands(path=None):
    """The (line, command) pairs of the README: lines of indented and fenced blocks, and inline code spans."""
    lines = readme_text(path).splitlines()
    found = block_commands(lines) + fenced_commands(lines) + span_commands(lines)
    if not found:
        raise Unreadable("no command found in the README: the reader reads nothing")
    return sorted(found, key=lambda pair: pair[0])


def fenced(lines):
    """The numbers (from 1) of the lines inside a fenced block, and of its fences."""
    inside, fence, numbers = set(), None, set()
    for number, line in enumerate(lines, 1):
        mark = re.match(r" {0,3}(`{3,}|~{3,})", line)
        if fence is None and mark:
            fence = mark[1]
            numbers.add(number)
        elif fence is not None:
            numbers.add(number)
            if line.strip().startswith(fence[0] * len(fence)) and not line.strip().strip(fence[0]):
                fence = None
            else:
                inside.add(number)
    return inside, numbers


def fenced_commands(lines):
    inside, _ = fenced(lines)
    found = []
    for number in sorted(inside):
        text = lines[number - 1].strip()
        if text and not text.startswith("#"):
            found.append((number, re.sub(r"\s+#\s.*$", "", re.sub(r"^\$ ", "", text))))
    return found


def span_commands(lines):
    """Inline code spans of the prose (every line that is not in a block), a span over two lines read as one."""
    _, fences = fenced(lines)
    prose = [(n, line) for n, line in enumerate(lines, 1) if n not in fences and not line.startswith("    ")]
    found, start, text = [], None, ""
    for number, line in prose + [(0, "")]:
        if not line.strip() or number == 0:  # a paragraph ends at a blank line
            for match in re.finditer(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)", text, re.S):
                span = match[2].replace("\n", " ")
                if span.startswith(" ") and span.endswith(" ") and span.strip():
                    span = span[1:-1]
                found.append((start + text[:match.start()].count("\n"), span))
            start, text = None, ""
            continue
        if start is None:
            start, text = number, line
        else:
            text += "\n" + line
    return found


def block_commands(lines):
    """The (line, command) pairs of the indented blocks: four spaces or more, joined at a trailing backslash."""
    found, joined, start = [], None, 0
    for number, line in enumerate(lines, 1):
        if joined is not None:
            joined += " " + line.strip().rstrip("\\").rstrip()
            if not line.rstrip().endswith("\\"):
                found.append((start, joined))
                joined = None
            continue
        text = line.strip()
        if not line.startswith("    ") or not text or text.startswith("#"):
            continue
        if line.rstrip().endswith("\\"):
            joined, start = text.rstrip("\\").rstrip(), number
        else:
            found.append((number, text))
    return [(number, re.sub(r"\s+#\s.*$", "", command)) for number, command in found]


def expand_home(text, home):
    """`~` at the start of a word and $HOME / ${HOME} read as the given home, as the shell does with HOME set to it."""
    text = re.sub(r"(?<![\w$~])~(?=[/\s'\")]|$)", str(home), text)
    return text.replace("${HOME}", str(home)).replace("$HOME", str(home))


ALLOWED_OUTSIDE = ("/dev/null", "/proc/")


def paths_outside(command, cwd, root, variables):
    """What a command would touch outside the temporary folder: its working directory, or an absolute path in it."""
    expanded = expand_home(command, variables["HOME"])
    for name, value in variables.items():
        expanded = expanded.replace(f"${name}", value)
    found = [] if Path(cwd).resolve().is_relative_to(root) else [f"working directory {cwd}"]
    for word in expanded.split():
        if "://" in word:
            continue
        for path in re.findall(r"(?:^|(?<=['\"<>=#(]))(/[\w./-]*)", word):
            if not path.startswith(ALLOWED_OUTSIDE) and not Path(path).resolve().is_relative_to(root):
                found.append(path)
    return found


def git(*args, cwd):
    subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.org", *args], cwd=cwd, check=True,
                   capture_output=True, env={"PATH": os.environ["PATH"], "HOME": str(cwd), "GIT_CONFIG_NOSYSTEM": "1"})


class ReadmeCommandsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.home = self.root / "home" / "testuser"
        self.home.mkdir(parents=True)
        self.env = stub_environment(self.root, self.home)
        (self.home / "show.env").write_text(f"AGENT_PERCENT_HOST={NAME}\n")
        self.build_standin()

    def build_standin(self):
        runner = ROOT / "services" / "runner"
        old, show = self.home / "work" / "agent-percent", self.home / "show" / "agent-percent"
        for folder in (old, show):
            (folder / "services" / "runner").mkdir(parents=True)
            (folder / ".gitignore").write_text("services/runner/results*/\n")
            for name in ("show", "guard"):
                shutil.copy(runner / name, folder / "services" / "runner" / name)
            git("init", "--quiet", "--initial-branch=main", cwd=folder)
        (show / "infra" / "prod-server").mkdir(parents=True)
        for name in ("public-check", "public-name", "downtime", "results-check", "show-log"):
            shutil.copy(SCRIPTS / name, show / "infra" / "prod-server" / name)
        for folder in (old, show):
            git("add", ".", cwd=folder)
            git("commit", "--quiet", "-m", "test", cwd=folder)
        git("update-ref", "refs/remotes/origin/main", "HEAD", cwd=show)
        git("config", "--local", "agent-percent.checkout", "show", cwd=show)
        text = story(1678)
        for folder, extra in ((old, ""), (show, '{"id": 99999, "better": false}\n' * 500)):
            results = folder / "services" / "runner" / "results"
            results.mkdir()
            (results / "story.jsonl").write_text(text + extra)
            (results / "best.json").write_text(json.dumps({"id": 3, "time": None, "reached": [["blue key", 26.46]]}))
        (self.home / "probe.log").write_text("10:00:01 200\n10:00:02 000\n10:00:04 200\n")
        # processes whose command lines name the home folder, as the show's page and agent do on the server
        for part, program in (("page", "live/serve.py"), ("agent", "agent/agent.py --ideas 0")):
            process = subprocess.Popen(["python3", "-c", "import time; time.sleep(60)",
                                        f"{show}/services/runner/{program}"])
            self.addCleanup(process.wait)
            self.addCleanup(process.kill)
            (show / "services" / "runner" / "results" / f"{part}.pid").write_text(f"{process.pid}\n")
        time.sleep(0.2)

    def in_the_test_home(self, command):
        if command.startswith("infra/prod-server/"):  # prose names the checks of the show's checkout from its top
            command = f"{SHOW}/{command}"
        return command.replace("/tmp/cutover-page.log", str(self.home / "probe.log"))

    def classify(self, command):
        group, index, kind, reason = classify(command, scripts())
        return (index if group == "rules" else None), (kind if group == "rules" else None), reason

    def test_every_command_of_the_readme_is_run_clean_or_listed_with_its_reason(self):
        variables = dict(self.env)
        folder = self.home
        unlisted, leaked, used, prose = [], [], set(), set()
        executables = scripts()
        for number, command in readme_commands():
            group, index, kind, _ = classify(command, executables)
            if group is None:
                unlisted.append(f"line {number}: {command}")
                continue
            if group == "prose":
                prose.add(index)
            if group != "rules":
                continue
            used.add(index)
            if kind == "assign":
                name, value = command.split("=", 1)
                variables[name] = expand_home(value, self.home)
            elif kind == "cd":
                folder = Path(expand_home(command.split(" ", 1)[1], self.home))
            elif kind == "step":
                target = self.home / "work" / "agent-percent" / ".claude" / "hooks"
                target.mkdir(parents=True)
                shutil.copy(HOOK, target / "show_checkout.py")
            elif kind == "run":
                command = self.in_the_test_home(command)
                outside = paths_outside(command, folder, self.root.resolve(), variables)
                self.assertEqual(outside, [], f"line {number}: {command} reaches outside the temporary folder")
                done = subprocess.run(["sh", "-c", command], cwd=folder, env=variables, capture_output=True, text=True,
                                      timeout=60)
                output = done.stdout + done.stderr
                for private in (NAME, HOSTNAME_FAKE, str(self.home), str(self.root)):
                    if private in output:
                        leaked.append(f"line {number}: {command}\n    prints {private.replace(str(self.root), '<test root>')}")
                if command.startswith("echo '{\"tool_name\""):
                    hook = (self.home / "work" / "agent-percent" / ".claude" / "hooks" / "show_checkout.py").exists()
                    self.assertEqual(done.stdout, "2\n" if hook else "0\n", f"line {number}: the hook command")
        self.assertEqual(unlisted, [], "a command of the README that is neither run nor listed with a reason")
        self.assertEqual(leaked, [], "a command of the README prints the public name or the home folder")
        self.assertEqual(sorted(set(range(len(RULES))) - used), [],
                         "a rule matches no line of the README: a command was removed or reworded")
        self.assertEqual([PROSE[i][0] for i in sorted(set(range(len(PROSE))) - prose)], [],
                         "an entry of PROSE matches nothing the README holds: it was removed or reworded, or not read")

    def test_every_command_runs_and_names_paths_inside_the_temporary_folder_only(self):
        root = self.root.resolve()
        variables = dict(self.env, U=expand_home("~/.config/systemd/user", self.home))
        self.assertEqual(paths_outside("git -C ~/show/agent-percent status --porcelain", self.home, root, variables), [])
        for broken, folder in (("git status --porcelain", Path.home()),
                               ("git -C /home/someone/show/agent-percent status", self.home),
                               ("cat /etc/passwd", self.home),
                               ("$U/x ~other/y /var/log/z", root.parent)):
            self.assertNotEqual(paths_outside(broken, folder, root, variables), [], broken)
        # and every command of the README, as the run test sees it, stays inside (the home is the test's, not the user's)
        folder = self.home
        for number, command in readme_commands():
            index, kind, _ = self.classify(command)
            if index is None:
                continue  # prose that is not run, and words: never run, so no path to reach
            if kind == "cd":
                folder = Path(expand_home(command.split(" ", 1)[1], self.home))
            self.assertEqual(paths_outside(self.in_the_test_home(command), folder, root, variables), [], f"line {number}: {command}")
        self.assertTrue(str(folder).startswith(str(root)))
        done = subprocess.run(["python3", "-c", "from pathlib import Path; import os; print(Path.home(), os.path.expanduser('~'), "
                               "os.environ['HOME'])"], env=self.env, capture_output=True, text=True)
        self.assertEqual(done.stdout.split(), [str(self.home)] * 3)

    def test_the_readme_holds_no_home_path_and_no_address_but_the_repository_and_this_computer(self):
        text = readme_text()
        self.assertNotIn("/home/", text)
        for address in re.findall(r"https?://[^\s'\"`)>]+", text):
            self.assertRegex(address, r"^(https://github\.com/trivox-and-ai/|http://127\.0\.0\.1[:/])", address)

    def test_the_hook_command_of_the_readme_is_the_one_of_settings(self):
        settings = json.loads((ROOT / ".claude" / "settings.json").read_text())
        commands = []

        def walk(node):
            if isinstance(node, dict):
                if isinstance(node.get("command"), str) and "show_checkout.py" in node["command"]:
                    commands.append(node["command"])
                for value in node.values():
                    walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)

        walk(settings)
        self.assertEqual(len(commands), 1, commands)
        lines = [command for _, command in readme_commands() if command.startswith("echo '{\"tool_name\"")]
        self.assertEqual(len(lines), 3, "the check section and the two proofs of item 1")
        for line in lines:
            self.assertIn(f"sh -c '{commands[0]}'", line)



class ReaderTest(unittest.TestCase):
    """The reader reads every shape of a command, and a README it cannot read fails the test plainly (AP-45)."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_a_command_in_prose_or_a_fenced_block_is_read_and_must_be_listed(self):
        broken = self.root / "README.md"
        broken.write_text(readme_text() + "\nAlso run `systemctl --user stop agent-percent-show` and\n"
                          "`journalctl --user -u agent-percent-show`, then:\n\n```\n$ curl https://x.example.org/\n```\n")
        found = dict((command, number) for number, command in readme_commands(broken))
        added = ["systemctl --user stop agent-percent-show", "journalctl --user -u agent-percent-show",
                 "curl https://x.example.org/"]
        for command in added:
            self.assertIn(command, found)
        executables = scripts()
        unlisted = [c for _, c in readme_commands(broken) if classify(c, executables)[0] is None]
        self.assertEqual(unlisted, added, "the three added commands, and nothing else, are unlisted")
        self.assertIn(("deploy install", "prose"), [(c, classify(c, executables)[0]) for _, c in readme_commands()])

    def test_every_prose_entry_has_a_kind_and_a_reason(self):
        for text, kind, reason in PROSE:
            self.assertIn(kind, ("named", "script", "placeholder", "fragment", "silent"), text)
            self.assertTrue(reason and reason.strip(), f"{text}: no reason")
        for pattern, kind, reason in RULES:
            self.assertTrue(kind == "run" or kind in ("assign", "cd") or (reason and reason.strip()), pattern)
        self.assertEqual(len({text for text, _, _ in PROSE}), len(PROSE), "an entry twice")

    def test_a_one_word_span_is_a_command_when_it_names_a_script(self):
        executables = scripts()
        for word in ("deploy", "downtime", "services/runner/guard", "~/show/agent-percent/infra/prod-server/show-log"):
            self.assertFalse(not_a_command(word, executables), word)
        for word in ("show.env", "--fresh", "best.json", "agent-percent-show"):
            self.assertTrue(not_a_command(word, executables), word)

    def test_a_readme_of_any_wrong_shape_fails_plainly_and_never_waits(self):
        path = self.root / "README.md"
        script = ("import sys; sys.path.insert(0, sys.argv[1]); from pathlib import Path\n"
                  "import test_readme_commands as t\n"
                  "try:\n    t.readme_commands(Path(sys.argv[2]))\nexcept t.Unreadable as error:\n"
                  "    print('refused:', str(error)); sys.exit(1)\nprint('read'); sys.exit(0)\n")
        refused = 0
        for shape in SHAPES:  # another shape: text with no command in it, which must not pass as a README read
            make_shape(path, shape, b"# A README\n\nwith no command at all, \x00\x01 and a binary tail.\n")
            done = bounded(["python3", "-c", script, str(HERE), str(path)], dict(os.environ), self.root)
            self.assertIsNotNone(done, f"{shape}: the reader was still running after {BOUND} s")
            code, out, err = done
            self.assertEqual((code, err), (1, ""), shape)
            self.assertTrue(out.startswith("refused: "), out)
            self.assertNotIn(str(self.root), out)
            refused += 1
        self.assertEqual(refused, len(SHAPES))


if __name__ == "__main__":
    unittest.main()
