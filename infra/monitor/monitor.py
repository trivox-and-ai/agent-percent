#!/usr/bin/env python3
"""The resource monitor of the shared server (AP-40): warns before the disk or memory runs out, holds large writes
and cleans up what the project owns.

    monitor.py run                     one round: measure, judge, act, write (a user timer starts it every minute)
    monitor.py measure                 print one reading as numbers and write nothing
    monitor.py brief                   the open alarms in plain words for the start of a session; silent when all is well
    monitor.py allows-build            exit 0 when an image may be built or pulled; 1, with the reason, while held
    monitor.py room                    the room a lab build needs, in decimal MB, and whether there is enough (exit 1 when
                                       short); reads only, changes nothing (AP-57)
    monitor.py make-room [--locked]    remove the project's own rebuildable data until there is room for a lab build; exit
                                       0 when the target is reached, 1 when not, 4 when a deploy holds its lock. The
                                       deploy calls it with --locked while it holds the lock itself (AP-57)
    monitor.py file-requests CHECKOUT  turn the request texts of the outbox into files in CHECKOUT/admin/requests/

No model is called. Everything written at run time goes to the state folder, outside every checkout, except the hold
marker in the show's results folder (ignored by Git). Every text that leaves the monitor (alarm, page line, request,
push, brief, log) is built from fixed words, a kind, a level, a number and a time: no probe's output or error text is
ever copied into one. The levels are in thresholds.toml; docs/monitoring.md describes the whole.
"""
import argparse
import contextlib
import fcntl
import glob
import http.client
import json
import math
import os
import re
import resource
import shutil
import stat
import subprocess
import sys
import time
import tomllib
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CONFIG = HERE / "thresholds.toml"
TEMPLATE = REPO / "docs" / "templates" / "human-request.md"
TOPIC = Path.home() / ".config" / "agent-percent-monitor" / "ntfy-topic"
AGENT = "agent-percent-monitor"  # the only User-Agent a push carries (decision condition 8)
GB = 10 ** 9
KINDS = {"disk": "disk", "memory": "memory", "load": "load", "lab": "game processor", "page": "page",
         "room": "room for a lab build"}
WORDS = {"warning": "warning", "critical": "critical", "cleared": "back to normal"}
RANK = {None: 0, "warning": 1, "critical": 2}
BODIES = {"disk": "{:.0f} % used", "memory": "{:.0f} % available", "load": "load {:.1f}", "lab": "{:.0f} % of one core"}
MEANT_ON = {"active", "failed", "activating", "reloading", "deactivating"}
LABEL = re.compile(r"[a-z][a-z0-9]{0,15}")
TOPIC_FORM = re.compile(r"[A-Za-z0-9_-]{1,64}")
SIZE = re.compile(r"([\d.]+)\s*([kKMGTP]?)(i?)B")
PRUNE_SECONDS = 120  # one prune of the container daemon; two of them and the other probes stay inside the unit's TimeoutStartSec
PROBE_SECONDS = 120  # the longest any other command may take
STATE_MAX_BYTES = 2 * 10 ** 6  # a state file larger than this is not ours
REQUEST_MAX_BYTES = 20_000  # a request text stops growing here: no more "seen again" lines


PROJECT_LABEL = "agent-percent.project=1"  # on every image the project builds; the only thing a prune may select
ROOM_MARGIN_GB = 1     # when thresholds.toml names none (it does: build_room_margin_gb)
IMAGE_UNKNOWN = GB     # the size of a lab image that cannot be read counts as 1 GB, as the deploy counts it
INSPECT_SECONDS = 30   # `docker image inspect` of the lab's image
WILDCARD = re.compile(r"[*?\[]")  # a scratch checkout is one exact path, never a pattern (AP-57)
LEFTOVER_SECONDS = 300  # a temporary request text older than this was left by a killed write, not one under way


def write_whole(path, text):
    """Publish a file another program reads (AP-48): the text goes to `<name>.tmp` in the same folder and a rename puts
    it under the final name, so a reader meets the previous whole file or the new whole file, never half of one. A
    write that fails removes its temporary file; a killed one leaves it, under a name no `*.md` or `*.json` glob reads."""
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(text)
        os.replace(temporary, path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def utc(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc)


def iso(seconds):
    return utc(seconds).strftime("%Y-%m-%dT%H:%M:%SZ")


def hhmm(seconds, now=None):
    """The time of day in UTC, with the date when it is not today."""
    when = utc(seconds)
    same_day = now is None or when.date() == utc(now).date()
    return when.strftime("%H:%M" if same_day else "%Y-%m-%d %H:%M")


def message(kind, level, number, at):
    """(title, body) of a push: fixed words, a kind, a level, one number and a UTC time. Nothing else can get in."""
    if kind not in KINDS or level not in WORDS:
        raise ValueError("an unknown kind or level")
    if isinstance(number, bool) or not isinstance(number, (int, float)) or not math.isfinite(number):
        raise ValueError("not a number")
    if isinstance(at, bool) or not isinstance(at, (int, float)):
        raise ValueError("not a time")
    title = f"Agent% {KINDS[kind]}: {WORDS[level]}"
    if kind == "room":
        body = f"{abs(number):.0f} MB {'above' if number >= 0 else 'below'} the need, {hhmm(at)} UTC"
    elif kind == "page":
        body = f"answering again, {hhmm(at)} UTC" if level == "cleared" else f"down since {hhmm(at)} UTC"
    else:
        body = f"{BODIES[kind].format(number)}, {hhmm(at)} UTC"
    return title, body


def public_line(alarm):
    """The page's line for an open alarm: plain words and no figure (compliance note 4)."""
    kind, level, human = alarm["kind"], alarm["level"], alarm.get("human")
    if kind == "disk":
        if level == "warning":
            line = "disk filling up: the project is watching it"
        elif alarm.get("held"):
            line = "disk nearly full: the lab records no new films and builds no images"
        else:
            line = "disk nearly full: the project removes its old scratch files"
    elif kind == "memory":
        line = "memory low on the server: the show may be slow"
    elif kind == "load":
        line = "the server is busy: the show may be slow"
    elif kind == "lab":
        line = "the game uses more processor than it should while the agent rests"
    elif kind == "room":
        line = "little room for a lab build: the project frees its own caches"
    else:
        line = "the page stopped answering: " + ("a person is asked to look" if human else "the show is restarted once")
        return line
    return line + ("; a person is asked to look" if human else "")


def size_of(text):
    """Bytes of a size the container tool prints, such as 1.718GB or 805MB; None when there is none."""
    found = SIZE.search(text or "")
    if not found:
        return None
    power = " kMGTP".index(found[2].upper().replace("K", "k")) if found[2] else 0
    return int(float(found[1]) * ((1024 if found[3] else 1000) ** power))


def number(value):
    """A finite number that is not a flag."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and abs(value) < 1e15


def moment(value):
    """A time the calendar can show."""
    return number(value) and 0 <= value < 4e9


def build_need(config, total, image_bytes):
    """The free space a build of the lab needs on the main filesystem, in bytes, and how it is made up (AP-57). The
    one place that computes it: the deploy's `held()` and this monitor both call it. The critical level is the
    stricter of the monitor's two rules (a build that is let in cannot make the monitor go critical); the headroom is
    `build_headroom_images` lab images; the margin is the room the monitor keeps above the need. Anything that is not
    as expected raises, and the deploy then holds the build."""
    main = config["filesystems"]["main"]
    values = [main["critical_free_gb"], main["critical_percent"], main["build_headroom_images"],
              main["build_room_margin_gb"], total, image_bytes]
    if not all(number(value) and value >= 0 for value in values) or not total or main["critical_percent"] > 100:
        raise ValueError("a figure of the room is not a number")
    by_free, by_percent = main["critical_free_gb"] * GB, total * (100 - main["critical_percent"]) / 100
    critical = max(by_free, by_percent)
    headroom = main["build_headroom_images"] * image_bytes
    return {"critical": critical, "rule": "free space" if by_free >= by_percent else "percent used",
            "headroom": headroom, "need": critical + headroom, "margin": main["build_room_margin_gb"] * GB}


def deploy_state_folder(env=None):
    """The deploy's state folder, by the deploy's own rule (infra/prod-server/deploy, Settings.state); its `lock` file
    is the deploy's lock. A test keeps the two the same."""
    env = os.environ if env is None else env
    if env.get("AGENT_PERCENT_DEPLOY_STATE"):
        return Path(env["AGENT_PERCENT_DEPLOY_STATE"])
    return Path(env.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / "agent-percent-deploy"


CONFIG_SHAPE = {
    "memory": {"warning_available_percent": number, "readings": number},
    "load": {"warning": number},
    "lab": {"warning_percent_of_core": number, "window_minutes": number},
    "page": {"url": str, "timeout_seconds": number, "failures": number, "restart_grace_minutes": number,
             "second_failure_hours": number},
    "show": {"checkout": str, "unit": str, "container": str, "results": str, "hold_marker": str, "films": str},
    "parts": {"interval_minutes": number, "checkouts": list},
    "cleanup": {"scratch_roots": list, "scratch_checkouts": list, "scratch_depth": number, "scratch_age_hours": number,
                "every_minutes": number},
    "history": {"cap_mb": number, "minute_hours": number, "log_mb": number},
    "push": {"base": str, "tries": number},
}
ROOM_NAMES = ("build_headroom_images", "build_room_margin_gb")  # only the main filesystem has them (AP-57)
FILESYSTEM_SHAPE = {"path": str, "warning_percent": number, "critical_percent": number, "pace_hours": number,
                    "pace_horizon_hours": number, "cleanup_margin_gb": number}


def load_config(path=CONFIG):
    """The levels file; a section or value of the wrong shape is named by section, never by path."""
    with open(path, "rb") as file:
        config = tomllib.load(file)
    for section, shape in CONFIG_SHAPE.items():
        found = config.get(section)
        if not isinstance(found, dict):
            raise ValueError(f"the configuration has no section {section}")
        for name, kind in shape.items():
            ok = kind(found.get(name)) if kind is number else isinstance(found.get(name), kind)
            if not ok:
                raise ValueError(f"the configuration has a missing or wrong value in {section}")
    filesystems = config.get("filesystems")
    if not isinstance(filesystems, dict) or not filesystems:
        raise ValueError("the configuration has no filesystems")
    for label, settings in filesystems.items():
        if not LABEL.fullmatch(label):
            raise ValueError("a filesystem label must be a short lower-case word")
        if not isinstance(settings, dict) or not all(
                number(settings.get(name)) if kind is number else isinstance(settings.get(name), kind)
                for name, kind in FILESYSTEM_SHAPE.items()) \
                or not all(number(settings[name]) for name in ("critical_free_gb",) if name in settings):
            raise ValueError("the configuration has a missing or wrong value in a filesystem")
        if not all(number(settings[name]) and settings[name] >= 0 for name in ROOM_NAMES if name in settings):
            raise ValueError("the configuration has a missing or wrong value in a filesystem")
    if not all(isinstance(path, str) and path.startswith(("~/", "/")) and not WILDCARD.search(path)
               for path in config["cleanup"]["scratch_checkouts"]):
        raise ValueError("the configuration has a missing or wrong value in cleanup")
    return config


def scratch_name(path):
    """The name the agent tool gives the scratch folder of a session started in `path`: every character that is not
    a letter or a digit becomes `-` (AP-57; seen on this server for the project's checkout). A wrong rule matches
    nothing, so the scratch step then removes nothing."""
    return re.sub(r"[^A-Za-z0-9]", "-", path)


def clean_state(raw):
    """(state, dropped): the state a file holds, each part checked for its shape. A part of the wrong shape is
    dropped on its own, and the rest of the state stays; a file that is not a mapping at all gives an empty state."""
    state, dropped = {}, 0
    if not isinstance(raw, dict):
        return state, 1

    bad = object()

    def keep(name, clean, value):
        """`clean` gives the sound form of a value, or `bad`."""
        nonlocal dropped
        if name in raw:
            result = clean(value)
            if result is bad:
                dropped += 1
            else:
                state[name] = result

    def whole(ok):
        return lambda value: value if ok(value) else bad

    def mapping(inner, limit=50):
        """A mapping keeps its sound entries; one that is not a mapping is dropped whole."""
        def clean(value):
            nonlocal dropped
            if not isinstance(value, dict):
                return bad
            result = {k: v for k, v in value.items() if isinstance(k, str) and len(k) <= 64 and inner(k, v)}
            if len(result) > limit:
                return bad
            dropped += len(value) - len(result)
            return result
        return clean

    def pairs(limit):
        return lambda value: isinstance(value, list) and len(value) <= limit and all(
            isinstance(p, list) and len(p) == 2 and all(number(x) for x in p) for p in value)

    def alarm(key, value):
        if not (isinstance(value, dict) and value.get("kind") in KINDS and value.get("level") in ("warning", "critical")
                and moment(value.get("since")) and number(value.get("value")) and number(value.get("threshold"))
                and isinstance(value.get("action"), str)):
            return False
        for name, ok in (("fs", lambda v: isinstance(v, str) and len(v) <= 16), ("held", lambda v: isinstance(v, bool)),
                         ("human", lambda v: isinstance(v, bool)), ("pace", lambda v: isinstance(v, bool)),
                         ("seen_again", lambda v: isinstance(v, bool)), ("freed", number), ("restarted", moment)):
            if name in value and not ok(value[name]):
                del value[name]
        return True

    def push(item):
        return isinstance(item, dict) and isinstance(item.get("title"), str) and isinstance(item.get("body"), str) \
            and isinstance(item.get("tries"), int) and not isinstance(item["tries"], bool) and 0 <= item["tries"] < 100

    keep("alarms", mapping(alarm), raw.get("alarms"))
    keep("pace", mapping(lambda k, v: pairs(500)(v)), raw.get("pace"))
    keep("clean", mapping(lambda k, v: isinstance(v, dict) and moment(v.get("at")) and number(v.get("freed", 0))),
         raw.get("clean"))
    keep("pushes", whole(lambda v: isinstance(v, list) and len(v) <= 50 and all(push(i) for i in v)), raw.get("pushes"))
    keep("counters", mapping(lambda k, v: number(v), 200), raw.get("counters"))
    keep("lab_samples", whole(pairs(200)), raw.get("lab_samples"))
    keep("restarts", whole(lambda v: isinstance(v, list) and len(v) <= 20 and all(moment(t) for t in v)), raw.get("restarts"))
    keep("cleared", mapping(lambda k, v: moment(v)), raw.get("cleared"))
    keep("room", whole(lambda v: isinstance(v, dict) and len(v) <= 8 and all(isinstance(k, str) and number(x)
                                                                             for k, x in v.items())), raw.get("room"))
    for name in ("hold", "thinned", "costly", "last_run", "lab_lookup"):
        keep(name, whole(moment), raw.get(name))
    for name in ("mem_low", "page_failures"):
        keep(name, whole(lambda v: number(v) and v >= 0), raw.get(name))
    keep("lab_cgroup", whole(lambda v: v is None or (isinstance(v, str) and len(v) <= 200)), raw.get("lab_cgroup"))
    return state, dropped


class Probes:
    """Everything the monitor reads from the system or does to it. The tests replace this class."""

    def now(self):
        return time.time()

    def statvfs(self, path):
        info = os.statvfs(path)
        return {"total": info.f_blocks * info.f_frsize, "free": info.f_bavail * info.f_frsize,
                "dev": os.stat(path).st_dev}

    def dev(self, path):
        return os.stat(path).st_dev

    def meminfo(self):
        """(available, total) in kB."""
        values = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines() if ":" in line)
        return int(values["MemAvailable"].split()[0]), int(values["MemTotal"].split()[0])

    def load15(self):
        return float(Path("/proc/loadavg").read_text().split()[2])

    def unit_state(self, unit):
        return subprocess.run(["systemctl", "--user", "is-active", unit], capture_output=True, text=True,
                              timeout=20).stdout.strip()

    def page(self, url, timeout):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as answer:
                return answer.status == 200
        except Exception:
            return False

    def restart(self, unit):
        return subprocess.run(["systemctl", "--user", "--no-block", "restart", unit], capture_output=True,
                              timeout=30).returncode == 0

    def socket(self):
        """Where the user's own container daemon listens."""
        return Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}") / "docker.sock"

    def socket_owned(self):
        try:
            info = os.lstat(self.socket())
        except OSError:
            return False
        return stat.S_ISSOCK(info.st_mode) and info.st_uid == os.getuid()

    def docker(self, args, timeout=PROBE_SECONDS):
        """(exit code, output) of the container tool, always on the user's own daemon."""
        env = dict(os.environ, DOCKER_HOST=f"unix://{self.socket()}")
        done = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout, env=env)
        return done.returncode, done.stdout

    def daemon_cpu(self):
        """Processor seconds the user's container daemon has used so far, or 0."""
        try:
            pid = (self.socket().parent / "docker.pid").read_text().split()[0]
            fields = Path(f"/proc/{int(pid)}/stat").read_text().rsplit(")", 1)[1].split()
            return (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")
        except (OSError, ValueError, IndexError):
            return 0.0

    def read(self, path):
        return Path(path).read_text()

    def lab_cgroup(self, container):
        """The cgroup folder of the running lab container, or None."""
        code, out = self.docker(["inspect", "--format", "{{.State.Running}} {{.State.Pid}}", container], timeout=30)
        words = out.split()
        if code != 0 or len(words) != 2 or words[0] != "true":
            return None
        line = Path(f"/proc/{int(words[1])}/cgroup").read_text().splitlines()[0]
        return "/sys/fs/cgroup" + line.split("::", 1)[1]

    def agent_running(self, pidfile):
        try:
            pid = int(Path(pidfile).read_text().split()[0])
            return b"agent.py" in Path(f"/proc/{pid}/cmdline").read_bytes()
        except (OSError, ValueError, IndexError):
            return False

    def du(self, path):
        done = subprocess.run(["du", "-s", "-B1", "--one-file-system", str(path)], capture_output=True, text=True,
                              timeout=PROBE_SECONDS)
        words = done.stdout.split()
        return int(words[0]) if words and words[0].isdigit() else None

    def cpu(self):
        """Processor seconds of this run and of the commands it waited for."""
        return sum(usage.ru_utime + usage.ru_stime for usage in (resource.getrusage(resource.RUSAGE_SELF),
                                                                 resource.getrusage(resource.RUSAGE_CHILDREN)))


class Monitor:
    def __init__(self, config, folder, probes=None, topic_file=TOPIC, out=sys.stdout):
        self.config = config
        self.folder = Path(folder)
        self.probes = probes or Probes()
        self.topic_file = Path(topic_file)
        self.out = out
        self.daemon = None
        show = config["show"]
        self.checkout = Path(os.path.expanduser(show["checkout"])) if show["checkout"] else REPO

    # ----- small helpers

    def show_path(self, name):
        return self.checkout / self.config["show"][name]

    def expand(self, text):
        return os.path.expanduser(text.format(uid=os.getuid()))

    def log(self, name, line, now=None):
        """One line of fixed words to a log of the state folder; the log rotates with two old copies."""
        path = self.folder / name
        try:
            if path.exists() and path.stat().st_size > self.config["history"]["log_mb"] * 10 ** 6:
                for older, newer in ((2, 1), (1, None)):
                    source = path.with_name(f"{name}.{newer}") if newer else path
                    if source.exists():
                        source.replace(path.with_name(f"{name}.{older}"))
            with open(path, "a", encoding="utf-8") as file:
                file.write(f"{iso(now if now is not None else self.probes.now())} {line}\n")
        except OSError:
            pass

    def probe(self, name, function, *args):
        """The result of a probe, or None when it fails; the log names the probe, never its error."""
        try:
            return function(*args)
        except Exception:
            self.log("monitor.log", f"probe failed: {name}")
            return None

    def load_state(self, report=False):
        """The state, each part checked for its shape; a damaged file or part starts from empty, and `run` says so."""
        path = self.folder / "state.json"
        try:
            if path.stat().st_size > STATE_MAX_BYTES:
                raise ValueError("too large")
            raw = json.loads(path.read_text())
            state, dropped = clean_state(raw)
        except FileNotFoundError:
            state, dropped = {}, 0
        except (OSError, ValueError, RecursionError):
            state, dropped = {}, 1
        if dropped and report:
            self.log("monitor.log", "the state file was damaged or of the wrong shape; the damaged part starts from empty")
        for key, empty in (("alarms", {}), ("pace", {}), ("clean", {}), ("pushes", []), ("counters", {}),
                           ("lab_samples", []), ("restarts", []), ("cleared", {}), ("room", {})):
            state.setdefault(key, empty)
        return state

    def save_state(self, state):
        write_whole(self.folder / "state.json", json.dumps(state, indent=1))

    def count(self, state, name, by=1):
        state["counters"][name] = state["counters"].get(name, 0) + by

    def topic(self):
        """The ntfy topic, or None (push off). The file must be the user's own and writable by nobody else."""
        try:
            info = os.stat(self.topic_file)
            if info.st_uid != os.getuid() or info.st_mode & 0o022:
                return None
            topic = self.topic_file.read_text().strip()
        except (OSError, ValueError):
            return None
        return topic if TOPIC_FORM.fullmatch(topic) else None

    # ----- measuring

    def filesystems(self):
        """(label, settings, path) of each watched filesystem."""
        return [(label, settings, self.expand(settings["path"])) for label, settings in self.config["filesystems"].items()]

    def measure(self, state, now, costly):
        reading = {"t": round(now), "probes": []}
        seen, disks = set(), {}
        for label, settings, path in self.filesystems():
            info = self.probe("disk", self.probes.statvfs, path)
            if not info or info["dev"] in seen or not info["total"]:
                continue
            seen.add(info["dev"])
            disks[label] = {"used_pct": round(100 * (info["total"] - info["free"]) / info["total"], 2),
                            "free": info["free"], "total": info["total"]}
        reading["fs"] = disks
        reading["probes"].append("disk")
        memory = self.probe("memory", self.probes.meminfo)
        if memory:
            reading["mem_avail_pct"] = round(100 * memory[0] / memory[1], 2)
            reading["mem_used"] = (memory[1] - memory[0]) * 1024
            reading["probes"].append("memory")
        load = self.probe("load", self.probes.load15)
        if load is not None:
            reading["load15"] = load
            reading["probes"].append("load")
        unit = self.probe("show", self.probes.unit_state, self.config["show"]["unit"])
        if unit is not None:
            reading["show_on"] = unit in MEANT_ON
            reading["probes"].append("show")
        self.measure_lab(reading, state, now)
        if reading.get("show_on"):
            page = self.config["page"]
            reading["page_ok"] = bool(self.probe("page", self.probes.page, page["url"], page["timeout_seconds"]))
            reading["probes"].append("page")
        if costly:
            reading["parts"] = self.measure_parts()
            reading["probes"].append("parts")
        return reading

    def measure_lab(self, reading, state, now):
        """The game container's processor use from its cgroup file; the folder is looked up once, then read."""
        path, usage = state.get("lab_cgroup"), None
        for attempt in (1, 2):
            if path:
                text = self.probe("lab", self.probes.read, f"{path}/cpu.stat")
                if text:
                    match = re.search(r"^usage_usec (\d+)$", text, re.M)
                    usage = int(match[1]) if match else None
                    memory = self.probe("lab", self.probes.read, f"{path}/memory.current")
                    reading["lab_mem"] = int(memory) if memory and memory.strip().isdigit() else 0
                    break
                path = None
            if attempt == 2 or not reading.get("show_on") or now - state.get("lab_lookup", 0) < 5 * 60:
                break
            state["lab_lookup"] = now
            path = self.probe("lab", self.probes.lab_cgroup, self.config["show"]["container"])
        state["lab_cgroup"] = path
        if usage is None:
            state["lab_samples"] = []
            reading["lab_running"] = False
            return
        reading["lab_running"] = True
        reading["probes"].append("lab")
        samples = [s for s in state["lab_samples"] if now - s[0] <= (self.config["lab"]["window_minutes"] + 1) * 60]
        if samples and usage >= samples[-1][1] and now > samples[-1][0]:
            reading["lab_pct"] = round((usage - samples[-1][1]) / (now - samples[-1][0]) / 1e4, 2)
        samples.append([now, usage])
        state["lab_samples"] = samples
        pidfile = self.show_path("results") / "agent.pid"
        reading["agent_resting"] = not self.probes.agent_running(pidfile)

    def checkouts(self):
        """The project's checkouts: folders the configured patterns match, the user's own and not links."""
        found = []
        for pattern in self.config["parts"]["checkouts"]:
            for name in sorted(glob.glob(self.expand(pattern))):
                info = os.lstat(name)
                if stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid():
                    found.append(Path(name))
        return found

    def measure_parts(self):
        """The project's own disk use by part: the container tool's own count, and `du` on the project's folders."""
        parts = {}
        result = self.probe("parts", self.probes.docker, ["system", "df", "--format", "{{.Type}}\t{{.Size}}"])
        if result and result[0] == 0:
            for line in result[1].splitlines():
                kind, _, size = line.partition("\t")
                name = {"Images": "images", "Build Cache": "build_cache"}.get(kind)
                if name:
                    parts[name] = size_of(size)
        checkouts = self.probe("parts", self.checkouts) or []

        def total(paths):
            sizes = [self.probe("parts", self.probes.du, path) for path in paths]
            return sum(size or 0 for size in sizes)

        parts["checkouts"] = total(checkouts)
        parts["results"] = total([Path(p) for c in checkouts for p in sorted(glob.glob(f"{glob.escape(str(c))}/services/runner/results*"))
                                  if not os.path.islink(p)])
        parts["runs"] = total([c / "runs" for c in checkouts if (c / "runs").is_dir()])
        films = self.show_path("films")
        parts["films"] = total([films] if films.is_dir() and not films.is_symlink() else [])
        parts["scratch"] = total([root for root in self.scratch_roots(None)])
        return parts

    # ----- judging

    def judge(self, reading, state, now):
        """key -> finding for everything measured this run; a key that was not measured keeps its alarm as it is."""
        findings = {}
        for label, settings, _ in self.filesystems():
            disk = reading["fs"].get(label)
            if disk:
                findings[f"disk:{label}"] = self.judge_disk(label, settings, disk, state, now)
        if "mem_avail_pct" in reading:
            settings = self.config["memory"]
            low = reading["mem_avail_pct"] < settings["warning_available_percent"]
            state["mem_low"] = state.get("mem_low", 0) + 1 if low else 0
            share = reading.get("lab_mem", 0) / reading["mem_used"] if reading["mem_used"] else 0
            known = "lab_mem" in reading or not reading.get("lab_running")
            findings["memory"] = {"kind": "memory", "level": "warning" if state["mem_low"] >= settings["readings"] else None,
                                  "value": reading["mem_avail_pct"], "threshold": settings["warning_available_percent"],
                                  "human": known and share < 0.5}
        if "load15" in reading:
            limit = self.config["load"]["warning"]
            cores = reading.get("lab_pct", 0) / 100
            known = "lab_pct" in reading or not reading.get("lab_running")  # the game's share is known
            findings["load"] = {"kind": "load", "level": "warning" if reading["load15"] > limit else None,
                                "value": reading["load15"], "threshold": limit,
                                "human": known and (cores / reading["load15"] < 0.5 if reading["load15"] else True)}
        findings["lab"] = self.judge_lab(reading, state, now)
        if "show_on" in reading:
            findings["page"] = self.judge_page(reading, state, now)
        return {key: finding for key, finding in findings.items() if finding is not None}

    def critical_free(self, settings):
        """The absolute free level of a filesystem in bytes, or 0 where it has none (decision condition 1)."""
        return settings.get("critical_free_gb", 0) * GB

    def disk_level(self, settings, disk):
        if disk["used_pct"] >= settings["critical_percent"] or disk["free"] < self.critical_free(settings):
            return "critical"
        if disk["used_pct"] >= settings["warning_percent"]:
            return "warning"
        return None

    def judge_disk(self, label, settings, disk, state, now):
        points = [p for p in state["pace"].get(label, []) if now - p[0] <= settings["pace_hours"] * 3600]
        used = disk["total"] - disk["free"]
        if not points or now - points[-1][0] >= 600:
            points.append([now, used])
        state["pace"][label] = points
        level = self.disk_level(settings, disk)
        pace = False
        if level is None and len(points) > 1 and now - points[0][0] >= 3600 and used > points[0][1]:
            rate = (used - points[0][1]) / (now - points[0][0])
            limit = min(disk["total"] * settings["critical_percent"] / 100, disk["total"] - self.critical_free(settings))
            pace = (limit - used) / rate <= settings["pace_horizon_hours"] * 3600
            level = "warning" if pace else None
        threshold = settings["critical_percent"] if level == "critical" else settings["warning_percent"]
        return {"kind": "disk", "fs": label, "level": level, "value": disk["used_pct"], "threshold": threshold,
                "pace": pace, "holds": bool(settings.get("holds")), "human": False}

    def judge_lab(self, reading, state, now):
        settings = self.config["lab"]
        if not reading.get("lab_running"):
            return {"kind": "lab", "level": None, "value": 0, "threshold": settings["warning_percent_of_core"]}
        samples = state["lab_samples"]
        span = now - samples[0][0]
        if not reading.get("agent_resting") or span < (settings["window_minutes"] - 1) * 60:
            return None
        average = (samples[-1][1] - samples[0][1]) / span / 1e4
        level = "warning" if average > settings["warning_percent_of_core"] else None
        return {"kind": "lab", "level": level, "value": round(average, 1),
                "threshold": settings["warning_percent_of_core"]}

    def judge_page(self, reading, state, now):
        settings = self.config["page"]
        restarts = [t for t in state["restarts"] if now - t <= settings["second_failure_hours"] * 3600]
        state["restarts"] = restarts
        if not reading["show_on"] or reading.get("page_ok"):
            state["page_failures"] = 0
            return {"kind": "page", "level": None, "value": 0, "threshold": settings["failures"]}
        if restarts and now - restarts[-1] < settings["restart_grace_minutes"] * 60:
            return None  # the show is starting again
        if (self.show_path("results") / "updating").exists():
            return None  # the deploy is updating the show on purpose (AP-24): it checks and rolls back by itself
        state["page_failures"] = state.get("page_failures", 0) + 1
        if state["page_failures"] < settings["failures"]:
            return None
        finding = {"kind": "page", "level": "critical", "value": 0, "threshold": settings["failures"],
                   "human": bool(restarts)}
        if not restarts:
            restarted = self.probe("restart", self.probes.restart, self.config["show"]["unit"])
            state["restarts"].append(now)
            state["page_failures"] = 0
            finding["restarted"] = now
            self.log("alarms.log", "page: the show was restarted once" if restarted else "page: the restart failed", now)
        return finding

    # ----- acting on the disk

    def act_on_disks(self, findings, state, now):
        """Hold large writes and clean up at critical; a critical that stays after the clean-up goes to a person."""
        every = self.config["cleanup"]["every_minutes"] * 60
        for label, settings, path in self.filesystems():
            finding = findings.get(f"disk:{label}")
            if not finding:
                continue
            if finding["level"] != "critical":
                state["clean"].pop(label, None)
            else:
                done = state["clean"].get(label)
                if not done or now - done["at"] >= every:
                    try:
                        done = self.clean(label, settings, path, now, done)
                    except Exception:
                        self.log("monitor.log", "the clean-up could not run")
                        done = {"at": now, "freed": (done or {}).get("freed", 0)}
                    state["clean"][label] = done
                finding["freed"] = done.get("freed", 0)
                after = self.probe("disk", self.probes.statvfs, path)
                if after:
                    finding["value"] = round(100 * (after["total"] - after["free"]) / after["total"], 2)
                    level = self.disk_level(settings, {"used_pct": finding["value"], "free": after["free"]})
                    if level != "critical":  # the clean-up was enough
                        finding["level"] = level or ("warning" if finding.get("pace") else None)
                        continue
                finding["human"] = True  # not enough, or not ours: a person looks
        held = [findings.get(f"disk:{label}") for label, settings, _ in self.filesystems() if settings.get("holds")]
        if any(f and f["level"] == "critical" for f in held):
            state.setdefault("hold", now)
        elif "hold" in state and self.hold_may_end(findings, state):
            state.pop("hold", None)
        for label, settings, _ in self.filesystems():
            if f"disk:{label}" in findings:
                findings[f"disk:{label}"]["held"] = bool(settings.get("holds")) and "hold" in state
        self.write_hold(state)

    def hold_may_end(self, findings, state):
        """True when a hold may end this round (AP-57, docs/decisions/2026-12-17-disk-hold-ends-at-room-level.md and
        runs/AP-57/07-plan-decision.md, condition 1): every holding filesystem, the main one included, has a finding
        this round, none is critical, none carries a pace warning, and the main disk has room for a lab build again."""
        for label, settings, _ in self.filesystems():
            if not (settings.get("holds") or label == "main"):
                continue
            finding = findings.get(f"disk:{label}")
            if not finding:
                return False  # not read this round: the hold stays
            if finding["level"] == "critical":
                return False
            if finding.get("pace"):
                return False  # filling fast toward critical: the hold stays (07, ruling 1)
        return self.room_regained(state)

    def room_regained(self, state):
        """True when the main disk's free space is at or above the room a lab build needs plus its margin, by a reading
        of its own that is not critical either. The image size is the last one the room part kept, else 1 GB: no lab
        image is built during a hold, and the deploy measures the image again before it builds. Fails closed."""
        try:
            main = self.main_disk()
            if not main:
                return False
            settings, _, info = main
            disk = {"used_pct": 100 * (info["total"] - info["free"]) / info["total"], "free": info["free"]}
            if self.disk_level(settings, disk) == "critical":
                return False
            figures = self.room_figures(info, state["room"].get("image", IMAGE_UNKNOWN))
            return info["free"] >= figures["target"]
        except Exception:
            return False

    def write_hold(self, state):
        """The hold markers: in the state folder, and again on every run in the show's results folder, which
        `show forget` moves away (decision condition 6)."""
        markers = [self.folder / "hold", self.show_path("hold_marker")]
        for marker in markers:
            try:
                if "hold" in state:
                    if marker.parent != self.folder and not marker.parent.is_dir():
                        if not marker.parent.parent.is_dir():
                            continue
                        marker.parent.mkdir()
                    marker.write_text(f"held since {iso(state['hold'])}: the disk is nearly full; no image is built "
                                      "or pulled and no new film is recorded (infra/monitor/monitor.py)\n")
                else:
                    marker.unlink(missing_ok=True)
            except OSError:
                self.log("monitor.log", "the hold marker could not be written")

    # ----- room for a lab build (AP-57)

    def main_disk(self):
        """(settings, path, statvfs) of the main filesystem, the one the deploy builds on, or None."""
        settings = self.config["filesystems"].get("main")
        if not settings:
            return None
        path = self.expand(settings["path"])
        info = self.probe("disk", self.probes.statvfs, path)
        return (settings, path, info) if info and info["total"] else None

    def lab_image_size(self):
        """Bytes of the lab's image, or None. The image has the container's name (services/runner/show)."""
        try:
            code, out = self.probes.docker(["image", "inspect", "--format", "{{.Size}}", self.config["show"]["container"]],
                                           timeout=INSPECT_SECONDS)
            size = int(out.strip())
        except Exception:
            return None
        return size if code == 0 and 0 < size < 10 ** 13 else None

    def room_figures(self, info, size):
        """The need, and the target (need plus margin), for a free space and an image size."""
        figures = build_need(self.config, info["total"], size)
        return figures | {"target": figures["need"] + figures["margin"]}

    @contextlib.contextmanager
    def deploy_lock(self):
        """Yields True while this process holds the deploy's lock (taken without waiting, kept until the block ends),
        False when a deploy holds it or it cannot be taken. With no deploy folder there is no deploy to wait for."""
        folder = deploy_state_folder()
        if not folder.is_dir():
            yield True
            return
        try:
            fd = os.open(folder / "lock", os.O_RDWR | os.O_CREAT | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
        except OSError:
            yield False
            return
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            yield False
            return
        try:
            yield True
        finally:
            os.close(fd)

    def room_steps(self):
        return (self.prune_images,)  # nothing else is provably the project's own (see prune_images)

    def keep_room(self, findings, state, now):
        """The room for a lab build: free it before the deploy would hold (one clean-up at most every `every_minutes`,
        under the deploy's lock), and say so when it cannot be had. Returns the finding of the `room` alarm, or None
        when the disk could not be read or is critical (the alarm is then kept as it is)."""
        main = self.main_disk()
        if not main:
            return None
        settings, path, info = main
        if (findings.get("disk:main") or {}).get("level") == "critical":
            return None  # the disk alarm and its own clean-up speak; the room alarm stays as it was
        room, every = state["room"], self.config["cleanup"]["every_minutes"] * 60
        figures = self.room_figures(info, room.get("image", IMAGE_UNKNOWN))
        if info["free"] < figures["target"] and now - room.get("image_at", 0) >= every:
            size = self.lab_image_size()
            if size:
                room["image"], room["image_at"] = size, now
                figures = self.room_figures(info, size)
        freed = 0
        if info["free"] < figures["target"] and now - room.get("clean_at", 0) >= every:
            with self.deploy_lock() as free_to_clean:
                if free_to_clean:
                    room["clean_at"] = now
                    try:
                        report = self.clean("main", settings, path, now, None, target=figures["target"],
                                            steps=self.room_steps(), why="room")
                        freed = report["freed"]
                    except Exception:
                        self.log("monitor.log", "the room clean-up could not run")
                    room["freed"] = freed
                else:
                    self.count(state, "room_clean_skipped")
                    self.log("monitor.log", "the room clean-up waits: a deploy holds its lock", now)
            after = self.probe("disk", self.probes.statvfs, path)
            if after:
                info = after
        level = "critical" if info["free"] < figures["need"] else "warning" if info["free"] < figures["target"] else None
        return {"kind": "room", "fs": "main", "level": level, "value": round((info["free"] - figures["need"]) / 10 ** 6),
                "threshold": round(figures["margin"] / 10 ** 6), "human": level is not None,
                "freed": room.get("freed", 0)}

    def room_text(self, info, size):
        """The lines of `room` and `make-room`: decimal MB, no path."""
        figures = self.room_figures(info, size)
        mb = lambda value: round(value / 10 ** 6)  # noqa: E731
        return figures, [f"free {mb(info['free'])} MB of {mb(info['total'])} MB",
                         f"critical level {mb(figures['critical'])} MB (the stricter rule: {figures['rule']})",
                         f"lab image {mb(size)} MB, headroom {mb(figures['headroom'])} MB",
                         f"need {mb(figures['need'])} MB, with the margin {mb(figures['target'])} MB",
                         f"free above the need {mb(info['free'] - figures['need'])} MB, above need and margin "
                         f"{mb(info['free'] - figures['target'])} MB"]

    def room(self):
        """Prints the room for a lab build and changes nothing. Exit 0 when free space is above need and margin."""
        main = self.main_disk()
        if not main:
            print("the room could not be measured", file=self.out)
            return 2
        size = self.lab_image_size() or IMAGE_UNKNOWN
        figures, lines = self.room_text(main[2], size)
        print("\n".join(lines), file=self.out)
        enough = main[2]["free"] >= figures["target"]
        print("enough room" if enough else "short of the room: the clean-up has work", file=self.out)
        return 0 if enough else 1

    def make_room(self, locked=False):
        """One clean-up for the room a lab build needs, now. `locked`: the caller (the deploy) holds the deploy's lock
        and says so, so this does not take it. Writes no state file: only a round does. Exit 0 target reached, 1 not,
        4 a deploy holds the lock."""
        main = self.main_disk()
        if not main:
            print("the room could not be measured", file=self.out)
            return 2
        settings, path, info = main
        size = self.lab_image_size() or IMAGE_UNKNOWN
        figures = self.room_figures(info, size)
        with (contextlib.nullcontext(True) if locked else self.deploy_lock()) as free_to_clean:
            if not free_to_clean:
                print("a deploy holds its lock: no clean-up now", file=self.out)
                return 4
            report = self.clean("main", settings, path, self.probes.now(), None, target=figures["target"],
                                steps=self.room_steps(), why="room")
        after = self.probe("disk", self.probes.statvfs, path) or info
        removed = ", ".join(f"{kind} {entry['count']} ({round(entry['bytes'] / 10 ** 6)} MB)"
                            for kind, entry in report["kinds"].items()) or "nothing"
        print(f"removed: {removed}; {report['skipped']} step(s) skipped", file=self.out)
        _, lines = self.room_text(after, size)
        print("\n".join(lines), file=self.out)
        reached = after["free"] >= figures["target"]
        print("target reached" if reached else f"short by {round((figures['target'] - after['free']) / 10 ** 6)} MB",
              file=self.out)
        return 0 if reached else 1

    def clean(self, label, settings, path, now, before, target=None, steps=None, why=None):
        """Delete what the project owns, regenerable things first and oldest first within each kind, until the
        filesystem is the margin below critical (decision condition 4), or, for the room a lab build needs (AP-57), is
        at `target` after `steps`. Returns what was done, without paths."""
        info = self.probes.statvfs(path)
        if target is None:
            target = max(info["total"] * (100 - settings["critical_percent"]) / 100, self.critical_free(settings)) \
                + settings["cleanup_margin_gb"] * GB
        report = {"at": now, "fs": label, "kinds": {}, "skipped": 0}

        def enough():
            current = self.probe("disk", self.probes.statvfs, path)
            return bool(current) and current["free"] >= target

        for step in steps or (self.prune_images, self.clean_scratch):
            if enough():
                break
            try:
                step(info["dev"], report, enough, now)
            except Exception:
                report["skipped"] += 1
                self.log("monitor.log", f"clean-up step failed: {step.__name__}")
        report["freed"] = sum(kind["bytes"] for kind in report["kinds"].values()) + (before or {}).get("freed", 0)
        entry = {"fs": label, "kinds": report["kinds"], "skipped": report["skipped"]}
        self.log("cleanup.log", json.dumps(entry | ({"for": why} if why else {})), now)
        return report

    def tally(self, report, kind, count, size):
        entry = report["kinds"].setdefault(kind, {"count": 0, "bytes": 0})
        entry["count"] += count
        entry["bytes"] += max(size, 0)

    def own_daemon(self, dev):
        """True when the container daemon is the user's own rootless one and its data is on this filesystem."""
        if self.daemon is None:
            self.daemon = {"ok": False}
            if self.probes.socket_owned():
                code, out = self.probes.docker(["info", "--format", "{{json .SecurityOptions}}\t{{.DockerRootDir}}"])
                options, _, root = out.strip().partition("\t")
                if code == 0 and "rootless" in options and root:
                    self.daemon = {"ok": True, "dev": self.probes.dev(root)}
        return self.daemon["ok"] and self.daemon["dev"] == dev

    def prune(self, dev, report, kind, args, counted):
        if not self.own_daemon(dev):
            report["skipped"] += 1
            return
        start = self.free_on(dev)
        code, out = self.probes.docker(args, timeout=PRUNE_SECONDS)
        if code == 0:
            self.tally(report, kind, sum(1 for line in out.splitlines() if counted(line)), self.free_on(dev) - start)

    def free_on(self, dev):
        for _, _, path in self.filesystems():
            info = self.probe("disk", self.probes.statvfs, path)
            if info and info["dev"] == dev:
                return info["free"]
        return 0

    def prune_images(self, dev, report, enough, now):
        # Dangling images of this project only, found by the label every image of the project's builds carries (the
        # deploy's and `show start`'s `agent-percent.project=1`): the daemon may hold the other project's images too.
        # Never -a, never `system prune`, never volumes. The build cache cannot be told apart by project (it has no
        # labels), so it is not pruned at all (AP-57, the maintainer's direction of 2026-12-17).
        self.prune(dev, report, "images", ["image", "prune", "--force", "--filter", f"label={PROJECT_LABEL}"],
                   lambda line: line.startswith("deleted:"))

    def scratch_roots(self, report):
        """The scratch roots that are safe: real folders of the user that nobody else can write to."""
        roots = []
        for pattern in self.config["cleanup"]["scratch_roots"]:
            root = Path(self.expand(pattern))
            try:
                info = os.lstat(root)
            except OSError:
                continue
            if stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o022:
                roots.append(root)
            elif report is not None:
                report["skipped"] += 1
        return roots

    def scratch_names(self):
        """The first-level scratch folder names that are this project's: one per listed checkout that exists as a
        folder, by the agent tool's naming rule (AP-57, runs/AP-57/07-plan-decision.md, ruling 4). Never printed."""
        names = set()
        for listed in self.config["cleanup"]["scratch_checkouts"]:
            path = os.path.expanduser(listed)
            if os.path.isdir(path):
                names.add(scratch_name(path))
        return names

    def safe(self, path, root, dev):
        """True for a candidate that may be deleted: not a link, the user's own, on the critical filesystem, and
        inside the root once every link is resolved."""
        try:
            info = os.lstat(path)
        except OSError:
            return False
        inside = os.path.realpath(path).startswith(os.path.realpath(root) + os.sep)
        return not stat.S_ISLNK(info.st_mode) and info.st_uid == os.getuid() and info.st_dev == dev and inside

    def newest(self, path):
        """The newest change time of a file or folder and everything under it, without following links."""
        newest = os.lstat(path).st_mtime
        if os.path.isdir(path) and not os.path.islink(path):
            for folder, folders, files in os.walk(path, followlinks=False):
                for name in folders + files:
                    try:
                        newest = max(newest, os.lstat(os.path.join(folder, name)).st_mtime)
                    except OSError:
                        pass
        return newest

    def remove(self, path):
        """Delete without following links; returns the bytes it held."""
        size = 0
        if os.path.isdir(path) and not os.path.islink(path):
            for folder, _, files in os.walk(path, followlinks=False):
                size += sum(os.lstat(os.path.join(folder, name)).st_size for name in files)
            shutil.rmtree(path)  # on Linux it works on open folders and follows no link
        else:
            size = os.lstat(path).st_size
            os.unlink(path)
        return size

    def clean_scratch(self, dev, report, enough, now):
        depth = self.config["cleanup"]["scratch_depth"]
        cutoff = now - self.config["cleanup"]["scratch_age_hours"] * 3600
        names = self.scratch_names()
        for root in self.scratch_roots(report):
            if os.lstat(root).st_dev != dev:
                continue  # it would free nothing on the critical filesystem (decision condition 3)
            level = [str(root)]
            for step in range(depth):
                below = []
                for folder in level:
                    with os.scandir(folder) as entries:
                        for entry in entries:
                            if step == 0 and entry.name not in names:
                                report["skipped"] += 1  # not provably this project's: kept whole, counted, not named
                            elif not self.safe(entry.path, root, dev):
                                report["skipped"] += 1
                            elif step == depth - 1 or entry.is_dir(follow_symlinks=False):
                                below.append(entry.path)
                level = below
            old = sorted((self.newest(path), path) for path in level if self.safe(path, root, dev))
            for newest, path in old:
                if newest >= cutoff:
                    continue
                if enough():
                    return
                self.tally(report, "scratch", 1, self.remove(path))

    # ----- alarms

    def update_alarms(self, findings, state, now, push):
        for key, finding in findings.items():
            old = state["alarms"].get(key)
            level = finding["level"]
            if level is None:
                if old:
                    del state["alarms"][key]
                    state["cleared"][key] = now
                    self.log("alarms.log", json.dumps({"alarm": key, "event": "cleared", "value": finding["value"],
                                                       "level_was": old["level"], "since": iso(old["since"])}), now)
                    push(finding["kind"], "cleared", finding["value"], now)
                continue
            event = "opened" if not old else "raised" if RANK[level] > RANK[old["level"]] else \
                "lowered" if RANK[level] < RANK[old["level"]] else None
            alarm = dict(old or {"since": now})
            alarm.update({name: value for name, value in finding.items() if name != "restarted"})
            if finding.get("restarted"):
                alarm["restarted"] = finding["restarted"]
            alarm["action"] = self.action(alarm)
            state["alarms"][key] = alarm
            if event:
                self.log("alarms.log", json.dumps({"alarm": key, "event": event, "level": level, "value": alarm["value"],
                                                   "threshold": alarm["threshold"], "action": alarm["action"]}), now)
                if event != "lowered":
                    push(finding["kind"], level, alarm["value"], now if event == "raised" else alarm["since"])
            if alarm.get("human"):
                try:
                    self.outbox(key, alarm, state, now, reopened=event == "opened")
                except OSError:
                    self.log("monitor.log", "a request text could not be written", now)

    def action(self, alarm):
        """What the project does about an alarm, in fixed words and numbers."""
        kind, level, human = alarm["kind"], alarm["level"], alarm.get("human")
        parts = []
        if kind == "disk":
            if alarm.get("held"):
                parts.append("image builds, pulls and new films are held")
            if level == "critical" or alarm.get("freed"):
                parts.append(f"the clean-up freed {alarm.get('freed', 0) / GB:.1f} GB")
            if not parts:
                parts.append("watched; nothing is done yet")
        elif kind in ("memory", "load"):
            parts.append("mostly not the project's own use; the project does not act on it" if human
                         else "mostly the game's own use; watched")
        elif kind == "room":
            if alarm.get("freed"):
                parts.append(f"the clean-up freed {alarm.get('freed', 0) / GB:.1f} GB")
            parts.append("lab builds are held by the deploy until there is room" if level == "critical"
                         else "the project frees its own rebuildable data; the deploy holds a lab build below the need")
        elif kind == "lab":
            parts.append("the resting game should use less; watched")
        elif kind == "page" and not human:
            parts.append(f"the show was restarted once at {hhmm(alarm.get('restarted', alarm['since']))} UTC")
        if human:
            parts.append("a person is asked to look (a request in the outbox)")
        return "; ".join(parts)

    def describe(self, alarm, now):
        kind = alarm["kind"]
        what = {"disk": f"disk used, {alarm.get('fs')} filesystem: {alarm['value']:.0f} %",
                "memory": f"memory available: {alarm['value']:.0f} %",
                "load": f"load over 15 minutes: {alarm['value']:.1f}",
                "lab": f"game processor while the agent rests: {alarm['value']:.0f} % of one core",
                "room": f"free space against what a lab build needs: {alarm['value']:.0f} MB above the need",
                "page": "the page did not answer"}[kind]
        level = {"disk": f"level {alarm['threshold']} % used" + (", by the pace of the last hours" if alarm.get("pace") else ""),
                 "memory": f"level below {alarm['threshold']} %", "load": f"level above {alarm['threshold']}",
                 "lab": f"level {alarm['threshold']} %",
                 "room": f"level: the need plus {alarm['threshold']:.0f} MB", "page": f"level {alarm['threshold']} checks in a row"}[kind]
        return f"{KINDS[kind]} {alarm['level']} since {hhmm(alarm['since'], now)} UTC: {what} ({level}). {alarm['action']}."

    # ----- requests for a person

    def outbox(self, key, alarm, state, now, reopened):
        """One request text per condition, from the template; a reopening adds a "seen again" line instead."""
        name = key.replace(":", "-")
        waiting, filed = self.folder / "outbox" / f"{name}.md", self.folder / "filed" / f"{name}.md"
        existing = waiting if waiting.exists() else filed if filed.exists() else None
        if existing:
            if reopened and existing.stat().st_size < REQUEST_MAX_BYTES:
                with open(existing, "a", encoding="utf-8") as file:
                    file.write(f"- seen again: {utc(now).strftime('%Y-%m-%d %H:%M')} UTC\n")
                alarm["seen_again"] = existing == filed
            return
        waiting.parent.mkdir(exist_ok=True)
        write_whole(waiting, self.request_text(name, alarm, now))
        self.count(state, "requests")

    def request_text(self, name, alarm, now):
        kind = alarm["kind"]
        title = f"The server needs a person: {KINDS[kind]} {alarm['level']}"
        needed = {
            "disk": "Free room on the server's disk, or decide where the project moves: its own clean-up could not "
                    "bring the disk below the critical level. Look at what else fills it.",
            "memory": "Look at the server's memory: it is low, and the project's game uses less than half of what is "
                      "in use.",
            "load": "Look at the server's load: it is high, and the project's game causes less than half of it.",
            "lab": "Look at the game's processor use while the agent rests.",
            "room": "Make room on the server's disk for a lab build, or decide where lab builds run: the project has "
                    "removed all of its own rebuildable data and the disk is still short of the room a build needs. A "
                    "lab change waits in the deploy until there is room, and every later merge with it.",
            "page": "Look at the show: the page stopped answering again within an hour of an automatic restart.",
        }[kind]
        why = (f"The resource monitor (AP-40) raised this at {utc(alarm['since']).strftime('%Y-%m-%d %H:%M')} UTC. "
               f"{self.describe(alarm, now)} " + (
                   "The monitor removes only the project's own rebuildable data." if kind == "room" else
                   "The monitor does not act on what is not the project's own, and it restarts the show only once an "
                   "hour."))
        values = {"title": title, "status": "open", "kind": "server", "raised_by": "the monitor, AP-40", "blocks": "",
                  "created": utc(now).strftime("%Y-%m-%d"), "answered": ""}
        sections = {"What is needed": needed, "Why": why,
                    "Cost": "A person's time. No money unless the answer is to rent more room (AP-4).",
                    "Cheapest alternative": "The monitor keeps the hold and the alarm, and the show stays as it is "
                                            "until the condition clears by itself." if kind != "room" else
                                            "The deploy holds every change of the lab until there is room; the monitor "
                                            "keeps freeing the project's own caches."}
        template = TEMPLATE.read_text()
        head, body = template.split("\n---\n", 1)
        lines = []
        for line in head.splitlines():
            field = line.split(":", 1)[0]
            lines.append(f"{field}: {values[field]}".rstrip() if field in values else line)
        for heading, text in sections.items():  # the text takes the place of the template's hint, where it has one
            body, found = re.subn(rf"(## {re.escape(heading)}\n\n)(?:\([^\n]*\)\n)?",
                                  lambda match: match[1] + text + "\n\n", body, count=1)
            if not found:
                raise ValueError("the request template changed")
        body = re.sub(r"\n{3,}", "\n\n", body)
        return "\n".join(lines) + "\n---\n" + body.rstrip("\n") + "\n\n## Seen again\n\n"

    def file_requests(self, checkout):
        """Write the outbox texts into CHECKOUT/admin/requests/, one file per condition while its request is open
        (decision condition 5). Prints one line per text; the admin session commits the files."""
        sys.path.insert(0, str(REPO / "tools"))
        import check_private  # noqa: E402
        target = Path(checkout) / "admin" / "requests"
        if not target.is_dir():
            print("no admin/requests folder in that checkout", file=self.out)
            return 1
        state, now = self.load_state(), self.probes.now()
        filed = self.folder / "filed"
        filed.mkdir(exist_ok=True)
        open_alarms = {key.replace(":", "-") for key in state["alarms"]}
        for old in sorted(filed.glob("*.md")):  # once its request is answered and the alarm is closed, a new
            if not self.open_request(target, old.stem) and old.stem not in open_alarms:  # occurrence is filed again
                old.unlink()
        for leftover in (self.folder / "outbox").glob("*.md.tmp"):  # a text whose writer was killed (AP-48)
            try:
                if time.time() - leftover.stat().st_mtime > LEFTOVER_SECONDS:
                    leftover.unlink()
            except OSError:
                pass
        scan, written = check_private.Scan(), 0
        for text in sorted(p for p in (self.folder / "outbox").glob("*.md") if p.is_file()):
            key = text.stem
            if self.open_request(target, key):
                text.replace(filed / text.name)
                print(f"{key}: a request is already open", file=self.out)
                continue
            content = text.read_text(errors="replace")
            if scan.found(content):
                print(f"{key}: refused, the text holds something private; it stays in the outbox", file=self.out)
                continue
            name = f"{utc(now).strftime('%Y-%m-%d')}-server-{key}.md"
            if (target / name).exists():
                print(f"{key}: a file of that name exists; it stays in the outbox", file=self.out)
                continue
            write_whole(target / name, content)
            text.replace(filed / text.name)
            written += 1
            print(f"written: admin/requests/{name}", file=self.out)
        print(f"{written} request(s) written; commit them on a branch", file=self.out)
        return 0

    def open_request(self, target, key):
        return any(re.search(r"^status: open\b", path.read_text(errors="replace"), re.M)
                   for path in target.glob(f"*-server-{key}.md") if path.is_file())

    # ----- pushes

    def send(self, topic, title, body):
        parts = urllib.parse.urlsplit(self.config["push"]["base"])
        kind = http.client.HTTPSConnection if parts.scheme == "https" else http.client.HTTPConnection
        connection = kind(parts.hostname, parts.port, timeout=10)
        try:
            data = body.encode()
            connection.putrequest("POST", parts.path.rstrip("/") + "/" + topic, skip_accept_encoding=True)
            for header, value in (("Title", title), ("User-Agent", AGENT), ("Content-Type", "text/plain; charset=utf-8"),
                                  ("Content-Length", str(len(data)))):
                connection.putheader(header, value)
            connection.endheaders(data)
            return 200 <= connection.getresponse().status < 300
        finally:
            connection.close()

    def push_all(self, state):
        """Send the queued messages; a failed one is tried again at the next runs, three tries in all."""
        topic = self.topic()
        if not topic:
            if state["pushes"]:
                self.count(state, "push_off", len(state["pushes"]))
            state["pushes"] = []
            return
        waiting = []
        for item in state["pushes"]:
            try:
                sent = self.send(topic, item["title"], item["body"])
            except Exception:
                sent = False
            if sent:
                self.count(state, "push_sent")
                continue
            item["tries"] += 1
            self.count(state, "push_failed")
            self.log("monitor.log", f"push failed, try {item['tries']}")
            if item["tries"] < self.config["push"]["tries"]:
                waiting.append(item)
            else:
                self.count(state, "push_dropped")
        state["pushes"] = waiting

    # ----- history

    def history(self, reading, state, now):
        try:
            with open(self.folder / "readings.jsonl", "a", encoding="utf-8") as file:
                file.write(json.dumps(reading, separators=(",", ":")) + "\n")
            size = (self.folder / "readings.jsonl").stat().st_size
            limit = self.config["history"]["cap_mb"] * 10 ** 6
            if now - state.get("thinned", 0) >= 3600 or size > min(4 * 10 ** 6, limit // 4):
                self.thin(now)
                state["thinned"] = now
        except Exception:  # the history is never worth a stopped round
            self.log("monitor.log", "the history could not be written or thinned", now)

    def thin(self, now):
        """Minute readings older than the limit become hourly averages, then the folder is kept under its cap.
        A line that is not a reading with a time is dropped."""
        path = self.folder / "readings.jsonl"
        keep, hours, dropped = [], {}, 0
        limit = now - self.config["history"]["minute_hours"] * 3600
        room = self.config["history"]["cap_mb"] * 10 ** 6
        with open(path, "rb") as file:
            size = file.seek(0, 2)
            if size > 2 * room:  # abnormal: keep the newest part only, never read all of it
                file.seek(size - room // 2)
                file.readline()
            else:
                file.seek(0)
            lines = [raw.decode("utf-8", "replace") for raw in file]
        for line in lines:
            try:
                reading = json.loads(line)
                if not isinstance(reading, dict) or not moment(reading.get("t")):
                    raise ValueError("not a reading")
            except (ValueError, RecursionError):
                dropped += 1
                continue
            if reading["t"] >= limit:
                keep.append(line if line.endswith("\n") else line + "\n")
            else:
                try:
                    mean([reading])  # a reading too deep or odd to average is dropped on its own
                except (RecursionError, ValueError, TypeError):
                    dropped += 1
                    continue
                hours.setdefault(int(reading["t"] // 3600) * 3600, []).append(reading)
        for hour, readings in sorted(hours.items()):
            try:
                average = {"hour": iso(hour), "t": hour, "n": len(readings), **mean(readings)}
                average.pop("probes", None)
                with open(self.folder / f"hourly-{utc(hour).strftime('%Y-%m')}.jsonl", "a", encoding="utf-8") as file:
                    file.write(json.dumps(average, separators=(",", ":")) + "\n")
            except (OSError, ValueError, TypeError, RecursionError, OverflowError):
                dropped += len(readings)
        if dropped:
            self.log("monitor.log", f"history: {dropped} unreadable line(s) dropped", now)
        temporary = path.with_suffix(".tmp")
        temporary.write_text("".join(keep))
        temporary.replace(path)
        self.cap()

    def used(self):
        total = 0
        for p in self.folder.rglob("*"):
            try:
                total += p.stat().st_size if p.is_file() else 0
            except OSError:
                pass
        return total

    def cap(self):
        """The folder stays under its cap: leftovers, hourly files and old log copies first, then the oldest minute
        readings, and only at the very end the current logs."""
        limit = self.config["history"]["cap_mb"] * 10 ** 6
        victims = sorted(self.folder.glob("*.tmp")) + sorted(self.folder.glob("hourly-*.jsonl")) \
            + sorted(self.folder.glob("*.log.2")) + sorted(self.folder.glob("*.log.1"))
        total = self.used()
        while total > limit and victims:
            victim = victims.pop(0)
            try:
                total -= victim.stat().st_size
                victim.unlink()
            except OSError:
                pass
        if total > limit:
            self.trim_readings(total - limit + limit // 10)
        if self.used() > limit:
            for log in sorted(self.folder.glob("*.log")):
                log.unlink(missing_ok=True)

    def trim_readings(self, excess):
        """Drop the oldest minute readings (the first lines) until `excess` bytes are gone."""
        path = self.folder / "readings.jsonl"
        gone, kept = 0, []
        with open(path, "rb") as file:
            for line in file:
                if gone < excess:
                    gone += len(line)
                else:
                    kept.append(line)
        temporary = path.with_suffix(".tmp")
        temporary.write_bytes(b"".join(kept))
        temporary.replace(path)

    # ----- the commands

    def run(self):
        """One round, alone: a second round started while one runs says so and leaves."""
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        with open(self.folder / "lock", "a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                print("skipped: another round is still running", file=self.out)
                return None
            return self.round()

    def round(self):
        now = self.probes.now()
        daemon = self.probes.daemon_cpu()
        state = self.load_state(report=True)
        costly = now - state.get("costly", 0) >= self.config["parts"]["interval_minutes"] * 60 - 30
        if costly:
            state["costly"] = now
        reading = self.measure(state, now, costly)
        findings = self.judge(reading, state, now)
        self.act_on_disks(findings, state, now)
        try:
            room = self.keep_room(findings, state, now)
        except Exception:
            room = None
            self.log("monitor.log", "the room for a lab build could not be judged")
        if room:
            findings["room"] = room

        def push(kind, level, number, at):
            if self.topic():
                title, body = message(kind, level, number, at)
                state["pushes"].append({"title": title, "body": body, "tries": 0})
            else:
                self.count(state, "push_off")

        self.update_alarms(findings, state, now, push)
        self.push_all(state)
        public = {"at": iso(now), "lines": [public_line(alarm) for alarm in state["alarms"].values()]}
        write_whole(self.folder / "alarms-public.json", json.dumps(public, indent=1))
        reading["cost"] = {"cpu_s": round(self.probes.cpu(), 4),
                           "daemon_s": round(max(self.probes.daemon_cpu() - daemon, 0), 4)}
        self.history(reading, state, now)
        state["last_run"] = now
        self.save_state(state)
        return reading

    def brief(self):
        """Plain words for the start of a session: requests waiting, open alarms, a stale monitor; else nothing."""
        path = self.folder / "state.json"
        if not path.is_file():
            return ""
        now = self.probes.now()
        state = self.load_state()
        lines = []
        waiting = sorted(p for p in (self.folder / "outbox").glob("*.md") if p.is_file())
        if waiting:
            lines.append(f"- {len(waiting)} request text(s) for a person wait in the outbox: run "
                         "`python3 infra/monitor/monitor.py file-requests <checkout>` and commit them on a branch")
        for alarm in state["alarms"].values():
            seen = " Seen again; its request is already filed." if alarm.get("seen_again") else ""
            lines.append(f"- {self.describe(alarm, now)}{seen}")
        if "hold" in state:
            lines.append("- image builds, pulls and new films are held until the disk has room for a lab build again "
                         "(need plus margin), never while it is critical or filling fast")
        age = now - state.get("last_run", path.stat().st_mtime)
        if age > 300:
            lines.append(f"- the monitor has not run for {int(age // 60)} minutes")
        if not lines:
            return ""
        head = f"Server monitor: {len(state['alarms'])} open alarm(s), push {'on' if self.topic() else 'off'}."
        return "\n".join([head, *lines]) + "\n"

    def allows_build(self):
        markers = [self.folder / "hold", self.show_path("hold_marker")]
        if any(marker.exists() for marker in markers):
            print("No image is built or pulled now: the disk is nearly full and the monitor holds large writes. "
                  "The show starts from the image it has.", file=self.out)
            return 1
        return 0


def mean(readings):
    """The average of every number in a list of nested readings."""
    sums = {}
    for reading in readings:
        for key, value in reading.items():
            if isinstance(value, dict):
                sums.setdefault(key, []).append(value)
            elif isinstance(value, (int, float)) and not isinstance(value, bool):
                sums.setdefault(key, []).append(value)
    result = {}
    for key, values in sums.items():
        if all(isinstance(v, dict) for v in values):
            result[key] = mean(values)
        elif all(isinstance(v, (int, float)) for v in values):
            result[key] = round(sum(values) / len(values), 3)
    return result


def state_folder():
    base = os.environ.get("AGENT_PERCENT_MONITOR_STATE")
    if base:
        return Path(base)
    return Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / "agent-percent-monitor"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("run", "measure", "brief", "allows-build", "room"):
        commands.add_parser(name)
    commands.add_parser("make-room").add_argument("--locked", action="store_true")
    commands.add_parser("file-requests").add_argument("checkout")
    args = parser.parse_args(argv)
    if args.command == "brief":
        try:  # never in a session's way (decision condition 7)
            print(Monitor(load_config(), state_folder()).brief(), end="")
        except Exception:
            pass
        return 0
    try:
        monitor = Monitor(load_config(), state_folder())
        if args.command == "run":
            monitor.run()
        elif args.command == "measure":
            reading = monitor.measure(monitor.load_state() | {"lab_cgroup": None}, monitor.probes.now(), costly=True)
            reading["cost"] = {"cpu_s": round(monitor.probes.cpu(), 4)}
            print(json.dumps(reading, indent=1))
        elif args.command == "allows-build":
            return monitor.allows_build()
        elif args.command == "room":
            return monitor.room()
        elif args.command == "make-room":
            return monitor.make_room(locked=args.locked)
        else:
            return monitor.file_requests(args.checkout)
    except Exception as error:  # a trace could show a path or a probe's text
        print(f"the monitor failed ({type(error).__name__})", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
