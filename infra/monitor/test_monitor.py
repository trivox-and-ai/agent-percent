"""Checks of the resource monitor (AP-40). Fake probes and a fake container daemon; temporary folders for the state,
the films, the scratch root and an "other project"; a local stand-in for ntfy. Nothing real is measured, pruned,
restarted or deleted."""
import copy
import http.server
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(REPO / "tools")]
import check_private  # noqa: E402
import monitor  # noqa: E402

GB = 10 ** 9
DAY = 86400
START = 1_800_000_000.0
# Known test values of every kind that must never leave the monitor; in pieces, because this file is scanned too.
PRIVATE = {
    "host name": "ap40" + "hostqz",
    "address": "10.77" + ".31.9",
    "port": ":47" + "113",
    "login": "ap40" + "loginqz",
    "path": "/ho" + "me/ap40userqz/secret.txt",
    "unit": "ap40-unit" + "-qz",
    "container": "ap40-box" + "-qz",
    "error": "Trace" + "back ap40-errorqz",
    "token": "ghp_" + "Ab3" * 12,
}
LEAK = " ".join(PRIVATE.values())


class Fake(monitor.Probes):
    """The system as a table. Free space rises by what is deleted in the temporary tree (one byte counts as a
    megabyte) and by what the fake daemon prunes."""

    SCALE = 10 ** 6

    def __init__(self, box):
        self.t = START
        self.box = box
        self.disks = {}      # path -> [total, free]
        self.devs = {}       # path -> a device number other than the real one
        self.trees = {}      # path -> the tree whose deletions count as freed space there
        self.initial = {}
        self.pruned = 0
        self.image_bytes = self.cache_bytes = 0
        self.mem = (2_000_000, 4_000_000)
        self.load = 1.0
        self.unit = "inactive"
        self.page_ok = True
        self.cgroup = None   # (usage_usec, memory bytes) of the game's container, or None
        self.agent = False
        self.rootless = True
        self.socket_ok = True
        self.calls = []
        self.du_paths = []
        self.restarts = 0
        self.fail = {}       # probe name -> exception text to raise

    def tree_size(self, roots):
        total = 0
        for root in [roots] if isinstance(roots, str) else roots:
            for folder, _, files in os.walk(root):
                for name in files:
                    try:
                        total += os.lstat(os.path.join(folder, name)).st_size
                    except OSError:
                        pass
        return total

    def watch(self, path, total, free, tree=None, dev=None):
        self.disks[path] = [total, free]
        self.trees[path] = tree or path
        self.initial[path] = self.tree_size(self.trees[path])
        if dev is not None:
            self.devs[path] = dev

    def raise_if(self, name):
        if name in self.fail:
            raise OSError(self.fail[name])

    def now(self):
        return self.t

    def statvfs(self, path):
        self.raise_if("disk")
        total, free = self.disks[path]
        freed = (self.initial[path] - self.tree_size(self.trees[path])) * self.SCALE
        if path == self.box.home:
            freed += self.pruned
        return {"total": total, "free": free + freed, "dev": self.devs.get(path, os.stat(path).st_dev)}

    def dev(self, path):
        return self.devs.get(path, os.stat(path).st_dev)

    def meminfo(self):
        self.raise_if("memory")
        return self.mem

    def load15(self):
        self.raise_if("load")
        return self.load

    def unit_state(self, unit):
        self.calls.append(("unit", unit))
        return self.unit

    def page(self, url, timeout):
        self.raise_if("page")
        return self.page_ok

    def restart(self, unit):
        self.restarts += 1
        self.raise_if("restart")
        return True

    def socket_owned(self):
        return self.socket_ok

    def docker(self, args, timeout=120):
        self.calls.append(("docker", tuple(args)))
        self.raise_if("docker")
        if args[0] == "info":
            options = '["name=seccomp","name=rootless"]' if self.rootless else '["name=seccomp"]'
            return 0, f"{options}\t{self.box.home}\n"
        if args[:2] == ["image", "prune"]:
            self.pruned += self.image_bytes
            return 0, "Deleted Images:\ndeleted: sha256:aaaa\ndeleted: sha256:bbbb\nTotal reclaimed space: 1GB\n"
        if args[:2] == ["builder", "prune"]:
            self.pruned += self.cache_bytes
            return 0, "ID\t\tRECLAIMABLE\tSIZE\nabcdef123456\ttrue\t1GB\nTotal:\t1GB\n"
        if args[:2] == ["system", "df"]:
            return 0, "Images\t1.718GB\nContainers\t0B\nLocal Volumes\t0B\nBuild Cache\t1.628GB\n"
        return 1, ""

    def daemon_cpu(self):
        return 0.0

    def read(self, path):
        if self.cgroup is None:
            raise FileNotFoundError(path)
        return f"usage_usec {self.cgroup[0]}\nuser_usec 1\n" if path.endswith("cpu.stat") else f"{self.cgroup[1]}\n"

    def lab_cgroup(self, container):
        self.calls.append(("docker", ("inspect", container)))
        return "/sys/fs/cgroup/fake" if self.cgroup is not None else None

    def agent_running(self, pidfile):
        return self.agent

    def du(self, path):
        self.du_paths.append(str(path))
        return self.tree_size(path)


class Box:
    """A temporary world: a main filesystem with the checkouts and an "other project", a small scratch filesystem
    with the user's scratch root, the state folder and the topic file."""

    def __init__(self, folder, config_text=None):
        self.root = Path(folder)
        self.home = str(self.root / "home")
        self.scratch = str(self.root / "scratch")
        self.checkout = self.root / "home" / "work" / "agent-percent"
        self.results = self.checkout / "services" / "runner" / "results"
        self.films = self.results / "films"
        self.other = self.root / "home" / "other-project"
        self.scratch_root = self.root / "scratch" / "claude-root"
        self.state = self.root / "state"
        self.topic = self.root / "topic"
        for folder in (self.films, self.other, self.scratch_root / "project", self.checkout / "runs",
                       self.checkout / "admin" / "requests"):
            folder.mkdir(parents=True)
        os.chmod(self.scratch_root, 0o700)
        (self.other / "precious.txt").write_text("not ours")
        if config_text is None:
            config = monitor.load_config()
        else:
            path = self.root / "thresholds.toml"
            path.write_text(config_text)
            config = monitor.load_config(path)
        config["filesystems"]["main"]["path"] = self.home
        config["filesystems"]["scratch"]["path"] = self.scratch
        config["show"]["checkout"] = str(self.checkout)
        config["parts"]["checkouts"] = [str(self.root / "home" / "work" / "agent-percent*")]
        config["cleanup"]["scratch_roots"] = [str(self.scratch_root)]
        self.config = config
        self.probes = Fake(self)
        self.probes.watch(self.home, 38 * GB, 20 * GB)
        self.probes.watch(self.scratch, int(1.9 * GB), int(1.6 * GB), dev=os.stat(self.scratch).st_dev + 1)
        self.out = io.StringIO()

    def monitor(self):
        return monitor.Monitor(self.config, self.state, self.probes, topic_file=self.topic, out=self.out)

    def run(self, minutes=1):
        """Runs once, then moves the clock on."""
        reading = self.monitor().run()
        self.probes.t += minutes * 60
        return reading

    def state_json(self):
        return json.loads((self.state / "state.json").read_text())

    def set_main(self, used_percent, free=None):
        total = 38 * GB
        self.probes.disks[self.home] = [total, free if free is not None else int(total * (100 - used_percent) / 100)]

    def old(self, path, days=3):
        stamp = self.probes.t - days * DAY
        for folder, folders, files in os.walk(path):
            for name in folders + files:
                os.utime(os.path.join(folder, name), (stamp, stamp), follow_symlinks=False)
        os.utime(path, (stamp, stamp), follow_symlinks=False)

    def outputs(self):
        """Every text the monitor wrote or would show, but its private state file."""
        texts = {}
        for path in self.state.rglob("*"):
            if path.is_file() and path.name != "state.json":
                texts[str(path.relative_to(self.state))] = path.read_text()
        texts["brief"] = self.monitor().brief()
        texts["stdout"] = self.out.getvalue()
        for path in (self.checkout / "admin" / "requests").glob("*.md"):
            texts[f"request {path.name}"] = path.read_text()
        return texts


class StandIn:
    """A local ntfy: records what it receives and answers with a chosen status."""

    def __init__(self, status=200):
        received = self.received = []
        stand_in = self
        self.status = status

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
                received.append({"path": self.path, "headers": dict(self.headers.items()), "body": body})
                self.send_response(stand_in.status)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class Case(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.box = Box(self.folder.name)
        values = Path(self.folder.name, "private-list")  # the scan reads this list, never the maintainer's
        values.write_text("ap40neverseen\n")
        patch = mock.patch.object(check_private, "LIST", values)
        patch.start()
        self.addCleanup(patch.stop)

    def tearDown(self):
        self.folder.cleanup()

    def with_film(self, name, days=3, size=1000):
        path = self.box.films / name
        path.write_bytes(b"f" * size)
        self.box.old(path, days)
        return path

    def published(self, names):
        (self.box.films / "published.json").write_text(json.dumps(names))


class Measuring(Case):
    def test_a_reading_has_every_field(self):
        box = self.box
        box.probes.unit, box.probes.cgroup = "active", (1_000_000, 50_000_000)
        box.run()
        box.probes.cgroup = (13_000_000, 50_000_000)
        reading = box.monitor().run()
        for field in ("fs", "mem_avail_pct", "load15", "lab_pct", "show_on", "page_ok", "cost"):
            self.assertIn(field, reading)
        self.assertEqual(set(reading["fs"]), {"main", "scratch"})
        self.assertEqual(reading["lab_pct"], 20.0)  # 12 s of processor in 60 s
        first = json.loads((box.state / "readings.jsonl").read_text().splitlines()[0])
        self.assertEqual(set(first["parts"]), {"images", "build_cache", "checkouts", "results", "runs", "films",
                                               "scratch"})
        self.assertEqual(first["parts"]["images"], 1_718_000_000)

    def test_no_model_is_called(self):
        checks = {"test_monitor.py", "seen_to_fail.py"}  # these two name a model client on purpose
        code = "\n".join(path.read_text() for path in HERE.glob("*.py") if path.name not in checks)
        self.assertNotRegex(code, r"(?i)import\s+(anthropic|openai)|api\.anthropic|/v1/messages|claude\s+-p")

    def test_costly_probes_run_every_fifteen_minutes_only(self):
        box = self.box
        runs = [box.run(minutes=1) for _ in range(16)]
        costly = [i for i, reading in enumerate(runs) if "parts" in reading["probes"]]
        self.assertEqual(costly, [0, 15])
        self.assertTrue(all("disk" in r["probes"] and "memory" in r["probes"] and "load" in r["probes"] for r in runs))

    def test_nothing_outside_the_project_is_walked(self):
        box = self.box
        os.symlink(box.other, box.root / "home" / "work" / "agent-percent-link")
        (box.root / "home" / "work" / "agent-percent-b").mkdir()
        box.run()
        self.assertTrue(box.probes.du_paths)
        for path in box.probes.du_paths:
            self.assertFalse(os.path.realpath(path).startswith(str(box.other)), "the other project was walked")
        self.assertIn(str(box.root / "home" / "work" / "agent-percent-b"), box.probes.du_paths)

    def test_the_unit_runs_as_the_user_with_low_priority(self):
        service = (HERE / "agent-percent-monitor.service").read_text()
        timer = (HERE / "agent-percent-monitor.timer").read_text()
        self.assertNotRegex(service, r"(?m)^User=|^Group=|sudo")
        self.assertRegex(service, r"(?m)^Type=oneshot$")
        self.assertRegex(service, r"(?m)^Nice=10$")
        self.assertRegex(service, r"(?m)^IOSchedulingClass=idle$")
        self.assertRegex(timer, r"(?m)^OnCalendar=minutely$")
        self.assertRegex(timer, r"(?m)^Persistent=true$")
        self.assertRegex(timer, r"(?m)^WantedBy=timers.target$")


class Levels(Case):
    def test_levels_come_from_the_configuration_file(self):
        self.box.set_main(82)
        self.box.run()
        self.assertNotIn("disk:main", self.box.state_json()["alarms"])
        text = (HERE / "thresholds.toml").read_text().replace("warning_percent = 85", "warning_percent = 80", 1)
        with tempfile.TemporaryDirectory() as folder:
            box = Box(folder, text)
            box.set_main(82)
            box.run()
            self.assertEqual(box.state_json()["alarms"]["disk:main"]["level"], "warning")

    def test_a_small_filesystem_has_no_absolute_level(self):
        # Decision condition 1: 1.9 GB at 15 % used is fine; the 3 GB level of the main disk does not apply there.
        box = self.box
        box.run()
        state = box.state_json()
        self.assertEqual(state["alarms"], {})
        self.assertNotIn("hold", state)
        self.assertEqual(box.monitor().allows_build(), 0)

    def test_the_scratch_filesystem_does_not_hold_builds(self):
        box = self.box
        box.probes.disks[box.scratch] = [int(1.9 * GB), int(0.05 * GB)]
        box.run()
        state = box.state_json()
        self.assertEqual(state["alarms"]["disk:scratch"]["level"], "critical")
        self.assertNotIn("hold", state)

    def test_an_alarm_opens_rises_and_clears(self):
        box = self.box
        box.set_main(86)
        box.run()
        alarm = box.state_json()["alarms"]["disk:main"]
        self.assertEqual((alarm["level"], alarm["threshold"], alarm["since"]), ("warning", 85, START))
        self.assertIn("watched", alarm["action"])
        box.set_main(93)
        box.run()
        alarm = box.state_json()["alarms"]["disk:main"]
        self.assertEqual((alarm["level"], alarm["threshold"], alarm["since"]), ("critical", 92, START))
        self.assertIn("held", alarm["action"])
        box.set_main(50)
        box.run()
        self.assertEqual(box.state_json()["alarms"], {})
        events = [json.loads(line.split(" ", 1)[1]) for line in (box.state / "alarms.log").read_text().splitlines()
                  if line.split(" ", 1)[1].startswith("{")]
        self.assertEqual([e["event"] for e in events], ["opened", "raised", "cleared"])
        self.assertEqual(events[-1]["level_was"], "critical")
        self.assertIn("value", events[-1])

    def test_the_pace_of_the_last_hours_warns_early(self):
        box = self.box
        for step in range(8):  # 70 % to 77 % used in seven hours: critical at 92 % within a day
            box.set_main(70 + step)
            box.run(minutes=60)
        alarm = box.state_json()["alarms"]["disk:main"]
        self.assertEqual(alarm["level"], "warning")
        self.assertTrue(alarm["pace"])

    def test_memory_warns_after_five_low_readings(self):
        box = self.box
        box.probes.mem = (300_000, 4_000_000)
        for _ in range(4):
            box.run()
        self.assertNotIn("memory", box.state_json()["alarms"])
        box.run()
        self.assertEqual(box.state_json()["alarms"]["memory"]["level"], "warning")

    def test_the_resting_game_warns_above_a_quarter_core(self):
        box = self.box
        box.probes.unit = "active"
        usage = 0
        for _ in range(11):
            box.probes.cgroup = (usage, 10 ** 8)
            usage += 18_000_000  # 30 % of one core
            box.run()
        self.assertEqual(box.state_json()["alarms"]["lab"]["level"], "warning")
        box.probes.agent = True  # the agent thinks: the level does not apply
        box.probes.cgroup = (usage, 10 ** 8)
        box.run()
        self.assertEqual(box.state_json()["alarms"]["lab"]["level"], "warning")


class Hold(Case):
    def test_at_critical_builds_are_refused_until_below_warning(self):
        box = self.box
        box.set_main(95)
        box.run()
        monitor_ = box.monitor()
        self.assertEqual(monitor_.allows_build(), 1)
        self.assertIn("No image is built", box.out.getvalue())
        self.assertTrue((box.results / "disk-hold").exists())
        box.set_main(88)  # below critical, above warning: still held
        box.run()
        self.assertEqual(box.monitor().allows_build(), 1)
        box.set_main(80)
        box.run()
        self.assertEqual(box.monitor().allows_build(), 0)
        self.assertFalse((box.results / "disk-hold").exists())

    def test_the_marker_comes_back_after_the_results_are_put_away(self):
        # Decision condition 6: `show forget` moves the results folder away; the next run writes the marker again.
        box = self.box
        box.set_main(95)
        box.run()
        box.results.rename(box.results.with_name("results-put-away"))
        box.run()
        self.assertTrue((box.results / "disk-hold").exists())

    def test_the_command_line_refuses_too(self):
        box = self.box
        box.set_main(95)
        box.run()
        env = dict(os.environ, AGENT_PERCENT_MONITOR_STATE=str(box.state))
        done = subprocess.run([sys.executable, str(HERE / "monitor.py"), "allows-build"], capture_output=True,
                              text=True, env=env)
        self.assertEqual(done.returncode, 1)


class CleanUp(Case):
    def critical_world(self):
        """The main disk at 95 % (1.9 GB free); the clean-up must free about 2.1 GB to be 1 GB below critical."""
        box = self.box
        box.set_main(95)
        self.published(["record.lmp", "linked.lmp"])
        self.with_film("record.lmp", days=30)
        self.with_film("linked.lmp", days=20)
        self.with_film("old-unpublished.lmp", days=10, size=1200)
        self.with_film("new-unpublished.lmp", days=5)
        os.symlink(box.other / "precious.txt", box.films / "link.lmp")
        old = box.scratch_root / "project" / "old-session"
        old.mkdir()
        (old / "notes").write_bytes(b"s" * 1000)
        box.old(old, days=2)
        fresh = box.scratch_root / "project" / "fresh-session"
        fresh.mkdir()
        (fresh / "notes").write_bytes(b"s" * 1000)
        box.old(fresh, days=0.1)
        os.symlink(box.other, box.scratch_root / "project" / "link-session")
        box.old(box.scratch_root / "project" / "link-session", days=5)
        # The scratch root lies on the main disk in this world, so that the main disk's clean-up may use it.
        box.probes.trees[box.home] = [box.home, str(box.scratch_root)]
        box.probes.initial[box.home] = box.probes.tree_size(box.probes.trees[box.home])
        return box

    def cleanup_log(self):
        return [json.loads(line.split(" ", 1)[1]) for line in (self.box.state / "cleanup.log").read_text().splitlines()]

    def test_the_clean_up_keeps_what_it_must(self):
        box = self.critical_world()
        box.run()
        for kept in ("record.lmp", "linked.lmp", "new-unpublished.lmp", "link.lmp"):
            self.assertTrue(os.path.lexists(box.films / kept), kept)
        self.assertFalse((box.films / "old-unpublished.lmp").exists())
        self.assertFalse((box.scratch_root / "project" / "old-session").exists())
        self.assertTrue((box.scratch_root / "project" / "fresh-session").exists())
        self.assertTrue(os.path.lexists(box.scratch_root / "project" / "link-session"))
        self.assertEqual((box.other / "precious.txt").read_text(), "not ours")

    def test_regenerable_things_go_first_and_it_stops_when_enough(self):
        box = self.critical_world()
        box.probes.image_bytes = int(1.5 * GB)
        box.probes.cache_bytes = int(1.5 * GB)
        box.run()
        commands = [c[1][:2] for c in box.probes.calls if c[0] == "docker" and c[1][0] in ("info", "image", "builder")]
        self.assertEqual(commands, [("info", "--format"), ("image", "prune"), ("builder", "prune")])
        builder = next(c[1] for c in box.probes.calls if c[1][:2] == ("builder", "prune"))
        self.assertEqual(builder, ("builder", "prune", "--force", "--filter", "until=24h"))
        self.assertTrue((box.films / "old-unpublished.lmp").exists())
        self.assertTrue((box.scratch_root / "project" / "old-session").exists())
        self.assertEqual(list(self.cleanup_log()[0]["kinds"]), ["images", "build cache"])

    def test_the_clean_up_is_recorded_without_paths(self):
        box = self.critical_world()
        box.run()
        entry = self.cleanup_log()[0]
        self.assertEqual(entry["kinds"]["films"], {"count": 1, "bytes": 1200})
        self.assertEqual(entry["kinds"]["scratch"], {"count": 1, "bytes": 1000})
        self.assertGreater(entry["skipped"], 0)
        self.assertNotIn(str(box.root), (box.state / "cleanup.log").read_text())
        self.assertIn("freed", box.state_json()["alarms"]["disk:main"]["action"])

    def test_without_the_published_list_no_film_is_deleted(self):
        # Decision condition 2.
        box = self.critical_world()
        (box.films / "published.json").unlink()
        box.run()
        for name in ("record.lmp", "linked.lmp", "old-unpublished.lmp", "new-unpublished.lmp"):
            self.assertTrue((box.films / name).exists(), name)
        self.assertIn("films were not cleaned", box.state_json()["alarms"]["disk:main"]["action"])

    def test_an_unreadable_published_list_keeps_every_film(self):
        box = self.critical_world()
        (box.films / "published.json").write_text("{not json")
        box.run()
        self.assertTrue((box.films / "old-unpublished.lmp").exists())

    def test_a_scratch_root_others_can_write_is_skipped(self):
        # Decision condition 3.
        box = self.critical_world()
        os.chmod(box.scratch_root, 0o777)
        box.run()
        self.assertTrue((box.scratch_root / "project" / "old-session").exists())

    def test_nothing_on_another_filesystem_is_deleted(self):
        # Decision condition 3: the main disk is critical, but these files are on another device.
        box = self.critical_world()
        box.probes.devs[box.home] = os.stat(box.home).st_dev + 7
        box.run()
        self.assertTrue((box.films / "old-unpublished.lmp").exists())
        self.assertTrue((box.scratch_root / "project" / "old-session").exists())

    def test_no_prune_on_a_daemon_that_is_not_the_users_rootless_one(self):
        # Decision condition 4.
        for setting in ("rootless", "socket_ok"):
            with self.subTest(setting):
                with tempfile.TemporaryDirectory() as folder:
                    self.box = box = Box(folder)
                    setattr(box.probes, setting, False)
                    box.set_main(95)
                    box.run()
                    self.assertFalse([c for c in box.probes.calls if "prune" in c[1]])

    def test_not_enough_goes_to_a_person_and_deletes_nothing_else(self):
        box = self.critical_world()
        self.published(["record.lmp", "linked.lmp", "old-unpublished.lmp", "new-unpublished.lmp"])
        box.set_main(99)
        box.run()
        box.run()
        alarm = box.state_json()["alarms"]["disk:main"]
        self.assertTrue(alarm["human"])
        self.assertEqual([p.name for p in (box.state / "outbox").glob("*.md")], ["disk-main.md"])
        self.assertEqual((box.other / "precious.txt").read_text(), "not ours")
        self.assertTrue((box.films / "record.lmp").exists())

    def test_load_and_memory_of_the_other_project_go_to_a_person(self):
        box = self.box
        box.probes.mem = (200_000, 4_000_000)
        box.probes.load = 12.0
        box.probes.unit, box.probes.cgroup = "active", (0, 50_000_000)
        for _ in range(5):
            box.run()
        alarms = box.state_json()["alarms"]
        self.assertTrue(alarms["memory"]["human"] and alarms["load"]["human"])
        self.assertEqual(sorted(p.name for p in (box.state / "outbox").glob("*.md")), ["load.md", "memory.md"])
        self.assertFalse([c for c in box.probes.calls if "prune" in c[1]])
        self.assertFalse((box.state / "cleanup.log").exists())

    def test_the_games_own_load_is_not_sent_to_a_person(self):
        box = self.box
        box.probes.load = 9.0
        box.probes.unit, box.probes.agent = "active", True
        usage = 0
        for _ in range(3):
            box.probes.cgroup = (usage, 50_000_000)
            usage += 300_000_000  # five cores' worth a minute: the load is the game's
            box.run()
        self.assertFalse(box.state_json()["alarms"]["load"]["human"])


class Page(Case):
    def test_the_show_is_restarted_once_then_a_person_is_asked(self):
        box = self.box
        box.probes.unit, box.probes.page_ok = "active", False
        box.run()
        self.assertEqual(box.probes.restarts, 0)
        box.run()
        self.assertEqual(box.probes.restarts, 1)
        self.assertIn("restarted once", box.state_json()["alarms"]["page"]["action"])
        for _ in range(6):
            box.run()
        self.assertEqual(box.probes.restarts, 1)
        self.assertTrue(box.state_json()["alarms"]["page"]["human"])
        self.assertEqual([p.name for p in (box.state / "outbox").glob("*.md")], ["page.md"])
        box.probes.page_ok = True
        box.run()
        self.assertNotIn("page", box.state_json()["alarms"])

    def test_a_show_stopped_on_purpose_is_no_alarm(self):
        box = self.box
        box.probes.unit, box.probes.page_ok = "inactive", False
        for _ in range(3):
            box.run()
        self.assertEqual(box.state_json()["alarms"], {})
        self.assertEqual(box.probes.restarts, 0)


class Brief(Case):
    def test_the_brief_lists_requests_first_then_alarms(self):
        box = self.box
        box.set_main(99)
        box.run()
        text = box.monitor().brief()
        lines = text.splitlines()
        self.assertIn("1 open alarm(s), push off", lines[0])
        self.assertIn("outbox", lines[1])
        self.assertIn("disk critical since", lines[2])
        self.assertIn("level 92 % used", lines[2])

    def test_a_quiet_server_says_nothing(self):
        self.box.run()
        self.assertEqual(self.box.monitor().brief(), "")

    def test_a_monitor_that_stopped_is_named(self):
        box = self.box
        box.run()  # the clock moves one minute on
        box.probes.t += 3540
        self.assertIn("has not run for 60 minutes", box.monitor().brief())

    def test_no_state_means_silence(self):
        # Decision condition 7: on another machine there is no state folder.
        self.assertEqual(self.box.monitor().brief(), "")

    def test_the_session_hook_never_gets_in_the_way(self):
        settings = json.loads((REPO / ".claude" / "settings.json").read_text())
        command = settings["hooks"]["SessionStart"][0]["hooks"][0]["command"]
        self.assertIn('[ ! -f "$f" ] ||', command)
        for state in (self.box.state, "/nonexistent-ap40"):
            env = dict(os.environ, CLAUDE_PROJECT_DIR=str(REPO), AGENT_PERCENT_MONITOR_STATE=str(state))
            done = subprocess.run(["sh", "-c", command], capture_output=True, text=True, env=env)
            self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "", ""))
        with tempfile.TemporaryDirectory() as folder:  # a broken monitor is silent too
            Path(folder, "infra", "monitor").mkdir(parents=True)
            Path(folder, "infra", "monitor", "monitor.py").write_text("raise SystemExit(3)\n")
            env = dict(os.environ, CLAUDE_PROJECT_DIR=folder)
            done = subprocess.run(["sh", "-c", command], capture_output=True, text=True, env=env)
            self.assertEqual(done.returncode, 0)


class Requests(Case):
    def test_one_request_per_condition(self):
        box = self.box
        box.set_main(99)
        for _ in range(3):
            box.run()
        self.assertEqual(len(list((box.state / "outbox").glob("*.md"))), 1)
        box.set_main(50)
        box.run()
        box.set_main(99)
        box.run()  # reopened: a line in the same text, not a second text
        texts = list((box.state / "outbox").glob("*.md"))
        self.assertEqual(len(texts), 1)
        self.assertIn("- seen again:", texts[0].read_text())

    def test_filing_twice_leaves_one_file(self):
        # Decision condition 5.
        box = self.box
        box.set_main(99)
        box.run()
        requests = box.checkout / "admin" / "requests"
        self.assertEqual(box.monitor().file_requests(box.checkout), 0)
        self.assertEqual(box.monitor().file_requests(box.checkout), 0)
        self.assertEqual(len(list(requests.glob("*.md"))), 1)
        (box.state / "filed" / "disk-main.md").replace(box.state / "outbox" / "disk-main.md")  # a stray second text
        box.monitor().file_requests(box.checkout)
        self.assertEqual(len(list(requests.glob("*.md"))), 1)
        self.assertIn("already open", box.out.getvalue())
        box.set_main(50)
        box.run()
        box.set_main(99)
        box.run()
        self.assertEqual(list((box.state / "outbox").glob("*.md")), [])  # filed and open: no second text

    def test_the_request_follows_the_template(self):
        box = self.box
        box.set_main(99)
        box.run()
        text = next((box.state / "outbox").glob("*.md")).read_text()
        template = monitor.TEMPLATE.read_text()
        keys = lambda t: re.findall(r"(?m)^(\w+):", t.split("\n---\n")[0])  # noqa: E731
        self.assertEqual(keys(text), keys(template))
        self.assertEqual(re.findall(r"(?m)^## (.+)$", text)[:5], re.findall(r"(?m)^## (.+)$", template))
        self.assertIn("kind: server", text)
        self.assertIn("status: open", text)
        self.assertEqual(check_private.Scan().found(text), [])

    def test_the_template_knows_the_server_kind(self):
        self.assertRegex(monitor.TEMPLATE.read_text(), r"kind:.*\| server")


class Private(Case):
    def test_no_private_value_reaches_any_output(self):
        box = self.box
        with _StandIn() as stand_in:
            box.config["push"]["base"] = stand_in.url
            box.topic.write_text("ap40-test-topic")
            os.chmod(box.topic, 0o600)
            box.config["show"]["unit"] = PRIVATE["unit"]
            box.config["show"]["container"] = PRIVATE["container"]
            box.probes.fail = {"memory": LEAK, "load": LEAK, "page": LEAK, "restart": LEAK}
            box.probes.unit = "failed"  # meant to be on: the page is checked, fails with the text, is restarted
            box.set_main(99)
            box.probes.disks[box.scratch] = [int(1.9 * GB), int(0.01 * GB)]
            (box.scratch_root / "project" / PRIVATE["host name"]).mkdir()
            box.old(box.scratch_root / "project" / PRIVATE["host name"])
            self.with_film(PRIVATE["host name"] + ".lmp")
            for _ in range(4):
                box.run()
            box.probes.fail["docker"] = LEAK
            box.set_main(50)
            box.run()
            box.monitor().file_requests(box.checkout)
            texts = box.outputs()
            texts.update({f"push {i}": json.dumps(m) for i, m in enumerate(stand_in.received)})
        self.assertGreater(len(stand_in.received), 2)
        self.assertTrue(any(name.startswith("request") for name in texts))
        with tempfile.NamedTemporaryFile("w", suffix=".txt") as values:
            values.write("\n".join(PRIVATE.values()) + "\n")
            values.flush()
            with mock.patch.object(check_private, "LIST", Path(values.name)):
                scan = check_private.Scan()
            for place, text in texts.items():
                for kind, value in PRIVATE.items():
                    self.assertNotIn(value, text, f"{kind} reached {place}")
                self.assertEqual(scan.found(text), [], place)
        for item in stand_in.received:  # decision condition 8: a neutral client
            self.assertEqual(set(item["headers"]), {"Host", "Title", "User-Agent", "Content-Type", "Content-Length"})
            self.assertEqual(item["headers"]["User-Agent"], "agent-percent-monitor")
        for place, text in texts.items():
            if not place.startswith("push"):
                self.assertNotIn("ap40-test-topic", text, place)

    def test_a_message_takes_only_its_fields(self):
        self.assertEqual(monitor.message("disk", "critical", 93.4, START),
                         ("Agent% disk: critical", "93 % used, 08:00 UTC"))
        self.assertEqual(monitor.message("page", "critical", 0, START)[1], "down since 08:00 UTC")
        for bad in (("disk " + LEAK, "critical", 1, START), ("disk", LEAK, 1, START), ("disk", "warning", LEAK, START),
                    ("disk", "warning", float("nan"), START), ("disk", "warning", 1, LEAK)):
            with self.assertRaises(ValueError):
                monitor.message(*bad)


class _StandIn(StandIn):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class Push(Case):
    def start(self, status=200):
        stand_in = _StandIn(status)
        self.addCleanup(stand_in.close)
        self.box.config["push"]["base"] = stand_in.url
        self.box.topic.write_text("ap40-test-topic\n")
        os.chmod(self.box.topic, 0o600)
        return stand_in

    def test_one_message_per_change_of_state(self):
        stand_in, box = self.start(), self.box
        box.set_main(86)
        box.run()
        box.run()
        box.set_main(93)
        box.run()
        box.run()
        box.set_main(50)
        box.run()
        box.run()
        titles = [m["headers"]["Title"] for m in stand_in.received]
        self.assertEqual(titles, ["Agent% disk: warning", "Agent% disk: critical", "Agent% disk: back to normal"])
        self.assertTrue(all(m["path"] == "/ap40-test-topic" for m in stand_in.received))
        self.assertIn("push on", (box.set_main(99), box.run(), box.monitor().brief())[2])

    def test_without_a_topic_push_is_off_and_the_rest_runs(self):
        box = self.box
        box.set_main(99)
        box.run()
        self.assertIn("push off", box.monitor().brief())
        self.assertTrue((box.state / "alarms-public.json").exists())
        self.assertEqual(box.state_json()["counters"]["push_off"], 1)

    def test_a_topic_others_could_change_is_not_used(self):
        box = self.box
        self.start()
        os.chmod(box.topic, 0o666)
        self.assertIsNone(box.monitor().topic())

    def test_a_failed_push_is_tried_three_times_and_counted(self):
        stand_in, box = self.start(status=500), self.box
        box.set_main(86)
        for _ in range(5):
            box.run()
        self.assertEqual(len(stand_in.received), 3)
        counters = box.state_json()["counters"]
        self.assertEqual((counters["push_failed"], counters["push_dropped"]), (3, 1))
        self.assertEqual(json.loads((box.state / "alarms-public.json").read_text())["lines"],
                         ["disk filling up: the project is watching it"])

    def test_an_unreachable_service_does_not_stop_the_run(self):
        box = self.box
        self.start()
        box.config["push"]["base"] = "http://127.0.0.1:9"  # nothing listens there
        box.set_main(86)
        box.run()
        self.assertEqual(box.state_json()["counters"]["push_failed"], 1)
        self.assertTrue((box.state / "readings.jsonl").exists())


class History(Case):
    def test_the_history_stays_under_its_cap(self):
        box = self.box
        box.state.mkdir()
        line = json.dumps({"t": 0, "fs": {"main": {"used_pct": 80.0, "free": 1, "total": 2}}, "load15": 1.0,
                           "pad": "x" * 150})
        for month in range(13):  # a year and more of hourly files, 2 MB each: past the 20 MB cap
            (box.state / f"hourly-2026-{month + 1:02d}.jsonl" if month < 12 else box.state / "hourly-2027-01.jsonl"
             ).write_text((line + "\n") * 11_000)
        minutes = []
        for minute in range(3 * 24 * 60):  # three days of minute readings, the oldest beyond 48 hours
            t = START - (3 * 24 * 60 - minute) * 60
            minutes.append(json.dumps({"t": t, "fs": {"main": {"used_pct": 80.0 + minute % 2, "free": 5, "total": 9}},
                                       "load15": 2.0, "probes": ["disk"]}))
        (box.state / "readings.jsonl").write_text("\n".join(minutes) + "\n")
        (box.state / "monitor.log").write_text("x" * 1_500_000)
        box.run()
        size = sum(p.stat().st_size for p in box.state.rglob("*") if p.is_file())
        self.assertLess(size, 20 * 10 ** 6)
        self.assertFalse((box.state / "hourly-2026-01.jsonl").exists())
        kept = [json.loads(line) for line in (box.state / "readings.jsonl").read_text().splitlines()]
        self.assertTrue(all(r["t"] >= START - 48 * 3600 for r in kept))
        hourly = [json.loads(line) for line in (box.state / "hourly-2027-01.jsonl").read_text().splitlines()
                  if '"hour"' in line]
        self.assertEqual(len(hourly), 24)
        self.assertEqual(hourly[0]["n"], 60)
        self.assertEqual(hourly[0]["fs"]["main"]["used_pct"], 80.5)
        self.assertTrue((box.state / "monitor.log.1").exists() or (box.state / "monitor.log").stat().st_size < 10 ** 6)

    def test_logs_rotate(self):
        box = self.box
        box.state.mkdir()
        (box.state / "monitor.log").write_text("x" * 1_100_000)
        box.monitor().log("monitor.log", "one line")
        self.assertTrue((box.state / "monitor.log.1").exists())
        self.assertLess((box.state / "monitor.log").stat().st_size, 100)


if __name__ == "__main__":
    unittest.main()
