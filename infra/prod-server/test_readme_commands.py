"""Every command of infra/prod-server/README.md, run against test values: none may print a public name or a home path (AP-43).

The commands are read from the README's code blocks (lines indented four spaces or more, joined at a trailing
backslash, comments cut). Each one is either run in order in a temporary home, with the stubs of test_checks.py for
curl, systemctl and journalctl, or stands on the explicit list below with the reason it prints neither. A command in
neither group fails the test, so a line added to the README must be classified here, and a rule that matches no line
fails too. After each run, neither the test name nor the test home may be in its output.
Every path the test uses lies under its temporary home, which it builds itself: `~` and $HOME mean that home in the test
and in every command it runs, never the home of whoever runs the test (on the server that is the live show's clone). A
test of its own fails if a command would run, or name a path, outside the temporary folder.
PROD_SERVER_DIR names another folder (a broken copy of the README and the scripts): that is how a check is seen to fail.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_checks import NAME, SCRIPTS, stub_environment, story  # noqa: E402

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
]


def readme_commands():
    """The (line, command) pairs of the README's code blocks."""
    found, joined, start = [], None, 0
    for number, line in enumerate(README.read_text().splitlines(), 1):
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
        for name in ("public-check", "downtime", "results-check", "show-log"):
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
        return command.replace("/tmp/cutover-page.log", str(self.home / "probe.log"))

    def classify(self, command):
        for index, (pattern, kind, reason) in enumerate(RULES):
            if re.fullmatch(pattern, command):
                return index, kind, reason
        return None, None, None

    def test_every_command_of_the_readme_is_run_clean_or_listed_with_its_reason(self):
        variables = dict(self.env)
        folder = self.home
        unlisted, leaked, used = [], [], set()
        for number, command in readme_commands():
            index, kind, _ = self.classify(command)
            if kind is None:
                unlisted.append(f"line {number}: {command}")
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
                for private in (NAME, str(self.home), str(self.root)):
                    if private in output:
                        leaked.append(f"line {number}: {command}\n    prints {private.replace(str(self.root), '<test root>')}")
                if command.startswith("echo '{\"tool_name\""):
                    hook = (self.home / "work" / "agent-percent" / ".claude" / "hooks" / "show_checkout.py").exists()
                    self.assertEqual(done.stdout, "2\n" if hook else "0\n", f"line {number}: the hook command")
        self.assertEqual(unlisted, [], "a command of the README that is neither run nor listed with a reason")
        self.assertEqual(leaked, [], "a command of the README prints the public name or the home folder")
        self.assertEqual(sorted(set(range(len(RULES))) - used), [],
                         "a rule matches no line of the README: a command was removed or reworded")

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
            _, kind, _ = self.classify(command)
            if kind == "cd":
                folder = Path(expand_home(command.split(" ", 1)[1], self.home))
            self.assertEqual(paths_outside(self.in_the_test_home(command), folder, root, variables), [], f"line {number}: {command}")
        self.assertTrue(str(folder).startswith(str(root)))
        done = subprocess.run(["python3", "-c", "from pathlib import Path; import os; print(Path.home(), os.path.expanduser('~'), "
                               "os.environ['HOME'])"], env=self.env, capture_output=True, text=True)
        self.assertEqual(done.stdout.split(), [str(self.home)] * 3)

    def test_the_readme_holds_no_home_path_and_no_address_but_the_repository_and_this_computer(self):
        text = README.read_text()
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


if __name__ == "__main__":
    unittest.main()
