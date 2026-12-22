"""Checks of the deploy (AP-24) that need neither the real service manager nor the real container daemon.

Each case builds a throw-away world: a bare repository as `origin`, a clone marked `test` as the show's checkout,
`systemctl` and `docker` replaced on PATH by stubs that write down every call, and a page on a loopback port that
answers as the real page or as the stand-in, depending on what the stubbed units did. The deploy runs in this process
with its limits made short. Nothing real is started, stopped, built or pruned. test_deploy_live.py runs the parts
that need the real manager and the real daemon, with test names only.
"""
import contextlib
import errno
import fcntl
import hashlib
import importlib.machinery
import importlib.util
import io
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(REPO / "tools"), str(REPO / "services" / "web" / "live"), str(REPO / "infra" / "monitor")]
import check_private  # noqa: E402
import updating  # noqa: E402

REAL_GIT = shutil.which("git")
TEST_LAB, TEST_UNITS = "agent-percent-lab-test", "agent-percent-test"
# Known values of every kind that must never reach an output; in pieces, because this file is scanned like any other.
SECRET_HOST = "ap24" + "secrethost.example"
SECRET_HOME = "/ho" + "me/ap24user/secret"
SECRET_IP = "10.24" + ".77.5"
SECRET_LOGIN = "ap24user" + "@" + "ap24box"
SECRET_LINE = "AP24_TOKEN=" + "s3cr3t-ap24-value"
SECRETS = (SECRET_HOST, SECRET_HOME, SECRET_IP, SECRET_LOGIN, "s3cr3t-ap24-value")
JPEG = b"\xff\xd8\xff\xe0" + bytes(64) + b"\xff\xd9"

# The files of the real tree a world's commits carry; everything else in it is made up.
CARRIED = [
    "infra/prod-server/deploy", "infra/prod-server/downtime", "infra/prod-server/public-check",
    "infra/prod-server/public-name",
    "infra/prod-server/results-check", "infra/prod-server/agent-percent-show.service",
    "infra/prod-server/agent-percent-page.socket", "infra/prod-server/agent-percent-page.service",
    "infra/prod-server/agent-percent-updating.service",
    "infra/prod-server/agent-percent-deploy.service", "infra/prod-server/agent-percent-deploy.timer",
    "infra/monitor/agent-percent-monitor.service", "infra/monitor/agent-percent-monitor.timer",
    "infra/prod-server/agent-percent-board-status.service", "infra/prod-server/agent-percent-board-status.timer",
    "infra/prod-server/agent-percent-devstate.service", "infra/prod-server/agent-percent-devstate.timer",
    "infra/prod-server/board-status", "infra/monitor/monitor.py", "infra/monitor/thresholds.toml", "services/runner/guard",
    "services/runner/lab/Dockerfile", "services/web/live/serve.py", "services/web/live/updating.py",
]

# The scripts that ran on the server before AP-68, the real ones: CI's checkout has no history (tools/check_ci_tests.py
# counts a job's tests only with a bare checkout step), so they lie in testdata/ and are held to the blob of their commit
# (`git rev-parse <commit>:infra/prod-server/deploy`).
OLD_SCRIPTS = {"1d985de": "d672bc02425d36d8c6bf7272f54894126b81d391", "10c8a4a": "1e4ffd9e5c51d8343aa3a49d962608b73d8d165e",
               "defeabf": "20648166890f136cd8ad9ba136020b20f77ad846"}
# Each other script as a change of 1d985de's: (the diff, whether it is applied in reverse).
OLD_DIFFS = {"10c8a4a": ("deploy-10c8a4a-to-1d985de.diff", True),  # kept as the change that led from it to 1d985de
             "defeabf": ("deploy-1d985de-to-defeabf.diff", False)}  # main's script before AP-77, which lacks the exporter


def old_script(commit):
    """infra/prod-server/deploy as it was at a commit, or a failure when it is not exactly that."""
    data = (HERE / "testdata" / "deploy-1d985de").read_bytes()
    if commit in OLD_DIFFS:
        name, reverse = OLD_DIFFS[commit]
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "infra" / "prod-server" / "deploy"
            script.parent.mkdir(parents=True)
            script.write_bytes(data)
            subprocess.run([REAL_GIT, "apply", *(["--reverse"] if reverse else []), str(HERE / "testdata" / name)],
                           cwd=folder, env={**os.environ, "GIT_CEILING_DIRECTORIES": str(Path(folder).parent)},
                           capture_output=True, check=True, timeout=30)
            data = script.read_bytes()
    blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    if blob != OLD_SCRIPTS[commit]:
        raise AssertionError(f"testdata does not hold the script of {commit}")
    return data.decode()


SYSTEMCTL = r'''#!/usr/bin/env python3
"""Stands in for `systemctl --user`: notes each call and plays the units of the page, the stand-in and the show."""
import json, os, subprocess, sys, time
from pathlib import Path
state = Path(os.environ["FAKE_STATE"])
args = [a for a in sys.argv[1:] if a not in ("--user", "--quiet", "--no-block")]
with open(state / "systemctl", "a") as calls:
    calls.write(json.dumps(args) + "\n")
how = json.loads((state / "how.json").read_text()) if (state / "how.json").exists() else {}
if how.get("error_text"):
    print(how["error_text"], file=sys.stderr)
verb = (args + [""])[0]
unit = ([a for a in args[1:] if not a.startswith("--")] + [""])[0]
units = os.environ.get("FAKE_UNITS", "agent-percent-test")
def head():
    return subprocess.run(["git", "-C", os.environ["FAKE_CHECKOUT"], "rev-parse", "HEAD"], capture_output=True,
                          text=True).stdout.strip()
def page(mode):
    (state / "mode").write_text(mode)
    if mode == "page":
        (state / "started").write_text(head())
if verb in how.get("hang", []):
    time.sleep(60)
if [verb, unit] in how.get("fail", []):  # a failure of one verb on one unit; `fired` shows that it happened
    with open(state / "fired", "a") as fired:
        fired.write(json.dumps([verb, unit]) + "\n")
    sys.exit(1)
if unit.endswith(".timer"):  # timers.json: {timer: [enabled, active]}; as measured, enable fails without the unit's file
    path = state / "timers.json"
    timers = json.loads(path.read_text()) if path.exists() else {}
    enabled, active = timers.get(unit, [False, False])
    now = "--now" in args
    if verb in ("is-enabled", "is-active"):
        sys.exit(0 if (enabled if verb == "is-enabled" else active) else 3)
    file = Path(os.environ["XDG_CONFIG_HOME"]) / "systemd" / "user" / unit
    if how.get("exit") or (verb == "enable" and (not file.is_file() or file.is_symlink())):
        sys.exit(how.get("exit") or 1)
    timers[unit] = {"enable": [True, active or now], "disable": [False, active and not now], "start": [enabled, True],
                    "restart": [enabled, True], "stop": [enabled, False]}[verb]
    path.write_text(json.dumps(timers))
    sys.exit(0)
if verb == "is-active":
    state = "inactive" if unit in how.get("inactive", []) else how.get("active", "active")
    print(state)
    sys.exit(0 if state == "active" else 3)
elif verb in ("restart", "start") and unit == units + "-show.service":
    time.sleep(how.get("show_sleep", 0))
    # `show start` builds the lab's image with the labels of its own commit (a cache hit) and starts the lab from it
    tree = subprocess.run(["git", "-C", os.environ["FAKE_CHECKOUT"], "rev-parse", "HEAD:services/runner/lab"],
                          capture_output=True, text=True).stdout.strip()
    docker = json.loads((state / "docker.json").read_text())
    lab = os.environ["FAKE_LAB"]
    if how.get("show_builds", True):
        ident = "sha256:%064d" % (len(docker["images"]) + 100)
        docker["images"][ident] = {"labels": {"agent-percent.project": "1", "agent-percent.lab-tree": tree}, "size": 100}
        docker["tags"][lab] = ident
    docker["containers"][lab] = {"image": docker["tags"].get(lab), "running": True}
    (state / "docker.json").write_text(json.dumps(docker))
    page("page")
elif verb in ("restart", "start") and unit == units + "-page.service":
    page("page")
elif verb == "start" and unit == units + "-updating.service":
    page("updating")
elif verb == "stop" and unit == units + "-page.service":
    if (state / "mode").exists() and (state / "mode").read_text() == "page":
        page("down")
sys.exit(how.get("exit", 0))
'''

DOCKER = r'''#!/usr/bin/env python3
"""Stands in for docker: notes each call and keeps images, tags and containers in docker.json."""
import json, os, sys, time
from pathlib import Path
state = Path(os.environ["FAKE_STATE"])
args = sys.argv[1:]
with open(state / "docker", "a") as calls:
    calls.write(json.dumps(args) + "\n")
how = json.loads((state / "how.json").read_text()) if (state / "how.json").exists() else {}
if how.get("error_text"):
    print(how["error_text"], file=sys.stderr)
time.sleep(how.get("docker_sleep", 0))
data = json.loads((state / "docker.json").read_text())
def save():
    (state / "docker.json").write_text(json.dumps(data))
def ident_of(name):
    return data["tags"].get(name) or data["tags"].get(name.split(":")[0] if name.endswith(":latest") else "")
if args[:2] == ["image", "inspect"]:
    ident = ident_of(args[-1])
    if not ident:
        sys.exit(1)
    image = data["images"][ident]
    if ".Labels" in args[3]:
        print(json.dumps(ident), json.dumps(image["size"]), json.dumps(image["labels"] or None))
    else:
        print(ident)
elif args[:2] == ["container", "inspect"]:
    container = data["containers"].get(args[-1])
    if not container:
        sys.exit(1)
    print(json.dumps(container["image"]), json.dumps(container["running"]))
elif args[0] == "tag":
    data["tags"][args[2]] = ident_of(args[1])
    save()
elif args[0] == "build":
    if how.get("build_fails"):
        sys.exit(1)
    tag = args[args.index("--tag") + 1]
    labels = dict(a.split("=", 1) for i, a in enumerate(args) if i and args[i - 1] == "--label")
    ident = "sha256:%064d" % (len(data["images"]) + 1)
    data["images"][ident] = {"labels": labels, "size": how.get("built_size", 100)}
    data["tags"][tag] = ident
    save()
elif args[:2] == ["image", "prune"]:
    pass
'''

GIT = r'''#!/bin/sh
# Stands in for git in front of the real one: notes network calls and their environment, and sleeps or answers
# wrongly when the test says so.
case " $* " in
*" ls-remote "* | *" fetch "*)
    echo "$* | prompt=${GIT_TERMINAL_PROMPT-} askpass=${GIT_ASKPASS-}" >> "$FAKE_STATE/git"
    ;;
esac
case " $* " in
*" ls-remote "*)
    if [ -f "$FAKE_STATE/ls-remote-sleep" ]; then sleep "$(cat "$FAKE_STATE/ls-remote-sleep")"; fi
    if [ -f "$FAKE_STATE/ls-remote-answer" ]; then cat "$FAKE_STATE/ls-remote-answer"; exit 0; fi
    ;;
*" fetch "*)
    if [ -f "$FAKE_STATE/fetch-sleep" ]; then sleep "$(cat "$FAKE_STATE/fetch-sleep")"; fi
    ;;
esac
exec @GIT@ "$@"
'''

FAKE_AGENT = '''import sys, time
time.sleep(float(sys.argv[1]) if len(sys.argv) > 1 else 60)
'''


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def sh(*args, cwd=None, env=None, check=True):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, check=check)


class Page(BaseHTTPRequestHandler):
    """The page on its loopback port: the real page, the stand-in or nothing, as the stubbed units left it; `how` breaks
    one part at a time."""
    protocol_version = "HTTP/1.0"
    world = None

    def log_message(self, *_):
        pass

    def do_GET(self):
        world, how = self.world, self.world.how
        mode = world.mode()
        if mode == "down":
            self.connection.close()
            return
        if mode == "updating":
            status, headers, body = updating.answer(self.path.split("?")[0])
            self.send_response(status)
            for key, value in headers + [("X-Agent-Percent", "updating")]:
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)
            return
        path = self.path.split("?")[0]
        if how.get("slow") == path:  # 20 s in all, well past the probe's 3 s and the health window's bound
            self.send_response(200)
            self.end_headers()
            for _ in range(80):
                self.wfile.write(b" ")
                self.wfile.flush()
                time.sleep(0.25)
            return
        broken = (world.checkout / "broken").exists() or how.get("broken_always")
        if path == "/":
            self.reply(200, b"<html>the page</html>", marker=how.get("marker", "page"))
        elif path == "/story":
            if how.get("story") == "text":
                return self.reply(200, b"not json")
            if how.get("story") == "huge":
                return self.reply(200, json.dumps({"events": [], "pad": "x" * (3 * 2 ** 20)}).encode())
            if how.get("story") == "endless":
                self.send_response(200)
                self.send_header("X-Agent-Percent", "page")
                self.end_headers()
                with contextlib.suppress(OSError):
                    for _ in range(400):
                        self.wfile.write(b"x" * 65536)
                return
            self.reply(200, json.dumps({"now": 1, "next": 0, "events": [], "damaged": 0}).encode())
        elif path == "/picture":
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=next")
            self.end_headers()
            picture = {"none": None, "text": b"plain text, not a picture", "huge": b"\xff\xd8" + bytes(5 * 2 ** 20)}.get(
                how.get("picture"), JPEG)
            with contextlib.suppress(OSError):
                if picture is not None:
                    self.wfile.write(b"--next\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(picture))
                    self.wfile.write(picture + b"\r\n")
                time.sleep(0.3 if picture is not None else 4)
        elif path == "/version":
            if broken:
                return self.reply(500, b"broken")
            started = (world.fake / "started").read_text() if (world.fake / "started").exists() else None
            head = how.get("head") or world.head()
            self.reply(200, json.dumps({"head": head, "started": how.get("started") or started}).encode())
        else:
            self.reply(404, b"no")

    def reply(self, status, body, marker="page"):
        self.send_response(status)
        if marker:
            self.send_header("X-Agent-Percent", marker)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class World:
    """A throw-away origin, a test checkout of it, stubs and a page. `before` changes files of the first commit (None
    leaves one out). A world with a page is a show that runs, so its units are in place (AP-68); one without a page is a
    server before `deploy install`."""

    def __init__(self, case, mark="test", port=None, lab=TEST_LAB, units=TEST_UNITS, page=True, extra_env=None,
                 before=None):
        folder = tempfile.TemporaryDirectory()
        case.addCleanup(folder.cleanup)
        self.case = case
        self.root = Path(folder.name)
        self.home = self.root / "home"
        self.fake = self.root / "fake"
        self.bin = self.root / "bin"
        self.state = self.root / "state"
        for path in (self.home, self.fake, self.bin):
            path.mkdir()
        self.how = {}
        (self.fake / "docker.json").write_text(json.dumps({"images": {}, "tags": {}, "containers": {}}))
        for name, text in (("systemctl", SYSTEMCTL), ("docker", DOCKER), ("git", GIT.replace("@GIT@", REAL_GIT))):
            (self.bin / name).write_text(text)
            (self.bin / name).chmod(0o755)
        self.src = self.root / "src"
        self.src.mkdir()
        self.git("init", "--quiet", "--initial-branch=main", cwd=self.src)
        for part in CARRIED:
            target = self.src / part
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO / part, target)
        (self.src / "services" / "runner" / "lab" / "lab.py").write_text("# the lab\n")
        (self.src / "docs").mkdir()
        (self.src / "docs" / "note.md").write_text("a note\n")
        (self.src / ".gitignore").write_text("services/runner/results/\n")
        # The world's home is on the scratch filesystem: its critical level is lowered so that the headroom rule
        # holds only where a test makes the image too large to fit.
        thresholds = self.src / "infra" / "monitor" / "thresholds.toml"
        text = thresholds.read_text()
        assert "critical_free_gb = 3 " in text
        thresholds.write_text(text.replace("critical_free_gb = 3 ", "critical_free_gb = 0.001 "))
        for part, new in (before or {}).items():
            (self.src / part).unlink() if new is None else (self.src / part).write_text(new)
        self.commit("first")
        self.origin = self.root / "origin.git"
        self.git("clone", "--quiet", "--bare", str(self.src), str(self.origin))
        self.git("remote", "add", "origin", str(self.origin), cwd=self.src)
        self.checkout = self.root / "checkout"
        self.git("clone", "--quiet", str(self.origin), str(self.checkout))
        self.git("config", "agent-percent.checkout", mark, cwd=self.checkout)
        self.git("checkout", "--quiet", "--detach", "HEAD", cwd=self.checkout)
        self.results = self.checkout / "services" / "runner" / "results"
        self.results.mkdir(parents=True)
        (self.results / "story.jsonl").write_text("")
        self.port = port or free_port()
        self.show_env = self.home / "show.env"
        self.show_env.write_text(f"AGENT_PERCENT_HOST={SECRET_HOST}\nLAB_NAME={lab}\nAGENT_PERCENT_PORT={self.port}\n"
                                 f"{SECRET_LINE}\n")
        self.env = {
            "PATH": f"{self.bin}:{os.environ['PATH']}", "HOME": str(self.home), "FAKE_STATE": str(self.fake),
            "FAKE_CHECKOUT": str(self.checkout), "FAKE_LAB": lab, "FAKE_UNITS": units,
            "AGENT_PERCENT_PORT": str(self.port), "LAB_NAME": lab, "AGENT_PERCENT_UNITS": units,
            "AGENT_PERCENT_HOST": SECRET_HOST, "AGENT_PERCENT_DEPLOY_STATE": str(self.state),
            "XDG_CONFIG_HOME": str(self.home / ".config"), "XDG_STATE_HOME": str(self.home / ".state"),
            "SHOW_ENV": str(self.show_env), "DEPLOY_ENV": str(self.home / "deploy.env"),
            "AGENT_PERCENT_MONITOR_STATE": str(self.home / "monitor-state"),
            "AGENT_PERCENT_BOARD_STATE": str(self.home / "board-state"), **(extra_env or {})}
        (self.fake / "mode").write_text("page")
        (self.fake / "started").write_text(self.head())
        if page:
            handler = type("WorldPage", (Page,), {"world": self})
            self.server = ThreadingHTTPServer(("127.0.0.1", self.port), handler)
            self.server.daemon_threads = True
            threading.Thread(target=self.server.serve_forever, daemon=True).start()
            case.addCleanup(self.server.server_close)
            case.addCleanup(self.server.shutdown)
        self.out = io.StringIO()
        self.module = None
        self.unit_dir = self.home / ".config" / "systemd" / "user"
        if page:
            self.settle()

    # ----- the units (AP-68)

    def settle(self):
        """The units of the checked-out script's own list in place and its timers on, as an earlier deploy left them."""
        module = self.load()
        with mock.patch.dict(os.environ, self.env, clear=True):
            module.install_units(module.Settings(), self.head())
        self.set_timers(*module.TIMERS)
        self.state.mkdir(mode=0o700)
        self.note_on(*module.TIMERS)
        self.module = None

    def note_on(self, *timers):
        (self.state / "units.json").write_text(json.dumps({"on": list(timers), "open": False}))

    def set_timers(self, *timers):
        (self.fake / "timers.json").write_text(
            json.dumps({f"{self.env['AGENT_PERCENT_UNITS']}-{timer}": [True, True] for timer in timers}))

    def installed(self):
        """The names of the installed units, without the test's prefix."""
        return sorted(p.name.removeprefix(f"{TEST_UNITS}-") for p in self.unit_dir.iterdir())

    def timers(self, which):
        """The timers that are enabled (0) or active (1) for the stubbed service manager."""
        states = json.loads((self.fake / "timers.json").read_text())
        return sorted(name.removeprefix(f"{TEST_UNITS}-") for name, state in states.items() if state[which])

    def person(self, *args):
        """A person's own `systemctl --user ...`, taken out of the log of the deploy's calls."""
        log = self.fake / "systemctl"
        calls = log.read_text() if log.exists() else ""
        sh(str(self.bin / "systemctl"), "--user", *args, env=self.env)
        log.write_text(calls)

    def poll(self):
        """One run of the timer: (exit code, output, the systemctl calls of this run). Each run on the server is a new
        process, so the script is loaded again from the checkout."""
        seen = len(self.calls("systemctl"))
        self.load()
        code, text = self.deploy("auto")
        return code, text, self.calls("systemctl")[seen:]

    # ----- git

    def git(self, *args, cwd=None):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env |= {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL":
                "t@example.com", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
        return sh(REAL_GIT, *args, cwd=cwd or self.src, env=env).stdout.strip()

    def commit(self, subject, files=None, removed=(), push=False, branch=None):
        for name, text in (files or {}).items():
            path = self.src / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        for name in removed:
            (self.src / name).unlink()
        self.git("add", "-A")
        self.git("commit", "--quiet", "--allow-empty", "-m", subject)
        commit = self.git("rev-parse", "HEAD")
        if push:
            self.git("push", "--quiet", "origin", f"HEAD:{branch or 'main'}")
        return commit

    def head(self):
        return sh(REAL_GIT, "-C", str(self.checkout), "rev-parse", "HEAD").stdout.strip()

    # ----- the stubs

    def mode(self):
        return (self.fake / "mode").read_text()

    def calls(self, tool):
        path = self.fake / tool
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def set_how(self, **how):
        (self.fake / "how.json").write_text(json.dumps(how))

    def docker_state(self):
        return json.loads((self.fake / "docker.json").read_text())

    def lab_running(self, tree=None, labelled=True):
        """A lab built by `show start` at the checkout's commit, as the live show has it."""
        tree = tree or sh(REAL_GIT, "-C", str(self.checkout), "rev-parse", "HEAD:services/runner/lab").stdout.strip()
        data = self.docker_state()
        data["images"]["sha256:" + "a" * 64] = {"labels": {"agent-percent.project": "1", "agent-percent.lab-tree": tree}
                                                if labelled else {}, "size": 100}
        data["tags"][self.env["LAB_NAME"]] = "sha256:" + "a" * 64
        data["containers"][self.env["LAB_NAME"]] = {"image": "sha256:" + "a" * 64, "running": True}
        (self.fake / "docker.json").write_text(json.dumps(data))

    # ----- the deploy, in this process

    def load(self, **limits):
        name = f"deploy_{id(self)}_{time.monotonic_ns()}"
        loader = importlib.machinery.SourceFileLoader(name, str(self.checkout / "infra" / "prod-server" / "deploy"))
        spec = importlib.util.spec_from_loader(name, loader)
        module = importlib.util.module_from_spec(spec)
        writes, sys.dont_write_bytecode = sys.dont_write_bytecode, True  # a cache file would be a local change
        try:
            loader.exec_module(module)
        finally:
            sys.dont_write_bytecode = writes
        quick = {"HEALTH_SECONDS": 2, "HEALTH_EVERY": 0.2, "IDEA_LIMIT": 2, "PROBE_HTTP": 1, "PROBE_DOCKER": 2,
                 "RESTART_SECONDS": 10, "LS_REMOTE_SECONDS": 5, "GIT_SECONDS": 10} | limits
        for key, value in quick.items():
            setattr(module, key, value)
        self.module = module
        return module

    def deploy(self, *argv, **limits):
        module = self.load(**limits) if limits or self.module is None else self.module
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, self.env, clear=True), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            code = module.main(list(argv))
        self.out.write(out.getvalue() + err.getvalue())
        return code, out.getvalue() + err.getvalue()

    def records(self):
        path = self.state / "deploys.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def restarts(self):
        return [c for c in self.calls("systemctl") if c[0] in ("restart", "start", "stop")]

    def outputs(self):
        texts = {"console": self.out.getvalue()}
        for path in list(self.state.rglob("*")) + [self.results / "deploys.json"]:
            if path.is_file() and path.name not in ("lock", "probe.log"):
                texts[str(path.name)] = path.read_text(errors="replace")
        texts["brief"] = self.deploy("brief")[1]
        return texts


def scan(case, texts):
    for place, text in texts.items():
        for secret in SECRETS:
            case.assertNotIn(secret, text, place)
        found = check_private.Scan().found(text)
        case.assertEqual([kind for _, kind in found if kind != "a value from the private list"], [], place)


class TheDeploy(unittest.TestCase):
    def test_no_argument_takes_the_newest_main(self):
        world = World(self)
        world.lab_running()
        new = world.commit("docs: a second note", {"docs/two.md": "two\n"}, push=True)
        code, _ = world.deploy()
        self.assertEqual(code, 0)
        self.assertEqual(world.head(), new)
        self.assertEqual(world.records()[-1]["result"], "deployed")

    def test_a_deploy_that_passes_records_the_code_of_public_check(self):
        """AP-45 condition 13: public-check runs in the world with its helper, and its code reaches the record."""
        world = World(self)
        world.lab_running()
        (world.bin / "curl").write_text("#!/bin/sh\nprintf 200\n")  # the world reaches no network
        (world.bin / "curl").chmod(0o755)
        (world.home / "deploy.env").write_text(f"AGENT_PERCENT_HOST={SECRET_HOST}\n{SECRET_LINE}\n")
        world.commit("docs: a second note", {"docs/two.md": "two\n"}, push=True)
        code, text = world.deploy()
        self.assertEqual(code, 0, text)
        self.assertEqual(world.records()[-1]["result"], "deployed")
        self.assertEqual(world.records()[-1]["checks"]["public_check"], 200)
        scan(self, world.outputs())

    def test_a_tag_annotated_or_light_is_deployed(self):
        world = World(self)
        world.lab_running()
        one = world.commit("docs: one", {"docs/one.md": "1\n"}, push=True)
        world.git("tag", "light-one")
        two = world.commit("docs: two", {"docs/two.md": "2\n"}, push=True)
        world.git("tag", "-a", "-m", "release", "annotated-two")
        world.git("push", "--quiet", "origin", "--tags")
        self.assertEqual(world.deploy("light-one")[0], 0)
        self.assertEqual(world.head(), one)
        self.assertEqual(world.deploy("annotated-two")[0], 0)
        self.assertEqual(world.head(), two)

    def test_a_commit_or_tag_of_a_side_branch_is_refused_and_changes_nothing(self):
        world = World(self)
        world.lab_running()
        before = world.head()
        world.git("checkout", "--quiet", "-b", "side")
        side = world.commit("docs: side", {"docs/side.md": "s\n"}, push=True, branch="side")
        world.git("tag", "side-tag")
        world.git("push", "--quiet", "origin", "--tags")
        world.git("fetch", "--quiet", "origin", "+refs/heads/side:refs/remotes/origin/side", cwd=world.checkout)
        for target in (side, "side-tag"):
            code, text = world.deploy(target)
            self.assertEqual(code, 2, text)
            self.assertIn("not a commit of main", text)
        self.assertEqual(world.head(), before)
        self.assertEqual(world.restarts(), [])
        self.assertEqual(world.records(), [])

    def restarted(self, files):
        world = World(self)
        world.lab_running()
        world.commit("change", files, push=True)
        code, text = world.deploy()
        self.assertEqual(code, 0, text)
        return [c[:2] for c in world.restarts()], world

    def test_only_what_changed_is_restarted(self):
        u = TEST_UNITS
        docs, _ = self.restarted({"docs/two.md": "2\n", "board/x.md": "x\n", "infra/prod-server/README.md": "r\n"})
        self.assertEqual(docs, [])
        worker, _ = self.restarted({"infra/worker/install-worker.sh": "# for a worker PC, never this server\n"})
        self.assertEqual(worker, [])
        page, _ = self.restarted({"services/web/live/index.html": "<html>\n"})
        self.assertEqual(page, [["start", f"{u}-updating.service"], ["restart", f"{u}-page.service"]])
        show = [["stop", f"{u}-page.service"], ["start", f"{u}-updating.service"], ["restart", f"{u}-show.service"],
                ["start", f"{u}-page.service"]]
        runner, _ = self.restarted({"services/runner/agent/agent.py": "# the agent\n"})
        self.assertEqual(runner, show)
        unlisted, _ = self.restarted({"somewhere/new.txt": "n\n"})
        self.assertEqual(unlisted, show)

    def test_a_page_change_restarts_the_show_while_the_page_has_no_unit_of_its_own(self):
        world = World(self)
        world.lab_running()
        world.set_how(inactive=[f"{TEST_UNITS}-page.service"])
        world.commit("page", {"services/web/live/index.html": "<html>\n"}, push=True)
        self.assertEqual(world.deploy()[0], 0)
        self.assertIn(["restart", f"{TEST_UNITS}-show.service"], [c[:2] for c in world.restarts()])
        self.assertEqual(world.records()[-1]["group"], "show")

    def test_the_cutover_stops_the_page_the_show_started_itself_and_nothing_else(self):
        world = World(self)
        world.lab_running()
        world.set_how(inactive=[f"{TEST_UNITS}-page.service"])
        live = world.root / "fake-live"
        (live / "live").mkdir(parents=True)
        (live / "live" / "serve.py").write_text("import time\ntime.sleep(60)\n")
        (live / "other.py").write_text("import time\ntime.sleep(60)\n")
        page = subprocess.Popen([sys.executable, str(live / "live" / "serve.py")])
        other = subprocess.Popen([sys.executable, str(live / "other.py")])
        for process in (page, other):
            self.addCleanup(process.wait)
            self.addCleanup(process.kill)
        results = world.checkout / "services" / "runner" / "results"
        results.mkdir(parents=True, exist_ok=True)
        (results / "page.pid").write_text(f"{page.pid}\n")
        world.commit("runner", {"services/runner/x.py": "x\n"}, push=True)
        self.assertEqual(world.deploy()[0], 0)
        self.assertIsNotNone(page.poll(), "the old page was stopped by the deploy")
        (results / "page.pid").write_text(f"{other.pid}\n")
        world.commit("runner again", {"services/runner/x.py": "y\n"}, push=True)
        self.assertEqual(world.deploy()[0], 0)
        self.assertIsNone(other.poll(), "a process that is not the page is never signalled")

    def test_a_rename_counts_on_both_sides(self):
        world = World(self)
        world.lab_running()
        world.commit("seed", {"services/runner/old.py": "x = 1\n" * 20}, push=True)
        self.assertEqual(world.deploy()[0], 0)
        seen = len(world.restarts())
        (world.src / "services" / "runner" / "old.py").rename(world.src / "docs" / "old.py")
        world.commit("move a file of the runner to the documents", push=True)
        self.assertEqual(world.deploy()[0], 0)
        self.assertIn(["restart", f"{TEST_UNITS}-show.service"], [c[:2] for c in world.restarts()[seen:]])
        self.assertEqual(world.records()[-1]["group"], "show")

    def test_a_change_too_long_to_read_restarts_everything(self):
        world = World(self)
        world.lab_running()
        world.commit("many documents", {f"docs/n{i}.md": f"{i}\n" for i in range(60)}, push=True)
        code, text = world.deploy(DIFF_CAP=200)
        self.assertEqual(code, 0, text)
        self.assertIn(["restart", f"{TEST_UNITS}-show.service"], [c[:2] for c in world.restarts()])

    def test_a_changed_unit_file_is_reloaded_before_any_restart(self):
        world = World(self)
        world.lab_running()
        unit = (REPO / "infra/prod-server/agent-percent-show.service").read_text() + "# changed\n"
        world.commit("a changed unit", {"infra/prod-server/agent-percent-show.service": unit}, push=True)
        self.assertEqual(world.deploy()[0], 0)
        verbs = [c[0] for c in world.calls("systemctl")]
        self.assertIn("daemon-reload", verbs)
        self.assertLess(verbs.index("daemon-reload"), verbs.index("restart"))
        installed = world.home / ".config" / "systemd" / "user" / f"{TEST_UNITS}-show.service"
        self.assertIn("# changed", installed.read_text())


class Credentials(unittest.TestCase):
    def test_an_address_with_a_name_is_refused(self):
        world = World(self)
        world.git("remote", "set-url", "origin", f"https://{SECRET_LOGIN.split('@')[0]}@example.com/x.git", cwd=world.checkout)
        code, text = world.deploy()
        self.assertEqual(code, 2)
        self.assertIn("carries a name or a credential", text)
        self.assertNotIn(SECRET_LOGIN.split("@")[0], text)

    def test_reading_runs_without_a_prompt_or_a_credential_helper(self):
        world = World(self)
        world.lab_running()
        world.commit("docs", {"docs/a.md": "a\n"}, push=True)
        self.assertEqual(world.deploy("auto")[0], 0)
        lines = (world.fake / "git").read_text().splitlines()
        self.assertTrue(any("ls-remote" in line for line in lines) and any("fetch" in line for line in lines))
        for line in lines:
            self.assertIn("credential.helper=", line)
            self.assertIn("prompt=0", line)
            self.assertIn("askpass=/bin/false", line)
        own = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}  # as the deploy reads it
        self.assertEqual(sh(REAL_GIT, "-C", str(world.checkout), "config", "--get-regexp", "credential", env=own,
                            check=False).stdout, "")


class ByItself(unittest.TestCase):
    def test_auto_deploys_a_new_head_and_ignores_the_same_and_a_failed_one(self):
        world = World(self)
        world.lab_running()
        self.assertEqual(world.deploy("auto")[0], 0)
        self.assertEqual(world.records(), [], "nothing new: no record")
        new = world.commit("docs", {"docs/a.md": "a\n"}, push=True)
        self.assertEqual(world.deploy("auto")[0], 0)
        self.assertEqual(world.head(), new)
        broken = world.commit("broken", {"broken": "x\n"}, push=True)
        self.assertEqual(world.deploy("auto")[0], 1)
        self.assertEqual(world.head(), new)
        count = len(world.records())
        restarts = len(world.restarts())
        self.assertEqual(world.deploy("auto")[0], 0)
        self.assertEqual((len(world.records()), len(world.restarts())), (count, restarts), "a failed head is not retried")
        self.assertIn(broken, (world.state / "failed").read_text())

    def test_the_timer_looks_every_five_minutes_and_catches_up(self):
        text = (HERE / "agent-percent-deploy.timer").read_text()
        self.assertIn("OnCalendar=*:0/5\n", text)
        self.assertIn("AccuracySec=10s\n", text)
        self.assertIn("Persistent=true\n", text)
        self.assertIn("WantedBy=timers.target", text)

    def test_a_repository_that_does_not_answer_ends_the_run(self):
        world = World(self)
        (world.fake / "ls-remote-sleep").write_text("6")
        began = time.monotonic()
        code, text = world.deploy("auto", LS_REMOTE_SECONDS=1)
        self.assertEqual(code, 5)
        self.assertIn("unreachable", text)
        self.assertLess(time.monotonic() - began, 4)
        self.assertEqual(world.records(), [])

    def test_a_fetch_that_hangs_ends_the_run_as_unreachable(self):
        world = World(self)
        world.commit("docs", {"docs/a.md": "a\n"}, push=True)
        before = world.head()
        (world.fake / "fetch-sleep").write_text("6")
        began = time.monotonic()
        code, text = world.deploy("auto", GIT_SECONDS=1)
        self.assertEqual(code, 5, text)
        self.assertLess(time.monotonic() - began, 4)
        self.assertEqual(world.head(), before)

    def test_an_answer_that_is_not_one_commit_of_main_is_refused(self):
        for answer in ("garbage\n", "a" * 40 + "\trefs/heads/main\n" + "b" * 40 + "\trefs/heads/main\n",
                       "a" * 40 + "\trefs/heads/other\n", "A" * 40 + "\trefs/heads/main\n"):
            with self.subTest(answer=answer[:12]):
                world = World(self)
                (world.fake / "ls-remote-answer").write_text(answer)
                code, text = world.deploy("auto")
                self.assertEqual(code, 5, text)
                self.assertEqual(world.restarts(), [])

    def test_a_held_lock_ends_the_run_at_once(self):
        world = World(self)
        world.state.mkdir(exist_ok=True)
        with open(world.state / "lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            world.commit("docs", {"docs/a.md": "a\n"}, push=True)
            began = time.monotonic()
            code, text = world.deploy("auto")
        self.assertEqual(code, 4)
        self.assertIn("busy", text)
        self.assertLess(time.monotonic() - began, 2)
        self.assertEqual(world.calls("git"), [])

    def test_a_merge_during_a_deploy_is_taken_by_the_first_poll_after_it(self):
        world = World(self)
        world.lab_running()
        world.state.mkdir(exist_ok=True)
        newest = world.commit("docs", {"docs/a.md": "a\n"}, push=True)
        with open(world.state / "lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.assertEqual(world.deploy("auto")[0], 4)
        self.assertEqual(world.deploy("auto")[0], 0)
        self.assertEqual(world.head(), newest)

    def test_a_killed_deploy_leaves_no_lock_behind_even_with_a_child_alive(self):
        world = World(self)
        world.lab_running()
        world.commit("runner", {"services/runner/x.py": "x\n"}, push=True)
        world.set_how(show_sleep=30)
        env = {**world.env, "PYTHONDONTWRITEBYTECODE": "1"}
        deploy = subprocess.Popen([sys.executable, str(world.checkout / "infra/prod-server/deploy")], env=env,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        self.addCleanup(lambda: os.killpg(deploy.pid, signal.SIGKILL) if deploy.poll() is None else None)
        deadline = time.monotonic() + 20
        while not any(c[:2] == ["restart", f"{TEST_UNITS}-show.service"] for c in world.calls("systemctl")):
            self.assertLess(time.monotonic(), deadline, "the restart did not begin")
            time.sleep(0.1)
        children = sh("pgrep", "-s", str(deploy.pid), check=False).stdout.split()
        deploy.kill()
        deploy.wait()
        self.addCleanup(lambda: [os.kill(int(p), signal.SIGKILL) for p in children
                                 if Path(f"/proc/{p}").exists()])
        self.assertTrue(any(Path(f"/proc/{p}").exists() for p in children if int(p) != deploy.pid), "a child lives on")
        began = time.monotonic()
        world.set_how()
        code, text = world.deploy("health")
        self.assertNotIn("busy", text)
        self.assertLess(time.monotonic() - began, 5)

    def test_the_units_time_limit_covers_every_bound_of_the_deploy(self):
        world = World(self, page=False)
        module = world.load(HEALTH_SECONDS=120, IDEA_LIMIT=600, RESTART_SECONDS=1020, GIT_SECONDS=60)
        text = (HERE / "agent-percent-deploy.service").read_text()
        limit = int(re.search(r"^TimeoutStartSec=(\d+)$", text, re.M)[1])
        source = (HERE / "deploy").read_text()
        values = {name: int(re.search(rf"^{name} = (\d+)", source, re.M)[1]) for name in
                  ("GIT_SECONDS", "BUILD_SECONDS", "IDEA_LIMIT", "SHOW_START_SECONDS", "SHOW_STOP_SECONDS",
                   "HEALTH_SECONDS", "SYSTEMCTL_SECONDS", "SLACK")}
        total = (values["GIT_SECONDS"] + values["BUILD_SECONDS"] + values["IDEA_LIMIT"]
                 + 2 * (values["SHOW_START_SECONDS"] + values["SHOW_STOP_SECONDS"] + values["HEALTH_SECONDS"]
                        + 3 * values["SYSTEMCTL_SECONDS"]) + values["SLACK"])
        self.assertGreaterEqual(limit, total)
        self.assertIn(f"= {total} s", text)
        self.assertEqual(values["SHOW_START_SECONDS"], int(re.search(
            r"TimeoutStartSec=(\d+)", (HERE / "agent-percent-show.service").read_text())[1]))
        self.assertIsNotNone(module)

    def test_every_child_has_a_time_limit(self):
        source = (HERE / "deploy").read_text()
        for call in re.findall(r"subprocess\.run\([^\n]*(?:\n[^\n]*){0,3}", source):
            self.assertIn("timeout=", call, call)
        self.assertNotRegex(source, r"setsid|nohup|start_new_session")  # nothing long-lived is started by the deploy
        self.assertEqual(re.findall(r'tool\("public-check".*', source), ['tool("public-check", env={**os.environ, "SHOW_ENV": str(settings.deploy_env)})'],
                         "public-check reads the name itself and gets none as an argument")


class NoPush(unittest.TestCase):
    def test_nothing_in_the_operational_space_pushes(self):
        found = []
        for path in HERE.iterdir():
            if path.is_file() and not path.name.startswith(("test_", "seen_to_fail")):
                text = path.read_text(errors="replace")
                found += [path.name for line in text.splitlines() if re.search(r"\bgit\b.*\bpush\b", line)]
        self.assertEqual(found, [])
        readme = (HERE / "README.md").read_text()
        self.assertIn("admin/requests/2026-12-14-foreman-github-login.md", readme)


class Names(unittest.TestCase):
    spellings = [("test", {"LAB_NAME": "agent-percent-lab-"}), ("test", {"LAB_NAME": "agent-percent-lab-X"}),
                 ("test", {"AGENT_PERCENT_PORT": " 8125"}), ("test", {"AGENT_PERCENT_PORT": "8125 "})]

    def test_a_test_deploy_names_only_its_own_lab(self):
        world = World(self)
        world.lab_running()
        world.commit("lab", {"services/runner/lab/lab.py": "# a new lab\n"}, push=True)
        self.assertEqual(world.deploy()[0], 0)
        calls = world.calls("docker")
        self.assertTrue(any(c[0] == "build" for c in calls))
        for call in calls:
            names = [a for a in call if a.startswith("agent-percent-lab")]
            for name in names:
                self.assertTrue(name.startswith(TEST_LAB), call)
            self.assertNotIn("agent-percent-lab", call)
            self.assertNotIn("agent-percent-lab:previous", call)

    def test_the_mark_and_the_names_go_together(self):
        cases = [("test", {"LAB_NAME": "agent-percent-lab"}), ("test", {"AGENT_PERCENT_PORT": "8018"}),
                 ("test", {"AGENT_PERCENT_UNITS": "agent-percent"}), ("show", {}), ("dev", {}),
                 ("test", {"AGENT_PERCENT_PORT": "08018"}), ("test", {"LAB_NAME": "/agent-percent-lab"}),
                 ("test", {"LAB_NAME": "agent-percent-labx"}), ("test", {"AGENT_PERCENT_UNITS": "agent-percent-T"})]
        cases += self.spellings
        for mark, change in cases:
            with self.subTest(mark=mark, change=change):
                world = World(self, mark=mark, page=False)
                world.env.update(change)
                world.commit("docs", {"docs/a.md": "a\n"}, push=True)
                before = world.head()
                code, text = world.deploy()
                self.assertEqual(code, 2, text)
                self.assertEqual(world.head(), before)
                self.assertEqual(world.calls("docker"), [])
                self.assertEqual(world.restarts(), [])


class Hold(unittest.TestCase):
    def held(self, monitor_text=None, missing=False, marker=False):
        world = World(self)
        world.lab_running()
        world.commit("lab", {"services/runner/lab/lab.py": "# a new lab\n"}, push=True)
        module = world.load()
        if missing:
            module.MONITOR = world.root / "no-monitor.py"
        elif monitor_text is not None:
            stub = world.root / "monitor.py"
            stub.write_text(monitor_text)
            module.MONITOR = stub
        if marker:
            (world.results / "disk-hold").write_text("held")
        before = world.head()
        results = [world.deploy("auto") for _ in range(3)]
        for code, text in results:
            self.assertEqual(code, 3, text)
        self.assertEqual(world.head(), before)
        verbs = [c[0] for c in world.calls("docker")]
        for verb in ("build", "pull", "load", "run"):
            self.assertNotIn(verb, verbs)
        self.assertEqual(world.restarts(), [])
        self.assertEqual([r["result"] for r in world.records()], ["held"], "one record per hold, not per poll")
        return results[0][1]

    def test_a_hold_of_the_monitor_means_no_build_and_no_pull(self):
        self.assertIn("the disk is nearly full", self.held("import sys\nsys.exit(1)\n"))

    def test_a_monitor_that_fails_is_a_hold(self):
        self.assertIn("the disk is nearly full", self.held("import sys\nsys.exit(2)\n"))

    def test_a_missing_monitor_is_a_hold(self):
        self.assertIn("resource monitor is not in this checkout", self.held(missing=True))

    def test_the_marker_of_the_show_alone_is_a_hold(self):
        self.assertIn("the disk is nearly full", self.held(marker=True))

    def test_too_little_room_for_the_build_is_a_hold(self):
        world = World(self)
        world.lab_running()
        data = world.docker_state()
        data["images"]["sha256:" + "a" * 64]["size"] = 10 ** 15
        (world.fake / "docker.json").write_text(json.dumps(data))
        world.commit("lab", {"services/runner/lab/lab.py": "# a new lab\n"}, push=True)
        code, text = world.deploy()
        self.assertEqual(code, 3)
        self.assertIn("too little room", text)
        self.assertNotIn("build", [c[0] for c in world.calls("docker")])

    def test_a_pass_prunes_only_the_projects_dangling_images_and_the_build_never_pulls(self):
        world = World(self)
        world.lab_running()
        world.commit("lab", {"services/runner/lab/lab.py": "# a new lab\n"}, push=True)
        self.assertEqual(world.deploy()[0], 0)
        calls = world.calls("docker")
        build = next(c for c in calls if c[0] == "build")
        self.assertIn("--pull=false", build)
        self.assertNotIn("--pull", build)
        self.assertIn("agent-percent.project=1", build)
        prunes = [c for c in calls if c[:2] == ["image", "prune"]]
        self.assertEqual(prunes, [["image", "prune", "--force", "--filter", "label=agent-percent.project=1"]])
        self.assertIn(["tag", TEST_LAB, f"{TEST_LAB}:previous"], calls)


class Install(unittest.TestCase):
    def install(self, world):
        code, text = world.deploy("install")
        self.assertEqual(code, 0, text)
        return text

    def test_install_writes_the_settings_and_the_units_and_enables_the_timers_once(self):
        world = World(self, page=False)
        first = self.install(world)
        settings = world.home / "deploy.env"
        self.assertEqual(settings.stat().st_mode & 0o777, 0o600)
        lines = settings.read_text().splitlines()
        self.assertEqual(sorted(line.split("=")[0] for line in lines), ["AGENT_PERCENT_HOST", "AGENT_PERCENT_PORT", "LAB_NAME"])
        self.assertNotIn(SECRET_LINE, settings.read_text())
        units = world.home / ".config" / "systemd" / "user"
        names = sorted(p.name for p in units.iterdir())
        self.assertEqual(names, sorted(f"{TEST_UNITS}-{n}" for n in (
            "show.service", "page.socket", "page.service", "updating.service", "deploy.service", "deploy.timer", "monitor.service",
            "monitor.timer", "board-status.service", "board-status.timer", "devstate.service", "devstate.timer")))
        texts = {p.name: p.read_text() for p in units.iterdir()}
        for name, text in texts.items():
            self.assertNotIn("@CHECKOUT@", text, name)
            self.assertNotIn("%h/show/agent-percent", text, name)
            self.assertNotRegex(text, r"(?<![\w/.-])agent-percent-(show|page|updating|deploy|monitor|board-status|devstate)\b", name)
        self.assertIn(f"{world.checkout}/infra/monitor/monitor.py run", texts[f"{TEST_UNITS}-monitor.service"])
        self.assertIn(f"Environment=AGENT_PERCENT_MONITOR_STATE={world.home / 'monitor-state'}",
                      texts[f"{TEST_UNITS}-monitor.service"])
        self.assertIn(f"Conflicts={TEST_UNITS}-updating.service", texts[f"{TEST_UNITS}-page.service"])
        self.assertIn(f"Sockets={TEST_UNITS}-page.socket", texts[f"{TEST_UNITS}-updating.service"])
        self.assertIn(f"ListenStream=127.0.0.1:{world.port}\n", texts[f"{TEST_UNITS}-page.socket"])
        for name, text in texts.items():
            self.assertNotIn("@PORT@", text, name)
        calls = [c for c in world.calls("systemctl")]
        self.assertIn(["enable", "--now", f"{TEST_UNITS}-deploy.timer"], calls)
        self.assertIn(["enable", "--now", f"{TEST_UNITS}-monitor.timer"], calls)
        self.assertIn(["enable", "--now", f"{TEST_UNITS}-board-status.timer"], calls)
        self.assertIn(["daemon-reload"], calls)
        before = {p.name: p.read_text() for p in units.iterdir()} | {"env": settings.read_text()}
        reloads = calls.count(["daemon-reload"])
        second = self.install(world)
        after = {p.name: p.read_text() for p in units.iterdir()} | {"env": settings.read_text()}
        self.assertEqual(before, after, "a second install changes nothing")
        self.assertEqual(world.calls("systemctl").count(["daemon-reload"]), reloads)
        self.assertIn("unchanged", second)
        scan(self, {"first": first, "second": second})

    def test_a_test_install_never_names_the_live_board_state_or_a_live_unit(self):
        """AP-61, condition 5: the board status's folder of a test install is the test's own, in every unit."""
        world = World(self, page=False)
        self.install(world)
        units = world.home / ".config" / "systemd" / "user"
        texts = {p.name: p.read_text() for p in units.iterdir()}
        live = [str(Path.home() / ".local" / "state" / "agent-percent-board"),
                str(world.home / ".state" / "agent-percent-board")]
        for name, text in texts.items():
            for folder in live:
                self.assertNotIn(folder, text, name)
            self.assertNotRegex(text, r"(?<![\w/.-])agent-percent-(show|page|updating|deploy|monitor|board-status|devstate)\b", name)
            if "[Service]" in text:
                self.assertIn(f"Environment=AGENT_PERCENT_BOARD_STATE={world.home / 'board-state'}\n", text, name)
        self.assertIn(f"{world.checkout}/infra/prod-server/board-status", texts[f"{TEST_UNITS}-board-status.service"])
        module = world.load()
        with mock.patch.object(module, "CHECKOUT", Path.home() / "show" / "agent-percent"):
            env = {"HOME": str(Path.home())}
            self.assertTrue(module.Settings(env).live_paths())
            self.assertFalse(module.Settings({**env, "AGENT_PERCENT_BOARD_STATE": str(world.home / "b")}).live_paths())

    def test_the_board_status_timer_and_its_run_are_inside_the_bound(self):
        """AP-61, check B (i): from a pushed move to the page's answer, at most 15 minutes, read from the units."""
        timer = (HERE / "agent-percent-board-status.timer").read_text()
        service = (HERE / "agent-percent-board-status.service").read_text()
        source = (HERE / "board-status").read_text()
        page = (REPO / "services" / "web" / "live" / "board.py").read_text()
        every = (int(re.search(r"^OnUnitActiveSec=(\d+)min$", timer, re.M)[1]) * 60
                 + int(re.search(r"^AccuracySec=(\d+)s$", timer, re.M)[1]))
        deadline = int(re.search(r"^DEADLINE = (\d+)", source, re.M)[1])
        stale = int(re.search(r"^STATUS_STALE = (\d+) \* 60", (REPO / "tools" / "board.py").read_text(), re.M)[1]) * 60
        cache = int(re.search(r"^CACHE = (\d+)", page, re.M)[1])
        self.assertLessEqual(every + deadline + cache, 900, "a move or a closure is shown within 15 minutes")
        self.assertLessEqual(stale + cache, 900, "a dead timer's file is dropped within 15 minutes")
        self.assertGreater(int(re.search(r"^TimeoutStartSec=(\d+)$", service, re.M)[1]), deadline)
        self.assertIn("OnActiveSec=", timer)  # the first run after enabling; OnBootSec alone would never fire

    def test_a_changed_value_of_the_shows_settings_is_written_again(self):
        world = World(self, page=False)
        self.install(world)
        world.show_env.write_text(world.show_env.read_text().replace(f"AGENT_PERCENT_PORT={world.port}",
                                                                     "AGENT_PERCENT_PORT=8125"))
        self.install(world)
        self.assertIn("AGENT_PERCENT_PORT=8125", (world.home / "deploy.env").read_text())

    def test_a_refused_install_prints_no_value(self):
        world = World(self, page=False)
        world.show_env.write_text(f"AGENT_PERCENT_HOST={SECRET_HOST}\nLAB_NAME=agent-percent-lab-test\n"
                                  f"AGENT_PERCENT_PORT={SECRET_HOST}\n{SECRET_LINE}\n")
        code, text = world.deploy("install")
        self.assertEqual(code, 2)
        scan(self, {"refusal": text})
        self.assertFalse((world.home / "deploy.env").exists())

    def test_the_settings_file_has_its_mode_before_any_value_is_written(self):
        world = World(self, page=False)
        module = world.load()
        modes = []
        real = module.os.fdopen
        class Watch:
            def __getattr__(self, name):
                return getattr(os, name)
            @staticmethod
            def fdopen(fd, *args, **kwargs):
                if fcntl.fcntl(fd, fcntl.F_GETFL) & os.O_ACCMODE != os.O_RDONLY:  # files written, not files read
                    modes.append(os.fstat(fd).st_mode & 0o777)
                return real(fd, *args, **kwargs)
        module.os = Watch()
        code, text = world.deploy("install")
        self.assertEqual(code, 0, text)
        self.assertEqual(modes, [0o600])

    def test_every_unit_file_of_the_folders_is_installed_and_every_timer_enabled(self):
        """AP-61: a unit added beside the others but not to UNIT_FILES would never be installed."""
        world = World(self, page=False)
        module = world.load()
        found = sorted(str(path.relative_to(REPO)) for folder in ("infra/prod-server", "infra/monitor")
                       for path in (REPO / folder).iterdir() if path.suffix in (".service", ".timer", ".socket"))
        self.assertEqual(sorted(module.UNIT_FILES.values()), [p for p in found if p not in module.NOT_YET_INSTALLED])
        self.assertEqual(sorted(module.TIMERS), sorted(role for role in module.UNIT_FILES if role.endswith(".timer")))

    def test_a_unit_left_out_of_the_install_names_an_open_ticket_that_installs_it(self):
        """AP-61: a unit kept out of UNIT_FILES on purpose exists, is not installed too, and its ticket is still open."""
        module = World(self, page=False).load()
        for path, key in module.NOT_YET_INSTALLED.items():
            self.assertTrue((REPO / path).is_file(), path)
            self.assertNotIn(path, module.UNIT_FILES.values())
            tickets = [t for t in (REPO / "board").glob(f"*/*-{key}.md") if t.parent.name not in ("done", "cancelled")]
            self.assertEqual(len(tickets), 1, f"{path}: {key} is not an open ticket")

    def test_the_deploys_unit_reads_only_its_own_settings(self):
        text = (HERE / "agent-percent-deploy.service").read_text()
        self.assertEqual(re.findall(r"^EnvironmentFile=(.*)$", text, re.M), ["%h/deploy.env"])
        self.assertNotIn("show.env", text)
        self.assertIn("Type=oneshot", text)
        self.assertEqual(re.findall(r"^EnvironmentFile=(.*)$", (HERE / "agent-percent-updating.service").read_text(),
                                    re.M), ["%h/deploy.env"])


DEPLOY = "infra/prod-server/deploy"
BOARD = {f"infra/prod-server/agent-percent-board-status.{kind}": (HERE / f"agent-percent-board-status.{kind}").read_text()
         for kind in ("service", "timer")}
DEVSTATE = {f"infra/prod-server/agent-percent-devstate.{kind}": (HERE / f"agent-percent-devstate.{kind}").read_text()
            for kind in ("service", "timer")}
EIGHT = sorted(["show.service", "page.socket", "page.service", "updating.service", "deploy.service", "deploy.timer",
                "monitor.service", "monitor.timer"])
TEN = sorted(EIGHT + ["board-status.service", "board-status.timer"])
ON_TWO, ON_THREE = ["deploy.timer", "monitor.timer"], ["board-status.timer", "deploy.timer", "monitor.timer"]
TWELVE = sorted(TEN + ["devstate.service", "devstate.timer"])  # AP-77: the development state's two units
ON_FOUR, NO_BOARD = sorted(ON_THREE + ["devstate.timer"]), ["deploy.timer", "devstate.timer", "monitor.timer"]
DEV_UNIT = "agent-percent-test-devstate.timer"
BOARD_TIMER = f"{TEST_UNITS}-board-status.timer"


class Units(unittest.TestCase):
    """AP-68: a unit that a merge adds is installed and its timer switched on by the runs after that merge. The numbers
    are the cases of runs/AP-68/01-plan.md, as cut and folded by 03-plan-decision.md."""

    ERROR = f"failed for {SECRET_LOGIN} at {SECRET_IP} in {SECRET_HOME}"

    def words(self, world):
        return [r["result"] for r in world.records()]

    def alarms(self, world):
        path = world.state / "alarms.json"
        return [a["kind"] for a in json.loads(path.read_text())] if path.exists() else []

    def missing(self, *names):
        """A world whose timers are all on, with these unit files missing."""
        world = World(self)
        world.lab_running()
        for name in names:
            (world.unit_dir / f"{TEST_UNITS}-{name}").unlink()
        return world

    def never_switched_on(self, *names):
        """A world whose board status timer was never switched on, with these unit files missing."""
        world = self.missing(*names)
        world.note_on(*ON_TWO)
        world.set_timers(*ON_TWO)
        return world

    def unwritable(self, world, name):
        """The write of one unit fails, in the module loaded now; returns the list of the failures that happened."""
        module, fired = world.module, []
        real = module.write

        def write(path, text, mode=None):
            if path.name == f"{TEST_UNITS}-{name}":
                fired.append(path.name)
                raise PermissionError(errno.EACCES, self.ERROR, f"{SECRET_HOME}/{path.name}")
            real(path, text, mode)
        module.write = write
        return fired

    # ----- a merge that adds a unit and its timer, from the real old scripts

    def ap61_merge(self):
        """The server before AP-61, with 10c8a4a's script, and a merge that brings the two board status units, the script
        that lists them and the two units that no deploy installs yet."""
        world = World(self, before={DEPLOY: old_script("10c8a4a"), **dict.fromkeys(BOARD)})
        world.lab_running()
        (world.state / "units.json").unlink()  # that script kept no such file
        self.assertEqual((world.installed(), world.timers(0)), (EIGHT, ON_TWO))
        world.commit("a merge that adds a timer", {DEPLOY: (HERE / "deploy").read_text(), **BOARD, **DEVSTATE}, push=True)
        return world

    def test_u1_a_merge_that_adds_a_timer_ends_with_it_on(self):
        world = self.ap61_merge()
        self.assertEqual(world.poll()[0], 0)
        self.assertEqual((self.words(world), world.installed()), (["deployed"], EIGHT), "the old list lacks the new units")
        code, text, _ = world.poll()
        self.assertEqual(code, 0, text)
        self.assertEqual((world.installed(), world.timers(0), world.timers(1)), (TWELVE, ON_FOUR, ON_FOUR))
        self.assertEqual(world.poll(), (0, "", []), "the third run is quiet")
        self.assertEqual((world.installed(), world.timers(0)), (TWELVE, ON_FOUR))

    def todays_server(self):
        """The server on 2026-12-21: 1d985de's script checked out, eight units, two timers on, no units.json."""
        world = World(self, before={DEPLOY: old_script("1d985de")})
        world.lab_running()
        for name in ("board-status.service", "board-status.timer"):
            (world.unit_dir / f"{TEST_UNITS}-{name}").unlink()
        world.set_timers(*ON_TWO)
        (world.state / "units.json").unlink()
        self.assertEqual((world.checkout / DEPLOY).read_text(), old_script("1d985de"))
        self.assertEqual((world.installed(), world.timers(0), world.timers(1)), (EIGHT, ON_TWO, ON_TWO))
        self.assertEqual(world.poll()[2], [], "that script finds nothing to do")
        self.assertEqual(world.installed(), EIGHT)
        return world

    def test_u2_the_server_of_today_is_repaired_by_the_run_after_the_fix_arrives(self):
        for other_merge_first in (False, True):
            with self.subTest(other_merge_first=other_merge_first):
                world = self.todays_server()
                if other_merge_first:  # condition 5: the old script meets another merge before the fix
                    world.commit("docs: another merge", {"docs/other.md": "o\n"}, push=True)
                    self.assertEqual(world.poll()[0], 0)
                    self.assertEqual((world.installed(), world.timers(0)), (TEN, ON_TWO), "files in place, the timer off")
                fix = world.commit("the fix", {DEPLOY: (HERE / "deploy").read_text()}, push=True)
                code, text, _ = world.poll()
                self.assertEqual((code, world.head()), (0, fix), text)
                self.assertEqual((world.installed(), world.timers(0)), (TEN, ON_TWO), "run 1 is still the old script")
                self.assertEqual(world.records()[-1]["group"], "nothing")
                code, text, calls = world.poll()
                self.assertEqual(code, 0, text)
                self.assertEqual((world.installed(), world.timers(0), world.timers(1)), (TWELVE, ON_FOUR, ON_FOUR))
                self.assertEqual(calls, [["daemon-reload"], ["enable", "--now", BOARD_TIMER], ["enable", "--now", DEV_UNIT]])
                self.assertEqual(self.words(world)[-1], "units-installed")
                self.assertEqual(world.poll(), (0, "", []), "the third run is quiet")
                self.assertEqual(world.restarts(), [], "the show and the page were never restarted")

    # ----- each cause alone

    def test_u3_cause_1_units_the_old_list_lacked_are_installed_by_the_next_run(self):
        world = self.ap61_merge()
        world.poll()
        self.assertEqual(world.installed(), EIGHT)
        world.poll()
        self.assertEqual(world.installed(), TWELVE)

    def test_u4_cause_2_a_run_with_nothing_new_repairs_a_missing_unit(self):
        for failed_head in (False, True):  # True: main's newest commit is on the failed list (U23)
            with self.subTest(failed_head=failed_head):
                world = World(self)
                world.lab_running()
                if failed_head:
                    good = world.head()
                    world.commit("broken", {"broken": "1\n"}, push=True)
                    self.assertEqual(world.poll()[0], 1)
                    self.assertEqual(world.head(), good)
                unit = world.unit_dir / f"{TEST_UNITS}-page.service"
                text = unit.read_text()
                unit.unlink()
                code, out, calls = world.poll()
                self.assertEqual((code, calls), (0, [["daemon-reload"]]), out)
                self.assertEqual(unit.read_text(), text)
                self.assertEqual(self.words(world)[-1], "units-installed")

    def test_u5_cause_3_a_timer_that_was_never_switched_on_is_switched_on(self):
        world = self.never_switched_on()
        self.assertEqual((world.installed(), world.timers(0)), (TWELVE, ON_TWO))
        code, text, _ = world.poll()
        self.assertEqual(code, 0, text)
        self.assertEqual((world.timers(0), world.timers(1)), (ON_FOUR, ON_FOUR))

    # ----- a repair that fails

    def fails_then_works(self, world, breaks, mends, fired, words):
        """Three polls that fail, told once and tried every time; then one that works."""
        head = world.head()
        breaks()
        for number in (1, 2, 3):
            code, text, _ = world.poll()
            self.assertEqual(code, 1, text)
            self.assertIn(f"are not all in place ({words}); the next poll tries again", text)
            self.assertEqual(fired(), number, "every poll tries again")
        self.assertEqual((self.words(world), self.alarms(world)), (["units-failed"], ["units-failed"]), "told once")
        self.assertIn("not all in place", world.deploy("brief")[1])
        self.assertEqual((world.head(), (world.state / "failed").exists(), world.restarts()), (head, False, []))
        scan(self, world.outputs())
        mends()
        code, text, _ = world.poll()
        self.assertEqual(code, 0, text)
        self.assertEqual((self.words(world), self.alarms(world)), (["units-failed", "units-installed"], []))
        self.assertEqual((world.installed(), world.timers(0), world.timers(1)), (TWELVE, ON_FOUR, ON_FOUR))
        self.assertEqual(world.poll(), (0, "", []))

    def test_u6_a_timer_that_cannot_be_enabled(self):  # with U10: told once
        world = self.never_switched_on()
        self.fails_then_works(world, lambda: world.set_how(fail=[["enable", BOARD_TIMER]], error_text=self.ERROR),
                              world.set_how, lambda: world.calls("fired").count(["enable", BOARD_TIMER]),
                              "board-status.timer is not switched on")

    def test_u7_a_reload_that_fails(self):
        world = self.missing("board-status.service")
        self.fails_then_works(world, lambda: world.set_how(fail=[["daemon-reload", ""]], error_text=self.ERROR),
                              world.set_how, lambda: world.calls("fired").count(["daemon-reload", ""]),
                              "the manager did not reload")

    def test_u8_a_unit_folder_that_cannot_be_written(self):
        if os.geteuid() == 0:
            self.fail("run as root: a folder without the write mode does not stop a write")
        world = self.missing("board-status.service")
        self.addCleanup(world.unit_dir.chmod, 0o755)
        self.fails_then_works(world, lambda: world.unit_dir.chmod(0o500), lambda: world.unit_dir.chmod(0o755),
                              lambda: world.calls("systemctl").count(["daemon-reload"]), "a unit file is missing or different")

    def test_u9_a_unit_that_cannot_be_written_during_a_deploy_of_the_show(self):
        last = "infra/prod-server/agent-percent-board-status.timer"
        first = "infra/prod-server/agent-percent-show.service"
        world = World(self)
        world.lab_running()
        target = world.commit("a merge of the show", {"services/runner/x.py": "x\n", last: BOARD[last] + "# new\n",
                                                      first: (REPO / first).read_text() + "# new\n"}, push=True)
        world.load()
        fired = self.unwritable(world, "board-status.timer")
        code, text = world.deploy("auto")
        self.assertEqual((code, world.head()), (1, target), text)
        self.assertEqual(len(fired), 2, "once in the switch, once in the look after the deploy")
        self.assertEqual(self.words(world), ["deployed", "units-failed"])
        self.assertIsNone(world.records()[0]["rollback"])
        verbs = [c[0] for c in world.calls("systemctl")]
        self.assertLess(verbs.index("daemon-reload"), verbs.index("stop"))
        self.assertEqual(world.calls("systemctl").count(["restart", f"{TEST_UNITS}-show.service"]), 1)
        restarts = len(world.restarts())
        for _ in range(2):
            world.load()
            fired = self.unwritable(world, "board-status.timer")
            self.assertEqual((world.deploy("auto")[0], len(fired)), (1, 1))
        self.assertEqual(len(world.restarts()), restarts, "the next polls restart nothing")
        self.assertFalse((world.results / "updating").exists())
        scan(self, world.outputs())
        self.assertEqual(world.poll()[0], 0)
        self.assertIn("# new", (world.unit_dir / BOARD_TIMER).read_text())

    def test_u9_what_was_written_before_the_failure_is_reloaded_before_the_restart(self):
        """Condition 3, where only the caught error can ask for the reload: `changed` does not count a socket's file."""
        socket_unit = "infra/prod-server/agent-percent-page.socket"
        world = self.missing("board-status.timer")
        world.commit("a merge of the show", {"services/runner/x.py": "x\n",
                                             socket_unit: (REPO / socket_unit).read_text() + "# new\n"}, push=True)
        world.load()
        fired = self.unwritable(world, "board-status.timer")
        self.assertEqual(world.deploy("auto")[0], 1)
        self.assertEqual(len(fired), 3, "the look before the deploy, the switch, the look after it")
        self.assertIn("# new", (world.unit_dir / f"{TEST_UNITS}-page.socket").read_text())
        verbs = [c[0] for c in world.calls("systemctl")]
        self.assertEqual(verbs[:verbs.index("stop")].count("daemon-reload"), 2, "the look before the deploy, then the switch")
        self.assertEqual(self.words(world), ["units-failed", "deployed", "units-failed"])

    def test_condition_2_a_failed_repair_wins_over_every_other_end_of_the_run(self):
        """And a repair that worked leaves the other exit codes as they are; with it U22, the hold."""
        def held(world):
            world.commit("lab", {"services/runner/lab/lab.py": "# a new lab\n"}, push=True)
            world.load().MONITOR = world.root / "no-monitor.py"
            return world.deploy("auto")

        def unreachable(world):
            (world.fake / "ls-remote-answer").write_text("garbage\n")
            return world.deploy("auto")

        def refused(world):
            return world.deploy("no-such-tag")
        for end, own in ((held, 3), (unreachable, 5), (refused, 2)):
            for broken in (False, True):
                with self.subTest(end=end.__name__, broken=broken):
                    world = self.missing("board-status.service")
                    if broken:
                        world.set_how(fail=[["daemon-reload", ""]])
                    code, text = end(world)
                    self.assertIn(end.__name__, text)
                    self.assertEqual(code, 1 if broken else own, text)
                    self.assertEqual(world.calls("fired"), [["daemon-reload", ""]] if broken else [])
                    self.assertEqual(world.installed(), TWELVE)
                    self.assertEqual(self.words(world)[0], "units-failed" if broken else "units-installed")

    # ----- quiet runs, and a repair that touches nothing else

    def files(self, world):
        return {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for top in (world.state, world.home, world.results)
                for p in top.rglob("*") if p.is_file() and p.name != "last-poll"}

    def test_u11_quiet_runs_call_nothing_and_change_no_file(self):
        world = World(self)
        world.lab_running()
        world.poll()  # makes the lock's file
        before = self.files(world)
        self.assertIn(str(world.state / "units.json"), before)
        for _ in range(20):
            self.assertEqual(world.poll(), (0, "", []))
        self.assertEqual(self.files(world), before)

    def test_u12_a_repair_restarts_nothing(self):
        world = self.never_switched_on("board-status.service", "board-status.timer", "page.service")
        self.assertEqual(world.poll()[0], 0)
        self.assertEqual((world.installed(), world.timers(0)), (TWELVE, ON_FOUR))
        self.assertEqual(world.restarts(), [], "no restart, start or stop")

    def test_u13_a_repair_while_the_page_is_unwell_rolls_nothing_back(self):
        for how in ("auto", "by hand"):
            with self.subTest(how=how):
                world = self.missing("page.service")
                before = world.head()
                world.how["broken_always"] = True
                code, text = world.deploy("auto") if how == "auto" else world.deploy()
                self.assertEqual((code, world.head(), world.installed()), (0, before, TWELVE), text)
                self.assertFalse((world.state / "failed").exists())
                self.assertEqual((self.words(world), world.restarts()), (["units-installed"], []))

    # ----- what a person did

    def test_u14_a_timer_turned_off_by_a_person_stays_off(self):  # with U15: stopped only
        for verb, enabled in ((("disable", "--now"), NO_BOARD), (("stop",), ON_FOUR)):
            with self.subTest(verb=verb[0]):
                world = World(self)
                world.lab_running()
                world.person(*verb, BOARD_TIMER)
                self.assertEqual((world.timers(0), world.timers(1)), (enabled, NO_BOARD))
                for _ in range(3):
                    self.assertEqual(world.poll(), (0, "", []))
                world.commit("docs", {"docs/a.md": "a\n"}, push=True)
                self.assertEqual(world.poll()[0], 0)
                self.assertEqual(world.poll()[0], 0)
                self.assertEqual((world.timers(0), world.timers(1)), (enabled, NO_BOARD))

    def test_u16_a_monitor_turned_off_is_not_switched_on_by_a_lost_note(self):
        world = World(self)
        world.lab_running()
        world.person("disable", "--now", f"{TEST_UNITS}-monitor.timer")
        (world.state / "units.json").unlink()
        code, text, calls = world.poll()
        self.assertEqual((code, calls), (0, [["daemon-reload"], ["enable", "--now", BOARD_TIMER],
                                             ["enable", "--now", DEV_UNIT]]), text)
        self.assertEqual(world.timers(0), ["board-status.timer", "deploy.timer", "devstate.timer"])

    def test_u19_a_timer_removed_by_a_merge_and_added_again_is_switched_on_again(self):
        script = (HERE / "deploy").read_text()
        without = re.sub(r'    "board-status\.(service|timer)": .*\n', "", script).replace(' "board-status.timer",', "")
        self.assertEqual(script.count("\n") - without.count("\n"), 2)
        world = World(self)
        world.lab_running()
        world.commit("the board status goes", {DEPLOY: without}, removed=list(BOARD), push=True)
        self.assertEqual(world.poll()[0], 0)
        self.assertEqual(world.poll(), (0, "", []))
        self.assertEqual(world.installed(), TWELVE, "the files stay; the README says who removes them")
        world.person("disable", "--now", BOARD_TIMER)
        world.commit("the board status comes back", {DEPLOY: script, **BOARD}, push=True)
        for _ in range(2):
            self.assertEqual(world.poll()[0], 0)
        self.assertEqual((world.installed(), world.timers(0), world.timers(1)), (TWELVE, ON_FOUR, ON_FOUR))

    def test_u24_the_units_of_a_failed_commit_are_not_installed(self):
        world = self.never_switched_on("page.service")
        (world.state / "failed").write_text(world.head() + "\n")
        self.assertEqual(world.poll(), (0, "", []))
        self.assertEqual((world.timers(0), "page.service" in world.installed()), (ON_TWO, False))

    # ----- the note itself

    def test_u20_a_run_killed_at_the_reload_is_finished_by_the_next(self):
        world = self.missing("board-status.service")  # a service alone: no timer to enable asks for the reload again
        world.set_how(hang=["daemon-reload"])
        run = subprocess.Popen([sys.executable, str(world.checkout / DEPLOY), "auto"], start_new_session=True,
                               env={**world.env, "PYTHONDONTWRITEBYTECODE": "1"}, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)

        def end_group():
            with contextlib.suppress(ProcessLookupError):
                os.killpg(run.pid, signal.SIGKILL)
        self.addCleanup(end_group)
        deadline = time.monotonic() + 20
        while ["daemon-reload"] not in world.calls("systemctl"):
            self.assertLess(time.monotonic(), deadline, "the reload did not begin")
            time.sleep(0.05)
        run.kill()
        self.assertEqual(run.wait(), -signal.SIGKILL)
        self.assertEqual(world.installed(), TWELVE, "the file was written before the kill")
        world.set_how()
        code, text, calls = world.poll()
        self.assertEqual((code, calls), (0, [["daemon-reload"]]), text)
        self.assertEqual(world.poll(), (0, "", []))

    def test_u21_a_note_of_the_wrong_shape_is_read_as_missing(self):  # its bytes and shapes: Damaged and Shapes
        for on in (5, None, True, "board-status.timer", {"board-status.timer": 1}, [5, ["board-status.timer"], None]):
            with self.subTest(on=on):
                world = World(self)
                world.lab_running()
                world.person("disable", "--now", BOARD_TIMER)
                (world.state / "units.json").write_text(json.dumps({"on": on, "open": False}))
                code, text, _ = world.poll()
                self.assertEqual((code, world.timers(0)), (0, ON_FOUR), text)
                self.assertEqual(json.loads((world.state / "units.json").read_text()),
                                 {"on": ["board-status.timer", "devstate.timer"], "open": False})

    def test_an_install_by_hand_switches_every_timer_on_and_notes_it(self):
        world = World(self)
        world.lab_running()
        for timer in ("monitor.timer", "board-status.timer"):
            world.person("disable", "--now", f"{TEST_UNITS}-{timer}")
        (world.state / "units.json").unlink()
        code, text = world.deploy("install")
        self.assertEqual((code, world.timers(0)), (0, ON_FOUR), text)
        world.person("disable", "--now", BOARD_TIMER)
        self.assertEqual(world.poll(), (0, "", []))
        self.assertEqual(world.timers(0), NO_BOARD)

    # ----- the test's own names, and the timers themselves

    def test_u25_a_test_names_only_its_own_units_and_writes_only_in_its_folder(self):
        world = self.never_switched_on("board-status.service")
        self.assertEqual(shutil.which("systemctl", path=world.env["PATH"]), str(world.bin / "systemctl"))
        module, written = world.load(), []
        real = module.write

        def write(path, text, mode=None):
            written.append(path)
            real(path, text, mode)
        module.write = write
        world.deploy("auto")
        named = [a for call in world.calls("systemctl") for a in call[1:] if not a.startswith("--")]
        self.assertTrue(named and written)
        self.assertEqual([n for n in named if not n.startswith(f"{TEST_UNITS}-")], [])
        self.assertEqual([p for p in written if not p.is_relative_to(world.root)], [])

    def test_u27_every_timer_is_started_again_after_a_restart_of_the_server(self):
        module = World(self, page=False).load()
        for timer in module.TIMERS:
            install = (REPO / module.UNIT_FILES[timer]).read_text().partition("\n[Install]\n")[2]
            self.assertIn("WantedBy=timers.target\n", install, timer)


class Viewer(unittest.TestCase):
    """The stand-in: fixed routes and bodies, a time limit and a size cap on a request, nothing of it echoed."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.marker = Path(folder.name) / "updating"
        patches = [mock.patch.object(updating, "MARKER", self.marker), mock.patch.object(updating, "HEAD_SECONDS", 1)]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        self.server = updating.server(free_port(), bind_seconds=1)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def ask(self, raw, wait=5):
        with socket.create_connection(("127.0.0.1", self.port), timeout=wait) as sock:
            sock.sendall(raw)
            data = b""
            with contextlib.suppress(OSError):
                while chunk := sock.recv(65536):
                    data += chunk
        return data

    def test_the_page_says_that_it_is_being_updated_and_comes_back(self):
        data = self.ask(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
        self.assertTrue(data.startswith(b"HTTP/1.1 200 "))
        self.assertIn(b"X-Agent-Percent: updating", data)
        self.assertIn(b"Retry-After: 10", data)
        self.assertIn(b"being updated", data)
        self.assertIn(b'http-equiv="refresh"', data)
        self.assertIn(b'{"updating": true', self.ask(b"GET /story?after=5 HTTP/1.1\r\n\r\n"))
        self.assertTrue(self.ask(b"GET /version HTTP/1.1\r\n\r\n").startswith(b"HTTP/1.1 503 "))

    def test_a_failed_update_is_told_as_a_failure(self):
        self.marker.write_text(json.dumps({"failed": True}))
        data = self.ask(b"GET / HTTP/1.1\r\n\r\n")
        self.assertIn(b"The update failed", data)
        self.assertNotIn(b"being updated", data)
        self.assertIn(b'"failed": true', self.ask(b"GET /story HTTP/1.1\r\n\r\n"))

    def test_every_other_path_is_a_fixed_404_that_echoes_nothing(self):
        for path in (b"/../agent.log", b"/%2e%2e/x", b"/" + SECRET_HOST.encode(), b"/story/../x"):
            data = self.ask(b"GET " + path + b" HTTP/1.1\r\nHost: " + SECRET_IP.encode() + b"\r\n\r\n")
            self.assertTrue(data.startswith(b"HTTP/1.1 404 "), path)
            self.assertTrue(data.endswith(b"\r\n\r\nNot found"), path)
            for secret in (SECRET_HOST, SECRET_IP):
                self.assertNotIn(secret.encode(), data)

    def test_a_slow_client_is_let_go(self):
        began = time.monotonic()
        with socket.create_connection(("127.0.0.1", self.port), timeout=5) as sock:
            data = b""
            with contextlib.suppress(OSError):
                for _ in range(40):
                    sock.sendall(b"G")
                    time.sleep(0.25)
                while chunk := sock.recv(1024):
                    data += chunk
        self.assertLess(time.monotonic() - began, 4.5)
        self.assertTrue(data == b"" or data.startswith(b"HTTP/1.1 400 "))

    def test_an_oversized_request_line_is_refused(self):
        data = self.ask(b"GET /" + b"a" * 5000 + b" HTTP/1.1\r\n\r\n")
        self.assertTrue(data.startswith(b"HTTP/1.1 400 "), data[:40])

    def test_a_head_over_its_cap_is_refused_however_it_arrives(self):
        head = b"GET / HTTP/1.1\r\nX-Pad: " + b"a" * 9000 + b"\r\n\r\n"
        self.assertTrue(self.ask(head).startswith(b"HTTP/1.1 400 "), "a 9 KB head sent at once")
        self.assertTrue(self.ask(b"GET / HTTP/1.1\r\nX-Pad: " + b"a" * 8000 + b"\r\n\r\n").startswith(b"HTTP/1.1 200 "),
                        "a head under the cap is answered")

    def test_the_stand_in_answers_never_with_a_server_error(self):
        for path in (b"/", b"/lab", b"/cv", b"/story", b"/level"):
            self.assertTrue(self.ask(b"GET " + path + b" HTTP/1.1\r\n\r\n").startswith(b"HTTP/1.1 200 "), path)

    def test_the_page_shows_the_update_and_reloads_only_on_its_own_commit(self):
        page = (REPO / "services" / "web" / "live" / "index.html").read_text()
        self.assertIn("news.updating", page)
        self.assertIn("being updated", page)
        self.assertIn("The update failed", page)
        self.assertRegex(page, r"\.started;")
        self.assertNotRegex(page, r"\)\)\.head\b|version\.head|\.head;")

    def test_the_served_files_take_no_path_or_parameter(self):
        import serve  # noqa: E402  (only here: it reads its settings when imported)
        with tempfile.TemporaryDirectory() as folder:
            results = Path(folder)
            (results / "deploys.json").write_text('[{"result": "deployed"}]')
            (results / "secret.txt").write_text(SECRET_LINE)
            handler = type("P", (serve.Page,), {"results": results})
            server = serve.server(handler, free_port())
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            port = server.server_address[1]
            def get(path):
                with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
                    sock.sendall(b"GET " + path + b" HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n")
                    data = b""
                    while chunk := sock.recv(65536):
                        data += chunk
                return data
            self.assertIn(b'[{"result": "deployed"}]', get(b"/deploys"))
            self.assertIn(b'[{"result": "deployed"}]', get(b"/deploys?file=secret.txt"))
            for path in (b"/deploys/../secret.txt", b"/deploys/secret.txt", b"/version/x"):
                self.assertTrue(get(path).startswith(b"HTTP/1.0 404"), path)
            version = json.loads(get(b"/version").split(b"\r\n\r\n", 1)[1])
            self.assertEqual(sorted(version), ["head", "started"])
            self.assertIn(b"X-Agent-Percent: page", get(b"/"))


class Idea(unittest.TestCase):
    def world_with_agent(self, seconds, open_idea=True, alive=True):
        world = World(self)
        world.lab_running()
        world.commit("runner", {"services/runner/x.py": "x\n"}, push=True)
        fake = world.root / "agent" / "agent.py"
        fake.parent.mkdir()
        fake.write_text(FAKE_AGENT)
        if alive:
            agent = subprocess.Popen([sys.executable, str(fake), str(seconds)])
            self.addCleanup(lambda: (agent.kill(), agent.wait()))
            (world.results / "agent.pid").write_text(f"{agent.pid}\n")
        else:
            (world.results / "agent.pid").write_text("999999\n")
        line = {"number": 3, "end": "open" if open_idea else "done", "tokens": 5}
        (world.results / "ideas.jsonl").write_text(json.dumps({"number": 2, "end": "done"}) + "\n" + json.dumps(line) + "\n")
        return world

    def deploy_and_time(self, world, **limits):
        began = time.monotonic()
        code, text = world.deploy(**limits)
        self.assertEqual(code, 0, text)
        return world.records()[-1]["idea"], time.monotonic() - began

    def test_an_idea_that_ends_within_the_limit_is_waited_for(self):
        world = self.world_with_agent(1)
        def close():
            time.sleep(1)
            (world.results / "ideas.jsonl").write_text(json.dumps({"number": 3, "end": "done"}) + "\n")
        threading.Thread(target=close, daemon=True).start()
        idea, took = self.deploy_and_time(world, IDEA_LIMIT=5)
        self.assertEqual(idea, "ended")
        self.assertGreaterEqual(took, 0.9)
        self.assertLess(took, 5)
        calls = [c[:2] for c in world.restarts()]
        self.assertIn(["restart", f"{TEST_UNITS}-show.service"], calls)

    def test_an_idea_past_the_limit_is_cut_and_the_restart_goes_ahead(self):
        world = self.world_with_agent(30)
        idea, took = self.deploy_and_time(world, IDEA_LIMIT=1.5)
        self.assertEqual(idea, "cut")
        self.assertGreaterEqual(took, 1.4)
        self.assertIn(["restart", f"{TEST_UNITS}-show.service"], [c[:2] for c in world.restarts()])

    def test_an_open_idea_of_a_dead_agent_is_not_waited_for(self):
        world = self.world_with_agent(0, alive=False)
        idea, took = self.deploy_and_time(world, IDEA_LIMIT=5)
        self.assertEqual(idea, "none")
        self.assertLess(took, 4)

    def test_a_huge_or_broken_notes_file_is_read_by_its_tail_only(self):
        world = self.world_with_agent(30)
        notes = world.results / "ideas.jsonl"
        with open(notes, "w") as out:
            for number in range(60000):
                out.write(json.dumps({"number": number, "end": "done", "idea": "x" * 100}) + "\n")
            out.write(json.dumps({"number": 60001, "end": "open"}) + "\n")
        module = world.load()
        module.RESULTS = world.results
        read = []
        real_open = module.open_regular

        def counting_open(path):  # every reader of the deploy opens through open_regular (round 3)
            handle = real_open(path)
            real_read = handle.read
            def counted(*a):
                data = real_read(*a)
                read.append(len(data))
                return data
            handle.read = counted
            return handle
        module.open_regular = counting_open
        self.assertTrue(module.idea_open())
        self.assertLessEqual(sum(read), 64 * 1024)
        with open(notes, "a") as out:
            out.write('{"number": 60002, "end": "op')
        self.assertFalse(module.idea_open())

    def test_the_wait_is_on_the_monotonic_clock(self):
        world = self.world_with_agent(30)
        module = world.load(IDEA_LIMIT=1)
        module.RESULTS = world.results
        real = time
        class SteppingBack:
            sleep, strftime, monotonic = staticmethod(real.sleep), staticmethod(real.strftime), staticmethod(real.monotonic)
            t = 1_000_000.0
            @classmethod
            def time(cls):
                cls.t -= 3600
                return cls.t
        module.time = SteppingBack
        answer = []
        thread = threading.Thread(target=lambda: answer.append(module.wait_for_idea()), daemon=True)
        thread.start()
        thread.join(6)
        self.assertEqual(answer, ["cut"])

    def test_the_agent_names_the_update_as_the_reason(self):
        sys.path.insert(0, str(REPO / "services" / "runner" / "agent"))
        sys.path.insert(0, str(REPO / "services" / "runner" / "lab"))
        import agent  # noqa: E402
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(agent, "RESULTS", Path(folder)):
                with self.assertRaises(agent.Stop) as stop:
                    agent.away()
                self.assertEqual((str(stop.exception), stop.exception.why), ("The maintainer left.", "away"))
                (Path(folder) / "updating").write_text("{}")
                with self.assertRaises(agent.Stop) as stop:
                    agent.away()
                self.assertEqual((str(stop.exception), stop.exception.why), ("Cut off by an update.", "update"))
        show = (REPO / "services" / "runner" / "show").read_text()
        self.assertIn('not in ("away", "done", "update")', show)


class Health(unittest.TestCase):
    def broken(self, part, **how):
        world = World(self)
        world.lab_running()
        world.how.update(how)
        module = world.load(PROBE_HTTP=3)  # the real probe limit: a sound part is not failed by a loaded machine
        with mock.patch.dict(os.environ, world.env, clear=True):
            began = time.monotonic()
            parts = module.health(module.Settings(), world.head(), "show", True, wait_unit=False)
            took = time.monotonic() - began
        failed = sorted(p for p, v in parts.items() if v == "fail")
        self.assertEqual(failed, [part], parts)
        self.assertLess(took, 2 + 3 * 3 + 2)
        return world, module

    def test_all_four_parts_pass_on_a_good_show(self):
        world = World(self)
        world.lab_running()
        module = world.load()
        with mock.patch.dict(os.environ, world.env, clear=True):
            self.assertEqual(module.health(module.Settings(), world.head(), "show", True),
                             {"a": "pass", "b": "pass", "c": "pass", "d": "pass"})

    def test_a_the_stand_in_or_another_page_is_not_the_page(self):
        self.broken("a", marker="updating")
        self.broken("a", marker=None)

    def test_b_the_story_must_be_json_and_the_picture_a_whole_jpeg_under_the_cap(self):
        self.broken("b", story="text")
        self.broken("b", story="endless")
        self.broken("b", story="huge")
        self.broken("b", picture="none")
        self.broken("b", picture="text")
        self.broken("b", picture="huge")

    def test_b_a_slow_answer_is_cut_by_the_probes_own_limit(self):
        self.broken("b", slow="/story")

    def test_c_the_lab_runs_the_image_of_the_deployed_tree(self):
        world = World(self)
        world.lab_running(tree="b" * 40)
        module = world.load()
        with mock.patch.dict(os.environ, world.env, clear=True):
            self.assertEqual(module.health(module.Settings(), world.head(), "show", True)["c"], "fail")
        world = World(self)
        world.lab_running()
        data = world.docker_state()
        data["images"]["sha256:" + "c" * 64] = data["images"]["sha256:" + "a" * 64]
        data["tags"][TEST_LAB] = "sha256:" + "c" * 64
        (world.fake / "docker.json").write_text(json.dumps(data))
        module = world.load()
        with mock.patch.dict(os.environ, world.env, clear=True):
            self.assertEqual(module.health(module.Settings(), world.head(), "show", True)["c"], "fail")

    def test_c_a_daemon_that_hangs_is_cut_by_its_own_limit(self):
        world = World(self)
        world.lab_running()
        world.set_how(docker_sleep=5)
        module = world.load(PROBE_DOCKER=1)
        with mock.patch.dict(os.environ, world.env, clear=True):
            began = time.monotonic()
            self.assertEqual(module.part_c(module.Settings(), "x"), "fail")
        self.assertLess(time.monotonic() - began, 3)

    def test_d_the_show_reports_the_deployed_commit(self):
        self.broken("d", head="0" * 40)
        self.broken("d", started="0" * 40)

    def test_a_unit_stuck_in_activating_is_waited_for_only_within_its_bound(self):
        world = World(self)
        world.lab_running()
        world.set_how(active="activating")
        module = world.load(RESTART_SECONDS=1)
        with mock.patch.dict(os.environ, world.env, clear=True):
            began = time.monotonic()
            module.health(module.Settings(), world.head(), "show", True)
        self.assertLess(time.monotonic() - began, 1 + 2 + 2 + 2)

    def test_the_probe_log_counts_the_stand_in_as_down(self):
        world = World(self)
        module = world.load()
        (world.fake / "mode").write_text("updating")
        with mock.patch.dict(os.environ, world.env, clear=True):
            probe = module.Probe(module.Settings(), world.root / "probe.log")
            probe.start()
            time.sleep(1.5)
            (world.fake / "mode").write_text("page")
            time.sleep(1.2)
            probe.end()
        codes = [line.split()[1] for line in (world.root / "probe.log").read_text().splitlines()]
        self.assertEqual(codes[0], "503")
        self.assertEqual(codes[-1], "200")
        self.assertGreaterEqual(probe.updating, 1)
        done = sh(str(HERE / "downtime"), str(world.root / "probe.log"))
        self.assertRegex(done.stdout, r"^[1-3] seconds down in 1 outage,")

    def test_the_deploy_reads_the_seconds_of_downtime_whatever_the_count_of_outages(self):
        """AP-45 condition 11: the first line of downtime, read as tool() reads it, by the pattern deploy holds."""
        source = (HERE / "deploy").read_text()
        patterns = re.findall(r'number = re\.match\(r"([^"]+)", line\)', source)
        self.assertEqual(patterns, [r"(\d+) seconds"], "deploy reads downtime by one pattern")
        self.assertIn('code, line = tool("downtime", ', source)
        cases = [(["10:00:00 200", "10:00:01 200"], 0),
                 (["10:00:00 200", "10:00:01 503", "10:00:04 200"], 3),
                 (["10:00:00 200", "10:00:01 503", "10:00:04 200", "10:00:05 000", "10:00:07 200"], 5)]
        read = []
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "probe.log"
            for lines, seconds in cases:
                log.write_text("".join(line + "\n" for line in lines))
                done = sh(str(HERE / "downtime"), str(log), check=False)
                self.assertEqual(done.returncode, 0, done.stderr)
                line = (done.stdout.splitlines() or [""])[0][:200]
                number = re.match(patterns[0], line)
                self.assertIsNotNone(number, line)
                read.append(int(number[1]))
        self.assertEqual(read, [seconds for _, seconds in cases])


class Rollback(unittest.TestCase):
    def test_a_broken_commit_rolls_back_to_the_last_good_one_and_is_not_retried(self):
        world = World(self)
        world.lab_running()
        good = world.commit("Merge pull request #1 from trivox-and-ai/agent/AP-70-good", {"docs/a.md": "a\n"}, push=True)
        self.assertEqual(world.deploy("auto")[0], 0)
        failed = world.commit("Merge pull request #2 from trivox-and-ai/agent/AP-71-bad", {"broken": "1\n",
                              "services/runner/x.py": "x\n"}, push=True)
        self.assertEqual(world.deploy("auto")[0], 1)
        self.assertEqual(world.head(), good)
        broken = world.commit("Merge pull request #3 from trivox-and-ai/agent/AP-72-also-bad",
                              {"services/runner/y.py": "y\n"}, push=True)
        self.assertEqual(world.deploy("auto")[0], 1)
        self.assertEqual(world.head(), good, "back to the last good commit, not to the one before")
        record = world.records()[-1]
        self.assertEqual(record["result"], "rolled-back")
        self.assertEqual(record["rollback"]["to"], good)
        self.assertEqual(record["ticket"], "AP-72")
        self.assertEqual(record["health"]["d"], "fail")
        self.assertTrue(all(v in ("pass", "skip") for v in record["rollback"]["health"].values()))
        failed_list = (world.state / "failed").read_text()
        self.assertIn(failed, failed_list)
        self.assertIn(broken, failed_list)
        count = len(world.restarts())
        self.assertEqual(world.deploy("auto")[0], 0)
        self.assertEqual(len(world.restarts()), count, "the failed head is not tried again by itself")
        brief = world.deploy("brief")[1]
        self.assertIn("AP-72", brief)
        self.assertIn("rolled back", brief)
        self.assertFalse((world.results / "updating").exists())

    def test_a_rollback_builds_nothing_and_takes_the_previous_image(self):
        world = World(self)
        world.lab_running()
        before = world.docker_state()["tags"][TEST_LAB]
        world.set_how(show_builds=False)
        world.commit("a broken lab", {"services/runner/lab/lab.py": "# broken\n", "broken": "1\n"}, push=True)
        self.assertEqual(world.deploy("auto")[0], 1)
        builds = [c for c in world.calls("docker") if c[0] == "build"]
        self.assertEqual(len(builds), 1, "the deploy's build only; the rollback builds nothing")
        self.assertEqual(world.docker_state()["tags"][TEST_LAB], before, "the lab's tag is back on the previous image")

    def test_a_rollback_that_fails_too_leaves_the_failure_said_and_tries_nothing_more(self):
        world = World(self)
        world.lab_running()
        self.assertEqual(world.deploy("auto")[0], 0)
        world.commit("docs", {"docs/a.md": "a\n"}, push=True)
        self.assertEqual(world.deploy("auto")[0], 0)
        good = world.head()
        world.commit("Merge pull request #9 from x/agent/AP-73-bad", {"services/runner/x.py": "x\n"}, push=True)
        world.how["broken_always"] = True
        self.assertEqual(world.deploy("auto")[0], 1)
        self.assertEqual(world.head(), good)
        shows = [c for c in world.restarts() if c[:2] == ["restart", f"{TEST_UNITS}-show.service"]]
        self.assertEqual(len(shows), 2, "the deploy and one rollback, no third try")
        self.assertEqual(world.restarts()[-1][:2], ["start", f"{TEST_UNITS}-updating.service"])
        self.assertTrue(json.loads((world.results / "updating").read_text())["failed"])
        self.assertEqual(world.records()[-1]["result"], "rollback-failed")
        brief = world.deploy("brief")[1]
        self.assertIn("critical", brief)
        self.assertIn("rollback", brief)
        count = len(world.restarts())
        self.assertEqual(world.deploy("auto")[0], 0)
        self.assertEqual(len(world.restarts()), count)

    def test_the_first_deploy_takes_a_healthy_running_commit_as_the_last_good_one(self):
        world = World(self)
        world.lab_running()
        running = world.head()
        world.commit("bad", {"services/runner/x.py": "x\n", "broken": "1\n"}, push=True)
        self.assertEqual(world.deploy("auto")[0], 1)
        self.assertEqual(world.head(), running)
        self.assertEqual(world.records()[-1]["result"], "rolled-back")

    def test_the_first_deploy_without_a_healthy_running_commit_has_no_rollback(self):
        world = World(self)
        world.lab_running()
        world.how["broken_always"] = True
        world.commit("bad", {"services/runner/x.py": "x\n"}, push=True)
        code, text = world.deploy("auto")
        self.assertEqual(code, 1)
        self.assertIn("no commit to roll back to", text)
        self.assertEqual(world.records()[-1]["result"], "failed-no-target")
        self.assertIn("critical", world.deploy("brief")[1])
        shows = [c for c in world.restarts() if c[:2] == ["restart", f"{TEST_UNITS}-show.service"]]
        self.assertEqual(len(shows), 1)

    def test_a_page_failing_on_both_commits_names_the_settings(self):
        world = World(self)
        world.lab_running()
        self.assertEqual(world.deploy("auto")[0], 0)
        world.commit("docs", {"docs/a.md": "a\n"}, push=True)
        self.assertEqual(world.deploy("auto")[0], 0)
        world.commit("runner", {"services/runner/x.py": "x\n"}, push=True)
        world.how["marker"] = None
        self.assertEqual(world.deploy("auto")[0], 1)
        self.assertIn("the settings may have changed", world.deploy("brief")[1])

    def test_a_half_finished_deploy_is_finished_with_an_alarm(self):
        world = World(self)
        world.lab_running()
        (world.results / "updating").write_text(json.dumps({"since": "2026-12-16T00:00:00Z", "from": world.head(),
                                                            "to": world.head()}))
        (world.fake / "mode").write_text("updating")
        self.assertEqual(world.deploy("auto")[0], 0)
        self.assertFalse((world.results / "updating").exists())
        self.assertEqual(world.mode(), "page")
        self.assertEqual(world.records()[-1]["result"], "recovered")
        self.assertIn("stopped half-way", world.deploy("brief")[1])

    def test_a_live_deploy_that_runs_long_is_not_taken_for_a_dead_one(self):
        world = World(self)
        world.state.mkdir(exist_ok=True)
        (world.results / "updating").write_text(json.dumps({"since": "2000-01-01T00:00:00Z", "from": world.head(),
                                                            "to": world.head()}))
        with open(world.state / "lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.assertEqual(world.deploy("auto")[0], 4)
        self.assertTrue((world.results / "updating").exists())
        self.assertEqual(world.restarts(), [])

    def test_a_document_change_moves_head_but_not_started(self):
        world = World(self)
        world.lab_running()
        started = (world.fake / "started").read_text()
        new = world.commit("docs", {"docs/a.md": "a\n"}, push=True)
        self.assertEqual(world.deploy()[0], 0)
        self.assertEqual(world.head(), new)
        self.assertEqual((world.fake / "started").read_text(), started)
        self.assertEqual(world.records()[-1]["health"]["d"], "pass")

    def test_the_lists_are_capped_and_a_gone_commit_is_skipped(self):
        world = World(self)
        module = world.load()
        with mock.patch.dict(os.environ, world.env, clear=True):
            state = module.State(module.Settings())
            keep = "f" * 40
            state.add("failed", keep)
            for number in range(250):
                state.add("failed", "%040x" % number, keep=keep)
            found = state.commits("failed")
            self.assertEqual(len(found), 200)
            self.assertIn(keep, found)
            self.assertIn("%040x" % 249, found)
            state.add("good", world.head())
            state.add("good", "e" * 40)
            self.assertEqual(module.last_good(state, "1" * 40), world.head())


class Damaged(unittest.TestCase):
    """Round 2 (14-test.md, row 43): every file the deploy reads that a crash, a full disk or a person could damage
    survives any bytes (empty, cut short, not UTF-8, the wrong shape of JSON): read as nothing, or repaired with an
    alarm, never a crash. One test per reader."""

    BAD = b"\xff\xfe\x00 not text \xc3("

    def test_damaged_commit_lists_neither_stop_the_deploy_nor_bring_a_failed_commit_back(self):
        world = World(self)
        world.lab_running()
        good = world.commit("Merge pull request #1 from trivox-and-ai/agent/AP-80-good", {"docs/a.md": "a\n"}, push=True)
        self.assertEqual(world.deploy("auto")[0], 0)
        failed = world.commit("Merge pull request #2 from trivox-and-ai/agent/AP-81-bad", {"broken": "1\n",
                              "services/runner/x.py": "x\n"}, push=True)
        self.assertEqual(world.deploy("auto")[0], 1)
        for name in ("good", "failed"):
            with open(world.state / name, "ab") as damaged:
                damaged.write(self.BAD + b"\n" + b"c" * 17)  # bad bytes, then a commit cut short by a crash
        code, text = world.deploy("auto")
        self.assertEqual(code, 0, text)
        self.assertEqual(world.head(), good, "the failed commit is still in its list and is not tried again")
        self.assertEqual((world.state / "failed").read_bytes().decode("ascii").split(), [failed], "repaired when read")
        brief = world.deploy("brief")[1]
        self.assertIn("damaged", brief)
        newer = world.commit("Merge pull request #3 from trivox-and-ai/agent/AP-82-fix", {"docs/b.md": "b\n"},
                             removed=["broken"], push=True)
        code, text = world.deploy(newer)
        self.assertEqual(code, 0, text)
        self.assertEqual(world.head(), newer)
        listed = (world.state / "good").read_bytes().decode("ascii").split()
        self.assertEqual(listed[-2:], [good, newer], "the good list repaired when read, its commits kept")
        self.assertIn("damaged", world.deploy("brief")[1], "the alarm stays through the deploy that found the damage")

    def test_damaged_or_misshapen_json_files_of_the_state_are_taken_as_empty(self):
        world = World(self)
        world.lab_running()
        module = world.load()
        world.state.mkdir(mode=0o700, exist_ok=True)
        with mock.patch.dict(os.environ, world.env, clear=True):
            state = module.State(module.Settings())
            for name, default, wrong in (("held.json", {}, b"[1]"), ("alarms.json", [], b"{}"), ("recent.json", [], b'"x"'),
                                         ("units.json", {}, b"[1]")):
                for data in (self.BAD, b"", b"[" * 100000, wrong):
                    (world.state / name).write_bytes(data)
                    self.assertEqual(state.read(name, default), default, (name, data[:10]))
        (world.state / "alarms.json").write_bytes(self.BAD)
        (world.state / "recent.json").write_bytes(b"{}")
        (world.state / "held.json").write_bytes(b"[1]")
        world.commit("Merge pull request #4 from trivox-and-ai/agent/AP-83-docs", {"docs/c.md": "c\n"}, push=True)
        code, text = world.deploy("auto")
        self.assertEqual(code, 0, text)
        self.assertEqual(world.deploy("brief")[0], 0)

    def test_a_damaged_installed_unit_or_settings_file_is_written_again(self):
        world = World(self, page=False)
        self.assertEqual(world.deploy("install")[0], 0)
        unit = world.home / ".config" / "systemd" / "user" / f"{TEST_UNITS}-page.service"
        settings = world.home / "deploy.env"
        good_unit, good_settings = unit.read_bytes(), settings.read_bytes()
        unit.write_bytes(self.BAD)
        settings.write_bytes(self.BAD)
        code, text = world.deploy("install")
        self.assertEqual(code, 0, text)
        self.assertEqual((unit.read_bytes(), settings.read_bytes()), (good_unit, good_settings))
        self.assertNotIn("\xff", text)
        unit.write_bytes(self.BAD)
        module = world.load()
        with mock.patch.dict(os.environ, world.env, clear=True):
            self.assertTrue(module.install_units_needed(module.Settings(), world.head()))

    def test_damaged_files_of_the_show_are_read_as_nothing(self):
        world = World(self)
        module = world.load()
        results = world.checkout / "services" / "runner" / "results"
        results.mkdir(parents=True, exist_ok=True)
        for data in (self.BAD, b"\xff" * 20, b"", b"12\xff"):
            (results / "agent.pid").write_bytes(data)
            (results / "page.pid").write_bytes(data)
            (results / "ideas.jsonl").write_bytes(b'{"end": "done"}\n' + data)
            (results / "updating").write_bytes(data)
            with mock.patch.dict(os.environ, world.env, clear=True):
                self.assertFalse(module.agent_alive(), data)
                self.assertFalse(module.idea_open(), data)
                self.assertEqual(module.wait_for_idea(), "none")
                self.assertEqual(module.read_marker(), {}, data)
                self.assertIsNone(module.retire_old_page(module.Settings()))
        (results / "updating").write_bytes(b"[" * 100000)
        self.assertEqual(module.read_marker(), {})
        thresholds = world.checkout / "infra" / "monitor" / "thresholds.toml"
        thresholds.write_bytes(self.BAD)
        self.assertEqual(module.critical_free_gb(), 3.0)
        marker = REPO / "services" / "runner" / "results" / "updating"
        with mock.patch.object(updating, "MARKER", results / "updating"):
            for data in (self.BAD, b"[" * 100000):
                (results / "updating").write_bytes(data)
                self.assertFalse(updating.failed(), "a damaged marker is read as being updated")
        self.assertFalse(marker.exists() and marker.read_bytes() == self.BAD)


class Shapes(unittest.TestCase):
    """Round 3 (17-test.md, row 17): a file the deploy reads or writes that is not a regular file - a folder, a pipe,
    a link to nowhere - is read as missing and, where the deploy writes it, set aside as <name>.damaged with an alarm:
    never a crash, never a wait on a pipe, never a write through a link."""

    SHAPES = ("folder", "pipe", "link")

    def make(self, path, shape, aim):
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        elif os.path.lexists(path):
            path.unlink()
        if shape == "folder":
            path.mkdir()
            (path / "inside").write_text("kept\n")
        elif shape == "pipe":
            os.mkfifo(path)
        else:
            path.symlink_to(aim)

    def bounded(self, call, pipes, seconds=60):
        """call() in a thread; a thread still waiting after `seconds` waits on a pipe: it is let go and the test fails."""
        result = {}
        thread = threading.Thread(target=lambda: result.update(value=call()), daemon=True)
        thread.start()
        thread.join(seconds)
        if thread.is_alive():
            for pipe in pipes:
                for flags in (os.O_RDONLY | os.O_NONBLOCK, os.O_WRONLY | os.O_NONBLOCK):
                    with contextlib.suppress(OSError):
                        os.close(os.open(pipe, flags))
            thread.join(10)
            self.fail(f"waited on a pipe: {[str(p.name) for p in pipes]}")
        self.assertIn("value", result, "the call raised")
        return result["value"]

    def regular_or_gone(self, path):
        return not os.path.lexists(path) or (path.is_file() and not path.is_symlink())

    def test_a_state_file_of_another_shape_neither_stops_nor_hangs_the_deploy(self):
        world = World(self)
        world.lab_running()
        world.commit("Merge pull request #1 from trivox-and-ai/agent/AP-80-docs", {"docs/a.md": "a\n"}, push=True)
        self.assertEqual(world.deploy("auto")[0], 0)
        aim = world.root / "nowhere"
        number = 1
        for shape in self.SHAPES:
            for name in ("good", "failed", "alarms.json", "recent.json", "held.json", "deploys.jsonl", "last-poll",
                         "lock", "probe.log", "units.json"):
                number += 1
                path = world.state / name
                self.make(path, shape, aim)
                target = world.commit(f"Merge pull request #{number} from trivox-and-ai/agent/AP-8{number:02d}-page",
                                      {"services/web/live/index.html": f"<html>{number}\n"}, push=True)
                code, text = self.bounded(lambda: world.deploy("auto"), [path])
                self.assertEqual(code, 0, (shape, name, text))
                self.assertEqual(world.head(), target, (shape, name))
                self.assertFalse(os.path.lexists(aim), f"written through a link: {name}")
                self.assertTrue(self.regular_or_gone(path), (shape, name))
                code, text = self.bounded(lambda: world.deploy("brief"), [path])
                self.assertEqual(code, 0, (shape, name, text))
                self.assertIn("damaged", text, (shape, name))
                if shape == "folder":
                    self.assertEqual((world.state / f"{name}.damaged" / "inside").read_text(), "kept\n",
                                     "a folder is set aside, never emptied")

    def test_files_of_the_show_of_another_shape_are_read_as_nothing_and_never_waited_on(self):
        world = World(self)
        world.lab_running()
        module = world.load()
        results = world.checkout / "services" / "runner" / "results"
        results.mkdir(parents=True, exist_ok=True)
        aim = world.root / "nowhere"
        names = ("agent.pid", "page.pid", "ideas.jsonl", "updating")
        number = 1
        for shape in self.SHAPES:
            paths = [results / name for name in names]
            for path in paths:
                self.make(path, shape, aim)

            def read():
                with mock.patch.dict(os.environ, world.env, clear=True):
                    return (module.agent_alive(), module.idea_open(), module.wait_for_idea(),
                            module.retire_old_page(module.Settings()))
            self.assertEqual(self.bounded(read, paths), (False, False, "none", None), shape)
            self.assertEqual(self.bounded(module.read_marker, paths), {}, shape)
            with mock.patch.object(updating, "MARKER", results / "updating"):
                self.assertFalse(self.bounded(updating.failed, paths), shape)
            number += 1
            target = world.commit(f"Merge pull request #{number} from trivox-and-ai/agent/AP-9{number:02d}-page",
                                  {"services/web/live/index.html": f"<html>{number}\n"}, push=True)
            code, text = self.bounded(lambda: world.deploy("auto"), paths)
            self.assertEqual(code, 0, (shape, text))
            self.assertIn("stopped half-way", text, "a marker that cannot be read is a deploy that stopped half-way")
            code, text = self.bounded(lambda: world.deploy("auto"), paths)
            self.assertEqual(code, 0, (shape, text))
            self.assertEqual(world.head(), target, shape)
            self.assertFalse(os.path.lexists(aim), shape)
            self.assertTrue(self.regular_or_gone(results / "updating"), shape)
        thresholds = world.checkout / "infra" / "monitor" / "thresholds.toml"
        saved = thresholds.read_bytes()
        for shape in self.SHAPES:
            self.make(thresholds, shape, aim)
            self.assertEqual(self.bounded(module.critical_free_gb, [thresholds]), 3.0, shape)
        thresholds.unlink() if thresholds.is_symlink() or not thresholds.is_dir() else shutil.rmtree(thresholds)
        thresholds.write_bytes(saved)

    def test_an_installed_unit_or_settings_file_of_another_shape_is_set_aside_and_written_again(self):
        world = World(self, page=False)
        self.assertEqual(world.deploy("install")[0], 0)
        unit = world.home / ".config" / "systemd" / "user" / f"{TEST_UNITS}-page.service"
        settings = world.home / "deploy.env"
        good = unit.read_bytes(), settings.read_bytes()
        aim = world.root / "nowhere"
        module = world.load()
        for shape in self.SHAPES:
            self.make(unit, shape, aim)
            self.make(settings, shape, aim)

            def needed():
                with mock.patch.dict(os.environ, world.env, clear=True):
                    return module.install_units_needed(module.Settings(), world.head())
            self.assertTrue(self.bounded(needed, [unit, settings]), shape)
            code, text = self.bounded(lambda: world.deploy("install"), [unit, settings])
            self.assertEqual(code, 0, (shape, text))
            self.assertEqual((unit.read_bytes(), settings.read_bytes()), good, shape)
            self.assertFalse(unit.is_symlink() or settings.is_symlink() or os.path.lexists(aim), shape)
            self.assertEqual(settings.stat().st_mode & 0o777, 0o600, shape)
            code, text = self.bounded(lambda: world.deploy("install"), [unit, settings])
            self.assertEqual(code, 0, text)
            self.assertIn("the deploy's settings are unchanged", text, "the second install changes nothing")
        self.make(world.show_env, "pipe", aim)
        code, text = self.bounded(lambda: world.deploy("install"), [world.show_env])
        self.assertEqual(code, 2, text)


class Records(unittest.TestCase):
    def test_no_private_value_reaches_any_output(self):
        world = World(self)
        world.lab_running()
        world.set_how(error_text=f"failed for {SECRET_LOGIN} at {SECRET_IP} in {SECRET_HOME}")
        world.commit(f"Merge pull request #5 from {SECRET_HOST}{SECRET_HOME}/agent/AP-74-x", {"docs/a.md": "a\n"}, push=True)
        self.assertEqual(world.deploy("auto")[0], 0)
        world.commit(f"broken at {SECRET_IP} AP-75", {"services/runner/x.py": "x\n", "broken": "1\n"}, push=True)
        world.deploy("auto")
        world.env["AGENT_PERCENT_PORT"] = "08018"
        world.deploy("auto")
        world.env["AGENT_PERCENT_PORT"] = str(world.port)
        world.git("remote", "set-url", "origin", f"https://{SECRET_LOGIN}/x.git", cwd=world.checkout)
        world.deploy("auto")
        world.deploy("install")
        texts = world.outputs()
        scan(self, texts)
        self.assertIn("AP-74", texts["deploys.jsonl"])
        for record in world.records():
            self.assertEqual(sorted(record), sorted([
                "started", "ended", "before", "target", "after", "ticket", "result", "group", "restarted",
                "updating_seconds", "idea", "health", "rollback", "checks", "image_mb", "free_mb"]))

    def test_a_refusal_names_the_home_folder_as_tilde(self):
        world = World(self)
        world.env["HOME"] = str(world.root)  # the checkout lies under this home
        (world.checkout / "local.txt").write_text("a local change")
        code, text = world.deploy()
        self.assertEqual(code, 2)
        self.assertIn("git -C ~/checkout status", text)
        self.assertNotIn(str(world.root), text)

    def test_polls_with_nothing_new_write_no_record_and_a_hold_writes_one(self):
        world = World(self)
        world.lab_running()
        for _ in range(1000):
            world.deploy("auto")
        self.assertEqual(world.records(), [])
        self.assertEqual(world.out.getvalue(), "", "a poll with nothing new says nothing")
        self.assertEqual(len((world.state / "last-poll").read_text().splitlines()), 1)
        world.commit("lab", {"services/runner/lab/lab.py": "# a new lab\n"}, push=True)
        world.load().MONITOR = world.root / "no-monitor.py"
        for _ in range(300):
            self.assertEqual(world.deploy("auto")[0], 3)
        self.assertEqual([r["result"] for r in world.records()], ["held"])
        self.assertLess(sum(p.stat().st_size for p in world.state.rglob("*") if p.is_file()), 50_000)

    def test_the_record_log_rotates_and_the_page_shows_the_last_fifty(self):
        world = World(self)
        module = world.load()
        with mock.patch.dict(os.environ, world.env, clear=True), contextlib.redirect_stdout(io.StringIO()):
            state = module.State(module.Settings())
            for number in range(10000):
                module.record(state, {"result": "deployed", "target": "%040x" % number, "group": "nothing"})
        sizes = {p.name: p.stat().st_size for p in world.state.glob("deploys.jsonl*")}
        self.assertEqual(sorted(sizes), ["deploys.jsonl", "deploys.jsonl.1", "deploys.jsonl.2"])
        self.assertTrue(all(size <= 2 ** 20 for size in sizes.values()), sizes)
        shown = json.loads((world.results / "deploys.json").read_text())
        self.assertEqual(len(shown), 50)
        self.assertEqual(shown[-1]["target"], "%040x" % 9999)

    def test_the_snapshot_is_private_and_gone_on_every_way_out(self):
        world = World(self)
        world.lab_running()
        (world.results / "score.json").write_text("{}")
        world.state.mkdir(mode=0o700, exist_ok=True)
        leftover = world.state / "snapshot"
        leftover.mkdir()
        (leftover / "old").write_text("left by a killed run")
        self.assertEqual(world.deploy("auto")[0], 0)
        self.assertFalse(leftover.exists(), "a leftover of a killed run is removed by the next run")
        world.commit("runner", {"services/runner/x.py": "x\n"}, push=True)
        module = world.load()
        seen = []
        real = module.snapshot
        def watch(folder):
            seen.append(folder.stat().st_mode & 0o777)
            real(folder)
            self.assertTrue((folder / "best.json").exists())
            raise RuntimeError("a crash in the middle")
        module.snapshot = watch
        code, _ = world.deploy()
        self.assertEqual(code, 1)
        self.assertEqual(seen, [0o700])
        self.assertFalse(leftover.exists(), "removed on the way out of a crash")
        self.assertEqual(world.head(), sh(REAL_GIT, "-C", str(world.checkout), "rev-parse", "HEAD").stdout.strip())


class TheSnapshot(unittest.TestCase):
    """AP-53: the snapshot accounts for every entry (copied, skipped as results-check skips, or named), and a comparison
    of less than the results is never `ok`. Stubs only; the mode-000 cases fail as root and prove the mode bites."""

    def unreadable(self, path):
        if os.geteuid() == 0:
            self.fail("run as root: chmod 000 does not stop a read, so these cases would test nothing")
        mode = path.stat().st_mode
        path.chmod(0)
        self.addCleanup(path.chmod, mode)
        with self.assertRaises(PermissionError):  # a filesystem that ignores modes fails here, not silently
            os.listdir(path) if path.is_dir() else open(path, "rb").close()

    def runner_deploy(self, world, **stubs):
        world.lab_running()
        world.commit("runner", {"services/runner/x.py": "x\n"}, push=True)
        return world.deploy()

    def last_checks(self, world):
        return world.records()[-1]["checks"]

    def snap(self, world, module=None):
        module = module or world.load()
        module.RESULTS = world.results
        folder = world.root / "snap"
        folder.mkdir(exist_ok=True)
        return module, folder, module.snapshot(folder)

    def held(self, folder):
        return sorted(str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file())

    def test_an_unreadable_results_file_is_named_and_the_check_is_not_ok(self):  # A
        world = World(self)
        (world.results / "score.json").write_text("{}")
        (world.results / "films" / "1").mkdir(parents=True)
        (world.results / "films" / "1" / "a.json").write_text("TOPSECRET-CONTENT")
        self.unreadable(world.results / "films" / "1" / "a.json")
        code, text = self.runner_deploy(world)
        self.assertEqual(code, 0)
        checks = self.last_checks(world)
        self.assertEqual((checks["results_check"], checks["not_copied"], checks["not_copied_count"]),
                         ("not-run", ["films/1/a.json"], 1))
        shown = (world.state / "deploys.jsonl").read_text() + text
        for private in (str(world.root), "TOPSECRET-CONTENT", "Permission"):
            self.assertNotIn(private, shown)
        scan(self, world.outputs())

    def test_a_deploy_that_copied_everything_records_ok_and_an_empty_list(self):  # B
        world = World(self)
        (world.results / "score.json").write_text("{}")
        self.assertEqual(self.runner_deploy(world)[0], 0)
        checks = self.last_checks(world)
        self.assertEqual((checks["results_check"], checks["not_copied"], checks["not_copied_count"]), ("ok", [], 0))

    def test_the_snapshot_skips_what_results_check_skips_by_behaviour(self):  # C, D, condition 1
        world = World(self)
        module = world.load()
        loader = importlib.machinery.SourceFileLoader("results_check_tool", str(world.checkout / "infra" / "prod-server" / "results-check"))
        spec = importlib.util.spec_from_loader("results_check_tool", loader)
        check = importlib.util.module_from_spec(spec)
        loader.exec_module(check)
        for constant in ("SKIPPED_TOP_FILES", "SKIPPED_TOP_FOLDERS", "SKIPPED_SUFFIXES"):
            self.assertEqual(getattr(module, constant), getattr(check, constant), constant)
        top = ["level.json", "live.jpg", "live.new", "watched", "beat.json", "in", "x.log", "x.pid", "other.txt", "log", "in.txt"]
        names = top + [f"a/{n}" for n in top] + ["films/1/watched", "a/in/b", "x.log/inner.txt"]
        seen = {}
        for name in names:
            for folder in (False, True):  # a file, a folder; a link is not a folder, so it answers as a file
                path = module.PurePosixPath(name)
                seen[name, folder] = module.skipped(path, folder)
                self.assertEqual(seen[name, folder], check.skipped(path, folder), (name, folder))
        self.assertTrue(seen["in", True] and not seen["in", False], "in: skipped as a folder only")
        self.assertTrue(seen["watched", True] and seen["watched", False], "a top-level name: any type")
        self.assertTrue(seen["x.log", False] and not seen["x.log", True], "a suffix: files only")
        self.assertFalse(seen["a/watched", False] or seen["a/watched", True] or seen["a/in", False], "only the top is special")

    def test_the_snapshot_copies_exactly_the_expected_set(self):  # C, D
        world = World(self)
        r = world.results
        for name in ("level.json", "live.jpg", "live.new", "watched", "beat.json", "a.pid", "b.log", "keep.txt", "in"):
            (r / name).write_text("x")
        (r / "films" / "1").mkdir(parents=True)
        (r / "films" / "1" / "watched").write_text("x")
        (r / "a").mkdir()
        (r / "a" / "level.json").write_text("x")
        (r / "x.log").mkdir()
        (r / "x.log" / "inner.txt").write_text("x")
        os.symlink("keep.txt", r / "link.log")
        os.mkfifo(r / "p.log")
        os.symlink("keep.txt", r / "link.txt")
        module, folder, missed = self.snap(world)
        self.assertEqual(self.held(folder), sorted(["a/level.json", "films/1/watched", "in", "keep.txt", "story.jsonl",
                                                    "x.log/inner.txt"]))
        self.assertEqual([str(m) for m in missed], ["link.txt"], "a link not on the skip list is named, never followed")
        other = World(self)
        (other.results / "in").mkdir()
        (other.results / "in" / "x").write_text("x")
        os.symlink("in", other.results / "inlink")
        os.symlink("in", other.results / "in2")
        module, folder, missed = self.snap(other)
        self.assertEqual(self.held(folder), ["story.jsonl"], "the folder in is skipped whole")
        self.assertEqual([str(m) for m in missed], ["in2", "inlink"])

    def test_a_top_level_link_named_in_is_named_like_results_check_does(self):  # cond. 1
        world = World(self)
        os.symlink("elsewhere", world.results / "in")
        module, folder, missed = self.snap(world)
        self.assertEqual([str(m) for m in missed], ["in"])

    def test_an_unreadable_folder_is_named_as_the_folder(self):  # E
        world = World(self)
        (world.results / "films").mkdir()
        (world.results / "films" / "a.json").write_text("x")
        (world.results / "keep.json").write_text("x")
        self.unreadable(world.results / "films")
        module, folder, missed = self.snap(world)
        self.assertEqual([str(m) for m in missed], ["films"])
        self.assertEqual(self.held(folder), ["keep.json", "story.jsonl"])
        self.assertEqual(self.runner_deploy(world)[0], 0)
        self.assertEqual((self.last_checks(world)["results_check"], self.last_checks(world)["not_copied"]), ("not-run", ["films"]))

    def test_a_link_a_pipe_and_a_dangling_link_are_named_and_never_opened(self):  # F
        world = World(self)
        outside = world.root / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("OUTSIDE-CONTENT")
        r = world.results
        (r / "file.txt").write_text("x")
        os.mkfifo(r / "fifo")
        os.symlink("file.txt", r / "link")
        os.symlink("nowhere", r / "dangling")
        os.symlink(outside, r / "outside")
        os.symlink("loop", r / "loop")
        module = world.load()
        module.RESULTS = r
        folder = world.root / "snap"
        folder.mkdir()
        done = {}
        pipe_is_open = []

        def work():
            done["listing"] = module.snapshot(folder)
            done["direct"] = module.copy_entry(folder, module.PurePosixPath("fifo")), \
                module.copy_entry(folder, module.PurePosixPath("link")), module.copy_entry(folder, module.PurePosixPath("loop"))
        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        thread.join(15)  # its own deadline: a hang is an assertion, not a stuck suite
        if thread.is_alive():
            pipe_is_open.append(os.open(r / "fifo", os.O_RDWR))  # lets a blocked open end
            self.addCleanup(os.close, pipe_is_open[0])
            thread.join(5)
            self.fail("the snapshot waited on a pipe")
        self.assertEqual([str(m) for m in done["listing"]], ["dangling", "fifo", "link", "loop", "outside"])
        self.assertEqual(done["direct"], (False, False, False), "the open itself refuses a pipe and a link")
        self.assertEqual(self.held(folder), ["file.txt", "story.jsonl"])
        self.assertNotIn("OUTSIDE-CONTENT", "".join(p.read_text() for p in folder.rglob("*") if p.is_file()))

    def test_a_failed_copy_is_named_and_leaves_no_partial_file(self):  # G
        world = World(self)
        (world.results / "half.json").write_text("0123456789")
        module = world.load()
        fired = []

        def half(source, target):
            fired.append(target.name)
            target.write_bytes(source.read(4))
            raise OSError(errno.EIO, "disk")
        module.copy_open = half
        module, folder, missed = self.snap(world, module)
        self.assertEqual([str(m) for m in missed], ["half.json", "story.jsonl"])
        self.assertEqual(fired, ["half.json", "story.jsonl"], "the stub fired once per file")
        self.assertEqual(self.held(folder), [], "no half-written target stays")

    def test_an_entry_that_vanishes_during_the_copy_is_not_a_loss(self):  # H
        world = World(self)
        (world.results / "gone.txt").write_text("x")
        (world.results / "score.json").write_text("{}")
        world.lab_running()
        world.commit("runner", {"services/runner/x.py": "x\n"}, push=True)
        module = world.load()
        fired = []
        real = module.copy_open
        snapshot_folder = world.state / "snapshot"

        def vanishing(source, target):
            if target.name != "gone.txt":
                return real(source, target)
            fired.append(target.name)
            (world.results / "gone.txt").unlink()
            raise FileNotFoundError(errno.ENOENT, "gone")
        module.copy_open = vanishing
        self.assertEqual(world.deploy()[0], 0)
        checks = self.last_checks(world)
        self.assertEqual(fired, ["gone.txt"])
        self.assertEqual((checks["results_check"], checks["not_copied"]), ("ok", []))

    def test_the_names_are_escaped_cut_capped_and_relative(self):  # I
        world = World(self)
        r = world.results
        odd = os.fsencode(r) + b"/bad\xff\nname.txt"
        long = r / ("l" * 250)
        for path in (odd, long):
            with open(path, "w") as out:
                out.write("TOPSECRET-CONTENT")
        self.unreadable(Path(os.fsdecode(odd)))
        self.unreadable(long)
        code, text = self.runner_deploy(world)
        self.assertEqual(code, 0)
        checks = self.last_checks(world)
        self.assertEqual(checks["not_copied_count"], 2)
        self.assertEqual(sorted(checks["not_copied"], key=len), ["bad\\xff\\x0aname.txt", "l" * 200])
        shown = (world.state / "deploys.jsonl").read_text() + text
        for private in (str(world.root), "TOPSECRET-CONTENT"):
            self.assertNotIn(private, shown)
        scan(self, world.outputs())
        many = World(self)
        (many.results / "u").mkdir()
        for number in range(25):
            (many.results / "u" / f"f{number:02d}").write_text("x")
            self.unreadable(many.results / "u" / f"f{number:02d}")
        self.runner_deploy(many)
        checks = self.last_checks(many)
        self.assertEqual((checks["not_copied_count"], len(checks["not_copied"]), checks["results_check"]), (25, 20, "not-run"))
        self.assertEqual(checks["not_copied"][0], "u/f00")

    def test_a_failed_comparison_wins_and_a_check_that_did_not_run_is_not_run(self):  # J
        world = World(self)
        (world.results / "changed.txt").write_text("same")
        (world.results / "locked.txt").write_text("x")
        self.unreadable(world.results / "locked.txt")
        world.lab_running()
        world.commit("runner", {"services/runner/x.py": "x\n"}, push=True)
        module = world.load()
        fired = []
        real = module.snapshot

        def change_after(folder):
            fired.append("snapshot")
            missed = real(folder)
            (world.results / "changed.txt").write_text("different")
            return missed
        module.snapshot = change_after
        self.assertEqual(world.deploy()[0], 0)
        self.assertEqual(fired, ["snapshot"])
        self.assertEqual((self.last_checks(world)["results_check"], self.last_checks(world)["not_copied"]), ("failed", ["locked.txt"]))
        for code in (2, None, 7):
            other = World(self)
            other.lab_running()
            other.commit("runner", {"services/runner/x.py": "x\n"}, push=True)
            module = other.load()
            real_tool = module.tool
            asked = []

            def tool(name, *args, env=None, code=code):
                if name == "results-check":
                    asked.append(code)
                    return code, ""
                return real_tool(name, *args, env=env)
            module.tool = tool
            self.assertEqual(other.deploy()[0], 0)
            self.assertEqual(asked, [code], "the stub fired once")
            self.assertEqual(self.last_checks(other)["results_check"], "not-run", code)

    def test_the_checks_of_a_record_have_these_keys_and_a_deploy_without_a_snapshot_has_none(self):  # K
        world = World(self)
        world.lab_running()
        self.assertEqual(self.runner_deploy(world)[0], 0)
        self.assertEqual(sorted(self.last_checks(world)), ["downtime_seconds", "not_copied", "not_copied_count", "public_check",
                                                           "results_check"])
        world.commit("a note", {"docs/note.md": "b\n"}, push=True)
        self.assertEqual(world.deploy()[0], 0)
        checks = self.last_checks(world)
        self.assertEqual((checks["results_check"], checks["not_copied"], checks["not_copied_count"]), (None, None, None))

    def test_a_large_unreadable_file_is_named_and_not_linked(self):  # condition 2
        world = World(self)
        big = world.results / "big.bin"
        with open(big, "wb") as out:
            out.truncate(9 * 2 ** 20)
        self.unreadable(big)
        module, folder, missed = self.snap(world)
        self.assertEqual([str(m) for m in missed], ["big.bin"])
        self.assertFalse((folder / "big.bin").exists())
        small = world.load(SNAPSHOT_COPY=10)
        (world.results / "mid.bin").write_bytes(b"x" * 100)
        self.unreadable(world.results / "mid.bin")
        shutil.rmtree(world.root / "snap")
        module, other, missed = self.snap(world, small)
        self.assertEqual(sorted(str(m) for m in missed), ["big.bin", "mid.bin"], "small and large are named alike")

    def test_a_readable_large_file_is_linked_and_still_compared(self):  # condition 2, B
        world = World(self)
        big = world.results / "big.bin"
        with open(big, "wb") as out:
            out.truncate(9 * 2 ** 20)
        module, folder, missed = self.snap(world)
        self.assertEqual(missed, [])
        self.assertEqual((folder / "big.bin").stat().st_ino, big.stat().st_ino)

    def test_a_rollback_keeps_what_the_snapshot_left_out_and_no_verdict(self):  # condition 7
        world = World(self)
        world.lab_running()
        world.commit("Merge pull request #1 from trivox-and-ai/agent/AP-70-good", {"docs/a.md": "a\n"}, push=True)
        self.assertEqual(world.deploy("auto")[0], 0)
        (world.results / "locked.txt").write_text("x")
        self.unreadable(world.results / "locked.txt")
        world.commit("Merge pull request #2 from trivox-and-ai/agent/AP-71-bad", {"broken": "1\n", "services/runner/x.py": "x\n"}, push=True)
        self.assertEqual(world.deploy("auto")[0], 1)
        record = world.records()[-1]
        self.assertEqual(record["result"], "rolled-back")
        self.assertEqual((record["checks"]["results_check"], record["checks"]["not_copied"]), (None, ["locked.txt"]))


class Cutover(unittest.TestCase):
    """`show start` under the unit: the page's own unit when it is installed (restarted, so that a hung page is replaced,
    condition 5), else the page as before, so that no order of the cutover leaves the show without a page (condition 3)."""

    def show(self, loaded, updating=False):
        sys.path.insert(0, str(REPO / "services" / "runner"))
        import test_show  # noqa: E402
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        runner, state, binaries = root / "services" / "runner", root / "state", root / "bin"
        for path in (runner / "lab", runner / "agent", root / "services" / "web" / "live", state, binaries):
            path.mkdir(parents=True)
        shutil.copy(REPO / "services" / "runner" / "show", runner / "show")
        shutil.copy(REPO / "services" / "runner" / "guard", runner / "guard")
        (runner / "agent" / "agent.py").write_text(test_show.FAKE_AGENT)
        (root / "services" / "web" / "live" / "serve.py").write_text(test_show.FAKE_PAGE)
        (binaries / "docker").write_text(test_show.FAKE_DOCKER)
        (binaries / "systemctl").write_text("#!/bin/sh\necho \"$*\" >> \"$FAKE_STATE/systemctl\"\n"
                                           f"case \"$*\" in *LoadState*) echo {'loaded' if loaded else 'not-found'} ;; esac\n")
        for name in ("docker", "systemctl"):
            (binaries / name).chmod(0o755)
        results = runner / "results"
        (results / "films" / "kept").mkdir(parents=True)
        (results / "films" / "kept" / "complete").write_text("")
        env = {k: v for k, v in os.environ.items() if not k.startswith(("LAB_", "FAKE_", "AGENT_PERCENT"))}
        env |= {"PATH": f"{binaries}:{os.environ['PATH']}", "FAKE_STATE": str(state), "AGENT_PERCENT_PORT": "8099",
                "LAB_NAME": "agent-percent-lab-test", "AGENT_PERCENT_PAGE_UNIT": "agent-percent-t24-page"}
        done = subprocess.run(["sh", str(runner / "show"), "start"], env=env, capture_output=True, text=True, timeout=60)
        self.addCleanup(subprocess.run, ["sh", str(runner / "show"), "stop"], env=env, capture_output=True)
        if updating:
            (results / "updating").write_text("{}")
        stopped = subprocess.run(["sh", str(runner / "show"), "stop"], env=env, capture_output=True, text=True, timeout=60)
        calls = (state / "systemctl").read_text().splitlines() if (state / "systemctl").exists() else []
        return done, stopped, calls, results, (state / "calls").read_text().split()

    def test_without_the_page_unit_the_show_starts_the_page_itself(self):
        done, _, calls, results, fake = self.show(loaded=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("page", fake, "the page was started by the show")
        self.assertFalse(any("restart" in call for call in calls))

    def test_with_the_page_unit_the_show_restarts_it_and_its_stop_stops_it(self):
        done, stopped, calls, results, fake = self.show(loaded=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("--user restart agent-percent-t24-page.service", calls)
        self.assertNotIn("page", fake, "no second page beside the unit's")
        self.assertIn("--user --no-block stop agent-percent-t24-page.socket agent-percent-t24-page.service", calls,
                      "a stop of the show closes the page's port")

    def test_while_the_deploy_updates_the_show_its_stop_keeps_the_port(self):
        done, stopped, calls, results, fake = self.show(loaded=True, updating=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual([c for c in calls if "stop" in c and "socket" in c][1:], [],
                         "the stop during the deploy leaves the socket, so the stand-in keeps the port")
        self.assertEqual(calls[-1], "--user --no-block stop agent-percent-t24-page.service")

    def test_the_shows_unit_names_the_page_unit(self):
        self.assertIn("Environment=AGENT_PERCENT_PAGE_UNIT=agent-percent-page\n",
                      (HERE / "agent-percent-show.service").read_text())
        page = (HERE / "agent-percent-page.service").read_text()
        self.assertIn("Conflicts=agent-percent-updating.service", page)
        self.assertIn("Restart=on-failure", page)
        self.assertIn("Conflicts=agent-percent-page.service", (HERE / "agent-percent-updating.service").read_text())

    def test_the_page_and_the_stand_in_share_one_held_port(self):
        socket_unit = (HERE / "agent-percent-page.socket").read_text()
        self.assertIn("ListenStream=127.0.0.1:@PORT@\n", socket_unit)
        for name in ("page", "updating"):
            unit = (HERE / f"agent-percent-{name}.service").read_text()
            for line in ("Requires=agent-percent-page.socket", "After=agent-percent-page.socket", "Sockets=agent-percent-page.socket"):
                self.assertIn(line + "\n", unit, name)

    def handed_over(self, script):
        """A server started the way the service manager starts it: the port on descriptor 3, LISTEN_PID its own."""
        held = socket.socket()
        held.bind(("127.0.0.1", 0))
        held.listen(16)
        self.addCleanup(held.close)
        port = held.getsockname()[1]
        waiting = socket.create_connection(("127.0.0.1", port), timeout=10)  # queued before any server runs
        self.addCleanup(waiting.close)
        waiting.sendall(b"GET / HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n")
        env = {k: v for k, v in os.environ.items() if not k.startswith(("LISTEN_", "AGENT_PERCENT"))}
        env |= {"AGENT_PERCENT_PORT": str(port + 1 if port < 65535 else port - 1), "LISTEN_FDS": "1"}
        server = subprocess.Popen(["sh", "-c", f'LISTEN_PID=$$ exec "$0" "$1" 3<&{held.fileno()}', sys.executable, str(script)],
                                  pass_fds=(held.fileno(),), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(server.wait)
        self.addCleanup(server.kill)
        data = b""
        while chunk := waiting.recv(65536):
            data += chunk
            if b"\r\n\r\n" in data:
                break
        return data

    def handing_over(self, script):
        """One server on a held port is stopped while a request is under way; the next one takes the queue."""
        held = socket.socket()
        held.bind(("127.0.0.1", 0))
        held.listen(16)
        self.addCleanup(held.close)
        port = held.getsockname()[1]
        env = {k: v for k, v in os.environ.items() if not k.startswith(("LISTEN_", "AGENT_PERCENT"))}
        env |= {"AGENT_PERCENT_PORT": str(port + 1 if port < 65535 else port - 1), "LISTEN_FDS": "1"}

        def start():
            server = subprocess.Popen(["sh", "-c", f'LISTEN_PID=$$ exec "$0" "$1" 3<&{held.fileno()}', sys.executable,
                                       str(script)], pass_fds=(held.fileno(),), env=env,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.addCleanup(server.wait)
            self.addCleanup(server.kill)
            return server

        def read(connection):
            connection.settimeout(10)
            data = b""
            with contextlib.suppress(OSError):
                while chunk := connection.recv(65536):
                    data += chunk
                    if b"\r\n\r\n" in data:
                        break
            return data

        first = start()
        probe = socket.create_connection(("127.0.0.1", port), timeout=10)
        probe.sendall(b"GET / HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n")
        self.assertRegex(read(probe), rb"^HTTP/1\.[01] 200")
        probe.close()
        under_way = socket.create_connection(("127.0.0.1", port), timeout=10)
        self.addCleanup(under_way.close)
        under_way.sendall(b"GET / HTTP/1.0\r\n")  # taken by the first server, which waits for the rest of the head
        time.sleep(0.5)
        first.send_signal(signal.SIGTERM)
        time.sleep(0.05)
        under_way.sendall(b"Host: 127.0.0.1\r\n\r\n")
        answered = read(under_way)
        self.assertEqual(first.wait(10), 0)
        queued = socket.create_connection(("127.0.0.1", port), timeout=10)  # between the two: waits in the queue
        self.addCleanup(queued.close)
        queued.sendall(b"GET / HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n")
        time.sleep(0.3)
        start()
        return answered, read(queued)

    def test_the_page_finishes_a_request_under_way_when_stopped_and_the_next_takes_the_queue(self):
        answered, queued = self.handing_over(REPO / "services" / "web" / "live" / "serve.py")
        self.assertRegex(answered, rb"^HTTP/1\.[01] 200", "the request under way at the stop is answered")
        self.assertRegex(queued, rb"^HTTP/1\.[01] 200", "the request that came between the two is answered by the next")

    def test_the_stand_in_finishes_a_request_under_way_when_stopped_and_the_next_takes_the_queue(self):
        answered, queued = self.handing_over(REPO / "services" / "web" / "live" / "updating.py")
        self.assertRegex(answered, rb"^HTTP/1\.[01] 200", "the request under way at the stop is answered")
        self.assertRegex(queued, rb"^HTTP/1\.[01] 200", "the request that came between the two is answered by the next")

    def test_the_page_answers_on_the_port_it_is_handed_with_the_queued_request(self):
        data = self.handed_over(REPO / "services" / "web" / "live" / "serve.py")
        self.assertRegex(data, rb"^HTTP/1\.[01] 200")
        self.assertIn(b"X-Agent-Percent: page", data)

    def test_the_stand_in_answers_on_the_port_it_is_handed_with_the_queued_request(self):
        data = self.handed_over(REPO / "services" / "web" / "live" / "updating.py")
        self.assertRegex(data, rb"^HTTP/1\.[01] 200")
        self.assertIn(b"X-Agent-Percent: updating", data)


class Monitor(unittest.TestCase):
    """The monitor's cost with a full history and many checkouts, under a stated budget (L5). The program and its fake
    probes are AP-40's; what this cannot show (the live state, the daemon's own time, a deploy beside it) is measured on
    the server by AP-46 (F1, F8). Processor time of this process is counted, which is what the monitor's round spends."""

    HOUR_SHARE = 0.01   # the ticket's 1 % of one core, over an hour of 60 rounds: one thinning round and 59 plain ones
    ROUND = 0.25        # seconds of one plain round, a stated budget well inside it (0.6 s a minute is 1 %)

    def full_box(self, folder):
        import test_monitor  # noqa: E402
        box = test_monitor.Box(folder)
        box.run()
        one = json.loads((box.state / "readings.jsonl").read_text().splitlines()[-1])
        now = box.probes.t
        with open(box.state / "readings.jsonl", "w") as out:  # 49 hours of minute readings: the next round thins
            for minute in range(49 * 60, 0, -1):
                out.write(json.dumps(one | {"t": now - 60 * minute}, separators=(",", ":")) + "\n")
        hourly = json.dumps({"hour": "2026-01-01T00:00:00Z", "t": 1, "n": 60, "load15": 1.0}) + "\n"
        for month in range(1, 13):  # the rest of the cap in hourly files, as years of history leave it
            (box.state / f"hourly-2025-{month:02d}.jsonl").write_text(hourly * (1_500_000 // len(hourly)))
        state = box.state_json()
        state["thinned"] = now - 3601
        (box.state / "state.json").write_text(json.dumps(state))
        return box

    def test_an_hour_with_a_full_history_stays_under_one_percent_of_a_core(self):
        with tempfile.TemporaryDirectory() as folder:
            box = self.full_box(folder)
            used = sum(p.stat().st_size for p in box.state.iterdir() if p.is_file())
            self.assertGreater(used, 18 * 10 ** 6, "the history is at its cap")
            began = time.process_time()
            box.run()
            thinning = time.process_time() - began
            plain = []
            for _ in range(5):
                began = time.process_time()
                box.run()
                plain.append(time.process_time() - began)
            average = max(plain)
            self.assertLess(average, self.ROUND, plain)
            share = (thinning + 59 * average) / 3600
            self.assertLess(share, self.HOUR_SHARE, (thinning, plain))
            print(f"\nL5: thinning round {thinning:.3f} s, plain rounds up to {average:.4f} s, "
                  f"an hour {share * 100:.4f} % of one core", file=sys.stderr)

    def test_a_costly_round_with_many_checkouts_and_scratch_entries_stays_in_its_budget(self):
        import test_monitor  # noqa: E402
        with tempfile.TemporaryDirectory() as folder:
            box = test_monitor.Box(folder)
            for number in range(200):
                (box.root / "home" / "work" / f"agent-percent-{number}").mkdir(parents=True)
            for number in range(5000):
                (box.scratch_root / "project" / f"e{number}").mkdir()
            began = time.process_time()
            box.run()
            costly = time.process_time() - began
            # one costly round each 15 minutes: four in an hour, beside 56 plain ones
            self.assertLess((4 * costly + 56 * self.ROUND) / 3600, self.HOUR_SHARE, costly)
            print(f"\nL5: a costly round with 200 checkouts and 5000 scratch entries {costly:.3f} s", file=sys.stderr)


DEV_SERVICE, DEV_TIMER = (f"infra/prod-server/agent-percent-devstate.{kind}" for kind in ("service", "timer"))
# The paths this change (AP-77) holds; item 2 of its Definition of Done holds them to group `nothing`.
OWN_CHANGE = ["infra/prod-server/deploy", "infra/prod-server/test_deploy.py", "infra/prod-server/test_deploy_live.py",
              "infra/prod-server/seen_to_fail_deploy.py", "infra/prod-server/testdata/deploy-1d985de-to-defeabf.diff",
              "infra/prod-server/README.md", "infra/prod-server/test_readme_commands.py",
              "docs/monitoring.md", "tools/README.md", "STATUS.md",
              "board/in-progress/001-AP-77.md", "board/in-review/001-AP-77.md", "board/done/001-AP-77.md",
              "runs/AP-77/03-build.md", "runs/AP-77/07-build.md"]


class Devstate(unittest.TestCase):
    """AP-77: the deploy installs AP-25's development-state exporter, switches its timer on once and restarts nothing.
    Failures name fixed words only: no live path, user or host name."""

    def merge(self):
        """main before AP-77 (defeabf's script, whose lists lack the exporter, and the exporter's two unit files that
        AP-25 put beside it), running with its units in place, and the merge that brings this script."""
        world = World(self, before={DEPLOY: old_script("defeabf"), **DEVSTATE})
        world.lab_running()
        self.assertEqual((world.installed(), world.timers(0)), (TEN, ON_THREE))
        merge = world.commit("Merge pull request #1 from t/agent/AP-77-devstate-install",
                             {DEPLOY: (HERE / "deploy").read_text()}, push=True)
        return world, merge

    def installed(self):
        """The merge, taken by the old script and then installed by the new one."""
        world, _ = self.merge()
        for _ in range(2):
            self.assertEqual(world.poll()[0], 0)
        self.assertEqual((world.installed(), world.timers(0)), (TWELVE, ON_FOUR))
        return world

    def enables(self, world):
        return world.calls("systemctl").count(["enable", "--now", DEV_UNIT])

    # ----- item 1: the lists, the replay, a person's stop

    def test_the_lists_install_the_exporter_and_switch_its_timer_on_automatically(self):
        module = World(self, page=False).load()
        self.assertEqual((module.UNIT_FILES.get("devstate.service"), module.UNIT_FILES.get("devstate.timer")),
                         (DEV_SERVICE, DEV_TIMER))
        self.assertIn("devstate.timer", module.TIMERS)
        self.assertNotIn("devstate.timer", module.BY_HAND)
        self.assertEqual(module.NOT_YET_INSTALLED, {})

    def test_a_merge_that_adds_the_exporter_is_installed_by_the_next_poll_and_restarts_nothing(self):
        world, merge = self.merge()
        code, text, _ = world.poll()
        self.assertEqual((code, world.head()), (0, merge), text)
        self.assertEqual((world.records()[-1]["result"], world.records()[-1]["group"]), ("deployed", "nothing"))
        self.assertEqual((world.installed(), world.timers(0)), (TEN, ON_THREE), "the first run is the old script")
        code, text, calls = world.poll()
        self.assertEqual(code, 0, text)
        self.assertEqual(calls, [["daemon-reload"], ["enable", "--now", DEV_UNIT]])
        self.assertEqual((world.installed(), world.timers(0), world.timers(1)), (TWELVE, ON_FOUR, ON_FOUR))
        self.assertEqual(world.records()[-1]["result"], "units-installed")
        note = json.loads((world.state / "units.json").read_text())
        self.assertEqual((sorted(note["on"]), note["open"]), (ON_FOUR, False))
        service = (world.unit_dir / f"{TEST_UNITS}-devstate.service").read_text()
        self.assertIn(f"ExecStart=/usr/bin/python3 {world.checkout}/tools/devstate.py export\n", service)
        self.assertIn(f"Environment=AGENT_PERCENT_DEV_STATE={world.state / 'dev'}\n", service)
        self.assertEqual((world.unit_dir / f"{TEST_UNITS}-devstate.timer").read_text(), DEVSTATE[DEV_TIMER])
        self.assertEqual(world.poll(), (0, "", []), "the third run is quiet")
        self.assertEqual(world.poll(), (0, "", []), "and so is every run after it")
        self.assertEqual(world.restarts(), [], "the show and the page were never restarted")
        self.assertEqual(self.enables(world), 1)

    def test_a_timer_a_person_turned_off_stays_off_also_when_a_merge_changes_it(self):
        world = self.installed()
        world.person("disable", "--now", DEV_UNIT)
        self.assertEqual((world.timers(0), world.timers(1)), (ON_THREE, ON_THREE))
        for _ in range(3):
            self.assertEqual(world.poll(), (0, "", []))
        changed = DEVSTATE[DEV_TIMER] + "# changed by a merge\n"
        world.commit("the exporter's timer changes", {DEV_TIMER: changed}, push=True)
        code, text, calls = world.poll()
        self.assertEqual((code, world.records()[-1]["result"]), (0, "deployed"), text)
        self.assertEqual((world.unit_dir / f"{TEST_UNITS}-devstate.timer").read_text(), changed, "the file is written again")
        self.assertNotIn(["enable", "--now", DEV_UNIT], calls)
        self.assertEqual(world.poll(), (0, "", []))
        self.assertEqual((world.timers(0), world.timers(1), self.enables(world)), (ON_THREE, ON_THREE, 1))

    def test_a_lost_note_switches_the_exporter_on_once_more_as_the_board_status(self):
        """The rule this change keeps: only BY_HAND's timers stay off without units.json; the exporter's timer is not
        one of them, so a lost note switches it on once more and a person's stop is then made again (README.md)."""
        world = self.installed()
        world.person("disable", "--now", DEV_UNIT)
        (world.state / "units.json").unlink()
        code, text, calls = world.poll()
        self.assertEqual((code, calls), (0, [["daemon-reload"], ["enable", "--now", BOARD_TIMER],
                                             ["enable", "--now", DEV_UNIT]]), text)
        self.assertEqual((world.timers(0), self.enables(world)), (ON_FOUR, 2))
        world.person("disable", "--now", DEV_UNIT)
        self.assertEqual(world.poll(), (0, "", []))
        self.assertEqual(world.timers(0), ON_THREE)

    # ----- item 1: odd input

    def test_a_damaged_installed_exporter_unit_is_written_again_and_nothing_restarts(self):
        for content in (b"\xff\xfe\x00 not a unit", b"", b"[Service]\nExecStart=/bin/true\n"):
            with self.subTest(content=content[:4]):
                world = self.installed()
                unit = world.unit_dir / f"{TEST_UNITS}-devstate.service"
                good = unit.read_bytes()
                unit.write_bytes(content)
                code, text, calls = world.poll()
                self.assertEqual((code, calls, unit.read_bytes()), (0, [["daemon-reload"]], good), text)
                self.assertEqual((world.records()[-1]["result"], world.restarts(), self.enables(world)),
                                 ("units-installed", [], 1))

    def test_an_exporter_unit_that_cannot_be_written_is_units_failed_and_the_next_poll_finishes(self):
        world, _ = self.merge()
        world.poll()
        module, fired = world.load(), []
        real = module.write

        def write(path, text, mode=None):
            if path.name == f"{TEST_UNITS}-devstate.service":
                fired.append(path.name)
                raise PermissionError(errno.EACCES, "fixed words")
            real(path, text, mode)
        module.write = write
        code, text = world.deploy("auto")
        self.assertEqual((code, len(fired) > 0), (1, True), text)
        self.assertEqual(world.records()[-1]["result"], "units-failed")
        self.assertNotIn("devstate.service", world.installed())
        code, text, calls = world.poll()
        self.assertEqual((code, calls), (0, [["daemon-reload"], ["enable", "--now", DEV_UNIT]]), text)
        self.assertEqual((world.installed(), world.timers(0)), (TWELVE, ON_FOUR))
        self.assertEqual(world.records()[-1]["result"], "units-installed")
        self.assertEqual(world.poll(), (0, "", []))

    def test_a_commit_that_lists_the_exporter_without_its_files_installs_the_rest_and_switches_nothing_on(self):
        """AP-68's rule, unchanged: a unit the commit lacks stays as it is, and a timer without its file is not due."""
        world = World(self, before={DEPLOY: old_script("defeabf"), DEV_SERVICE: None, DEV_TIMER: None})
        world.lab_running()
        world.commit("the script alone", {DEPLOY: (HERE / "deploy").read_text()}, push=True)
        for _ in range(2):
            self.assertEqual(world.poll()[0], 0)
        self.assertEqual((world.installed(), world.timers(0), self.enables(world)), (TEN, ON_THREE, 0))
        self.assertNotIn("units-failed", [r["result"] for r in world.records()])

    # ----- item 2: this change restarts nothing

    def group_of(self, paths):
        world = World(self, page=False)
        module = world.load()
        before = world.git("rev-parse", "HEAD")
        target = world.commit("the change", {path: f"# {path}, changed\n" for path in paths})
        with mock.patch.object(module, "CHECKOUT", world.src):
            return module.changed(before, target)

    def test_this_changes_own_paths_restart_nothing_and_a_changed_exporter_unit_restarts_the_show(self):
        self.assertEqual(self.group_of(OWN_CHANGE), ("nothing", False, False))
        self.assertEqual(self.group_of(OWN_CHANGE + [DEV_TIMER]), ("show", False, True))

    def test_the_branchs_real_change_restarts_nothing(self):
        """In a clone with a `base` ref (the checkers') or origin/main: the paths the branch really changes."""
        for ref in ("base", "origin/main"):
            done = subprocess.run([REAL_GIT, "-C", str(REPO), "merge-base", ref, "HEAD"], capture_output=True, text=True)
            if done.returncode == 0:
                break
        else:
            self.skipTest("no base to compare with (a checkout without history)")
        module = World(self, page=False).load()
        with mock.patch.object(module, "CHECKOUT", REPO):
            self.assertEqual(module.changed(done.stdout.strip(), "HEAD")[0], "nothing")

    # ----- item 3: the test copy's own markers folder, and its own names

    def test_a_test_render_gives_the_exporter_its_own_markers_folder_and_a_live_render_does_not(self):
        world = World(self, page=False)
        module = world.load()
        with mock.patch.dict(os.environ, world.env, clear=True):
            settings = module.Settings()
            test = module.render(DEVSTATE[DEV_SERVICE], settings)
            others = [module.render((REPO / module.UNIT_FILES[role]).read_text(), settings)
                      for role in module.UNIT_FILES if role not in ("devstate.service", "page.service")]
        self.assertIn(f"\nEnvironment=AGENT_PERCENT_DEV_STATE={world.state / 'dev'}\n", test)
        self.assertEqual(test.count("AGENT_PERCENT_DEV_STATE="), 1)
        self.assertEqual([t for t in others if "AGENT_PERCENT_DEV_STATE" in t], [], "the exporter's and the page's units only")
        live_checkout = Path.home() / "show" / "agent-percent"
        with mock.patch.object(module, "CHECKOUT", live_checkout), \
                mock.patch.dict(os.environ, {"HOME": str(Path.home())}, clear=True):
            settings = module.Settings()
            self.assertTrue(settings.live_paths(), "the live settings")
            live = module.render(DEVSTATE[DEV_SERVICE], settings)
        self.assertFalse("AGENT_PERCENT_DEV_STATE" in live, "a live render names no markers folder of its own")
        self.assertTrue(live == DEVSTATE[DEV_SERVICE].replace("@CHECKOUT@", str(live_checkout)),
                        "a live render is the unit with the checkout put in, nothing more")

    def test_a_test_render_gives_the_page_and_the_exporter_the_same_markers_folder_and_a_live_page_none(self):
        """Item 5: the test page's /dev-state reads the file the test exporter writes, never the live one."""
        world = World(self, page=False)
        module = world.load()
        page_unit = (REPO / module.UNIT_FILES["page.service"]).read_text()
        self.assertIn("services/web/live/serve.py", page_unit, "the page unit runs the page")
        with mock.patch.dict(os.environ, world.env, clear=True):
            settings = module.Settings()
            page = module.render(page_unit, settings)
            exporter = module.render(DEVSTATE[DEV_SERVICE], settings)

        def folders(text):
            return [line.split("=", 2)[2] for line in text.splitlines() if line.startswith("Environment=AGENT_PERCENT_DEV_STATE=")]
        self.assertEqual(folders(page), [str(world.state / "dev")], "the test page unit names the test markers folder once")
        self.assertEqual(folders(page), folders(exporter), "the test page and the test exporter name the same folder")
        live_checkout = Path.home() / "show" / "agent-percent"
        with mock.patch.object(module, "CHECKOUT", live_checkout), \
                mock.patch.dict(os.environ, {"HOME": str(Path.home())}, clear=True):
            settings = module.Settings()
            self.assertTrue(settings.live_paths(), "the live settings")
            live = module.render(page_unit, settings)
        self.assertFalse("AGENT_PERCENT_DEV_STATE" in live, "a live page unit names no markers folder: both take the default")

    def test_a_test_copy_names_only_test_units_for_every_unit_the_deploy_installs(self):
        world = World(self, page=False)
        module = world.load()
        with mock.patch.dict(os.environ, world.env, clear=True):
            settings = module.Settings()
            for role in module.UNIT_FILES:
                name, kind = role.split(".")
                text = f"[Unit]\nAfter=agent-percent-{name}.{kind}\n\n[Service]\nExecStart=/bin/true\n"
                self.assertIn(f"\nAfter={TEST_UNITS}-{name}.{kind}\n", module.render(text, settings), role)

    def test_install_by_hand_puts_the_test_exporter_in_place_with_test_names(self):
        world = World(self, page=False, before=DEVSTATE)
        code, text = world.deploy("install")
        self.assertEqual(code, 0, text)
        self.assertEqual(world.installed(), TWELVE)
        self.assertIn(["enable", "--now", DEV_UNIT], world.calls("systemctl"))
        named = world.load().NAMED
        for path in world.unit_dir.iterdir():
            self.assertNotRegex(path.read_text(), rf"(?<![\w/.-])agent-percent-({named})\b", path.name)
        scan(self, {"install": text})

    # ----- item 3: the live suite's clean-up names both test units

    @staticmethod
    def live_suite():
        spec = importlib.util.spec_from_file_location(f"deploy_live_{time.monotonic_ns()}", HERE / "test_deploy_live.py")
        live = importlib.util.module_from_spec(spec)
        writes, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        try:
            spec.loader.exec_module(live)
        finally:
            sys.dont_write_bytecode = writes
        return live

    @staticmethod
    def stub_systemctl(calls):
        def systemctl(*args, timeout=None):
            calls.append(list(args))
            if args[0] == "is-active":
                out = "active\n"
            elif args[0] == "show" and "--value" not in args:
                out = "Result=success\nExecMainStatus=0\nExecMainExitTimestampMonotonic=5\nNRestarts=0\n"
            else:
                out = ""
            return subprocess.CompletedProcess(args, 0, out, "")
        return systemctl

    def test_the_live_suites_step_3b_keeps_the_test_exporter_on_and_finds_its_file_beside_its_markers(self):
        """Item 5: the timer is not stopped, the file is read from the test markers folder, and a file of the exporter
        under the test results is a failure."""
        live = self.live_suite()
        with tempfile.TemporaryDirectory() as folder:
            suite = live.Suite(Path(folder))
            suite.results.mkdir(parents=True)
            (suite.state / "dev").mkdir(parents=True)
            (suite.state / "dev" / "export.lock").write_text("")
            (suite.state / "dev" / "dev-state.json").write_text("{}")

            def step():
                calls, failures = [], []
                with mock.patch.object(live, "systemctl", self.stub_systemctl(calls)), \
                        mock.patch.object(live, "FAILURES", failures), contextlib.redirect_stdout(io.StringIO()):
                    suite.exporter_runs()
                return calls, failures
            calls, failures = step()
            self.assertEqual(failures, [])
            self.assertNotIn(["stop", f"{live.P}-devstate.timer"], calls, "the test exporter's timer stays on")
            self.assertIn(["is-active", f"{live.P}-devstate.timer"], calls)
            (suite.results / ".dev-state.json.devstate-x").write_text("")
            self.assertEqual(step()[1], ["3b: the test exporter wrote nothing into the test checkout's results"])
            (suite.results / ".dev-state.json.devstate-x").unlink()
            (suite.state / "dev" / "dev-state.json").rename(suite.results / "dev-state.json")
            self.assertEqual(step()[1], ["the test exporter wrote its file beside its own markers",
                                         "3b: the test exporter wrote nothing into the test checkout's results"])

    def test_the_live_suites_show_and_page_deploys_require_results_check_ok_with_the_exporter_on(self):
        live = self.live_suite()

        class Fast:
            samples = [("00:00:00", "updating"), ("00:00:01", "page")]

            def longest_gap(self):
                return 0
        with tempfile.TemporaryDirectory() as folder:
            suite = live.Suite(Path(folder))
            suite.results.mkdir(parents=True)
            for word in ("ok", "failed", "not-run", None):
                for step, name, group in ((suite.show_deploy, "the show deploy's results check is ok", "show"),
                                          (suite.page_deploy, "the page deploy's results check is ok", "page")):
                    record = {"result": "deployed", "target": "t", "group": group, "health": {"a": "pass"},
                              "checks": {} if word is None else {"results_check": word}}
                    calls, failures = [], []
                    with mock.patch.object(live, "systemctl", self.stub_systemctl(calls)), \
                            mock.patch.object(live, "FAILURES", failures), \
                            mock.patch.object(live, "answer", lambda *a, **k: (200, "page")), \
                            mock.patch.object(live, "version", lambda: {"head": "t", "started": "t"}), \
                            mock.patch.object(live.time, "sleep", lambda seconds: None), \
                            mock.patch.object(suite, "commit", lambda *a: "t", create=True), \
                            mock.patch.object(suite, "head", lambda: "t", create=True), \
                            mock.patch.object(suite, "deploy_unit", lambda *a, **k: (Fast(), record)), \
                            contextlib.redirect_stdout(io.StringIO()):
                        step()
                    self.assertEqual(name in failures, word != "ok", (group, word))
                    self.assertIn(["is-active", f"{live.P}-devstate.timer"], calls, group)

    def test_the_live_suites_clean_up_disables_stops_and_removes_both_exporter_units(self):
        live = self.live_suite()
        with tempfile.TemporaryDirectory() as folder:
            units, base = Path(folder) / "units", Path(folder) / "base"
            units.mkdir()
            base.mkdir()
            for role in ("devstate.service", "devstate.timer"):
                (units / f"{live.P}-{role}").write_text("[Unit]\n")
                (units / f"{live.P}-{role}.d").mkdir()
                (units / f"{live.P}-{role}.d" / "t.conf").write_text("[Service]\n")
            calls = []

            def systemctl(*args, timeout=None):
                calls.append(list(args))
                return subprocess.CompletedProcess(args, 0, "", "")

            def run(*args, **kwargs):
                return subprocess.CompletedProcess(args, 0, "", "")
            with mock.patch.object(live, "UNITS", units), mock.patch.object(live, "systemctl", systemctl), \
                    mock.patch.object(live, "run", run), mock.patch.object(live, "FAILURES", []), \
                    contextlib.redirect_stdout(io.StringIO()):
                live.Suite(base).clean()
            self.assertIn(["disable", "--now", f"{live.P}-devstate.timer"], calls)
            self.assertIn(["stop", f"{live.P}-devstate.service"], calls)
            self.assertEqual(sorted(p.name for p in units.iterdir()), [], "both unit files and their drop-in folders go")


if __name__ == "__main__":
    unittest.main()
