#!/usr/bin/env python3
"""The worker pool (AP-64): runs jobs on the maintainer's worker PCs as their guide, infra/worker/README.md, says, and on
the server when no worker answers. Its notes, choices and checks: infra/worker/POOL.md.

    python3 infra/worker/pool.py workers
    python3 infra/worker/pool.py submit <folder> --cpus N --memory 8G --disk 20G --runtime 2h [--heavy] [--cache NAME]
    python3 infra/worker/pool.py tick [--heavy-slot held]
    python3 infra/worker/pool.py run <folder> --cpus N --memory 8G --disk 20G --runtime 2h [--heavy] [--heavy-slot held]
    python3 infra/worker/pool.py status [<job id>]
    python3 infra/worker/pool.py cancel <job id>

Workers are read from the registry folder, one `<name>.json` each (`AGENT_PERCENT_WORKERS` points it elsewhere); the
pool's own state is `~/.local/state/agent-percent/pool/` (`AGENT_PERCENT_POOL_STATE`). Every line printed or stored
names a worker by its registry file name only. Standard library only; it starts `ssh`, `rsync`, `sh` (a job on the
server) and `git check-ignore`, and nothing else.

Exit: 0 done, 1 the job failed (`run`), 2 refused or a usage error, 70 an internal error, 75 pool busy or waiting for
the heavy slot; `run` ends with the job's own EXIT when it has one.
"""
import argparse
import fcntl
import hashlib
import json
import os
import re
import secrets
import selectors
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

# The choices the guide leaves to the project (POOL.md, "Choices"; a test compares the two).
ANSWER_SECONDS = 10           # the whole ap-worker-info call: the guide's "~10 s"
CONNECT_SECONDS = 10          # ssh ConnectTimeout: the guide's command
ROUND_MARGIN_SECONDS = 2      # one round of asking ends within ANSWER_SECONDS plus this (measured overhead: 0.04 s)
RSYNC_IDLE_SECONDS = 120      # rsync --timeout: bounds idle time only, not a transfer that trickles
CALL_SECONDS = 30             # every other remote command
TICK_SECONDS = 30             # a round of `run`
FETCH_EVERY_SECONDS = 600     # the last state of a running job is fetched this often
LOST_SECONDS = 600            # a worker with jobs is lost after this long without an answer ...
LOST_ROUNDS = 3               # ... and this many rounds in a row without one
RUNTIME_GRACE_SECONDS = 300   # a unit still active this long after its RuntimeMaxSec counts as killed
RUNTIME_MOST_SECONDS = 86400  # the most RuntimeMaxSec a job may declare
DISK_MARGIN_BYTES = 10 << 30  # free disk minus the job's need must stay above this
CACHE_SHARE_PERCENT = 20      # cache/ plus podman's images: at most this share of the worker's disk
ATTEMPTS = 3                  # a job killed this many times fails
REGISTRY_MOST = 32            # registry files read
READ_MOST = 64 * 1024         # a registry file, ap-worker-info's output, a remote command's output
RECORD_MOST = 16 << 20        # pool.json
EVENTS_MOST = 1 << 20         # events.jsonl is started anew above this
SUMS_MOST = 8 << 20           # the checksum list of one job
TAIL_BYTES = 4096             # the part of log.txt searched for "No space left on device"

OVERRIDE = "AGENT_PERCENT_POOL_TIMEOUTS"
TIMEOUTS = {"answer": ANSWER_SECONDS, "connect": CONNECT_SECONDS, "call": CALL_SECONDS, "rsync": RSYNC_IDLE_SECONDS,
            "tick": TICK_SECONDS, "fetch": FETCH_EVERY_SECONDS, "lost": LOST_SECONDS, "grace": RUNTIME_GRACE_SECONDS}
WHOLE = ("connect", "rsync")  # handed to ssh and rsync, which take whole seconds of at least 1

ROOT = Path(__file__).resolve().parents[2]
ID = re.compile(r"ap-\d{14}-[0-9a-f]{6}")
FILE_NAME = re.compile(r"([a-z][a-z0-9-]{0,31})\.json")
RESERVED = ("server",)
HOST = re.compile(r"[A-Za-z0-9:][A-Za-z0-9.:-]{0,252}")
USER = re.compile(r"[a-z_][a-z0-9_-]{0,31}")
KEY = re.compile(r"[^\s-]\S{0,4095}")
SIZE = re.compile(r"([0-9]{1,15})([KMGT]?)")
RUNTIME = re.compile(r"([0-9]{1,6})([smhd]?)")
CACHE_NAME = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")
ENTRY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
STATES = ("waiting", "running", "server", "counted", "failed", "cancelled", "fetch-failed")
ENDS = ("counted", "failed", "cancelled")
ENV_NAMES = (".env",)
CREDENTIAL_NAMES = (".netrc", ".git-credentials", ".pgpass")
KEY_NAMES = ("id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", "id_ecdsa_sk", "id_ed25519_sk")
NO_DISK = b"No space left on device"
WRAPPER = "./run.sh > log.txt 2>&1; echo $? > EXIT"
JOB_PATH = "/usr/local/bin:/usr/bin:/bin"


class Refused(Exception):
    """The pool will not do it; the message says why and holds nothing of a worker but its name."""


class Busy(Exception):
    """Another pool command holds the lock."""


# ---- reading files: a file that cannot be read counts as missing, never a crash or a wait

def read_regular(path, most):
    """The bytes of a regular file of at most `most` bytes; None for anything else (missing, a link, a folder, a pipe,
    larger, unreadable). Never waits: opened without following a link and without blocking."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError:
        return None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return None
        data = b""
        while len(data) <= most:
            piece = os.read(fd, most + 1 - len(data))
            if not piece:
                break
            data += piece
        return None if len(data) > most else data
    except OSError:
        return None
    finally:
        os.close(fd)


def read_tail(path, size):
    """The last `size` bytes of a regular file; None for anything else."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError:
        return None
    try:
        length = os.fstat(fd)
        if not stat.S_ISREG(length.st_mode):
            return None
        os.lseek(fd, max(0, length.st_size - size), os.SEEK_SET)
        return os.read(fd, size)
    except OSError:
        return None
    finally:
        os.close(fd)


def text_of(data):
    if data is None:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def json_of(text):
    if text is None:
        return None
    try:
        return json.loads(text)
    except (ValueError, RecursionError):
        return None


def remove_any(path):
    """Removes a file, a link, a pipe or a folder; nothing when it is not there."""
    try:
        if stat.S_ISDIR(os.lstat(path).st_mode):
            shutil.rmtree(path)
        else:
            os.unlink(path)
    except FileNotFoundError:
        pass


def write_atomic(path, text):
    tmp = path.with_name(path.name + ".tmp")
    remove_any(tmp)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(fd, "w") as out:
        out.write(text)
        out.flush()
        os.fsync(out.fileno())
    os.replace(tmp, path)


# ---- sizes and times

def size_of(text):
    """Bytes of an IEC size as systemd and install-worker.sh write it (`16G`); None when malformed."""
    match = SIZE.fullmatch(text) if isinstance(text, str) else None
    if not match:
        return None
    return int(match[1]) << {"": 0, "K": 10, "M": 20, "G": 30, "T": 40}[match[2]]


def seconds_of(text):
    match = RUNTIME.fullmatch(text) if isinstance(text, str) else None
    if not match:
        return None
    return int(match[1]) * {"": 1, "s": 1, "m": 60, "h": 3600, "d": 86400}[match[2]]


def shown(size):
    return f"{size / (1 << 30):.1f} GiB"


def count(value):
    """An integer of at least 0 that is not a boolean, else None."""
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


def timeouts(say):
    """The timeouts: the constants, or lower values from AGENT_PERCENT_POOL_TIMEOUTS (`name=seconds,...`). An override
    only lowers: a value above its constant, a name not known or another form is refused with one line, and then no
    override is taken at all."""
    taken = dict(TIMEOUTS)
    text = os.environ.get(OVERRIDE, "")
    if not text:
        return taken
    lowered = {}
    for part in text.split(","):
        match = re.fullmatch(r"([a-z]+)=([0-9]{1,6}(?:\.[0-9]{1,3})?)", part.strip())
        if not match or match[1] not in TIMEOUTS:
            say(f"{OVERRIDE}: not of the form name=seconds with a known name; no override taken")
            return taken
        value = float(match[2])
        if match[1] in WHOLE and (value != int(value) or value < 1):
            say(f"{OVERRIDE}: {match[1]} takes whole seconds of at least 1; no override taken")
            return taken
        if value > TIMEOUTS[match[1]]:
            say(f"{OVERRIDE}: {match[1]} is above its constant and an override only lowers; no override taken")
            return taken
        lowered[match[1]] = int(value) if match[1] in WHOLE else value
    taken.update(lowered)
    return taken


# ---- the private-data patterns of tools/check_private.py: missing means deny

def private_patterns(root=ROOT):
    path = root / "tools" / "check_private.py"
    text = text_of(read_regular(path, 1 << 20))
    if text is None:
        raise Refused("tools/check_private.py cannot be read, so nothing is shipped or printed (missing means deny)")
    space = {"__name__": "check_private_for_the_pool", "__file__": str(path)}
    try:
        exec(compile(text, str(path), "exec"), space)  # noqa: S102 - the repository's own guard, as an import would
    except Exception:  # noqa: BLE001 - any failure of the guard's own file means deny
        raise Refused("tools/check_private.py cannot be loaded, so nothing is shipped or printed (missing means deny)")
    names = ("IP4", "IP6", "HOME")
    if not all(isinstance(space.get(name), re.Pattern) for name in names) or not (
            isinstance(space.get("CREDENTIALS"), list) and space["CREDENTIALS"]
            and all(isinstance(p, re.Pattern) for p in space["CREDENTIALS"])):
        raise Refused("tools/check_private.py is not of the shape the pool reads, so nothing is shipped or printed")
    return SimpleNamespace(**{name: space[name] for name in (*names, "CREDENTIALS")})


class Redact:
    """The one function every line passes before it is printed or stored: each registry host, `user@host` and key path
    becomes the worker's name, and every other address or home folder becomes a placeholder."""

    def __init__(self, patterns):
        self.patterns = patterns
        self.pairs = []

    def add(self, text, name):
        if isinstance(text, str) and len(text) >= 3:
            self.pairs.append((text, name))
            self.pairs.sort(key=lambda pair: -len(pair[0]))

    def __call__(self, line):
        line = str(line)
        for text, name in self.pairs:
            line = line.replace(text, name)
        line = self.patterns.IP6.sub("<address>", line)
        line = self.patterns.IP4.sub("<address>", line)
        line = self.patterns.HOME.sub("<home>", line)
        return re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "?", line)


# ---- the registry

def registry(folder, say):
    """The workers of the registry folder, one `<name>.json` file each with `host`, `user` and `key`. A file that is not
    of that form is skipped with one line that names the file and none of its content."""
    try:
        entries = sorted(os.listdir(folder))
    except OSError:
        return []
    workers = []
    for number, entry in enumerate(entry for entry in entries if entry.endswith(".json")):
        if number >= REGISTRY_MOST:
            say(f"registry: {entry} skipped: the pool reads {REGISTRY_MOST} files at most")
            continue
        named = FILE_NAME.fullmatch(entry)
        if not named or named[1] in RESERVED:
            say(f"registry: {entry} skipped: a registry file is named <lowercase name>.json, and not server.json")
            continue
        data = read_regular(folder / entry, READ_MOST)
        if data is None:
            say(f"registry: {entry} skipped: not a regular file of at most 64 KiB")
            continue
        text = text_of(data)
        if text is None:
            say(f"registry: {entry} skipped: not UTF-8")
            continue
        value = json_of(text)
        if not isinstance(value, dict):
            say(f"registry: {entry} skipped: not one JSON object")
            continue
        problem = registry_problem(value)
        if problem:
            say(f"registry: {entry} skipped: {problem}")
            continue
        key = value["key"]
        expanded = str(Path.home() / key[2:]) if key.startswith("~/") else key
        workers.append(SimpleNamespace(name=named[1], host=value["host"], user=value["user"], key=key,
                                       key_path=expanded))
    return workers


def registry_problem(value):
    if "host" not in value:
        return "host missing"
    if "user" not in value:
        return "user missing"
    if "key" not in value:
        return "key missing"
    if not isinstance(value["host"], str):
        return "host is not text"
    if not HOST.fullmatch(value["host"]):
        return "host is not an address or a host name"
    if not isinstance(value["user"], str) or not USER.fullmatch(value["user"]):
        return "user is not a user name"
    if not isinstance(value["key"], str) or not KEY.fullmatch(value["key"]):
        return "key is not a path without spaces"
    return None


# ---- talking to a worker: always the registry's user and key, BatchMode, a connect timeout, no forwarding

def ssh_options(worker, t):
    return ["ssh", "-i", worker.key_path, "-o", "BatchMode=yes", "-o", f"ConnectTimeout={t['connect']}",
            "-o", "ClearAllForwardings=yes"]


def ssh_argv(worker, t, command):
    return [*ssh_options(worker, t), "-T", f"{worker.user}@{worker.host}", command]


def remote_spec(worker, path):
    host = f"[{worker.host}]" if ":" in worker.host else worker.host
    return f"{worker.user}@{host}:{path}"


def stop_group(proc):
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def run_bounded(argv, seconds, most=READ_MOST):
    """Runs argv with stdin closed in a process group of its own and reads its output up to `most` bytes, for at most
    `seconds` (None: no bound). (code or None, out, err, why), why "" or "time" or "long"; at the bound the whole group
    is killed, so a child that holds the pipe cannot keep the call open."""
    proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            start_new_session=True)
    deadline = None if seconds is None else time.monotonic() + seconds
    buffers = {proc.stdout.fileno(): bytearray(), proc.stderr.fileno(): bytearray()}
    why = ""
    with selectors.DefaultSelector() as selector:
        for pipe in (proc.stdout, proc.stderr):
            selector.register(pipe, selectors.EVENT_READ)
        while selector.get_map() and not why:
            left = None if deadline is None else deadline - time.monotonic()
            if left is not None and left <= 0:
                why = "time"
                break
            for key, _ in selector.select(left):
                piece = os.read(key.fd, 65536)
                if not piece:
                    selector.unregister(key.fileobj)
                    continue
                buffers[key.fd] += piece
                if len(buffers[key.fd]) > most:
                    why = "long"
                    break
    code = None
    if not why:
        try:
            code = proc.wait(None if deadline is None else max(0.0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            why = "time"
    if why:
        stop_group(proc)
        try:
            proc.wait(2)
        except subprocess.TimeoutExpired:
            pass
    out, err = bytes(buffers[proc.stdout.fileno()]), bytes(buffers[proc.stderr.fileno()])
    proc.stdout.close()
    proc.stderr.close()
    return code, out, err, why


def first_line(err):
    for line in err.decode("utf-8", "replace").splitlines():
        if line.strip():
            return line.strip()[:200]
    return ""


def worker_info(out):
    """ap-worker-info's whole output as one JSON object of the guide's shape, or None."""
    value = json_of(text_of(out))
    if not isinstance(value, dict):
        return None
    worker, state = value.get("worker"), value.get("state")
    if not isinstance(worker, dict) or not isinstance(state, dict) or not isinstance(worker.get("limits"), dict):
        return None
    cpus = count(worker["limits"].get("cpus"))
    memory_max = size_of(worker["limits"].get("memory_max"))
    disk = state.get("disk_bytes")
    if not cpus or memory_max is None or not isinstance(disk, dict):
        return None
    if not isinstance(state.get("enabled"), bool) or not isinstance(state.get("maintainer_at_desk"), bool):
        return None
    size, free, available = count(disk.get("size")), count(disk.get("free")), count(state.get("mem_available_bytes"))
    if size is None or free is None or available is None:
        return None
    return SimpleNamespace(cpus=cpus, memory_max=memory_max, enabled=state["enabled"],
                           at_desk=state["maintainer_at_desk"], size=size, free=free, mem_available=available,
                           own=[worker.get("name"), worker.get("workdir"), worker.get("cachedir")])


# ---- the pool

class Pool:
    def __init__(self, out=print):
        self.out = out
        self.patterns = private_patterns()
        self.redact = Redact(self.patterns)
        self.t = timeouts(self.say)
        home = Path.home()
        self.folder = Path(os.environ.get("AGENT_PERCENT_WORKERS") or home / ".config" / "agent-percent" / "workers")
        self.state = Path(os.environ.get("AGENT_PERCENT_POOL_STATE")
                          or home / ".local" / "state" / "agent-percent" / "pool")
        self.workers = registry(self.folder, self.say)
        for worker in self.workers:
            self.redact.add(f"{worker.user}@{worker.host}", worker.name)
            self.redact.add(f"[{worker.host}]", worker.name)
            self.redact.add(worker.host, worker.name)
            self.redact.add(worker.key_path, f"{worker.name}'s key")
            self.redact.add(worker.key, f"{worker.name}'s key")
        self.record = None
        self.lock_fd = None

    def say(self, line):
        self.out(self.redact(line))

    # -- state folder, lock, record, events

    def open_state(self):
        probe = self.state
        while not probe.exists() and probe != probe.parent:
            probe = probe.parent
        try:
            done = subprocess.run(["git", "-C", str(probe if probe.is_dir() else probe.parent), "check-ignore", "-q",
                                   "--", str(self.state)], stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            raise Refused("git check-ignore could not be run, so the state folder is not known to be out of Git's reach")
        if done.returncode == 1:
            raise Refused("the state folder is inside a Git work tree that does not ignore it: results would stand "
                          "where `git add` reaches; point AGENT_PERCENT_POOL_STATE elsewhere")
        self.state.mkdir(parents=True, exist_ok=True, mode=0o700)
        for part in ("jobs", "results", "orphans"):
            (self.state / part).mkdir(exist_ok=True, mode=0o700)

    def lock(self):
        path = self.state / "lock"
        try:
            fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, 0o600)
        except OSError:
            fd = None
        if fd is not None and not stat.S_ISREG(os.fstat(fd).st_mode):
            os.close(fd)
            fd = None
        if fd is None:  # not a regular file: made anew
            remove_any(path)
            fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(fd)
            raise Busy()
        self.lock_fd = fd

    def unlock(self):
        if self.lock_fd is not None:
            os.close(self.lock_fd)
            self.lock_fd = None

    def load(self):
        for name in ("pool.json", "pool.json.prev"):
            value = json_of(text_of(read_regular(self.state / name, RECORD_MOST)))
            if record_sound(value):
                self.record = value
                return
        self.record = {"version": 1, "jobs": {}, "workers": {}}

    def save(self):
        text = self.redact(json.dumps(self.record, indent=1, sort_keys=True))
        current = self.state / "pool.json"
        try:
            regular = stat.S_ISREG(os.lstat(current).st_mode)
        except FileNotFoundError:
            regular = None
        if regular:
            os.replace(current, self.state / "pool.json.prev")
        elif regular is False:
            remove_any(current)
        write_atomic(current, text)

    def event(self, kind, job=None, worker=None, **more):
        path = self.state / "events.jsonl"
        try:
            if os.lstat(path).st_size > EVENTS_MOST:
                os.replace(path, self.state / "events.jsonl.1")
        except OSError:
            pass
        line = self.redact(json.dumps({"time": round(time.time(), 3), "event": kind, "job": job, "worker": worker,
                                       **more}))
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                         0o600)
        except OSError:
            return
        try:
            if stat.S_ISREG(os.fstat(fd).st_mode):
                os.write(fd, (line + "\n").encode())
        finally:
            os.close(fd)

    def events(self):
        text = text_of(read_regular(self.state / "events.jsonl", EVENTS_MOST))
        found = []
        for line in (text or "").splitlines():
            value = json_of(line)
            if isinstance(value, dict) and isinstance(value.get("event"), str):
                found.append(value)
        return found

    @property
    def jobs(self):
        return self.record["jobs"]

    def end(self, job, state, verdict):
        job["state"], job["verdict"] = state, verdict
        for part in ("inputs", "last", "server"):
            remove_any(self.state / "jobs" / job["id"] / part)
        remove_any(self.state / "jobs" / job["id"] / "server.json")
        self.event("end", job["id"], job.get("worker"), state=state, verdict=verdict)

    # -- asking

    def ask(self, worker):
        code, out, err, why = run_bounded(ssh_argv(worker, self.t, "ap-worker-info"), self.t["answer"])
        if why == "time":
            return SimpleNamespace(reason="no answer", detail="", info=None)
        if why == "long":
            return SimpleNamespace(reason="not one JSON object", detail="", info=None)
        if code != 0:
            line = first_line(err)
            if code == 255 and ("Permission denied" in line or "Host key verification" in err.decode("utf-8", "replace")
                                or "host key" in line):
                return SimpleNamespace(reason="refused", detail=line, info=None)
            return SimpleNamespace(reason="no answer", detail="", info=None)
        info = worker_info(out)
        if info is None:
            return SimpleNamespace(reason="not one JSON object", detail="", info=None)
        for own in info.own:
            self.redact.add(own, worker.name)
        return SimpleNamespace(reason="", detail="", info=info)

    def ask_all(self):
        answers = {}
        threads = [threading.Thread(target=lambda w=w: answers.__setitem__(w.name, self.ask(w))) for w in self.workers]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        return answers

    def reserved(self, name):
        mine = [job for job in self.jobs.values() if job["state"] == "running" and job["worker"] == name]
        return sum(job["cpus"] for job in mine), sum(job["memory"] for job in mine), sum(job["disk"] for job in mine)

    def verdict(self, answer, name):
        if answer.reason:
            return answer.reason
        info = answer.info
        cpus, memory, _ = self.reserved(name)
        if not info.enabled:
            return "enabled false"
        if info.free <= DISK_MARGIN_BYTES:
            return "too little free disk"
        if cpus >= info.cpus:
            return "too few free cores"
        if memory >= info.memory_max:
            return "too little memory"
        return "usable"

    def listing(self, answers):
        for worker in self.workers:
            answer = answers[worker.name]
            verdict = self.verdict(answer, worker.name)
            if answer.info is None:
                detail = f": {answer.detail}" if answer.detail else ""
                self.say(f"{worker.name}: {verdict}{detail}; at the desk: unknown")
                continue
            info = answer.info
            cpus, memory, _ = self.reserved(worker.name)
            self.say(f"{worker.name}: {verdict}; free cores {max(0, info.cpus - cpus)} of {info.cpus}, memory "
                     f"{shown(max(0, info.memory_max - memory))} of {shown(info.memory_max)}, disk {shown(info.free)} "
                     f"free of {shown(info.size)}; at the desk: {'yes' if info.at_desk else 'no'}")

    # -- remote commands

    def remote(self, worker, command, seconds=None, most=READ_MOST):
        return run_bounded(ssh_argv(worker, self.t, command), seconds or self.t["call"], most)

    def rsync(self, worker, source, target, pull):
        argv = ["rsync", "-a", "--delete", f"--timeout={self.t['rsync']}", "-e",
                " ".join(shlex.quote(word) for word in ssh_options(worker, self.t))]
        if pull:
            argv += ["--no-links", "--no-specials", "--no-devices", remote_spec(worker, source), f"{target}/"]
            Path(target).mkdir(parents=True, exist_ok=True)
        else:
            argv += ["--exclude=/EXIT", "--rsync-path=mkdir -p jobs && rsync", f"{source}/",
                     remote_spec(worker, target)]
        code, _, err, why = run_bounded(argv, None)
        if code != 0:
            self.say(f"{worker.name}: rsync failed (code {code}): {first_line(err)}")
            return False
        return True

    # -- one round

    def tick(self, heavy_held):
        answers = self.ask_all()
        now = time.time()
        self.mark(answers, now)
        for worker in self.workers:
            if self.contact(worker.name, answers):
                self.poll(worker, answers[worker.name].info, now)
        for job in [job for job in self.jobs.values() if job["state"] == "server"]:
            self.check_server(job, now)
        self.place(answers, heavy_held)

    def contact(self, name, answers):
        """A worker that may be sent more than ap-worker-info: it answered, is enabled and carries no mark."""
        answer = answers.get(name)
        entry = self.record["workers"].get(name, {})
        return bool(answer and answer.info and answer.info.enabled and not entry.get("mark"))

    def mark(self, answers, now):
        names = {worker.name for worker in self.workers} | set(self.record["workers"])
        names |= {job["worker"] for job in self.jobs.values() if job["state"] == "running"}
        for name in sorted(names):
            entry = self.record["workers"].setdefault(name, {"last_seen": now, "silent": 0, "mark": ""})
            answer = answers.get(name)
            mine = [job for job in self.jobs.values() if job["state"] == "running" and job["worker"] == name]
            if answer and answer.info and answer.info.enabled:
                if entry["mark"]:
                    self.event("back", worker=name, mark=entry["mark"])
                entry.update(last_seen=now, silent=0, mark="")
            elif answer and answer.info:
                if entry["mark"] != "disabled":
                    self.say(f"{name}: enabled false: it is sent nothing but ap-worker-info, its jobs go again")
                    self.event("disabled", worker=name)
                entry.update(last_seen=now, silent=0, mark="disabled")
                self.requeue(mine, "its worker reports enabled false")
            else:
                entry["last_seen"] = min(entry["last_seen"], now)  # a clock that stepped back
                entry["silent"] += 1
                if mine and now - entry["last_seen"] >= self.t["lost"] and entry["silent"] >= LOST_ROUNDS:
                    self.say(f"{name}: lost (no answer for {round(now - entry['last_seen'])} s and {entry['silent']} "
                             "rounds): its jobs go again from their last state")
                    self.event("lost", worker=name)
                    entry["mark"] = "lost"
                    self.requeue(mine, "its worker is lost")

    def requeue(self, jobs, why):
        for job in jobs:
            job.update(state="waiting", worker=None)
            self.say(f"{job['id']}: back to waiting: {why}")
            self.event("requeued", job["id"], why=why)

    # -- jobs on a worker

    def poll(self, worker, info, now):
        mine = [job for job in self.jobs.values() if job["state"] == "running" and job["worker"] == worker.name]
        lines = ["cd || exit 9"]
        if mine:
            ids = " ".join(job["id"] for job in mine)
            lines.append(
                f'for j in {ids}; do a=$(systemctl --user is-active "$j" 2>/dev/null); e=0; h=-; '
                'if [ -e "jobs/$j/EXIT" ] || [ -h "jobs/$j/EXIT" ]; then e=1; fi; '
                'if [ -f "jobs/$j/EXIT" ] && [ ! -h "jobs/$j/EXIT" ]; then '
                'h=$(head -c 16 "jobs/$j/EXIT" | od -An -tx1 | tr -d " \\n"); fi; '
                'echo "job $j ${a:-unknown} $e ${h:--}"; done')
        lines.append('if [ -d jobs ]; then ls -1A jobs | head -n 1000 | sed "s/^/dir /"; fi')
        code, out, err, why = self.remote(worker, "; ".join(lines))
        if code != 0:
            self.say(f"{worker.name}: poll failed ({why or f'code {code}'}): {first_line(err)}; tried again next round")
            return
        states, folders = {}, []
        for line in out.decode("utf-8", "replace").splitlines():
            words = line.split(" ")
            if len(words) == 5 and words[0] == "job" and ID.fullmatch(words[1]):
                states[words[1]] = (words[2], words[3] == "1", exit_of(words[4]))
            elif line.startswith("dir "):
                folders.append(line[4:])
        for job in mine:
            if job["id"] not in states:
                continue
            active, present, value = states[job["id"]]
            if present and (active != "active" or value is not None):
                self.collect(worker, job)
            elif active == "active":
                if now - job["started"] > job["runtime"] + self.t["grace"]:
                    self.say(f"{job['id']}: still active past its RuntimeMaxSec: counted killed")
                    self.killed(worker, job, "past its runtime")
                elif now - job["last_fetch"] >= self.t["fetch"]:
                    if self.rsync(worker, f"jobs/{job['id']}/", self.state / "jobs" / job["id"] / "last", pull=True):
                        remove_any(self.state / "jobs" / job["id"] / "last" / "EXIT")
                        job.update(last_fetch=now, has_last=True)
            else:
                self.killed(worker, job, "its unit ended without EXIT")
        self.sweep(worker, [name for name in folders if name not in {job["id"] for job in mine}])
        self.tend_cache(worker, info)

    def killed(self, worker, job, why):
        """A unit gone without EXIT (out of memory, timeout, switched off): run again from the last state, or fail."""
        if worker is not None:
            if self.rsync(worker, f"jobs/{job['id']}/", self.state / "jobs" / job["id"] / "last", pull=True):
                remove_any(self.state / "jobs" / job["id"] / "last" / "EXIT")
                job["has_last"] = True
            self.remote(worker, f"systemctl --user stop {job['id']}; rm -rf jobs/{job['id']}")
        if job["attempts"] >= ATTEMPTS:
            self.say(f"{job['id']}: failed: killed {job['attempts']} times")
            self.end(job, "failed", f"killed {job['attempts']} times")
            return
        job.update(state="waiting", worker=None)
        self.say(f"{job['id']}: killed ({why}): runs again")
        self.event("killed", job["id"], why=why)

    def collect(self, worker, job):
        """Pulls a finished job's results and counts them only when every file matches the worker's checksum."""
        folder = self.state / "results" / job["id"]
        code, out, _, _ = self.remote(
            worker, f"cd jobs/{job['id']} && find . -type f -print0 | xargs -0 -r sha256sum", most=SUMS_MOST)
        listed = sums_of(out) if code == 0 else None
        if listed is None:
            self.say(f"{job['id']}: no checksum list from {worker.name}; tried again next round")
            return
        for attempt in (1, 2):
            if not self.rsync(worker, f"jobs/{job['id']}/", folder, pull=True):
                return
            if same_sums(listed, sums_here(folder)):
                break
            self.say(f"{job['id']}: a checksum differs after pull {attempt}")
        else:
            job["state"] = "fetch-failed"
            self.say(f"{job['id']}: fetch failed from {worker.name}: not counted; its folder stays on the worker")
            self.event("fetch-failed", job["id"], worker.name)
            return
        value = exit_of_file(folder / "EXIT")
        if value is None:
            remove_any(folder)
            return self.killed(worker, job, "EXIT is not a number")
        tail = read_tail(folder / "log.txt", TAIL_BYTES)
        if value == 0:
            state, verdict = "counted", "counted"
        elif tail is not None and NO_DISK in tail:
            state, verdict = "failed", f"failed: no disk on {worker.name}"
        else:
            state, verdict = "failed", f"failed: exit {value}"
        job["exit"] = value
        write_atomic(folder / "pool-result.json", json.dumps(
            {"id": job["id"], "worker": worker.name, "exit": value, "attempts": job["attempts"], "verdict": verdict}))
        self.remote(worker, f"rm -rf jobs/{job['id']}")
        self.end(job, state, verdict)
        self.say(f"{job['id']}: {verdict} (exit {value}) on {worker.name}; results in the pool's results/{job['id']}/")
        if state == "failed" and tail:
            self.say(f"{job['id']}: the last line of its log: {last_line(tail)}")

    def sweep(self, worker, folders):
        """Folders under jobs/ that the record does not give to this worker: fetched into orphans/, stopped, removed."""
        assigned = {job["id"] for job in self.jobs.values()
                    if job["worker"] == worker.name and job["state"] in ("running", "fetch-failed")}
        for name in folders:
            if name in assigned:
                continue
            if not ENTRY.fullmatch(name):
                self.say(f"{worker.name}: an entry under jobs/ with a name the pool does not use is left alone")
                continue
            if self.rsync(worker, f"jobs/{name}/", self.state / "orphans" / worker.name / name, pull=True):
                self.remote(worker, f"systemctl --user stop {shlex.quote(name)} 2>/dev/null; "
                                    f"rm -rf jobs/{shlex.quote(name)}")
                self.say(f"{worker.name}: jobs/{name} is not the pool's now: kept in orphans/ and removed there")
                self.event("orphan", name, worker.name)

    def tend_cache(self, worker, info):
        """cache/ plus podman's images stay under the budget: podman's pruning first, then entries least recently
        used first (the time of their .ap-used; none counts oldest), then every unused image."""
        budget = info.size * CACHE_SHARE_PERCENT // 100
        listed = self.cache_listing(worker)
        if listed is None:
            return
        entries, images = listed
        total = sum(size for size, _, _ in entries if size is not None) + images
        unknown = any(size is None for size, _, _ in entries)
        if total <= budget and not unknown:
            return
        self.remote(worker, "podman image prune -f")
        self.event("cache-prune", worker=worker.name)
        listed = self.cache_listing(worker)
        if listed is None or unknown:
            return
        entries, images = listed
        total = sum(size for size, _, _ in entries) + images
        gone = []
        for size, _, name in sorted((e for e in entries if ENTRY.fullmatch(e[2])), key=lambda e: e[1]):
            if total <= budget:
                break
            gone.append(name)
            total -= size
        if gone:
            self.remote(worker, "cd cache && rm -rf -- " + " ".join(shlex.quote(name) for name in gone))
            self.say(f"{worker.name}: cache over its budget: {len(gone)} entries removed, least recently used first")
            self.event("cache-removed", worker=worker.name, entries=len(gone))
        if total > budget:
            self.remote(worker, "podman image prune -a -f")

    def cache_listing(self, worker):
        command = ('cd || exit 9; if [ -d cache ]; then cd cache; for e in * .[!.]*; do [ -e "$e" ] || continue; '
                   's=$(du -sb -- "$e" 2>/dev/null | cut -f1); t=$(stat -c %Y -- "$e/.ap-used" 2>/dev/null || echo 0); '
                   'printf "entry %s %s %s\\n" "${s:-x}" "$t" "$e"; done; cd; fi; printf "images "; '
                   'podman system df --format json 2>/dev/null | tr -d "\\n"; echo')
        code, out, _, _ = self.remote(worker, command)
        if code != 0:
            return None
        entries, images = [], 0
        for line in out.decode("utf-8", "replace").splitlines():
            words = line.split(" ", 3)
            if words[0] == "entry" and len(words) == 4:
                entries.append((int(words[1]) if words[1].isdigit() else None,
                                int(words[2]) if words[2].isdigit() else 0, words[3]))
            elif line.startswith("images "):
                value = json_of(line[7:])
                for row in value if isinstance(value, list) else []:
                    if isinstance(row, dict) and row.get("Type") == "Images" and count(row.get("RawSize")) is not None:
                        images = row["RawSize"]
        return entries, images

    # -- placing

    def place(self, answers, heavy_held):
        usable = {w.name: (w, answers[w.name].info) for w in self.workers
                  if self.contact(w.name, answers) and self.verdict(answers[w.name], w.name) != "enabled false"}
        reserved = {name: list(self.reserved(name)) for name in usable}
        for job in sorted((job for job in self.jobs.values() if job["state"] == "waiting"),
                          key=lambda job: job["submitted"]):
            if job["heavy"] and not heavy_held:
                self.say(f"{job['id']}: waiting for the heavy slot")
                continue
            if job["heavy"] and any(other["heavy"] and other["state"] in ("running", "server")
                                    for other in self.jobs.values()):
                self.say(f"{job['id']}: waiting for the heavy slot: another heavy job runs")
                continue
            fitting = []
            for name, (worker, info) in usable.items():
                cores = info.cpus  # limits.cpus, never nproc
                cpus, memory, disk = reserved[name]
                if (cpus + job["cpus"] <= cores and memory + job["memory"] <= info.memory_max
                        and info.free - disk - job["disk"] > DISK_MARGIN_BYTES):
                    fitting.append((-(cores - cpus), -(info.free - disk), name))
            if fitting:
                name = sorted(fitting)[0][2]
                worker, info = usable[name]
                if self.start_on_worker(worker, info, job):
                    for index, amount in enumerate((job["cpus"], job["memory"], job["disk"])):
                        reserved[name][index] += amount
                continue
            if not usable:
                self.say(f"no worker answers: {job['id']} runs on the server")
                self.start_on_server(job)
            elif not any(job["cpus"] <= info.cpus and job["memory"] <= info.memory_max
                         and job["disk"] + DISK_MARGIN_BYTES < info.size for _, info in usable.values()):
                self.say(f"no worker can take {job['id']} by its limits: it runs on the server")
                self.start_on_server(job)

    def start_on_worker(self, worker, info, job):
        source = self.state / "jobs" / job["id"] / ("last" if job.get("has_last") else "inputs")
        if not self.rsync(worker, source, f"jobs/{job['id']}/", pull=False):
            self.say(f"{job['id']}: the push to {worker.name} failed; it waits")
            return False
        self.remote(worker, start_command(job, info))
        now = time.time()
        job.update(state="running", worker=worker.name, started=now, last_fetch=now, attempts=job["attempts"] + 1)
        self.say(f"{job['id']}: started on {worker.name}" + (" from its last state" if job.get("has_last") else ""))
        self.event("started", job["id"], worker.name, attempt=job["attempts"])
        return True

    # -- the server, when no worker answers

    def start_on_server(self, job):
        base = self.state / "jobs" / job["id"]
        work = base / "server"
        remove_any(work)
        shutil.copytree(base / ("last" if job.get("has_last") else "inputs"), work, symlinks=True)
        proc = subprocess.Popen(["sh", "-c", WRAPPER], cwd=work, start_new_session=True, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                env={"HOME": str(work), "PATH": JOB_PATH, "LANG": "C.UTF-8"})
        write_atomic(base / "server.json", json.dumps({"pid": proc.pid, "start": start_of(proc.pid)}))
        now = time.time()
        job.update(state="server", worker=None, started=now, last_fetch=now, attempts=job["attempts"] + 1)
        self.event("started", job["id"], "server", attempt=job["attempts"])

    def check_server(self, job, now):
        base = self.state / "jobs" / job["id"]
        held = json_of(text_of(read_regular(base / "server.json", 4096)))
        pid = held.get("pid") if isinstance(held, dict) else None
        alive = False
        if count(pid) and pid > 1 and count(held.get("start")) is not None:
            reap(pid)
            alive = start_of(pid) == held["start"]
        value = exit_of_file(base / "server" / "EXIT")
        if value is not None or (not alive and (base / "server" / "EXIT").exists()):
            if value is None:
                return self.server_killed(job, "EXIT is not a number")
            folder = self.state / "results" / job["id"]
            remove_any(folder)
            os.replace(base / "server", folder)
            log = folder / "log.txt"
            tail = read_tail(log, TAIL_BYTES)
            if value == 0:
                state, verdict = "counted", "counted"
            elif tail is not None and NO_DISK in tail:
                state, verdict = "failed", "failed: no disk on the server"
            else:
                state, verdict = "failed", f"failed: exit {value}"
            job["exit"] = value
            write_atomic(folder / "pool-result.json", json.dumps(
                {"id": job["id"], "worker": "server", "exit": value, "attempts": job["attempts"], "verdict": verdict}))
            self.end(job, state, verdict)
            self.say(f"{job['id']}: {verdict} (exit {value}) on the server; results in the pool's results/{job['id']}/")
        elif not alive:
            self.server_killed(job, "its process is gone without EXIT")
        elif now - job["started"] > job["runtime"]:
            try:
                os.killpg(pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            self.server_killed(job, "past its runtime")

    def server_killed(self, job, why):
        base = self.state / "jobs" / job["id"]
        if (base / "server").is_dir():
            remove_any(base / "last")
            os.replace(base / "server", base / "last")
            remove_any(base / "last" / "EXIT")
            job["has_last"] = True
        remove_any(base / "server.json")
        self.killed(None, job, why)

    # -- commands

    def submit(self, folder, cpus, memory, disk, runtime, heavy, cache):
        folder = Path(folder)
        if not (folder / "run.sh").is_file() or (folder / "run.sh").is_symlink():
            raise Refused("a job is a folder with a run.sh")
        problem = secret_problem(folder, self.patterns)
        if problem:
            raise Refused(f"the job is not shipped: {problem}")
        job_id = time.strftime("ap-%Y%m%d%H%M%S-", time.gmtime()) + secrets.token_hex(3)
        base = self.state / "jobs" / job_id
        base.mkdir(parents=True, mode=0o700)
        shutil.copytree(folder, base / "inputs", symlinks=True)
        self.jobs[job_id] = {
            "id": job_id, "state": "waiting", "cpus": cpus, "memory": size_of(memory), "memory_text": memory,
            "disk": size_of(disk), "runtime": seconds_of(runtime), "heavy": heavy, "cache": list(cache),
            "worker": None, "attempts": 0, "submitted": time.time(), "started": 0, "last_fetch": 0,
            "has_last": False, "verdict": "", "exit": None}
        self.event("submitted", job_id)
        return job_id

    def cancel(self, job_id):
        job = self.jobs.get(job_id)
        if job is None:
            raise Refused(f"no job {job_id} in the record")
        if job["state"] in ENDS:
            self.say(f"{job_id}: already {job['state']}")
            return
        if job["state"] == "running":
            answers = self.ask_all()
            worker = next((w for w in self.workers if w.name == job["worker"]), None)
            if worker and self.contact(worker.name, answers):
                code, _, _, _ = self.remote(worker, f"systemctl --user stop {job_id}; rm -rf jobs/{job_id}")
                if code == 0:
                    self.say(f"{job_id}: stopped and removed on {worker.name}")
                else:
                    self.say(f"{job_id}: {worker.name} did not confirm; its folder goes at its next answer")
            else:
                self.say(f"{job_id}: {job['worker']} does not answer; its folder goes at its next answer")
        elif job["state"] == "server":
            held = json_of(text_of(read_regular(self.state / "jobs" / job_id / "server.json", 4096)))
            if isinstance(held, dict) and count(held.get("pid")) and start_of(held["pid"]) == held.get("start"):
                try:
                    os.killpg(held["pid"], signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
        self.end(job, "cancelled", "cancelled")
        self.say(f"{job_id}: cancelled")

    def status(self, job_id):
        jobs = [self.jobs[job_id]] if job_id else sorted(self.jobs.values(), key=lambda job: job["submitted"])
        for job in jobs:
            where = f" on {job['worker']}" if job["worker"] else (" on the server" if job["state"] == "server" else "")
            self.say(f"{job['id']}: {job['state']}{where}, attempts {job['attempts']}"
                     + (f", {job['verdict']}" if job["verdict"] else "") + (", heavy" if job["heavy"] else ""))
        if job_id:
            history = [event for event in self.events() if event.get("job") == job_id]
            if not history:
                self.say("no history shown")
            for event in history[-20:]:
                self.say(f"  {event.get('event')} {event.get('worker') or ''}".rstrip())
        if not jobs:
            self.say("no jobs")


def record_sound(value):
    """pool.json of the shape the pool writes; anything else is not used."""
    if not isinstance(value, dict) or value.get("version") != 1:
        return False
    jobs, workers = value.get("jobs"), value.get("workers")
    if not isinstance(jobs, dict) or not isinstance(workers, dict):
        return False
    for key, job in jobs.items():
        if not isinstance(job, dict) or job.get("id") != key or not ID.fullmatch(key):
            return False
        if job.get("state") not in STATES or not isinstance(job.get("heavy"), bool):
            return False
        if any(count(job.get(field)) is None for field in ("cpus", "memory", "disk", "runtime", "attempts")):
            return False
        if not all(isinstance(job.get(field), (int, float)) for field in ("submitted", "started", "last_fetch")):
            return False
        if not (job.get("worker") is None or isinstance(job.get("worker"), str)):
            return False
        if not isinstance(job.get("cache"), list) or not all(isinstance(c, str) and CACHE_NAME.fullmatch(c)
                                                             for c in job["cache"]):
            return False
        if not isinstance(job.get("memory_text"), str) or not SIZE.fullmatch(job["memory_text"]):
            return False
    for entry in workers.values():
        if not isinstance(entry, dict) or not isinstance(entry.get("last_seen"), (int, float)):
            return False
        if count(entry.get("silent")) is None or entry.get("mark") not in ("", "lost", "disabled"):
            return False
    return True


def start_command(job, info):
    """The guide's start command: detached, the job's own limits, the output into log.txt and the status into EXIT."""
    if job["cpus"] > info.cpus or job["memory"] > info.memory_max:
        raise Refused(f"{job['id']} is above the worker's limits")
    touches = "".join(f"mkdir -p cache/{name} && touch cache/{name}/.ap-used; " for name in job["cache"])
    return (f"cd && {touches}systemd-run --user --unit={job['id']} --collect "
            f'--working-directory="$HOME/jobs/{job["id"]}" -p CPUQuota={job["cpus"] * 100}% '
            f"-p MemoryMax={job['memory_text']} -p RuntimeMaxSec={job['runtime']} sh -c {shlex.quote(WRAPPER)}")


def last_line(tail):
    lines = tail.decode("utf-8", "replace").rstrip("\n").rsplit("\n", 1)
    return lines[-1][:200]


def exit_of(hexed):
    """EXIT's content as the poll prints it (hex), as a status 0 to 255, or None."""
    try:
        text = bytes.fromhex(hexed).decode("ascii").strip() if hexed != "-" else ""
    except (ValueError, UnicodeDecodeError):
        return None
    return int(text) if re.fullmatch(r"[0-9]{1,3}", text) and int(text) <= 255 else None


def exit_of_file(path):
    text = text_of(read_regular(path, 64))
    if text is None or not re.fullmatch(r"[0-9]{1,3}", text.strip()) or int(text.strip()) > 255:
        return None
    return int(text.strip())


def sums_of(out):
    """sha256sum's list: {relative path: hex}, or None when any line is not of its form."""
    text = text_of(out)
    if text is None:
        return None
    listed = {}
    for line in text.splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  \./(.+)", line)
        if not match:
            return None
        listed[match[2]] = match[1]
    return listed


def sums_here(folder):
    found = {}
    for top, folders, files in os.walk(folder):
        folders.sort()
        for name in files:
            path = Path(top) / name
            if not stat.S_ISREG(os.lstat(path).st_mode):
                continue
            digest = hashlib.sha256()
            with open(path, "rb") as source:
                for piece in iter(lambda: source.read(1 << 20), b""):
                    digest.update(piece)
            found[str(path.relative_to(folder))] = digest.hexdigest()
    found.pop("pool-result.json", None)
    return found


def same_sums(listed, here):
    return listed == here


def start_of(pid):
    """A live process's start time in clock ticks, or None when it is gone or a zombie."""
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    except (OSError, IndexError):
        return None
    return None if fields[0] in "ZX" else int(fields[19])


def reap(pid):
    try:
        os.waitpid(pid, os.WNOHANG)
    except ChildProcessError:
        pass


def within(path, folder):
    try:
        path.relative_to(folder)
        return True
    except ValueError:
        return False


def secret_problem(folder, patterns):
    """Why a job folder may not be shipped, or None. A list of what is bad, because a job's inputs are arbitrary build
    files and no list of good files exists; what it does not stop is in POOL.md."""
    real = folder.resolve()
    home = Path.home().resolve()
    if within(real, home / ".config" / "agent-percent-private"):
        return "the folder is inside the server's private configuration"
    if within(real, home / ".ssh"):
        return "the folder is inside ~/.ssh"
    if within(real, home / ".config" / "agent-percent"):
        return "the folder is inside the pool's registry"
    if "credentials" in real.parts:
        return "the folder is inside a credentials folder"
    for top, folders, files in os.walk(real):
        folders.sort()
        for name in sorted(folders + files):
            path = Path(top) / name
            shown_path = str(path.relative_to(real))
            mode = os.lstat(path).st_mode
            if stat.S_ISLNK(mode):
                return f"{shown_path} is a link"
            if stat.S_ISFIFO(mode) or stat.S_ISSOCK(mode) or stat.S_ISCHR(mode) or stat.S_ISBLK(mode):
                return f"{shown_path} is a pipe, a socket or a device"
            if name == "credentials":
                return f"{shown_path} is a credentials folder"
            if name in ENV_NAMES or name.startswith(".env."):
                return f"{shown_path} is an environment file"
            if name != ".env" and name.endswith(".env"):
                return f"{shown_path} is an environment file by its suffix"
            if name in KEY_NAMES:
                return f"{shown_path} has the name of a private key"
            if name in CREDENTIAL_NAMES:
                return f"{shown_path} has the name of a credential file"
            if stat.S_ISREG(mode) and holds_secret(path, patterns.CREDENTIALS):
                return f"{shown_path} holds a private key or a token"
    return None


def holds_secret(path, credentials):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as source:
        carried = b""
        for piece in iter(lambda: source.read(1 << 20), b""):
            text = (carried + piece).decode("latin-1")
            if any(pattern.search(text) for pattern in credentials):
                return True
            carried = piece[-4096:]
    return False


def arguments(argv):
    parser = argparse.ArgumentParser(prog="pool.py", description="The worker pool (AP-64); see infra/worker/POOL.md.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("workers")
    for name in ("submit", "run"):
        one = commands.add_parser(name)
        one.add_argument("folder")
        one.add_argument("--cpus", type=int, required=True)
        one.add_argument("--memory", required=True)
        one.add_argument("--disk", required=True)
        one.add_argument("--runtime", required=True)
        one.add_argument("--heavy", action="store_true")
        one.add_argument("--cache", action="append", default=[])
        one.add_argument("--env", action="append", default=[])
        if name == "run":
            one.add_argument("--heavy-slot", choices=["held"])
    commands.add_parser("tick").add_argument("--heavy-slot", choices=["held"])
    commands.add_parser("status").add_argument("id", nargs="?")
    commands.add_parser("cancel").add_argument("id")
    args = parser.parse_args(argv)
    if args.command in ("submit", "run"):
        if args.env:
            raise Refused("the pool gives jobs no variables: put what a job needs in its folder")
        if not 1 <= args.cpus <= 1024:
            raise Refused("--cpus is a whole number of cores of at least 1")
        if size_of(args.memory) is None or size_of(args.disk) is None or not size_of(args.memory):
            raise Refused("--memory and --disk are sizes such as 8G")
        runtime = seconds_of(args.runtime)
        if not runtime or runtime > RUNTIME_MOST_SECONDS:
            raise Refused(f"--runtime is a time such as 2h, at most {RUNTIME_MOST_SECONDS // 3600} h")
        if not all(CACHE_NAME.fullmatch(name) for name in args.cache):
            raise Refused("--cache names a cache entry: lowercase letters, digits, dots, dashes")
    if args.command in ("status", "cancel") and args.id and not ID.fullmatch(args.id):
        raise Refused("a job id is of the form ap-<time>-<6 hex>")
    return args


def main(argv):
    pool = None
    try:
        args = arguments(argv)
        pool = Pool()
        if args.command == "workers":
            if pool.state.exists():
                pool.load()
            else:
                pool.record = {"version": 1, "jobs": {}, "workers": {}}
            pool.listing(pool.ask_all())
            return 0
        pool.open_state()
        if args.command in ("status",):
            pool.load()
            if args.id and args.id not in pool.jobs:
                raise Refused(f"no job {args.id} in the record")
            pool.status(args.id)
            return 0
        heavy_held = getattr(args, "heavy_slot", None) == "held"
        if args.command in ("submit", "run"):
            pool.lock()
            pool.load()
            job_id = pool.submit(args.folder, args.cpus, args.memory, args.disk, args.runtime, args.heavy, args.cache)
            pool.save()
            pool.unlock()
            pool.say(job_id)
            if args.command == "submit":
                return 0
            if args.heavy and not heavy_held:
                pool.say(f"{job_id}: waiting for the heavy slot")
                return 75
            while True:
                try:
                    pool.lock()
                except Busy:
                    time.sleep(pool.t["tick"])
                    continue
                pool.load()
                pool.tick(heavy_held)
                pool.save()
                pool.unlock()
                job = pool.jobs[job_id]
                if job["state"] in ENDS:
                    return job["exit"] if job.get("exit") is not None else (0 if job["state"] == "counted" else 1)
                if job["state"] == "fetch-failed":
                    return 1
                time.sleep(pool.t["tick"])
        pool.lock()
        pool.load()
        if args.command == "tick":
            pool.tick(heavy_held)
        elif args.command == "cancel":
            pool.cancel(args.id)
        pool.save()
        return 0
    except Busy:
        print("pool busy: another pool command holds the lock; nothing was touched")
        return 75
    except Refused as refused:
        print(pool.redact(f"refused: {refused}") if pool else f"refused: {refused}")
        return 2
    except KeyboardInterrupt:
        return 130
    except Exception:  # noqa: BLE001 - one fixed line: a traceback could carry a worker's address
        print("pool: internal error; no details are printed (they could name a worker)")
        return 70


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
