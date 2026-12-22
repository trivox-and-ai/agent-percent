"""Tests of the worker pool (AP-64), against the stand-in worker in infra/worker/standin/: no worker, no network, no
container, no user manager and no outside call. Each test makes its own scratch world (registry, stand-in hosts in the
documentation ranges, state, HOME), puts the stand-in first on PATH and refuses to run when `ssh` is not the stand-in's.
Every test ends by showing that no address stands in what the pool printed or stored, and that no stand-in process it
started is still alive. The broken versions that make each test fail are in runs/AP-64/seen_to_fail.py.

    python3 -B infra/worker/test_pool.py [Class.test_name ...]
"""
import fcntl
import hashlib
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
POOL = HERE / "pool.py"
STANDIN = HERE / "standin"
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import pool as P  # noqa: E402

PATTERNS = P.private_patterns(ROOT)
SIZES = ("--cpus", "1", "--memory", "1G", "--disk", "1G", "--runtime", "10m")
GIB = 1 << 30
GUIDE_SHA256 = "0a99e2bbdd7a0f6ee23763c0759737257c422c611170cbc1de6ac1b4335d679f"  # infra/worker/README.md of 8516277: the guide is the maintainer's
COUNTER = "n=0; [ -f count ] && n=$(cat count); echo \"from $n\" >> from.txt\n" \
          "while [ $n -lt {steps} ]; do sleep {pause}; n=$((n+1)); echo $n > count; done\n"


def info_text(**state):
    """One whole ap-worker-info object of the guide's shape."""
    value = {"worker": {"schema": 1, "name": "x", "limits": {"disk": "200G", "cpus": 6, "memory_high": "12G",
                                                             "memory_max": "16G"}},
             "state": {"enabled": True, "disk_bytes": {"size": 200 * GIB, "used": 50 * GIB, "free": 150 * GIB},
                       "mem_available_bytes": 12 * GIB, "load": [0.1, 0.2, 0.3], "uptime_s": 1,
                       "maintainer_at_desk": False, **state}}
    return json.dumps(value, indent=2)


class Base(unittest.TestCase):
    TIMEOUTS = "answer=3,connect=3,call=10,rsync=10,tick=0.2"

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ap64-"))
        self.addCleanup(self.clean_up)  # runs even when setUp fails, unlike tearDown
        self.registry = self.tmp / "workers"
        self.world = self.tmp / "world"
        self.state = self.tmp / "state"
        self.home = self.tmp / "home"
        for folder in (self.registry, self.world, self.home):
            folder.mkdir()
        self.audit_log = self.tmp / "audit.jsonl"
        self.timeouts = self.TIMEOUTS
        self.outputs = []
        self.hosts = []
        self.jobs_made = 0
        self.extra_pids = []
        found = shutil.which("ssh", path=self.path())
        if found != str(STANDIN / "ssh"):
            raise RuntimeError("the stand-in ssh is not first on PATH: refusing to run")

    def clean_up(self):
        try:
            self.stop_everything()
            leftover = self.leftovers()
            for pid in leftover:
                kill(pid, group=False)
            self.assertEqual(leftover, [], "a stand-in process the test started is still alive")
            self.assert_no_address()
        finally:
            shutil.rmtree(self.tmp, ignore_errors=True)

    # -- the world

    def path(self):
        return f"{STANDIN}:/usr/bin:/bin"

    def env(self, **more):
        env = {"PATH": self.path(), "HOME": str(self.home), "LANG": "C.UTF-8",
               "AGENT_PERCENT_WORKERS": str(self.registry), "AGENT_PERCENT_POOL_STATE": str(self.state),
               "AGENT_PERCENT_STANDIN": str(self.world), "AP_POOL_AUDIT": str(self.audit_log),
               "AGENT_PERCENT_POOL_TIMEOUTS": self.timeouts}
        env.update(more)
        return {key: value for key, value in env.items() if value is not None}

    def worker(self, called, host=None, **settings):
        host = host or f"192.0.2.{11 + len(self.hosts)}"
        (self.registry / f"{called}.json").write_text(
            json.dumps({"host": host, "user": "apworker", "key": str(self.tmp / "key")}))
        (self.world / host / "home").mkdir(parents=True, exist_ok=True)
        (self.world / host / "settings.json").write_text(json.dumps(settings))
        self.hosts.append(host)
        return host

    def settings(self, host, **settings):
        path = self.world / host / "settings.json"
        value = json.loads(path.read_text())
        value.update(settings)
        path.write_text(json.dumps(value))

    def job(self, script="echo hello > out.txt\n", files=None):
        self.jobs_made += 1
        folder = self.tmp / f"job{self.jobs_made}"
        folder.mkdir()
        (folder / "run.sh").write_text("#!/bin/sh\n" + script)
        (folder / "run.sh").chmod(0o755)
        for name, data in (files or {}).items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_bytes(data if isinstance(data, bytes) else data.encode())
        return folder

    def counter(self, steps=20, pause=0.2):
        return self.job(COUNTER.format(steps=steps, pause=pause))

    # -- running the pool

    def pool(self, *args, timeout=60, env=None, script=None):
        argv = [sys.executable, "-B", str(STANDIN / "audit_run.py"), str(script or POOL), *map(str, args)]
        proc = subprocess.Popen(argv, env=env or self.env(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, start_new_session=True, cwd=self.tmp)
        try:
            out, err = proc.communicate("", timeout=timeout)
        except subprocess.TimeoutExpired:
            kill(proc.pid)
            out, err = proc.communicate()
            self.outputs.append(out + err)
            self.fail(f"the pool did not end within {timeout} s: {args[0]}")
        self.outputs.append(out + err)
        return SimpleNamespace(code=proc.returncode, out=out, err=err, lines=out.splitlines())

    def submit(self, folder, *more):
        done = self.pool("submit", folder, *(more or SIZES))
        self.assertEqual(done.code, 0, done.out + done.err)
        return done.lines[-1]

    def tick(self, *more, expect=0):
        done = self.pool("tick", *more)
        if expect is not None:
            self.assertEqual(done.code, expect, done.out + done.err)
        return done

    def record(self):
        return json.loads((self.state / "pool.json").read_text())

    def job_of(self, job_id):
        return self.record()["jobs"][job_id]

    def until(self, job_id, states, ticks=60, more=()):
        for _ in range(ticks):
            self.tick(*more)
            if self.job_of(job_id)["state"] in states:
                return self.job_of(job_id)
            time.sleep(0.2)
        self.fail(f"{job_id} did not reach {states}: {self.job_of(job_id)['state']}")

    def wait_for(self, check, seconds=20, what="a condition"):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if check():
                return
            time.sleep(0.05)
        self.fail(f"{what} did not come within {seconds} s")

    def log(self):
        path = self.world / "log.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def ssh_log(self, host=None):
        return [entry for entry in self.log() if entry["prog"] == "ssh" and (host is None or entry["host"] == host)]

    def audit(self):
        path = self.audit_log
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def home_of(self, host):
        return self.world / host / "home"

    def units(self, host):
        book = self.world / host / "units"
        found = {}
        for path in book.glob("*.json") if book.exists() else []:
            try:
                found[path.stem] = json.loads(path.read_text())
            except ValueError:
                pass
        return found

    def kill_units(self, host):
        """A unit killed as out-of-memory or a switched-off PC kills it: SIGKILL, no clean-up, no EXIT."""
        for unit in self.units(host).values():
            if "child" in unit:
                kill(unit["child"])
        for unit in self.units(host).values():
            if "supervisor" in unit:
                kill(unit["supervisor"], group=False)

    def stop_everything(self):
        for host in set(self.hosts) | {path.name for path in self.world.iterdir() if path.is_dir() and path.name != "pids"}:
            self.kill_units(host)
        for held in self.state.glob("jobs/*/server.json") if self.state.exists() else []:
            value = P.json_of(P.text_of(P.read_regular(held, 4096)))  # a test may have put a pipe there
            if isinstance(value, dict) and isinstance(value.get("pid"), int) and value["pid"] > 1:
                kill(value["pid"])
        for proc in self.extra_pids:
            kill(proc.pid, group=False)
            proc.wait()

    def leftovers(self):
        pids = []
        folder = self.world / "pids"
        for path in folder.iterdir() if folder.exists() else []:
            try:
                start = int(path.read_text())
            except ValueError:
                continue
            pids.append((int(path.name), start))
        end = time.monotonic() + 5
        while True:
            alive = [pid for pid, start in pids if P.start_of(pid) == start]
            if not alive or time.monotonic() > end:
                return alive
            time.sleep(0.1)

    def assert_no_address(self):
        texts = list(self.outputs)
        for name in ("pool.json", "pool.json.prev", "events.jsonl"):
            path = self.state / name
            if path.is_file() and not path.is_symlink():
                texts.append(path.read_text(errors="replace"))
        for text in texts:
            for pattern in (PATTERNS.IP4, PATTERNS.IP6):
                self.assertIsNone(pattern.search(text), f"an address in what the pool printed or stored: {text[:300]}")
            for host in self.hosts:
                self.assertNotIn(host, text)
            self.assertNotIn(str(self.tmp), text, "a path of the server (a key, a folder) in the pool's output")

    def read_registry(self):
        lines = []
        try:
            workers = P.registry(self.registry, lines.append)
        except Exception as error:  # noqa: BLE001
            self.fail(f"the registry crashed the pool: {type(error).__name__}")
        return workers, lines


def kill(pid, group=True):
    try:
        (os.killpg if group else os.kill)(pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def tree(folder, skip=("jobs", "cache")):
    """Every path under a home except jobs/ and cache/, with the content of each file."""
    found = {}
    for path in sorted(folder.rglob("*")):
        relative = path.relative_to(folder)
        if relative.parts[0] in skip:
            continue
        found[str(relative)] = path.read_bytes() if path.is_file() else None
    return found


# ---- item 1: the registry

class Registry(Base):
    def write(self, name, data):
        (self.registry / name).write_bytes(data if isinstance(data, bytes) else data.encode())

    def entry(self, **fields):
        value = {"host": "192.0.2.50", "user": "apworker", "key": "/srv/k"}
        value.update(fields)
        return json.dumps({k: v for k, v in value.items() if v is not None})

    def assert_skipped(self, name, data, why=None):
        self.write(name, data)
        workers, lines = self.read_registry()
        self.assertEqual(workers, [], f"{name} was not skipped")
        self.assertEqual(len(lines), 1, lines)
        self.assertIn(name, lines[0])
        if why:
            self.assertIn(why, lines[0])

    def test_two_valid_files_are_both_usable(self):
        self.worker("alpha")
        self.worker("beta")
        done = self.pool("workers")
        self.assertEqual([line.split(":")[0] for line in done.lines if "usable" in line], ["alpha", "beta"], done.out)

    def test_a_second_file_and_nothing_else_makes_a_second_worker_usable(self):
        self.worker("one")
        env = self.env()
        first = self.pool("workers", env=env)
        self.assertEqual(len([line for line in first.lines if ": usable" in line]), 1, first.out)
        before = sorted(os.listdir(self.registry))
        self.worker("two")
        self.assertEqual(sorted(os.listdir(self.registry)), sorted(before + ["two.json"]))
        second = self.pool("workers", env=env)
        self.assertIn("two: usable", second.out)

    def test_the_override_folder_is_read(self):
        other = self.tmp / "elsewhere"
        other.mkdir()
        self.worker("alpha")
        (self.registry / "alpha.json").rename(other / "alpha.json")
        done = self.pool("workers", env=self.env(AGENT_PERCENT_WORKERS=str(other)))
        self.assertIn("alpha: usable", done.out)

    def test_without_the_override_the_guides_folder_under_home_is_read(self):
        folder = self.home / ".config" / "agent-percent" / "workers"
        folder.mkdir(parents=True)
        self.worker("alpha")
        (self.registry / "alpha.json").rename(folder / "alpha.json")
        done = self.pool("workers", env=self.env(AGENT_PERCENT_WORKERS=None))
        self.assertIn("alpha: usable", done.out)

    def test_host_missing_is_skipped(self):
        self.assert_skipped("a.json", self.entry(host=None), "host missing")

    def test_user_missing_is_skipped(self):
        self.assert_skipped("a.json", self.entry(user=None), "user missing")

    def test_key_missing_is_skipped(self):
        self.assert_skipped("a.json", self.entry(key=None), "key missing")

    def test_host_a_number_is_skipped(self):
        self.assert_skipped("a.json", json.dumps({"host": 5, "user": "apworker", "key": "/k"}))

    def test_host_beginning_with_a_dash_is_skipped(self):
        self.assert_skipped("a.json", self.entry(host="-oProxyJump"))

    def test_host_with_a_space_is_skipped(self):
        self.assert_skipped("a.json", self.entry(host="192.0.2.5 x"))

    def test_host_with_an_at_sign_is_skipped(self):
        self.assert_skipped("a.json", self.entry(host="root@192.0.2.5"))

    def test_user_not_a_user_name_is_skipped(self):
        self.assert_skipped("a.json", self.entry(user="ap worker;rm"))

    def test_key_empty_is_skipped(self):
        self.assert_skipped("a.json", self.entry(key=""))

    def test_key_with_a_space_is_skipped(self):
        self.assert_skipped("a.json", self.entry(key="/srv/my key"))

    def test_not_utf8_is_skipped(self):
        self.assert_skipped("a.json", b'{"host": "\xff"}', "not UTF-8")

    def test_not_json_is_skipped(self):
        self.assert_skipped("a.json", "{host: 1", "not one JSON object")

    def test_a_json_list_is_skipped(self):
        self.assert_skipped("a.json", json.dumps(["host", "user", "key"]), "not one JSON object")

    def run_workers_quickly(self):
        self.worker("good")
        started = time.monotonic()
        done = self.pool("workers", timeout=10)
        self.assertLess(time.monotonic() - started, 8)
        self.assertEqual(done.code, 0, done.out)
        self.assertIn("good: usable", done.out)
        return done

    def test_a_folder_named_json_is_skipped(self):
        (self.registry / "x.json").mkdir()
        done = self.run_workers_quickly()
        self.assertIn("registry: x.json skipped", done.out)

    def test_a_pipe_named_json_is_skipped_at_once(self):
        os.mkfifo(self.registry / "x.json")
        done = self.run_workers_quickly()
        self.assertIn("registry: x.json skipped", done.out)

    def test_a_link_to_nowhere_is_skipped(self):
        (self.registry / "x.json").symlink_to(self.tmp / "nowhere")
        done = self.run_workers_quickly()
        self.assertIn("registry: x.json skipped", done.out)

    def test_a_file_larger_than_64_kib_is_skipped(self):
        self.assert_skipped("a.json", self.entry(padding="p" * 70000), "at most 64 KiB")

    def test_a_file_name_not_lowercase_is_skipped(self):
        self.assert_skipped("Alpha.json", self.entry(), "<lowercase name>.json")

    def test_the_reserved_name_server_is_skipped(self):
        self.assert_skipped("server.json", self.entry(), "not server.json")

    def test_a_skip_is_one_line_naming_the_file_and_none_of_its_content(self):
        marker = "planted" + "marker"
        self.assert_skipped("a.json", self.entry(user=None, note=marker))
        _, lines = self.read_registry()
        self.assertNotIn(marker, "\n".join(lines))
        self.assertNotIn("192.0.2.50", "\n".join(lines))

    def test_forty_files_32_are_read_and_8_skipped_with_a_line(self):
        for number in range(40):
            self.write(f"w{number:02d}.json", self.entry(host=f"192.0.2.{100 + number}"))
        workers, lines = self.read_registry()
        self.assertEqual(len(workers), 32)
        self.assertEqual(len(lines), 8)
        self.assertTrue(all("32 files at most" in line for line in lines))


# ---- item 2: BatchMode, the key, the user, the connect timeout

class Batch(Base):
    def assert_options(self, entries):
        self.assertTrue(entries)
        for entry in entries:
            argv = entry["argv"]
            self.assertIn(["-i", str(self.tmp / "key")], [argv[i:i + 2] for i in range(len(argv))], argv)
            self.assertIn(["-o", "BatchMode=yes"], [argv[i:i + 2] for i in range(len(argv))], argv)
            connect = [int(word.split("=")[1]) for word in argv if word.startswith("ConnectTimeout=")]
            self.assertEqual(len(connect), 1, argv)
            self.assertLessEqual(connect[0], 10)
            self.assertEqual(entry["user"], "apworker")

    def run_one_job(self):
        self.worker("alpha")
        job_id = self.submit(self.job())
        self.until(job_id, ("counted",))
        return job_id

    def test_every_ssh_call_has_the_key_batchmode_the_user_and_a_connect_timeout(self):
        self.run_one_job()
        self.assert_options([e for e in self.ssh_log() if e["remote"].split(" ")[0] not in ("rsync", "mkdir")])

    def test_every_rsync_call_has_them_too(self):
        self.run_one_job()
        entries = [e for e in self.ssh_log() if e["remote"].split(" ")[0] in ("rsync", "mkdir")]
        self.assertGreaterEqual(len(entries), 2)
        self.assert_options(entries)

    def test_a_refused_key_ends_at_once(self):
        self.timeouts = "answer=6,connect=6"
        self.worker("alpha", mode="refused")
        started = time.monotonic()
        done = self.pool("workers")
        self.assertLess(time.monotonic() - started, 4)
        self.assertIn("alpha: refused", done.out)

    def test_stdin_of_every_call_is_closed(self):
        self.run_one_job()
        entries = [e for e in self.ssh_log() if e["remote"].split(" ")[0] not in ("rsync", "mkdir")]
        self.assertTrue(entries)
        self.assertTrue(all(entry["stdin_null"] for entry in entries))

    def test_the_connect_timeout_is_at_most_10_seconds(self):
        self.timeouts = ""
        self.worker("alpha")
        self.pool("workers")
        self.assert_options(self.ssh_log())


# ---- item 3: asking every worker before every use

class Asking(Base):
    def listed(self, **settings):
        self.worker("alpha", **settings)
        return self.pool("workers")

    def test_an_answer_over_many_lines_in_two_writes_is_read_whole(self):
        done = self.listed(slow=True, disk_free=123 * GIB)
        self.assertIn("alpha: usable", done.out)
        self.assertIn("disk 123.0 GiB free", done.out)
        self.assertIn("at the desk: yes", done.out)

    def assert_not_one(self, done):
        self.assertEqual(done.code, 0, done.out)
        self.assertIn("alpha: not one JSON object", done.out)

    def test_two_json_objects_one_after_the_other_are_not_one(self):
        self.assert_not_one(self.listed(mode="garbage", garbage=info_text() + "\n" + info_text()))

    def test_one_object_and_a_trailing_word_is_not_one(self):
        self.assert_not_one(self.listed(mode="garbage", garbage=info_text() + " done"))

    def test_a_truncated_answer_is_not_one(self):
        self.assert_not_one(self.listed(mode="garbage", garbage=info_text()[:-10]))

    def test_an_empty_answer_is_not_one(self):
        self.assert_not_one(self.listed(mode="garbage", garbage=""))

    def test_a_list_is_not_one(self):
        self.assert_not_one(self.listed(mode="garbage", garbage="[1, 2]"))

    def test_an_answer_not_utf8_is_not_one(self):
        self.assert_not_one(self.listed(mode="garbage", garbage_hex=(info_text()[:-2] + '"').encode().hex() + "ff7d"))

    def test_an_answer_of_65_kib_is_not_one(self):
        self.assert_not_one(self.listed(padding=66 * 1024))

    def test_enabled_false_gets_no_job(self):
        self.worker("alpha", disabled=True)
        self.submit(self.job())
        self.tick()
        programs = [entry["prog"] for entry in self.log()]
        self.assertNotIn("systemd-run", programs)
        self.assertEqual([e for e in self.ssh_log() if e["remote"] != "ap-worker-info"], [])

    def test_enabled_the_string_false_is_not_one(self):
        self.assert_not_one(self.listed(enabled_raw='"false"'))

    def test_one_silent_worker_ends_within_the_answer_time(self):
        self.timeouts = "answer=1,connect=1"
        self.worker("alpha", mode="silent")
        started = time.monotonic()
        done = self.pool("workers", timeout=15)
        self.assertLess(time.monotonic() - started, 1 + P.ROUND_MARGIN_SECONDS + 1)  # + the start of Python
        self.assertIn("alpha: no answer", done.out)

    def test_a_silent_worker_whose_child_holds_the_pipe_leaves_no_process(self):
        self.timeouts = "answer=1,connect=1"
        self.worker("alpha", mode="silent")
        self.pool("workers", timeout=15)
        self.assertEqual(self.leftovers(), [], "the silent ssh's child is still alive")

    def test_three_silent_workers_at_the_real_answer_time_end_within_one(self):
        self.timeouts = ""
        for name in ("alpha", "beta", "gamma"):
            self.worker(name, mode="silent")
        started = time.monotonic()
        done = self.pool("workers", timeout=45)
        took = time.monotonic() - started
        self.assertLess(took, P.ANSWER_SECONDS + P.ROUND_MARGIN_SECONDS, f"took {took:.1f} s")
        self.assertEqual(done.out.count(": no answer"), 3, done.out)

    def test_every_round_asks_anew_and_uses_no_older_answer(self):
        host = self.worker("alpha")
        self.tick()
        self.settings(host, disabled=True)
        mark = time.time()
        job_id = self.submit(self.job())
        self.tick()
        later = [e for e in self.ssh_log(host) if e["time"] > mark]
        self.assertTrue(later and later[0]["remote"] == "ap-worker-info", later)
        self.assertEqual([e["remote"] for e in later if e["remote"] != "ap-worker-info"], [])
        self.assertNotEqual(self.job_of(job_id)["worker"], "alpha")


# ---- item 4: the listing

class Listing(Base):
    TIMEOUTS = "answer=4,connect=4,call=10,rsync=10,tick=0.2"

    def setUp(self):
        super().setUp()
        self.worker("busy")
        self.worker("busymem")
        self.worker("disabled", disabled=True)
        self.worker("full", full=True)
        self.worker("garbage", mode="garbage")
        self.worker("reachable", slow=True)
        self.worker("silent", mode="silent")
        self.state.mkdir()
        now = time.time()
        jobs = {}
        for number, (name, cpus, memory) in enumerate((("busy", 6, 1), ("busymem", 1, 16))):
            job_id = f"ap-20260101000000-00000{number}"
            jobs[job_id] = {"id": job_id, "state": "running", "cpus": cpus, "memory": memory * GIB,
                            "memory_text": f"{memory}G", "disk": GIB, "runtime": 600, "heavy": False, "cache": [],
                            "worker": name, "attempts": 1, "submitted": now, "started": now, "last_fetch": now,
                            "has_last": False, "verdict": "", "exit": None}
        (self.state / "pool.json").write_text(json.dumps({"version": 1, "jobs": jobs, "workers": {}}))
        self.done = self.pool("workers")
        self.assertEqual(self.done.code, 0, self.done.out)
        self.lines = {line.split(":")[0]: line for line in self.done.lines}
        self.assertEqual(sorted(self.lines), ["busy", "busymem", "disabled", "full", "garbage", "reachable", "silent"],
                         self.done.out)

    def test_reachable_is_usable_with_its_free_cores_memory_and_disk(self):
        self.assertIn("reachable: usable; free cores 6 of 6, memory 16.0 GiB of 16.0 GiB, disk 150.0 GiB free",
                      self.lines["reachable"])

    def test_silent_is_no_answer(self):
        self.assertIn("silent: no answer", self.lines["silent"])

    def test_garbage_is_not_one_json_object(self):
        self.assertIn("garbage: not one JSON object", self.lines["garbage"])

    def test_disabled_is_enabled_false(self):
        self.assertIn("disabled: enabled false", self.lines["disabled"])

    def test_full_is_too_little_free_disk(self):
        self.assertIn("full: too little free disk", self.lines["full"])

    def test_busy_is_too_few_free_cores(self):
        self.assertIn("busy: too few free cores", self.lines["busy"])

    def test_busy_memory_is_too_little_memory(self):
        self.assertIn("busymem: too little memory", self.lines["busymem"])

    def test_at_the_desk_is_yes_for_the_one_and_no_for_the_others(self):
        self.assertIn("at the desk: yes", self.lines["reachable"])
        for name in ("busy", "busymem", "disabled", "full"):
            self.assertIn("at the desk: no", self.lines[name])


# ---- item 5: placing by the worker's limits

class Placing(Base):
    def running(self, cpus, memory="1G", script="sleep 30\n"):
        job_id = self.submit(self.job(script), "--cpus", str(cpus), "--memory", memory, "--disk", "1G",
                             "--runtime", "10m")
        self.until(job_id, ("running",))
        return job_id

    def second(self, cpus, memory="1G", disk="1G"):
        job_id = self.submit(self.job("sleep 30\n"), "--cpus", str(cpus), "--memory", memory, "--disk", disk,
                             "--runtime", "10m")
        self.tick()
        return self.job_of(job_id)

    def test_four_cores_beside_four_running_are_not_placed(self):
        self.worker("alpha")
        self.running(4)
        self.assertEqual(self.second(4)["state"], "waiting")

    def test_four_cores_beside_two_running_are_placed(self):
        self.worker("alpha")
        self.running(2)
        self.assertEqual(self.second(4)["state"], "running")

    def test_eight_gigabytes_beside_twelve_under_sixteen_are_not_placed(self):
        self.worker("alpha")
        self.running(1, "12G")
        self.assertEqual(self.second(1, "8G")["state"], "waiting")

    def test_free_15_gib_need_6_with_a_margin_of_10_is_not_placed(self):
        self.worker("alpha", disk_free=15 * GIB)
        self.assertEqual(self.second(1, disk="6G")["state"], "waiting")

    def test_free_17_gib_need_6_is_placed(self):
        self.worker("alpha", disk_free=17 * GIB)
        self.assertEqual(self.second(1, disk="6G")["state"], "running")

    def test_free_minus_need_exactly_the_margin_is_not_placed(self):
        self.worker("alpha", disk_free=16 * GIB)
        self.assertEqual(self.second(1, disk="6G")["state"], "waiting")

    def test_the_worker_with_more_free_cores_is_chosen(self):
        self.worker("alpha", cpus=4)
        self.worker("beta", cpus=6)
        self.assertEqual(self.second(1)["worker"], "beta")

    def test_with_equal_cores_the_worker_with_more_free_disk_is_chosen(self):
        self.worker("alpha", disk_free=100 * GIB)
        self.worker("beta", disk_free=150 * GIB)
        self.assertEqual(self.second(1)["worker"], "beta")

    def test_a_job_above_every_workers_limits_runs_on_the_server(self):
        self.worker("alpha")
        job_id = self.submit(self.job(), "--cpus", "8", "--memory", "1G", "--disk", "1G", "--runtime", "10m")
        done = self.tick()
        self.assertIn(f"no worker can take {job_id} by its limits: it runs on the server", done.out)
        self.assertEqual(self.until(job_id, ("counted",))["verdict"], "counted")

    def test_the_start_command_carries_the_jobs_own_limits_and_refuses_above_the_workers(self):
        info = SimpleNamespace(cpus=6, memory_max=16 * GIB)
        job = {"id": "ap-20260101000000-abcdef", "cpus": 2, "memory": GIB, "memory_text": "1G", "runtime": 60,
               "cache": []}
        command = P.start_command(job, info)
        self.assertIn("-p CPUQuota=200% -p MemoryMax=1G -p RuntimeMaxSec=60", command)
        for above in ({"cpus": 7}, {"memory": 17 * GIB, "memory_text": "17G"}):
            with self.assertRaises(P.Refused):
                P.start_command({**job, **above}, info)


# ---- item 6: a job, detached, and a cut connection

class Job(Base):
    def test_a_folder_without_run_sh_is_refused(self):
        folder = self.tmp / "norun"
        folder.mkdir()
        (folder / "main.sh").write_text("true\n")
        done = self.pool("submit", folder, *SIZES)
        self.assertEqual(done.code, 2, done.out)
        self.assertIn("run.sh", done.out)

    def run_one(self, **settings):
        host = self.worker("alpha", **settings)
        job_id = self.submit(self.job())
        self.until(job_id, ("counted",))
        return host, job_id

    def test_the_push_goes_to_jobs_id_with_rsync_a_and_the_ssh(self):
        host, job_id = self.run_one()
        pushes = [e["remote"] for e in self.ssh_log(host) if e["remote"].startswith("mkdir -p jobs && rsync --server")]
        self.assertEqual(len(pushes), 1, pushes)
        self.assertTrue(pushes[0].endswith(f" jobs/{job_id}/"), pushes[0])
        audit = [e["argv"] for e in self.audit() if e["event"] == "popen" and e["argv"][0] == "rsync"]
        self.assertTrue(audit and all("-a" in argv and "-e" in argv for argv in audit))

    def test_the_start_command_is_the_guides_element_by_element(self):
        host, job_id = self.run_one()
        started = [e["argv"] for e in self.log() if e["prog"] == "systemd-run"]
        self.assertEqual(started, [[
            "--user", f"--unit={job_id}", "--collect", f"--working-directory={self.home_of(host)}/jobs/{job_id}",
            "-p", "CPUQuota=100%", "-p", "MemoryMax=1G", "-p", "RuntimeMaxSec=600",
            "sh", "-c", "./run.sh > log.txt 2>&1; echo $? > EXIT"]])

    def test_a_cut_connection_does_not_end_the_job(self):
        host = self.worker("alpha", cut=1.5)
        job_id = self.submit(self.counter(20, 0.2))
        job = self.until(job_id, ("counted", "failed"), ticks=80)
        self.assertEqual(job["state"], "counted", job)
        self.assertEqual(job["attempts"], 1, "the job was started again: the cut ended it")
        self.assertEqual((self.state / "results" / job_id / "count").read_text().strip(), "20")
        self.assertGreaterEqual(int((self.world / host / "cuts").read_text()), 1, "no connection was cut")


# ---- item 7: EXIT

class Exit(Base):
    def started(self, script="sleep 30\n", **settings):
        host = self.worker("alpha", **settings)
        job_id = self.submit(self.job(script))
        self.until(job_id, ("running",))
        return host, job_id

    def finished_on_worker(self, host, job_id):
        self.wait_for(lambda: (self.home_of(host) / "jobs" / job_id / "EXIT").exists() and not self.units(host),
                      what="the job's end")

    def test_a_unit_gone_without_exit_is_not_finished(self):
        host, job_id = self.started()
        self.kill_units(host)
        self.tick()
        job = self.job_of(job_id)
        self.assertNotIn(job["state"], ("counted", "failed"), job)
        self.assertFalse((self.state / "results" / job_id / "pool-result.json").exists())

    def test_a_unit_killed_without_exit_runs_again_and_then_counts(self):
        host, job_id = self.started(COUNTER.format(steps=8, pause=0.2))
        self.kill_units(host)
        job = self.until(job_id, ("counted", "failed"))
        self.assertEqual((job["state"], job["attempts"]), ("counted", 2))

    def test_killed_three_times_fails_with_no_fourth_start(self):
        host, job_id = self.started()
        for _ in range(3):
            self.wait_for(lambda: self.units(host), what="a unit")
            self.kill_units(host)
            for _ in range(3):
                self.tick()
                if self.job_of(job_id)["state"] != "waiting" and self.units(host) or \
                        self.job_of(job_id)["state"] == "failed":
                    break
        self.tick()
        job = self.job_of(job_id)
        self.assertEqual((job["state"], job["verdict"]), ("failed", "killed 3 times"))
        self.assertEqual(len([e for e in self.log() if e["prog"] == "systemd-run"]), 3)

    def overwritten_exit(self, data):
        host, job_id = self.started("true\n")
        self.finished_on_worker(host, job_id)
        path = self.home_of(host) / "jobs" / job_id / "EXIT"
        path.write_bytes(data)
        self.tick()
        return self.job_of(job_id)

    def killed_events(self, job_id):
        return [e for e in map(json.loads, (self.state / "events.jsonl").read_text().splitlines())
                if e["event"] == "killed" and e["job"] == job_id]

    def test_an_empty_exit_counts_as_killed(self):
        job = self.overwritten_exit(b"")
        self.assertNotIn(job["state"], ("counted", "failed"), job)
        self.assertEqual([e["why"] for e in self.killed_events(job["id"])], ["EXIT is not a number"])

    def test_an_exit_of_x_counts_as_killed(self):
        job = self.overwritten_exit(b"x\n")
        self.assertNotIn(job["state"], ("counted", "failed"), job)
        self.assertEqual([e["why"] for e in self.killed_events(job["id"])], ["EXIT is not a number"])

    def test_exit_3_is_reported_failed_with_exit_3(self):
        self.worker("alpha")
        done = self.pool("run", self.job("exit 3\n"), *SIZES)
        self.assertEqual(done.code, 3, done.out)
        self.assertIn("failed: exit 3", done.out)

    def test_no_space_at_the_end_of_the_log_is_failed_for_want_of_disk_on_that_worker(self):
        self.worker("alpha")
        done = self.pool("run", self.job("echo 'write: No space left on device' >&2\nexit 1\n"), *SIZES)
        self.assertEqual(done.code, 1, done.out)
        self.assertIn("failed: no disk on alpha", done.out)

    def test_the_words_in_the_middle_of_a_long_log_are_a_plain_failure(self):
        self.worker("alpha")
        script = "echo 'No space left on device'\nhead -c 9000 /dev/zero | tr '\\0' 'a'\necho\necho done\nexit 1\n"
        done = self.pool("run", self.job(script), *SIZES)
        self.assertIn("failed: exit 1", done.out)
        self.assertNotIn("no disk", done.out)


# ---- item 8: results

class Results(Base):
    def test_results_with_exit_and_matching_checksums_are_counted(self):
        self.worker("alpha")
        job_id = self.submit(self.job())
        self.until(job_id, ("counted",))
        folder = self.state / "results" / job_id
        self.assertEqual((folder / "out.txt").read_text(), "hello\n")
        self.assertEqual(json.loads((folder / "pool-result.json").read_text())["exit"], 0)

    def test_a_byte_changed_after_the_list_is_pulled_again_then_fetch_failed(self):
        host = self.worker("alpha", corrupt=True)
        job_id = self.submit(self.job())
        job = self.until(job_id, ("counted", "fetch-failed"))
        self.assertEqual(job["state"], "fetch-failed")
        self.assertTrue((self.home_of(host) / "jobs" / job_id).exists(), "the worker's folder was not kept")
        pulls = [e for e in self.ssh_log(host) if e["remote"].startswith("rsync --server --sender")]
        self.assertEqual(len(pulls), 2)

    def test_a_listed_file_missing_on_the_server_is_not_counted(self):
        self.worker("alpha", vanish=True)
        job_id = self.submit(self.job())
        job = self.until(job_id, ("counted", "fetch-failed"))
        self.assertEqual(job["state"], "fetch-failed")

    def test_a_state_folder_inside_a_git_work_tree_that_does_not_ignore_it_is_refused(self):
        repo = self.tmp / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
        self.worker("alpha")
        done = self.pool("tick", env=self.env(AGENT_PERCENT_POOL_STATE=str(repo / "state")))
        self.assertEqual(done.code, 2, done.out)
        self.assertIn("inside a Git work tree", done.out)
        self.assertFalse((repo / "state").exists())

    def test_the_worker_folder_is_removed_only_after_counting(self):
        host = self.worker("alpha")
        job_id = self.submit(self.job())
        self.until(job_id, ("counted",))
        remotes = [e["remote"] for e in self.ssh_log(host)]
        pull = next(i for i, r in enumerate(remotes) if r.startswith("rsync --server --sender") and job_id in r)
        removal = next(i for i, r in enumerate(remotes) if r == f"rm -rf jobs/{job_id}")
        self.assertLess(pull, removal)

    def test_the_pool_starts_no_git_but_check_ignore_and_no_gh(self):
        self.worker("alpha")
        job_id = self.submit(self.job())
        self.until(job_id, ("counted",))
        for entry in self.audit():
            if entry["event"] == "popen":
                program = os.path.basename(entry["argv"][0])
                self.assertNotEqual(program, "gh")
                if program == "git":
                    self.assertIn("check-ignore", entry["argv"])


# ---- item 9: the record, lost and slow workers

class Record(Base):
    def test_a_restart_finds_the_job_by_its_record(self):
        host = self.worker("alpha")
        argv = [sys.executable, "-B", str(POOL), "run", str(self.counter(10, 0.2)), *SIZES]
        runner = subprocess.Popen(argv, env=self.env(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, start_new_session=True, text=True)
        self.wait_for(lambda: self.units(host), what="the job's unit")
        kill(runner.pid)
        self.outputs.append(runner.communicate()[0])
        job_id = next(iter(self.units(host)))
        job = self.until(job_id, ("counted",))
        self.assertEqual(job["attempts"], 1)
        self.assertIn(f"{job_id}: counted", self.pool("status").out)

    def test_a_truncated_record_falls_back_to_the_one_before(self):
        self.worker("alpha")
        job_id = self.submit(self.job())
        self.tick()
        text = (self.state / "pool.json").read_text()
        (self.state / "pool.json").write_text(text[: len(text) // 2])
        done = self.pool("status")
        self.assertEqual(done.code, 0, done.out)
        self.assertIn(job_id, done.out)

    def test_a_lost_workers_job_resumes_on_another_from_the_last_state(self):
        self.timeouts = "answer=1,connect=1,call=10,rsync=10,tick=0.2,fetch=0.5,lost=1"
        alpha = self.worker("alpha", cpus=6)
        self.worker("beta", cpus=4)
        job_id = self.submit(self.counter(20, 0.3))
        self.until(job_id, ("running",))
        self.assertEqual(self.job_of(job_id)["worker"], "alpha")
        count = self.home_of(alpha) / "jobs" / job_id / "count"
        self.wait_for(lambda: count.exists() and int(count.read_text() or 0) >= 4, what="four steps")
        self.tick()
        fetched = int((self.state / "jobs" / job_id / "last" / "count").read_text())
        self.assertGreater(fetched, 0)
        self.kill_units(alpha)
        self.settings(alpha, mode="silent")
        job = self.until(job_id, ("counted",), ticks=80)
        self.assertEqual(job["worker"], "beta")
        starts = (self.state / "results" / job_id / "from.txt").read_text().split("\n")
        self.assertEqual(starts[:2], ["from 0", f"from {fetched}"])

    def test_silent_for_less_than_the_timeout_stays_with_its_worker(self):
        self.timeouts = "answer=1,connect=1,call=10,rsync=10,tick=0.2"
        alpha = self.worker("alpha")
        self.worker("beta")
        job_id = self.submit(self.job("sleep 30\n"))
        self.until(job_id, ("running",))
        first = self.job_of(job_id)["worker"]
        self.settings(alpha if first == "alpha" else self.hosts[1], mode="silent")
        for _ in range(4):
            self.tick()
        self.assertEqual((self.job_of(job_id)["state"], self.job_of(job_id)["worker"]), ("running", first))
        self.assertEqual(len([e for e in self.log() if e["prog"] == "systemd-run"]), 1)

    def silent_with_last_seen(self, shift):
        self.timeouts = "answer=1,connect=1,call=10,rsync=10,tick=0.2,lost=1"
        alpha = self.worker("alpha")
        job_id = self.submit(self.job("sleep 30\n"))
        self.until(job_id, ("running",))
        record = self.record()
        record["workers"]["alpha"]["last_seen"] = time.time() + shift
        (self.state / "pool.json").write_text(json.dumps(record))
        self.settings(alpha, mode="silent")
        return job_id

    def test_a_clock_step_does_not_declare_a_worker_lost(self):
        job_id = self.silent_with_last_seen(-3600)
        self.tick()
        self.assertEqual(self.job_of(job_id)["state"], "running")

    def test_a_last_seen_in_the_future_is_taken_as_now(self):
        job_id = self.silent_with_last_seen(3600)
        for _ in range(4):
            self.tick()
        self.assertEqual(self.record()["workers"]["alpha"]["mark"], "lost")
        self.assertNotEqual(self.job_of(job_id)["worker"], "alpha")

    def test_a_slow_job_on_an_answering_worker_is_not_lost(self):
        self.timeouts = "answer=3,connect=3,call=10,rsync=10,tick=0.2,lost=1"
        self.worker("alpha", slow=True)
        job_id = self.submit(self.job("sleep 4\n"))
        job = self.until(job_id, ("counted", "waiting"), ticks=40)
        self.assertEqual((job["state"], job["worker"], job["attempts"]), ("counted", "alpha", 1))

    def test_a_unit_still_active_past_its_runtime_and_grace_counts_killed(self):
        self.timeouts = "answer=3,connect=3,call=10,rsync=10,tick=0.2,grace=1"
        self.worker("alpha", stuck=True)
        job_id = self.submit(self.job("sleep 30\n"), "--cpus", "1", "--memory", "1G", "--disk", "1G",
                             "--runtime", "1s")
        self.until(job_id, ("running",))
        time.sleep(2.5)
        done = self.tick()
        self.assertIn("still active past its RuntimeMaxSec", done.out)
        self.assertNotEqual((self.job_of(job_id)["state"], self.job_of(job_id)["attempts"]), ("running", 1))

    def disabled_mid_job(self):
        alpha = self.worker("alpha", cpus=6)
        beta = self.worker("beta", cpus=4)
        job_id = self.submit(self.job("sleep 3\necho done > out.txt\n"))
        self.until(job_id, ("running",))
        self.assertEqual(self.job_of(job_id)["worker"], "alpha")
        self.settings(alpha, disabled=True)
        mark = time.time()
        job = self.until(job_id, ("counted",))
        return alpha, beta, job, mark

    def test_enabled_false_mid_job_sends_only_ap_worker_info_and_the_job_runs_on_b(self):
        alpha, _, job, mark = self.disabled_mid_job()
        self.assertEqual(job["worker"], "beta")
        later = {e["remote"] for e in self.ssh_log(alpha) if e["time"] > mark}
        self.assertEqual(later, {"ap-worker-info"})

    def test_enabled_false_mid_job_sends_no_stop(self):
        alpha, _, _, mark = self.disabled_mid_job()
        stops = [e for e in self.log() if e["prog"] == "systemctl" and "stop" in e["argv"] and e["host"] == alpha]
        self.assertEqual(stops, [])


# ---- item 10: cancel

class Cancel(Base):
    def test_cancel_stops_the_unit_then_removes_the_folder(self):
        host = self.worker("alpha")
        job_id = self.submit(self.job("sleep 30\n"))
        self.until(job_id, ("running",))
        child = self.units(host)[job_id]["child"]
        done = self.pool("cancel", job_id)
        self.assertEqual(done.code, 0, done.out)
        self.assertEqual(self.job_of(job_id)["state"], "cancelled")
        self.assertEqual(self.units(host), {})
        self.wait_for(lambda: P.start_of(child) is None, seconds=3, what="the unit's end")
        self.assertFalse((self.home_of(host) / "jobs" / job_id).exists())

    def test_cancel_while_the_worker_is_silent_is_done_at_its_next_answer(self):
        self.timeouts = "answer=1,connect=1,call=10,rsync=10,tick=0.2"
        host = self.worker("alpha")
        job_id = self.submit(self.job("sleep 30\n"))
        self.until(job_id, ("running",))
        self.settings(host, mode="silent")
        done = self.pool("cancel", job_id)
        self.assertIn("does not answer", done.out)
        self.assertEqual(self.job_of(job_id)["state"], "cancelled")
        self.settings(host, mode="answer")
        self.tick()
        self.assertFalse((self.home_of(host) / "jobs" / job_id).exists())
        self.assertEqual(self.units(host), {})
        self.assertTrue((self.state / "orphans" / "alpha" / job_id / "run.sh").exists())


# ---- condition 3: what the pool keeps on the server

class Keeping(Base):
    def assert_gone(self, job_id):
        base = self.state / "jobs" / job_id
        self.assertFalse((base / "inputs").exists() or (base / "last").exists(), "inputs or last kept")

    def test_inputs_and_last_go_when_a_job_is_counted(self):
        self.worker("alpha")
        job_id = self.submit(self.job())
        self.until(job_id, ("counted",))
        self.assert_gone(job_id)
        self.assertTrue((self.state / "results" / job_id).exists())

    def test_inputs_and_last_go_when_a_job_failed(self):
        self.worker("alpha")
        job_id = self.submit(self.job("exit 3\n"))
        self.until(job_id, ("failed",))
        self.assert_gone(job_id)

    def test_inputs_and_last_go_when_a_job_is_cancelled(self):
        job_id = self.submit(self.job())
        self.pool("cancel", job_id)
        self.assert_gone(job_id)


# ---- item 11: the worker's disk

class Tidy(Base):
    def test_the_job_folder_is_gone_after_counting(self):
        host = self.worker("alpha")
        job_id = self.submit(self.job())
        self.until(job_id, ("counted",))
        self.assertFalse((self.home_of(host) / "jobs" / job_id).exists())

    def test_an_unknown_folder_in_jobs_is_fetched_into_orphans_and_removed(self):
        host = self.worker("alpha")
        stray = self.home_of(host) / "jobs" / "ap-20200101000000-abcdef"
        stray.mkdir(parents=True)
        (stray / "result.txt").write_text("kept\n")
        self.tick()
        self.assertFalse(stray.exists())
        self.assertEqual((self.state / "orphans" / "alpha" / stray.name / "result.txt").read_text(), "kept\n")

    def cache(self, host):
        cache = self.home_of(host) / "cache"
        for age, name in enumerate(("old", "middle", "new")):
            (cache / name).mkdir(parents=True)
            (cache / name / "data").write_bytes(b"d" * 150_000)
            (cache / name / ".ap-used").touch()
            os.utime(cache / name / ".ap-used", (1_000_000 + age * 1000,) * 2)
        return cache

    def test_over_budget_the_least_recently_used_entries_go_first(self):
        host = self.worker("alpha", disk_size=1_000_000)
        cache = self.cache(host)
        self.tick()
        self.assertEqual(sorted(os.listdir(cache)), ["new"])

    def test_podman_prune_comes_before_entries_are_removed(self):
        host = self.worker("alpha", disk_size=1_000_000)
        self.cache(host)
        self.tick()
        order = [("prune" if e["prog"] == "podman" and "prune" in e["argv"] else "rm")
                 for e in self.log() if (e["prog"] == "podman" and "prune" in e["argv"])
                 or (e["prog"] == "ssh" and e["remote"].startswith("cd cache && rm -rf"))]
        self.assertEqual(order[:2], ["prune", "rm"])

    def test_nothing_is_written_outside_jobs_and_cache(self):
        host = self.worker("alpha")
        home = self.home_of(host)
        (home / "notes.txt").write_text("the maintainer's\n")
        before = tree(home)
        job_id = self.submit(self.job("mkdir -p sub && echo x > sub/y\n"))
        self.until(job_id, ("counted",))
        self.tick()
        self.assertEqual(tree(home), before)


# ---- item 12: one connection only

class OneConnection(Base):
    def run_and_fall_back(self):
        self.worker("alpha")
        job_id = self.submit(self.job())
        self.until(job_id, ("counted",))
        (self.registry / "alpha.json").unlink()
        other = self.submit(self.job())
        self.until(other, ("counted",))

    def test_no_socket_and_only_ssh_rsync_sh_and_git_check_ignore(self):
        self.run_and_fall_back()
        events = self.audit()
        self.assertFalse([e for e in events if e["event"] != "popen"], "the pool opened a socket")
        programs = {os.path.basename(e["argv"][0]) for e in events if e["event"] == "popen"}
        self.assertLessEqual(programs, {"ssh", "rsync", "sh", "git"}, programs)

    def test_no_forwarding_and_clear_all_forwardings_in_every_ssh_argv(self):
        self.run_and_fall_back()
        for entry in self.ssh_log():
            argv = entry["argv"]
            self.assertIn("ClearAllForwardings=yes", argv)
            for word in argv:
                self.assertNotIn(word, ("-L", "-R", "-D", "-W", "-J", "-A", "-X", "-Y"))
                self.assertFalse(word.split("=")[0] in ("ProxyCommand", "ProxyJump", "ControlMaster",
                                                        "LocalForward", "RemoteForward", "DynamicForward"), word)

    def test_rsync_only_through_ssh(self):
        self.run_and_fall_back()
        for entry in self.audit():
            if entry["event"] == "popen" and os.path.basename(entry["argv"][0]) == "rsync":
                self.assertIn("-e", entry["argv"])
                self.assertFalse(any("rsync://" in word or "::" in word for word in entry["argv"]), entry["argv"])

    def test_no_variables_and_no_server_name_in_remote_commands(self):
        self.run_and_fall_back()
        name = socket.gethostname()
        for entry in self.log():
            if entry["prog"] == "systemd-run":
                self.assertFalse([w for w in entry["argv"] if w in ("-E", "--setenv") or w.startswith("Environment")])
            if entry["prog"] == "ssh":
                self.assertNotIn(name, entry["remote"])


# ---- item 13: nothing secret

class Secrets(Base):
    def refused(self, folder, *more):
        done = self.pool("submit", folder, *SIZES, *more, timeout=20)
        self.assertEqual(done.code, 2, done.out + done.err)
        self.assertIn("refused", done.out)
        self.assertFalse([e for e in self.log() if e["prog"] == "ssh"])
        return done

    def test_a_file_named_env_is_refused(self):
        self.refused(self.job(files={".env": "A=1\n"}))

    def test_a_file_ending_in_env_is_refused(self):
        self.refused(self.job(files={"x.env": "A=1\n"}))

    def test_a_path_through_a_credentials_folder_is_refused(self):
        self.refused(self.job(files={"credentials/notes.txt": "x\n"}))

    def test_a_file_named_like_a_private_key_is_refused(self):
        self.refused(self.job(files={"id_ed25519": "x\n"}))

    def test_a_private_key_block_is_refused(self):
        self.refused(self.job(files={"data.txt": "-----BEGIN OPENSSH " + "PRIVATE KEY-----\nabc\n"}))

    def test_a_github_token_is_refused(self):
        self.refused(self.job(files={"data.txt": "gh" + "p_" + "A1b2C3d4" * 5 + "\n"}))

    def test_a_model_api_key_is_refused(self):
        self.refused(self.job(files={"data.txt": "sk-" + "ant-api03-" + "Xy9" * 12 + "\n"}))

    def test_a_netrc_is_refused(self):
        self.refused(self.job(files={".netrc": "machine x\n"}))

    def test_a_git_credentials_file_is_refused(self):
        self.refused(self.job(files={".git-credentials": "x\n"}))

    def test_a_link_is_refused(self):
        folder = self.job()
        (folder / "here").symlink_to(folder / "run.sh")
        self.refused(folder)

    def test_a_pipe_is_refused(self):
        folder = self.job()
        os.mkfifo(folder / "fifo")
        self.refused(folder)

    def test_a_folder_inside_the_servers_private_configuration_is_refused(self):
        folder = self.job()
        target = self.home / ".config" / "agent-percent-private" / "job"
        target.parent.mkdir(parents=True)
        shutil.move(str(folder), str(target))
        self.refused(target)

    def test_a_folder_inside_ssh_is_refused(self):
        folder = self.job()
        target = self.home / ".ssh" / "job"
        target.parent.mkdir(parents=True)
        shutil.move(str(folder), str(target))
        self.refused(target)

    def test_a_variable_for_the_job_is_refused(self):
        self.refused(self.job(), "--env", "NAME=value")

    def test_a_token_in_the_pools_own_environment_never_reaches_the_worker(self):
        self.worker("alpha")
        value = "gh" + "p_" + "Z9" * 20
        env = self.env(GITHUB_TOKEN=value)
        job_id = self.submit(self.job("env > env.txt\n"))
        for _ in range(30):
            self.assertEqual(self.pool("tick", env=env).code, 0)
            if self.job_of(job_id)["state"] == "counted":
                break
            time.sleep(0.2)
        self.assertEqual(self.job_of(job_id)["state"], "counted")
        self.assertFalse([e for e in self.ssh_log() if e["sent"]], "a variable was sent over SSH")
        self.assertNotIn(value, (self.state / "results" / job_id / "env.txt").read_text())


# ---- item 14: no worker

class NoWorker(Base):
    def test_an_empty_registry_runs_a_light_job_on_the_server(self):
        done = self.pool("run", self.job(), *SIZES)
        self.assertEqual(done.code, 0, done.out)
        job_id = done.lines[0]
        self.assertEqual(done.out.count("no worker answers"), 1, done.out)
        self.assertIn(f"no worker answers: {job_id} runs on the server", done.out)
        self.assertEqual((self.state / "results" / job_id / "out.txt").read_text(), "hello\n")

    def test_all_workers_silent_runs_it_on_the_server_too(self):
        self.timeouts = "answer=1,connect=1,tick=0.2"
        self.worker("alpha", mode="silent")
        done = self.pool("run", self.job(), *SIZES)
        self.assertEqual(done.code, 0, done.out)
        self.assertIn("no worker answers", done.out)

    def test_a_heavy_job_without_the_slot_is_placed_nowhere(self):
        self.worker("alpha")
        job_id = self.submit(self.job(), *SIZES, "--heavy")
        done = self.tick()
        self.assertIn(f"{job_id}: waiting for the heavy slot", done.out)
        self.assertEqual(self.job_of(job_id)["state"], "waiting")
        self.assertEqual([e["remote"] for e in self.ssh_log() if "rsync" in e["remote"]], [])
        self.assertNotIn("systemd-run", [e["prog"] for e in self.log()])

    def test_a_heavy_job_with_the_slot_is_placed_on_the_worker(self):
        self.worker("alpha")
        job_id = self.submit(self.job(), *SIZES, "--heavy")
        self.tick("--heavy-slot", "held")
        self.assertEqual(self.job_of(job_id)["worker"], "alpha")

    def test_run_heavy_without_the_slot_ends_at_once_with_75(self):
        self.worker("alpha")
        done = self.pool("run", self.job(), *SIZES, "--heavy", timeout=15)
        self.assertEqual(done.code, 75, done.out)
        self.assertIn("waiting for the heavy slot", done.out)
        self.assertEqual({e["remote"] for e in self.ssh_log()}, set())

    def test_a_heavy_job_without_the_slot_does_not_run_on_the_server(self):
        job_id = self.submit(self.job(), *SIZES, "--heavy")
        done = self.tick()
        self.assertIn("waiting for the heavy slot", done.out)
        self.assertFalse((self.state / "jobs" / job_id / "server.json").exists())

    def test_a_heavy_job_with_the_slot_runs_on_the_server_when_no_worker_answers(self):
        job_id = self.submit(self.job(), *SIZES, "--heavy")
        self.until(job_id, ("counted",), more=("--heavy-slot", "held"))

    def test_a_restart_finds_a_server_job_by_its_pid_and_start_time(self):
        job_id = self.submit(self.job("sleep 30\n"))
        self.until(job_id, ("server",))
        held = self.state / "jobs" / job_id / "server.json"
        original = json.loads(held.read_text())
        kill(original["pid"])
        other = subprocess.Popen(["sleep", "60"], start_new_session=True)
        self.extra_pids.append(other)
        held.write_text(json.dumps({"pid": other.pid, "start": original["start"]}))
        self.tick()
        job = self.job_of(job_id)
        self.assertEqual(job["attempts"], 2, job)


# ---- item 15 and condition 4: no address, no worker's own name

class NoAddress(Base):
    def test_a_connect_timeout_message_shows_the_name_only(self):
        self.timeouts = "answer=3,connect=1"
        self.worker("alpha", mode="timeout")
        done = self.pool("workers")
        self.assertIn("alpha: no answer", done.out)

    def test_rsyncs_message_naming_user_and_host_shows_the_name_only(self):
        self.worker("alpha", rsync_refused=True)
        self.submit(self.job())
        done = self.tick()
        self.assertIn("alpha: rsync failed", done.out)

    def test_a_host_key_message_naming_an_address_in_brackets_is_redacted(self):
        self.worker("alpha", host="2001:db8::14", mode="hostkey", hostkey_for="2001:db8::99")
        done = self.pool("workers")
        self.assertIn("alpha: refused: No ED25519 host key is known for [<address>]:22", done.out)

    def test_an_unexpected_error_is_one_fixed_line(self):
        (self.tmp / "afile").write_text("x")
        done = self.pool("tick", env=self.env(AGENT_PERCENT_POOL_STATE=str(self.tmp / "afile" / "state")))
        self.assertEqual(done.code, 70)
        self.assertEqual(len(done.lines) + len(done.err.splitlines()), 1, done.out + done.err)
        self.assertNotIn("Traceback", done.out + done.err)

    def test_the_record_and_events_hold_names_only(self):
        host = self.worker("alpha")
        job_id = self.submit(self.job())
        self.until(job_id, ("counted",))
        for name in ("pool.json", "events.jsonl"):
            text = (self.state / name).read_text()
            self.assertNotIn(host, text)
            self.assertIn("alpha", text)

    def test_the_last_line_of_a_log_naming_the_host_is_redacted(self):
        host = self.worker("alpha")
        done = self.pool("run", self.job(f"echo 'cannot write to {host}: No space left on device' >&2\nexit 1\n"),
                         *SIZES)
        self.assertIn("the last line of its log: cannot write to alpha: No space left on device", done.out)

    def test_a_remote_stderr_naming_an_address_is_redacted(self):
        host = self.worker("alpha")
        job_id = self.submit(self.job("sleep 30\n"))
        self.until(job_id, ("running",))
        self.settings(host, stderr_says=f"cannot reach {host} from 203.0.113.5")
        done = self.tick()
        self.assertIn("alpha: poll failed (code 1): cannot reach alpha from <address>", done.out)

    def test_the_workers_own_name_is_never_shown(self):
        own = "privatepc" + "name"
        self.worker("alpha", name=own)
        done = self.pool("run", self.job(f"echo 'built on {own}'\nexit 1\n"), *SIZES)
        self.assertIn("the last line of its log: built on alpha", done.out)
        for name in ("pool.json", "events.jsonl"):
            self.assertNotIn(own, (self.state / name).read_text())
        self.assertNotIn(own, done.out)

    def test_an_orphan_folder_named_like_an_address_is_redacted(self):
        host = self.worker("alpha")
        (self.home_of(host) / "jobs" / "198.51.100.7").mkdir(parents=True)
        done = self.tick()
        self.assertIn("alpha: jobs/<address> is not the pool's now", done.out)


# ---- the lock, the timeouts and the read-file table

class Limits(Base):
    def test_a_second_pool_command_gets_pool_busy(self):
        self.submit(self.job())
        fd = os.open(self.state / "lock", os.O_RDWR)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            done = self.pool("tick")
        finally:
            os.close(fd)
        self.assertEqual(done.code, 75, done.out)
        self.assertIn("pool busy", done.out)

    def test_a_raising_timeout_override_is_refused_and_changes_nothing(self):
        lines = []
        saved = os.environ.get(P.OVERRIDE)
        os.environ[P.OVERRIDE] = "lost=60,answer=60"
        try:
            taken = P.timeouts(lines.append)
        finally:
            os.environ.pop(P.OVERRIDE)
            if saved is not None:
                os.environ[P.OVERRIDE] = saved
        self.assertEqual(taken, P.TIMEOUTS)
        self.assertEqual(len(lines), 1)
        self.assertIn("only lowers", lines[0])


FEEDINGS = ("bytes", "shape", "folder", "pipe", "link")


def feed(path, feeding, data_bytes, data_shape):
    """Puts one bad feeding where a file the pool reads stands."""
    P.remove_any(path)
    if feeding == "bytes":
        path.write_bytes(data_bytes)
    elif feeding == "shape":
        path.write_bytes(data_shape)
    elif feeding == "folder":
        path.mkdir()
    elif feeding == "pipe":
        os.mkfifo(path)
    else:
        path.symlink_to(path.parent / "nowhere" / "at-all")


class Files(Base):
    """Every file the pool reads, fed bad bytes, another shape, a folder, a pipe and a link to nowhere: it counts as
    missing, never a crash or a wait (the registry's are in Registry)."""

    def record_case(self, feeding):
        job_id = self.submit(self.job())
        shutil.copy(self.state / "pool.json", self.state / "pool.json.prev")
        feed(self.state / "pool.json", feeding, b"\xff\xfe{", b"[1, 2]")
        done = self.pool("status", timeout=10)
        self.assertEqual(done.code, 0, done.out)
        self.assertIn(job_id, done.out)

    def events_case(self, feeding):
        job_id = self.submit(self.job())
        feed(self.state / "events.jsonl", feeding, b"\xff\xfe\n", b'[1]\n"x"\n')
        done = self.pool("status", job_id, timeout=10)
        self.assertEqual(done.code, 0, done.out)
        self.assertIn("no history shown", done.out)

    def lock_case(self, feeding):
        self.submit(self.job())
        feed(self.state / "lock", feeding, b"\xff\xfe", b"x")
        done = self.pool("tick", timeout=10)
        self.assertEqual(done.code, 0, done.out)
        self.assertTrue((self.state / "lock").is_file() and not (self.state / "lock").is_symlink())
        self.assertFalse((self.state / "nowhere").exists(), "a link was followed")

    def pid_case(self, feeding):
        job_id = self.submit(self.job("sleep 30\n"))
        self.until(job_id, ("server",))
        held = self.state / "jobs" / job_id / "server.json"
        kill(json.loads(held.read_text())["pid"])
        time.sleep(0.2)
        feed(held, feeding, b"\xff\xfe", b"[1, 2]")
        done = self.pool("tick", timeout=10)
        self.assertEqual(done.code, 0, done.out)
        self.assertEqual(self.job_of(job_id)["attempts"], 2)

    def exit_case(self, feeding):
        host = self.worker("alpha")
        job_id = self.submit(self.job("true\n"))
        self.until(job_id, ("running",))
        self.wait_for(lambda: (self.home_of(host) / "jobs" / job_id / "EXIT").exists() and not self.units(host),
                      what="the job's end")
        feed(self.home_of(host) / "jobs" / job_id / "EXIT", feeding, b"\xff\n", b"300\n")
        done = self.pool("tick", timeout=20)
        self.assertEqual(done.code, 0, done.out)
        job = self.job_of(job_id)
        self.assertNotIn(job["state"], ("counted", "failed"), job)

    def log_case(self, feeding):
        host = self.worker("alpha")
        job_id = self.submit(self.job("exit 1\n"))
        self.until(job_id, ("running",))
        self.wait_for(lambda: (self.home_of(host) / "jobs" / job_id / "EXIT").exists() and not self.units(host),
                      what="the job's end")
        feed(self.home_of(host) / "jobs" / job_id / "log.txt", feeding,
             b"\xff\xfe\nwrite: No space left on device\n", b"a" * 10000 + b" No space left on device")
        done = self.pool("tick", timeout=20)
        self.assertEqual(done.code, 0, done.out)
        expected = "failed: no disk on alpha" if feeding in ("bytes", "shape") else "failed: exit 1"
        self.assertEqual(self.job_of(job_id)["verdict"], expected)

    def guard_case(self, feeding):
        copy = self.tmp / "tree"
        (copy / "infra" / "worker").mkdir(parents=True)
        (copy / "tools").mkdir()
        shutil.copy(POOL, copy / "infra" / "worker" / "pool.py")
        feed(copy / "tools" / "check_private.py", feeding, b"\xff\xfe", b"X = 1\n")
        done = self.pool("submit", self.job(), *SIZES, script=copy / "infra" / "worker" / "pool.py", timeout=10)
        self.assertEqual(done.code, 2, done.out)
        self.assertIn("tools/check_private.py", done.out)


for _file in ("record", "events", "lock", "pid", "exit", "log", "guard"):
    for _feeding in FEEDINGS:
        def _case(self, _file=_file, _feeding=_feeding):
            getattr(self, f"{_file}_case")(_feeding)
        _case.__name__ = f"test_{_file}_{_feeding}"
        setattr(Files, _case.__name__, _case)


# ---- items 16 and 17: CI and the documents

class Documents(unittest.TestCase):
    def test_ci_runs_this_file(self):
        text = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
        self.assertIn("\n  worker-pool:\n", text)
        self.assertIn("        run: python3 -B infra/worker/test_pool.py\n", text)

    def test_pool_md_holds_the_constants_of_pool_py(self):
        text = (HERE / "POOL.md").read_text()
        rows = dict(re.findall(r"^\| `([A-Z_]+)` \| ([0-9]+) \|", text, re.M))
        names = [name for name in dir(P) if name.isupper() and name.endswith(("_SECONDS", "_BYTES", "_PERCENT",
                                                                               "_ROUNDS", "ATTEMPTS", "_MOST"))]
        self.assertTrue(names)
        for name in names:
            self.assertIn(name, rows, f"{name} is not in POOL.md's table")
            self.assertEqual(int(rows[name]), getattr(P, name), name)

    def test_the_guide_is_unchanged(self):
        digest = hashlib.sha256((HERE / "README.md").read_bytes()).hexdigest()
        self.assertEqual(digest, GUIDE_SHA256)

    def test_infra_readme_architecture_and_status_name_the_pool(self):
        for path in ("infra/README.md", "docs/architecture.md", "STATUS.md"):
            text = (ROOT / path).read_text()
            self.assertIn("infra/worker/", text, path)
            self.assertIn("pool", text, path)

    def test_the_shape_of_install_worker_sh_is_what_the_pool_reads(self):
        script = P.text_of(P.read_regular(HERE / "install-worker.sh", 1 << 20))
        self.assertIsNotNone(script, "install-worker.sh cannot be read")
        worker = script.split('cat > "$ETC/worker.json" <<EOF\n')[1].split("\nEOF\n")[0]
        printf = re.search(r"printf '(\{\"worker\":%s,\"state\":.*?)\\n'", script)[1]
        worker = (worker.replace("$NAME", "w").replace("$WUSER", "apworker").replace("$WHOME", "/srv/apworker/home")
                  .replace("$DISK", "200G").replace("$CPUS", "6").replace("$MEM_HIGH", "12G")
                  .replace("$MEM_MAX", "16G").replace("$(uname -m)", "x86_64"))
        values = ["true", str(200 * GIB), str(50 * GIB), str(150 * GIB), str(12 * GIB), "0.1,0.2,0.3", "100",
                  "false"]
        out = printf.replace("%s", worker, 1)
        for value in values:
            out = out.replace("%s", value, 1)
        info = P.worker_info(out.encode())
        self.assertIsNotNone(info)
        self.assertEqual((info.cpus, info.memory_max, info.free, info.enabled), (6, 16 * GIB, 150 * GIB, True))


if __name__ == "__main__":
    unittest.main(verbosity=1)
