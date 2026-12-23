"""The parts of the deploy (AP-24) that only the real user service manager and the real container daemon can show, run
with test names only, beside the live show and without touching it.

    AGENT_PERCENT_LIVE=t24 python3 infra/prod-server/test_deploy_live.py <empty folder of its own>

Without AGENT_PERCENT_LIVE=t24 it does nothing (CI, a session that did not mean it). It needs this checkout committed:
its test origin is a clone of HEAD. It runs for about half an hour: start it detached, with its output in a file.

Test names: units `agent-percent-t24-*`, lab `agent-percent-lab-t24`, page port 8124, a clone marked `test` under the
given folder, its own settings, deploy state, monitor state and monitor home (so the monitor sends no push and cleans
nothing but its own folder). The lab's container runs the lab's real image, built by the real daemon, with `sleep` in
place of the lab's program; the agent of the test clone ends at once. A stand-in for `docker` in front of the real one
refuses any call that names the public lab. The live show's unit and the live lab's container are read before and after,
and must be unchanged. Everything it made is removed at the end, and the leftovers are counted. Its output names the home
folder as `~` and holds no host name: the test host name is `ap24-test.invalid`.
"""
import calendar
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
P = "agent-percent-t24"
LAB = "agent-percent-lab-t24"
PORT = 8124
HOST = "ap24-test.invalid"
UNITS = Path.home() / ".config" / "systemd" / "user"
ROLES = ("show.service", "page.socket", "page.service", "updating.service", "deploy.service", "deploy.timer", "monitor.service",
         "monitor.timer", "fixture.service", "oneshot.service", "devstate.service", "devstate.timer")
JPEG = b"\xff\xd8\xff\xe0" + bytes(64) + b"\xff\xd9"
FAILURES = []

DOCKER = r'''#!/usr/bin/env python3
"""In front of the real docker for the test show: never the public lab; the lab's container runs `sleep`."""
import os, sys, subprocess
from pathlib import Path
args = sys.argv[1:]
base = Path(@BASE@)
if any(a == "agent-percent-lab" or a.startswith("agent-percent-lab:") or a == "/agent-percent-lab" for a in args):
    with open(base / "live-touch.log", "a") as log:
        log.write(" ".join(args[:2]) + "\n")
    sys.exit(97)
if args and args[0] == "run":
    results = next(a.split(":")[0] for a in args if a.endswith(":/results"))
    done = subprocess.run(["/usr/bin/docker", *args, "sleep", "86400"])
    if done.returncode == 0:
        Path(results, "level.json").write_text("{}")
        Path(results, "live.jpg").write_bytes(bytes.fromhex("@JPEG@"))
    sys.exit(done.returncode)
os.execv("/usr/bin/docker", ["docker", *args])
'''

FAKE_AGENT = '''"""The test show's agent: it flies nothing and ends at once, so that `show start` ends."""
import time
time.sleep(1)
'''


def say(text):
    home = str(Path.home())
    print(str(text).replace(home, "~"), flush=True)


def check(name, ok, detail=""):
    say(f"{'PASS' if ok else 'FAIL'} {name}{': ' + str(detail) if detail else ''}")
    if not ok:
        FAILURES.append(name)


def run(*args, env=None, timeout=120, check_ok=False, cwd=None):
    done = subprocess.run(args, capture_output=True, text=True, env=env, timeout=timeout, cwd=cwd)
    if check_ok and done.returncode != 0:
        raise RuntimeError(f"{args[:3]} failed")
    return done


def systemctl(*args, timeout=1100):
    return run("systemctl", "--user", *args, timeout=timeout)


def live():
    """The live show's unit and lab, read only."""
    unit = systemctl("show", "agent-percent-show", "--property=ActiveState,SubState,ActiveEnterTimestampMonotonic").stdout.split()
    lab = run("docker", "inspect", "--format", "{{.Id}} {{.State.StartedAt}} {{.State.Running}}", "agent-percent-lab").stdout.strip()
    return {"unit": unit, "lab": lab[:12] + lab[64:]}


def answer(path="/", host="127.0.0.1", seconds=1.0):
    """(status, marker header) of one request to the test page, or (0, None)."""
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=seconds) as sock:
            sock.settimeout(seconds)
            sock.sendall(f"GET {path} HTTP/1.0\r\nHost: {host}\r\n\r\n".encode())
            data = b""
            while b"\r\n\r\n" not in data:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                data += chunk
                if len(data) > 65536:
                    break
    except OSError:
        return 0, None
    match = re.match(rb"HTTP/1\.[01] (\d{3})", data)
    marker = re.search(rb"\r\nX-Agent-Percent: (\w+)", data)
    return (int(match[1]) if match else 0), (marker[1].decode() if marker else None)


def version():
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=2) as sock:
            sock.sendall(f"GET /version HTTP/1.0\r\nHost: {HOST}\r\n\r\n".encode())
            data = b""
            while chunk := sock.recv(4096):
                data += chunk
        return json.loads(data.split(b"\r\n\r\n", 1)[1])
    except (OSError, ValueError, IndexError):
        return {}


class Poller(threading.Thread):
    """Samples the test page every `every` seconds: 'page', 'updating' or 'none'."""

    def __init__(self, every):
        super().__init__(daemon=True)
        self.every, self.samples, self.stop = every, [], threading.Event()

    def run(self):
        while not self.stop.is_set():
            status, marker = answer(seconds=3.0)  # a sample fails when nothing answers within 3 s, the monitor's limit
            self.samples.append((time.strftime("%H:%M:%S"), "page" if status == 200 and marker == "page" else
                                 "updating" if status == 200 and marker == "updating" else "none"))
            self.stop.wait(self.every)

    def end(self):
        self.stop.set()
        self.join(5)
        return self.samples

    def longest_gap(self):
        longest = run_ = 0
        for _, kind in self.samples:
            run_ = run_ + 1 if kind == "none" else 0
            longest = max(longest, run_)
        return longest


class Suite:
    def __init__(self, base):
        self.base = base
        self.origin = base / "origin.git"
        self.src = base / "src"
        self.checkout = base / "checkout"
        self.results = self.checkout / "services" / "runner" / "results"
        self.state = base / "state"
        self.bin = base / "bin"
        self.show_env = base / "show.env"
        self.deploy_env = base / "deploy.env"
        self.env = {**{k: v for k, v in os.environ.items() if not k.startswith(("AGENT_PERCENT", "LAB_", "GIT_"))},
                    "SHOW_ENV": str(self.show_env), "DEPLOY_ENV": str(self.deploy_env), "AGENT_PERCENT_UNITS": P,
                    "AGENT_PERCENT_DEPLOY_STATE": str(self.state),
                    "AGENT_PERCENT_MONITOR_STATE": str(base / "monitor-state"),
                    "AGENT_PERCENT_MONITOR_HOME": str(base / "home"),
                    "AGENT_PERCENT_PORT": str(PORT), "LAB_NAME": LAB, "AGENT_PERCENT_HOST": HOST}

    # ----- git

    def git(self, *args, cwd=None):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update({"GIT_AUTHOR_NAME": "t24", "GIT_AUTHOR_EMAIL": "t24@example.com", "GIT_COMMITTER_NAME": "t24",
                    "GIT_COMMITTER_EMAIL": "t24@example.com"})
        return run("git", *args, cwd=cwd or self.src, env=env, check_ok=True).stdout.strip()

    def commit(self, subject, files):
        for name, text in files.items():
            path = self.src / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", subject)
        self.git("push", "--quiet", "--force", "origin", "HEAD:main")  # into the local test origin only, whose main is this HEAD
        return self.git("rev-parse", "HEAD")

    def head(self):
        return run("git", "-C", str(self.checkout), "rev-parse", "HEAD").stdout.strip()

    # ----- the steps

    def disk(self, why):
        """The monitor's answer and the headroom rule of plan 05 on the real home filesystem, before a build; a hold
        is waited for (every minute, up to 30), never skipped."""
        began = time.monotonic()
        while True:
            held = run(sys.executable, str(REPO / "infra" / "monitor" / "monitor.py"), "allows-build").returncode
            stat = os.statvfs(Path.home())
            free = stat.f_bavail * stat.f_frsize / 1e9
            size = int(run("docker", "image", "inspect", "--format", "{{.Size}}", "agent-percent-lab").stdout.strip() or 10 ** 9) / 1e9
            need = 3 + 1.5 * size
            say(f"disk before {why}: allows-build exit {held}, free {free:.2f} GB, lab image {size:.3f} GB, "
                f"needed {need:.2f} GB, margin {free - need:.2f} GB")
            if held == 0 and free > need:
                return
            if time.monotonic() - began > 1800:
                raise RuntimeError("the disk stayed held for 30 minutes")
            say("held: waiting a minute")
            time.sleep(60)

    def prepare(self):
        say("## 1. A local test origin from this checkout's HEAD, a test clone marked `test`, test settings")
        self.git("clone", "--quiet", "--bare", str(REPO), str(self.origin), cwd=self.base)
        self.git("clone", "--quiet", str(self.origin), str(self.src), cwd=self.base)
        thresholds = (self.src / "infra" / "monitor" / "thresholds.toml").read_text()
        for old, new in (('url = "http://127.0.0.1:8018/"', f'url = "http://127.0.0.1:{PORT}/"'),
                         ('unit = "agent-percent-show"', f'unit = "{P}-show"'),
                         ('container = "agent-percent-lab"', f'container = "{LAB}"'),
                         ('scratch_roots = ["/tmp/claude-{uid}"]', f'scratch_roots = ["{self.base / "scratch"}"]'),
                         ('checkouts = ["~/work/agent-percent*"]', f'checkouts = ["{self.checkout}"]'),
                         ("warning_percent = 85", "warning_percent = 98"), ("critical_percent = 92", "critical_percent = 99"),
                         ("critical_free_gb = 3 ", "critical_free_gb = 0.01 ")):
            assert old in thresholds, old
            thresholds = thresholds.replace(old, new)
        self.t0 = self.commit("test: the test show's names, an agent that ends at once", {
            "infra/monitor/thresholds.toml": thresholds, "services/runner/agent/agent.py": FAKE_AGENT})
        self.git("clone", "--quiet", str(self.origin), str(self.checkout), cwd=self.base)
        self.git("config", "agent-percent.checkout", "test", cwd=self.checkout)
        self.git("checkout", "--quiet", "--detach", self.t0, cwd=self.checkout)
        (self.results / "films" / "kept").mkdir(parents=True)
        (self.results / "films" / "kept" / "complete").write_text("")
        (self.results / "story.jsonl").write_text("")
        (self.base / "scratch").mkdir(mode=0o700)
        (self.base / "home").mkdir()
        self.show_env.write_text(f"AGENT_PERCENT_HOST={HOST}\nLAB_NAME={LAB}\nAGENT_PERCENT_PORT={PORT}\n")
        self.bin.mkdir()
        (self.bin / "docker").write_text(DOCKER.replace("@BASE@", repr(str(self.base))).replace("@JPEG@", JPEG.hex()))
        (self.bin / "docker").chmod(0o755)
        for role in ("show", "deploy", "monitor"):  # the stand-in for docker on the PATH of the test units only
            dropin = UNITS / f"{P}-{role}.service.d"
            dropin.mkdir(parents=True, exist_ok=True)
            (dropin / "t24.conf").write_text(f"[Service]\nEnvironment=PATH={self.bin}:/usr/bin:/bin\n")
        check("the test clone is clean and marked test",
              run("git", "-C", str(self.checkout), "status", "--porcelain").stdout == ""
              and run("git", "-C", str(self.checkout), "config", "--local", "agent-percent.checkout").stdout.strip() == "test")

    def deploy_module(self):
        import importlib.machinery
        import importlib.util
        sys.dont_write_bytecode = True
        loader = importlib.machinery.SourceFileLoader("deploy_t24", str(self.checkout / "infra/prod-server/deploy"))
        spec = importlib.util.spec_from_loader("deploy_t24", loader)
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)
        return module

    def cutover(self):
        say("## 2. Condition 3: the show's unit of the new code alone, no page unit installed: the page answers")
        module = self.deploy_module()
        saved = dict(os.environ)
        os.environ.update(self.env)
        try:
            settings = module.Settings()
            text = run("git", "-C", str(self.checkout), "show", "HEAD:infra/prod-server/agent-percent-show.service").stdout
            (UNITS / f"{P}-show.service").write_text(module.render(text, settings))
        finally:
            os.environ.clear()
            os.environ.update(saved)
        check("no page unit is installed", not (UNITS / f"{P}-page.service").exists())
        systemctl("daemon-reload")
        done = systemctl("start", f"{P}-show.service")
        status, marker = answer()
        check("the test show started from the new code", done.returncode == 0, systemctl("is-active", f"{P}-show").stdout.strip())
        check("the page answers, started by `show start` itself", status == 200 and marker == "page"
              and (self.results / "page.pid").exists(), f"{status} {marker}")

    def install(self):
        say("## 3. `deploy install` with test names, on the real manager; a second run changes nothing")
        timers = f"{P}-deploy.timer {P}-monitor.timer".split()
        before = systemctl("list-timers", "--all", *timers).stdout
        check("before: no test timer", "0 timers listed" in before, before.strip().splitlines()[-1])
        deploy = str(self.checkout / "infra/prod-server/deploy")
        first = run(sys.executable, deploy, "install", env=self.env)
        say(first.stdout + first.stderr)
        second = run(sys.executable, deploy, "install", env=self.env)
        say(second.stdout + second.stderr)
        check("install worked twice", first.returncode == 0 and second.returncode == 0)
        check("the second install changed nothing", "units unchanged" in second.stdout and "settings are unchanged" in second.stdout)
        listed = systemctl("list-timers", "--all", *timers).stdout
        say("\n".join(line[:16] + " ... " + line[-40:] for line in listed.splitlines()))
        check("both test timers are listed", "2 timers listed" in listed)
        check("the settings file is mode 600", (self.deploy_env.stat().st_mode & 0o777) == 0o600)
        linger = run("loginctl", "show-user", str(os.getuid()), "--property=Linger").stdout.strip()
        check("the user lingers", linger == "Linger=yes", linger)
        check("no push topic under the monitor's own home", not (self.base / "home" / ".config").exists())
        # The deploys of steps 5 to 9 are started by hand, each while the page is polled; the timer comes back in step 10.
        systemctl("stop", f"{P}-deploy.timer")

    def monitor_runs(self):
        say("## 4. The test monitor runs by its timer")
        readings = self.base / "monitor-state" / "readings.jsonl"
        deadline = time.monotonic() + 150
        while time.monotonic() < deadline and not readings.exists():
            time.sleep(5)
        check("the test monitor's timer wrote a reading", readings.exists())

    def exporter_runs(self):
        """AP-77: the test copy of the development-state exporter, installed and switched on by `deploy install`, runs
        once by its timer with its own markers folder, and its timer stays on: it writes `dev-state.json` beside its
        markers, never into the test results, so the deploys below compare those with it running (AP-82). Prints only
        fixed words and systemd's own fields."""
        say("## 3b. The test copy of the development-state exporter runs once by its timer, with result success")
        unit = f"{P}-devstate.service"
        fields = "--property=Result,ExecMainStatus,ExecMainExitTimestampMonotonic,NRestarts"
        deadline = time.monotonic() + 90
        while True:
            shown = dict(line.split("=", 1) for line in systemctl("show", unit, fields).stdout.splitlines() if "=" in line)
            if shown.get("ExecMainExitTimestampMonotonic", "0") not in ("", "0") or time.monotonic() > deadline:
                break
            time.sleep(1)
        shown = dict(line.split("=", 1) for line in systemctl("show", unit, fields).stdout.splitlines() if "=" in line)
        say("exporter: " + " ".join(f"{k}={shown.get(k, '?')}" for k in ("Result", "ExecMainStatus", "NRestarts")))
        check("the test exporter ran by its timer", shown.get("ExecMainExitTimestampMonotonic", "0") not in ("", "0"))
        check("the test exporter's run ended with result success",
              shown.get("Result") == "success" and shown.get("ExecMainStatus") == "0" and shown.get("NRestarts") == "0")
        check("the test exporter used its own markers folder", (self.state / "dev" / "export.lock").is_file())
        check("the test exporter wrote its file beside its own markers", (self.state / "dev" / "dev-state.json").is_file())
        self.exporter_on("3b")

    def exporter_on(self, step):
        """The test exporter's timer is on, and nothing of the exporter is under the test checkout's results."""
        check(f"{step}: the test exporter's timer is on", systemctl("is-active", f"{P}-devstate.timer").stdout.strip() == "active")
        check(f"{step}: the test exporter wrote nothing into the test checkout's results",
              not [name for name in os.listdir(self.results) if "dev-state" in name])

    def deploy_unit(self, why, every=0.05):
        """Starts the test deploy's unit and polls the page beside it at `every` and at 1 s."""
        fast, slow = Poller(every), Poller(1.0)
        fast.start()
        slow.start()
        time.sleep(1)
        began = time.monotonic()
        done = systemctl("start", f"{P}-deploy.service", timeout=4300)
        took = time.monotonic() - began
        time.sleep(2)
        fast.end()
        slow.end()
        log = self.base / f"probe-{why}.log"
        log.write_text("".join(f"{t} {200 if k == 'page' else 503 if k == 'updating' else 0:03d}\n" for t, k in slow.samples))
        downtime = run(str(HERE / "downtime"), str(log)).stdout.strip()
        kinds = {k for _, k in fast.samples}
        record = json.loads((self.state / "deploys.jsonl").read_text().splitlines()[-1])
        say(f"{why}: unit exit {done.returncode}, {took:.1f} s; samples at {every} s: {len(fast.samples)}, kinds {sorted(kinds)}, "
            f"longest run without an answer {fast.longest_gap()}; at 1 s: {downtime}")
        say("record: " + json.dumps(record, sort_keys=True))
        return fast, record

    def show_deploy(self):
        say("## 5. The cutover: the first change of the runner moves the page out of the show into its own unit and "
            "socket; the stand-in answers from the old page's stop until the new page is back (condition 1)")
        target = self.commit("Merge pull request #1 from t24/agent/AP-24-show", {"services/runner/t24-note.txt": "a note\n"})
        fast, record = self.deploy_unit("show")
        check("deployed", record["result"] == "deployed" and record["target"] == target and self.head() == target)
        check("the stand-in answered during the restart", "updating" in {k for _, k in fast.samples})
        check("at most one failed sample in a row at each switch", fast.longest_gap() <= 1, fast.longest_gap())
        check("the page now runs in its own unit, on the held port",
              systemctl("is-active", f"{P}-page").stdout.strip() == "active"
              and systemctl("is-active", f"{P}-page.socket").stdout.strip() == "active")
        check("all four health parts passed", all(v == "pass" for v in record["health"].values()), record["health"])
        check("the show deploy's results check is ok", record.get("checks", {}).get("results_check") == "ok",
              record.get("checks", {}).get("results_check"))
        self.exporter_on("5")

    def page_deploy(self):
        say("## 6. A change of the page alone: the page restarts through its unit and outlives the deploy (04 cond. 2)")
        target = self.commit("Merge pull request #2 from t24/agent/AP-24-page", {"services/web/live/t24-note.txt": "a note\n"})
        fast, record = self.deploy_unit("page")
        check("deployed as a page change", record["result"] == "deployed" and record["group"] == "page")
        check("the page deploy's results check is ok", record.get("checks", {}).get("results_check") == "ok",
              record.get("checks", {}).get("results_check"))
        self.exporter_on("6")
        check("no failed sample at the page's restart", fast.longest_gap() == 0, fast.longest_gap())
        time.sleep(3)
        status, marker = answer()
        check("the page answers after the deploy ended", status == 200 and marker == "page", f"{status} {marker}")
        check("/version names the deployed commit as head and started",
              version().get("head") == target and version().get("started") == target)
        group = systemctl("show", f"{P}-deploy.service", "--property=ControlGroup", "--value").stdout.strip()
        procs = Path("/sys/fs/cgroup" + group) / "cgroup.procs" if group else None
        left = procs.read_text().split() if procs and procs.exists() else []
        check("no process is left in the deploy unit's cgroup", left == [], f"{len(left)} left")
        page = systemctl("show", f"{P}-page", "--property=MainPID", "--value").stdout.strip()
        where = Path(f"/proc/{page}/cgroup").read_text() if page not in ("", "0") else ""
        check("the page's process is in the page's own unit", f"/{P}-page.service" in where)
        check("the deploy's unit is not active", systemctl("is-active", f"{P}-deploy.service").stdout.strip() != "active")

    def remedy(self):
        say("## 7. Condition 5: with the marker the monitor restarts nothing; without it, its restart of the show brings "
            "a hung page back")
        started = systemctl("show", f"{P}-show", "--property=ActiveEnterTimestampMonotonic", "--value").stdout.strip()
        pid = systemctl("show", f"{P}-page", "--property=MainPID", "--value").stdout.strip()
        (self.results / "updating").write_text(json.dumps({"since": "2026-12-16T00:00:00Z", "from": self.head(), "to": self.head()}))
        os.kill(int(pid), 19)  # SIGSTOP: the page hangs
        time.sleep(200)  # three rounds of the monitor
        after = systemctl("show", f"{P}-show", "--property=ActiveEnterTimestampMonotonic", "--value").stdout.strip()
        check("with the marker: no restart in three rounds", after == started and answer()[0] == 0)
        (self.results / "updating").unlink()
        deadline = time.monotonic() + 400
        while time.monotonic() < deadline and answer()[1] != "page":
            time.sleep(5)
        after = systemctl("show", f"{P}-show", "--property=ActiveEnterTimestampMonotonic", "--value").stdout.strip()
        check("without it: the monitor restarted the show and the page came back", after != started and answer()[1] == "page")
        check("the hung page was replaced", systemctl("show", f"{P}-page", "--property=MainPID", "--value").stdout.strip() != pid)
        log = (self.base / "monitor-state" / "alarms.log")
        say("monitor's alarms.log: " + (log.read_text().strip().splitlines() or [""])[-1] if log.exists() else "no alarms.log")

    def lab_deploy(self):
        say("## 8. A change of the lab: a real build with the labels, health part (c) on the real daemon, the prune")
        self.disk("the lab's build")
        target = self.commit("Merge pull request #3 from t24/agent/AP-24-lab", {
            "services/runner/lab/lab.py": (self.src / "services/runner/lab/lab.py").read_text() + "# t24\n"})
        fast, record = self.deploy_unit("lab")
        check("deployed with a build", record["result"] == "deployed" and record["image_mb"] is not None)
        check("condition 1: the stand-in answered from the stop until the page was back",
              "updating" in {k for _, k in fast.samples})
        check("at most one failed sample in a row at each switch of a show restart", fast.longest_gap() <= 1,
              fast.longest_gap())
        labels = json.loads(run("docker", "image", "inspect", "--format", "{{json .Config.Labels}}", LAB).stdout)
        tree = run("git", "-C", str(self.checkout), "rev-parse", f"{target}:services/runner/lab").stdout.strip()
        check("the image carries the project's label and the deployed tree",
              labels.get("agent-percent.project") == "1" and labels.get("agent-percent.lab-tree") == tree)
        image = run("docker", "image", "inspect", "--format", "{{.Id}}", LAB).stdout.strip()
        container = run("docker", "container", "inspect", "--format", "{{.Image}}", LAB).stdout.strip()
        check("the lab's container runs that image", image == container and record["health"]["c"] == "pass")
        check("the image before is kept as :previous", run("docker", "image", "inspect", f"{LAB}:previous").returncode == 0)

    def broken(self):
        say("## 9. A deliberately broken commit: health (d) fails, the deploy rolls back to the last good commit")
        good = self.head()
        serve = (self.src / "services/web/live/serve.py").read_text()
        broken = serve.replace('json.dumps({"head": head(), "started": STARTED})', 'json.dumps({"head": None, "started": STARTED})')
        assert broken != serve
        self.commit("Merge pull request #4 from t24/agent/AP-99-broken", {"services/web/live/serve.py": broken})
        self.serve = serve
        fast, record = self.deploy_unit("broken")
        check("no failed sample through the broken page and the rollback", fast.longest_gap() == 0, fast.longest_gap())
        check("rolled back to the last good commit", record["result"] == "rolled-back" and self.head() == good
              and record["rollback"]["to"] == good)
        check("part d failed, the rollback passed", record["health"]["d"] == "fail"
              and all(v != "fail" for v in record["rollback"]["health"].values()))
        brief = run(sys.executable, str(self.checkout / "infra/prod-server/deploy"), "brief", env=self.env).stdout
        say("brief: " + brief.strip().replace("\n", " | "))
        check("the alarm names the ticket", "AP-99" in brief and "rolled back" in brief)

    def by_itself(self):
        say("## 10. A merge is deployed by the timer within ten minutes, without a person")
        systemctl("start", f"{P}-deploy.timer")  # it catches up at once (Persistent=true): that run is let pass first
        time.sleep(5)
        while systemctl("is-active", f"{P}-deploy.service").stdout.strip() in ("active", "activating"):
            time.sleep(5)
        time.sleep(20)
        pushed = time.time()
        target = self.commit("Merge pull request #5 from t24/agent/AP-24-fix", {"services/web/live/serve.py": self.serve})
        deadline = time.monotonic() + 720
        record = None
        while time.monotonic() < deadline:
            lines = (self.state / "deploys.jsonl").read_text().splitlines()
            found = [json.loads(line) for line in lines if json.loads(line).get("target") == target]
            if found:
                record = found[-1]
                break
            time.sleep(10)
        started = calendar.timegm(time.strptime(record["started"], "%Y-%m-%dT%H:%M:%SZ")) if record else None
        took = started - pushed if started else None
        say(f"the merge at {time.strftime('%H:%M:%S', time.gmtime(pushed))} UTC, the deploy began "
            f"{'%.0f s' % took if took is not None else 'never'} later; record: {json.dumps(record, sort_keys=True)}")
        check("deployed within ten minutes of the merge", record is not None and took is not None and took <= 600
              and record["result"] == "deployed")

    def seen_to_fail(self):
        say("## 11. Seen to fail on the real manager: what 04's conditions 1 and 2 guard against")
        port = PORT + 1
        fixture = UNITS / f"{P}-fixture.service"
        fixture.write_text(f"[Service]\nType=oneshot\nRemainAfterExit=yes\nExecStart=/bin/true\nEnvironment=AGENT_PERCENT_PORT={port}\n"
                           f"ExecStop=/bin/sh -c 'setsid nohup /usr/bin/python3 {self.checkout}/services/web/live/updating.py "
                           f">/dev/null 2>&1 &'\n")
        systemctl("daemon-reload")
        systemctl("start", fixture.name)
        systemctl("stop", fixture.name)
        time.sleep(2)
        try:
            socket.create_connection(("127.0.0.1", port), timeout=1).close()
            alive = True
        except OSError:
            alive = False
        check("plan 02's form: a stand-in started from the show's ExecStop is killed with the show's unit", not alive)
        done = run("systemd-run", "--user", f"--unit={P}-oneshot", "--property=Type=oneshot", "--collect",
                   "/bin/sh", "-c", f"setsid nohup sleep 300 >/dev/null 2>&1 & echo $! > {self.base}/oneshot.pid")
        time.sleep(2)
        number = (self.base / "oneshot.pid").read_text().strip()
        check("a process that a oneshot unit started with setsid does not outlive it",
              done.returncode == 0 and not Path(f"/proc/{number}").exists())

    def prune(self):
        say("## 12. L11 on the real daemon: a labelled and an unlabelled dangling test image; only the labelled one goes")
        self.disk("two tiny test images")
        folder = self.base / "tiny"
        folder.mkdir()
        (folder / "Dockerfile").write_text("FROM scratch\nCOPY f /f\n")
        ids = {}
        for kind, extra in (("labelled", ["--label", "agent-percent.project=1"]), ("unlabelled", [])):
            (folder / "f").write_text(f"t24 {kind}\n")
            ids[kind] = run("docker", "build", "--quiet", "--pull=false", *extra, str(folder)).stdout.strip()
        dangling_before = run("docker", "image", "ls", "--filter", "dangling=true", "--format", "{{.ID}}").stdout.split()
        run("docker", "image", "prune", "--force", "--filter", "label=agent-percent.project=1")
        dangling_after = run("docker", "image", "ls", "--filter", "dangling=true", "--format", "{{.ID}}").stdout.split()
        check("the labelled dangling image is gone", run("docker", "image", "inspect", ids["labelled"]).returncode != 0)
        check("the unlabelled one stays", run("docker", "image", "inspect", ids["unlabelled"]).returncode == 0)
        check("no other dangling image went", set(dangling_before) - set(dangling_after) <= {ids["labelled"][7:19]},
              f"{len(dangling_before)} before, {len(dangling_after)} after")
        run("docker", "image", "rm", ids["unlabelled"])

    def clean(self):
        say("## 13. Everything removed; the leftovers counted")
        for timer in ("deploy.timer", "monitor.timer", "devstate.timer"):
            systemctl("disable", "--now", f"{P}-{timer}", timeout=120)
        for role in ("deploy.service", "monitor.service", "updating.service", "page.service", "page.socket", "show.service", "fixture.service",
                     "devstate.service"):
            systemctl("stop", f"{P}-{role}", timeout=300)
        for role in ROLES:
            (UNITS / f"{P}-{role}").unlink(missing_ok=True)
            shutil.rmtree(UNITS / f"{P}-{role}.d", ignore_errors=True)
        systemctl("daemon-reload")
        systemctl("reset-failed", f"{P}-*")
        run("docker", "rm", "--force", LAB)
        for tag in (LAB, f"{LAB}:previous"):
            run("docker", "image", "rm", tag)
        run("docker", "image", "prune", "--force", "--filter", "label=agent-percent.project=1")
        for path in list(self.base.iterdir()):
            shutil.rmtree(path, ignore_errors=True) if path.is_dir() else path.unlink()
        units = [p.name for p in UNITS.glob(f"{P}-*")]
        loaded = systemctl("list-units", "--all", "--no-legend", f"{P}-*").stdout.strip().splitlines()
        containers = run("docker", "ps", "--all", "--filter", f"name=^{LAB}$", "--format", "{{.ID}}").stdout.split()
        images = run("docker", "image", "ls", "--format", "{{.Repository}}", LAB).stdout.split()
        labelled = run("docker", "image", "ls", "--filter", "label=agent-percent.lab-tree", "--format", "{{.ID}}").stdout.split()
        folders = list(self.base.iterdir())
        count = len(units) + len(loaded) + len(containers) + len(images) + len(labelled) + len(folders)
        say(f"leftovers: {len(units)} unit files, {len(loaded)} loaded units, {len(containers)} containers, {len(images)} "
            f"images of the test lab, {len(labelled)} labelled images, {len(folders)} files in the folder: {count} in all")
        check("no leftover", count == 0)


def main(argv):
    if os.environ.get("AGENT_PERCENT_LIVE") != "t24":
        print("skipped: AGENT_PERCENT_LIVE=t24 is not set; this suite runs only on purpose, with test names")
        return 0
    if len(argv) != 1 or not Path(argv[0]).is_dir() or any(Path(argv[0]).iterdir()):
        print("usage: AGENT_PERCENT_LIVE=t24 test_deploy_live.py <empty folder of its own>", file=sys.stderr)
        return 2
    base = Path(argv[0]).resolve()
    suite = Suite(base)
    before = live()
    say(f"live before: unit {' '.join(before['unit'])}; lab {before['lab']}")
    try:
        if list(UNITS.glob(f"{P}-*")):
            raise RuntimeError("test units are left from an earlier run")
        suite.disk("the start")
        suite.prepare()
        suite.cutover()
        suite.install()
        suite.exporter_runs()
        suite.monitor_runs()
        suite.show_deploy()
        suite.page_deploy()
        suite.remedy()
        suite.lab_deploy()
        suite.broken()
        suite.by_itself()
        suite.seen_to_fail()
        suite.prune()
    except Exception as error:
        check("the suite ran to its end", False, f"{type(error).__name__}: {error}")
    finally:
        suite.clean()
        after = live()
        say(f"live after: unit {' '.join(after['unit'])}; lab {after['lab']}")
        check("the live show's unit and lab are unchanged", before == after)
        touched = base / "live-touch.log"
        check("no call named the public lab", not touched.exists())
    say(f"{len(FAILURES)} failed: {FAILURES}" if FAILURES else "all passed")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
