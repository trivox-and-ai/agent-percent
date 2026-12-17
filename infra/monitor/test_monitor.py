"""Checks of the resource monitor (AP-40). Fake probes and a fake container daemon; temporary folders for the state,
the films, the scratch root and an "other project"; a local stand-in for ntfy. Nothing real is measured, pruned,
restarted or deleted."""
import copy
import fcntl
import http.server
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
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
        self.other_image_bytes = 0  # a dangling image of the other project: only a prune without the label filter takes it
        self.other_removed = False
        self.lab_image = None      # bytes of the lab's image, or None when there is none
        self.on_prune = None       # called with the arguments of each prune (a test looks at the deploy's lock then)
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
        if args[:2] == ["image", "inspect"]:
            return (0, f"{self.lab_image}\n") if self.lab_image is not None else (1, "")
        if args[1:2] == ["prune"] and self.on_prune:
            self.on_prune(args)
        if args[:2] == ["image", "prune"]:
            self.pruned += self.image_bytes
            if "label=agent-percent.project=1" not in args and self.other_image_bytes:
                self.pruned += self.other_image_bytes
                self.other_removed = True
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
        # This project's folder under the scratch root, named by the agent tool's rule after the listed checkout (AP-57)
        self.scratch_own = self.scratch_root / monitor.scratch_name(str(self.checkout))
        self.state = self.root / "state"
        self.topic = self.root / "topic"
        for folder in (self.films, self.other, self.scratch_own, self.checkout / "runs",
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
        # The room for a lab build (AP-57) is the critical level alone here, so that the older checks see no room alarm
        # between the warning and the critical level; the checks of the room set their own.
        config["filesystems"]["main"].update(build_headroom_images=0, build_room_margin_gb=0)
        config["filesystems"]["scratch"]["path"] = self.scratch
        config["show"]["checkout"] = str(self.checkout)
        config["parts"]["checkouts"] = [str(self.root / "home" / "work" / "agent-percent*")]
        config["cleanup"]["scratch_roots"] = [str(self.scratch_root)]
        config["cleanup"]["scratch_checkouts"] = [str(self.checkout)]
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
        # Never the real deploy's state folder (and so never its lock): a folder that does not exist means no deploy.
        patch = mock.patch.dict(os.environ, {"AGENT_PERCENT_DEPLOY_STATE": str(self.box.root / "deploy-state")})
        patch.start()
        self.addCleanup(patch.stop)

    def tearDown(self):
        self.folder.cleanup()

    def with_film(self, name, days=3, size=1000, complete=True):
        """A film as AP-22 stores it: a folder of frames, with `complete` written last."""
        path = self.box.films / name
        path.mkdir()
        (path / "0.jpg").write_bytes(b"f" * size)
        if complete:
            (path / "complete").write_text("")
        self.box.old(path, days)
        return path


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
    """A hold set at critical ends when the main disk has room for a lab build again (AP-57). As in `Room`: a 38 GB disk
    and a 1 GB lab image, so the need is 4540 MB free and need plus margin 5540 MB; the warning level is 5700 MB free."""

    def room(self, image=GB):
        box = self.box
        box.config["filesystems"]["main"].update(build_headroom_images=1.5, build_room_margin_gb=1)
        box.probes.lab_image = image
        return box

    def held(self):
        return "hold" in self.box.state_json()

    def test_at_critical_builds_are_refused_until_the_room_is_back(self):
        # Rewritten from AP-40's "until below warning": 88 % used was the old rule's "still held" and stays so here,
        # because 4560 MB free is below need plus margin; 80 % used (7600 MB free) ends the hold.
        box = self.room()
        box.set_main(95)
        box.run()
        monitor_ = box.monitor()
        self.assertEqual(monitor_.allows_build(), 1)
        self.assertIn("No image is built", box.out.getvalue())
        self.assertTrue((box.results / "disk-hold").exists())
        box.set_main(88)  # below critical, above warning, below the room: still held
        box.run()
        self.assertEqual(box.monitor().allows_build(), 1)
        box.set_main(80)
        box.run()
        self.assertEqual(box.monitor().allows_build(), 0)
        self.assertFalse((box.results / "disk-hold").exists())

    def test_m_the_hold_ends_at_the_room_level_above_the_warning_level(self):
        box = self.room()
        box.set_main(95)
        box.run()
        self.assertTrue(self.held())
        # About 5620 MB free (85.2 % used): a warning, but above need plus margin. The fake counts each byte the round
        # writes in the home folder (the hold marker, about 140) as a megabyte, so 140 MB more are given.
        box.set_main(0, free=5760 * 10 ** 6)
        box.run()
        self.assertEqual(box.state_json()["alarms"]["disk:main"]["level"], "warning")
        self.assertFalse(self.held())
        self.assertFalse((box.results / "disk-hold").exists())
        self.assertEqual(box.monitor().allows_build(), 0)

    def test_n_no_room_figure_ends_a_hold_while_the_disk_is_critical(self):
        # The box's own levels have no headroom and no margin: the room target is the critical level itself.
        box = self.box
        self.assertEqual(box.config["filesystems"]["main"]["build_headroom_images"], 0)
        self.assertEqual(box.config["filesystems"]["main"]["build_room_margin_gb"], 0)
        # The fake counts each byte written in the home folder (the hold marker) as a megabyte; here nothing is counted,
        # so the free space is exactly the one set.
        box.probes.trees[box.home] = str(box.other)
        box.probes.initial[box.home] = box.probes.tree_size(str(box.other))
        box.set_main(95)
        box.run()
        box.set_main(92)  # exactly 92 % used: free equals the target, and the disk is critical
        for _ in range(2):
            box.run(minutes=16)
            self.assertTrue(self.held())
        state = box.monitor().load_state()
        self.assertFalse(box.monitor().room_regained(state))  # its own reading is critical

    def test_o_between_the_need_and_the_target_the_hold_stays(self):
        box = self.room()
        box.set_main(95)
        box.run()
        box.set_main(0, free=5000 * 10 ** 6)  # above the need (4540 MB), below need plus margin (5540 MB)
        box.run()
        self.assertTrue(self.held())
        box.set_main(0, free=5760 * 10 ** 6)  # about 5620 MB once the hold marker is counted (see case M)
        box.run()
        self.assertFalse(self.held())

    def test_p_a_room_that_cannot_be_worked_out_keeps_the_hold(self):
        box = self.room()
        box.set_main(95)
        box.run()
        box.set_main(80)
        state = box.monitor().load_state()
        box.probes.fail = {"disk": "unreadable"}
        self.assertFalse(box.monitor().room_regained(state))  # the main disk cannot be read
        box.probes.fail = {}
        broken = copy.deepcopy(box.config)
        broken["filesystems"]["main"]["build_room_margin_gb"] = "1"
        self.assertFalse(monitor.Monitor(broken, box.state, box.probes, topic_file=box.topic,
                                         out=box.out).room_regained(state))  # build_need() raises
        box.config["filesystems"]["main"]["build_room_margin_gb"] = "1"
        box.run()
        self.assertTrue(self.held())
        box.config["filesystems"]["main"]["build_room_margin_gb"] = 1
        box.run()
        self.assertFalse(self.held())

    def test_q_the_brief_names_the_room_not_the_warning_level(self):
        box = self.room()
        box.set_main(95)
        box.run()
        brief = box.monitor().brief()
        self.assertIn("held until the disk has room for a lab build again", brief)
        self.assertNotIn("warning level", brief)

    def test_s_a_pace_warning_keeps_the_hold_until_it_clears(self):
        box = self.room()
        box.set_main(95)
        box.run()
        # Two hours ago 70 % was used; now 80 %: below the warning level, well above the room, filling toward critical
        # within a day.
        state = box.state_json()
        state["pace"]["main"] = [[box.probes.t - 7200, int(38 * GB * 0.70)]]
        (box.state / "state.json").write_text(json.dumps(state))
        box.set_main(80)
        box.run()
        self.assertTrue(box.state_json()["alarms"]["disk:main"]["pace"])
        self.assertTrue(self.held())
        box.set_main(69)  # below the oldest point: no growth, the pace clears
        box.run()
        self.assertFalse(self.held())

    def test_t_no_reading_of_the_main_disk_this_round_keeps_the_hold(self):
        box = self.room()
        box.set_main(95)
        box.run()
        box.set_main(80)
        real, calls = box.probes.statvfs, []

        def first_read_fails(path):  # the round's own reading fails; the room's reading after it succeeds
            calls.append(path)
            if path == box.home and calls.count(box.home) == 1:
                raise OSError("unreadable")
            return real(path)

        box.probes.statvfs = first_read_fails
        box.run()
        self.assertGreater(calls.count(box.home), 1)  # the room's own reading came after the failed one
        self.assertTrue(self.held())
        box.run()
        self.assertFalse(self.held())

    def test_the_end_of_a_hold_uses_the_kept_image_size_and_asks_no_daemon(self):
        # Condition 3 of runs/AP-57/07-plan-decision.md: the last size the room part kept, else 1 GB; no daemon call.
        box = self.room(image=GB)
        box.set_main(0, free=int(6.5 * GB))  # enough for a 1 GB image (target 5.54 GB), not for 2 GB (7.04 GB)
        monitor_ = box.monitor()
        before = len(box.probes.calls)
        self.assertTrue(monitor_.room_regained({"room": {}}))
        self.assertFalse(monitor_.room_regained({"room": {"image": 2 * GB, "image_at": START}}))
        self.assertEqual(box.probes.calls[before:], [])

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
        self.with_film("shown", days=30)
        self.with_film("old-render.part", days=10, size=1200, complete=False)
        os.symlink(box.other / "precious.txt", box.films / "link.lmp")
        old = box.scratch_own / "old-session"
        old.mkdir()
        (old / "notes").write_bytes(b"s" * 1000)
        box.old(old, days=2)
        fresh = box.scratch_own / "fresh-session"
        fresh.mkdir()
        (fresh / "notes").write_bytes(b"s" * 1000)
        box.old(fresh, days=0.1)
        os.symlink(box.other, box.scratch_own / "link-session")
        box.old(box.scratch_own / "link-session", days=5)
        # The scratch root lies on the main disk in this world, so that the main disk's clean-up may use it.
        box.probes.trees[box.home] = [box.home, str(box.scratch_root)]
        box.probes.initial[box.home] = box.probes.tree_size(box.probes.trees[box.home])
        return box

    def cleanup_log(self):
        return [json.loads(line.split(" ", 1)[1]) for line in (self.box.state / "cleanup.log").read_text().splitlines()]

    def test_the_clean_up_keeps_what_it_must(self):
        box = self.critical_world()
        box.run()
        for kept in ("shown", "old-render.part", "link.lmp"):
            self.assertTrue(os.path.lexists(box.films / kept), kept)
        self.assertFalse((box.scratch_own / "old-session").exists())
        self.assertTrue((box.scratch_own / "fresh-session").exists())
        self.assertTrue(os.path.lexists(box.scratch_own / "link-session"))
        self.assertEqual((box.other / "precious.txt").read_text(), "not ours")

    def test_regenerable_things_go_first_and_it_stops_when_enough(self):
        box = self.critical_world()
        box.probes.image_bytes = int(2.5 * GB)
        box.probes.cache_bytes = int(1.5 * GB)
        box.run()
        commands = [c[1][:2] for c in box.probes.calls if c[0] == "docker" and c[1][0] in ("info", "image", "builder")]
        self.assertEqual(commands, [("info", "--format"), ("image", "prune")])  # the build cache is never pruned
        image = next(c[1] for c in box.probes.calls if c[1][:2] == ("image", "prune"))
        self.assertEqual(image, ("image", "prune", "--force", "--filter", "label=agent-percent.project=1"))
        self.assertTrue((box.scratch_own / "old-session").exists())
        self.assertEqual(list(self.cleanup_log()[0]["kinds"]), ["images"])

    def test_the_clean_up_is_recorded_without_paths(self):
        box = self.critical_world()
        box.run()
        entry = self.cleanup_log()[0]
        self.assertNotIn("films", entry["kinds"])
        self.assertEqual(entry["kinds"]["scratch"], {"count": 1, "bytes": 1000})
        self.assertGreater(entry["skipped"], 0)
        self.assertNotIn(str(box.root), (box.state / "cleanup.log").read_text())
        self.assertIn("freed", box.state_json()["alarms"]["disk:main"]["action"])

    def test_no_film_is_ever_deleted_by_the_monitor(self):
        # The lab keeps its own films (AP-22); even at critical the monitor deletes none, complete or not.
        box = self.critical_world()
        box.set_main(99)
        box.run()
        box.run()
        for name in ("shown", "old-render.part"):
            self.assertTrue((box.films / name).exists(), name)
        self.assertTrue((box.films / "shown" / "complete").exists())

    def test_r_scratch_folders_are_taken_only_by_the_exact_name_of_a_listed_checkout(self):
        # AP-57, condition 4 of runs/AP-57/07-plan-decision.md: names that only look like this project's are kept.
        box = self.critical_world()
        others = ["-x-other-project", "-x-other-agent-percent", "-x-work-agent-percent-fork",
                  box.scratch_own.name + "-fork"]
        for name in others:
            session = box.scratch_root / name / "old-session"
            session.mkdir(parents=True)
            (session / "notes").write_bytes(b"o" * 1000)
            box.old(box.scratch_root / name, days=5)  # older than ours: an unfiltered step would take them first
        (box.scratch_root / "tool-file.json").write_text("{}")  # the agent tool's own entry at that level
        box.old(box.scratch_root / "tool-file.json", days=5)
        box.probes.initial[box.home] = box.probes.tree_size(box.probes.trees[box.home])
        box.run()
        for name in others:
            self.assertTrue((box.scratch_root / name / "old-session" / "notes").exists(), name)
        self.assertTrue((box.scratch_root / "tool-file.json").exists())
        self.assertFalse((box.scratch_own / "old-session").exists())
        self.assertTrue((box.scratch_own / "fresh-session").exists())
        logs = "".join(path.read_text() for path in box.state.glob("*.log"))
        for name in others + [box.scratch_own.name, str(box.root)]:
            self.assertNotIn(name, logs)

    def test_an_empty_list_or_a_listed_path_that_is_not_there_removes_nothing(self):
        for listed in ([], ["~/never-a-folder-ap57"]):
            with self.subTest(listed=listed):
                self.tearDown()
                self.setUp()
                box = self.critical_world()
                box.config["cleanup"]["scratch_checkouts"] = listed
                gone = box.scratch_root / monitor.scratch_name(os.path.expanduser("~/never-a-folder-ap57"))
                (gone / "old-session").mkdir(parents=True)
                box.old(gone, days=5)
                box.run()
                self.assertTrue((box.scratch_own / "old-session").exists())
                self.assertTrue((gone / "old-session").exists())

    def test_the_scratch_name_is_the_agent_tools(self):
        # The rule seen on the server for the project's checkout: every character but a letter or a digit becomes "-".
        self.assertEqual(monitor.scratch_name("/srv/x/work/agent-percent"), "-srv-x-work-agent-percent")
        self.assertEqual(monitor.scratch_name("/srv/x.y/a_b"), "-srv-x-y-a-b")

    def test_the_levels_file_lists_exact_checkouts_and_refuses_a_pattern(self):
        self.assertEqual(monitor.load_config()["cleanup"]["scratch_checkouts"], ["~/work/agent-percent"])
        text = (HERE / "thresholds.toml").read_text()
        line = re.search(r"(?m)^scratch_checkouts = .*$", text)[0]
        path = Path(self.folder.name, "levels.toml")
        for bad in ('["~/work/agent-percent*"]', '["~/work/agent-percent-?"]', '["~/work/[a]gent-percent"]',
                    '"~/work/agent-percent"', '[1]', '["work/agent-percent"]', '[""]', None):
            with self.subTest(bad=bad):
                path.write_text(text.replace(line, f"scratch_checkouts = {bad}" if bad else ""))
                with self.assertRaises(ValueError) as caught:
                    monitor.load_config(path)
                self.assertNotIn(self.folder.name, str(caught.exception))
        path.write_text(text.replace(line, "scratch_checkouts = []"))
        self.assertEqual(monitor.load_config(path)["cleanup"]["scratch_checkouts"], [])

    def test_a_scratch_root_others_can_write_is_skipped(self):
        # Decision condition 3.
        box = self.critical_world()
        os.chmod(box.scratch_root, 0o777)
        box.run()
        self.assertTrue((box.scratch_own / "old-session").exists())

    def test_nothing_on_another_filesystem_is_deleted(self):
        # Decision condition 3: the main disk is critical, but these files are on another device.
        box = self.critical_world()
        box.probes.devs[box.home] = os.stat(box.home).st_dev + 7
        box.run()
        self.assertTrue((box.scratch_own / "old-session").exists())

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
        box.set_main(99)
        box.run()
        box.run()
        alarm = box.state_json()["alarms"]["disk:main"]
        self.assertTrue(alarm["human"])
        self.assertEqual([p.name for p in (box.state / "outbox").glob("*.md")], ["disk-main.md"])
        self.assertEqual((box.other / "precious.txt").read_text(), "not ours")
        self.assertTrue((box.films / "shown").exists())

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

    def test_no_restart_while_the_deploy_updates_the_show(self):
        # AP-24, condition 5 of runs/AP-24/07-plan-decision.md: with the deploy's marker the monitor restarts nothing.
        box = self.box
        marker = box.monitor().show_path("results") / "updating"
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text("{}")
        box.probes.unit, box.probes.page_ok = "active", False
        for _ in range(4):
            box.run()
        self.assertEqual(box.probes.restarts, 0)
        marker.unlink()
        box.run()
        box.run()
        self.assertEqual(box.probes.restarts, 1)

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
            (box.scratch_own / PRIVATE["host name"]).mkdir()
            box.old(box.scratch_own / PRIVATE["host name"])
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


WRONG = [[], {}, "x", 5, -1, None, True, ["a"], [["a", 1]], {"a": 1}, {"a": {"b": 1}}, float("nan"), 1e300, [1e300, 2]]


class Robust(Case):
    """Kind 1 of the round-1 test: any file the monitor reads back, valid but of the wrong shape, never stops it."""

    def rich_state(self):
        """A state that holds every part, as a round with an open disk alarm leaves it, plus the parts a quiet round lacks."""
        box = self.box
        box.set_main(99)
        box.run()
        state = box.state_json()
        state.update({"pace": {"main": [[START, 5.0]]}, "lab_samples": [[START, 1]], "restarts": [START],
                      "cleared": {"memory": START}, "pushes": [{"title": "t", "body": "b", "tries": 1}], "mem_low": 2,
                      "page_failures": 1, "lab_cgroup": "/sys/fs/cgroup/fake", "lab_lookup": START, "costly": START,
                      "thinned": START, "last_run": START, "counters": {"push_sent": 1}})
        return state

    def survives(self, text, expect_note=True):
        box = self.box
        box.state.mkdir(exist_ok=True)
        (box.state / "state.json").write_text(text)
        before = (box.state / "monitor.log").read_text() if (box.state / "monitor.log").exists() else ""
        for _ in range(2):  # the round after the damaged one must be sound as well
            box.run()
            box.monitor().brief()
        after = (box.state / "monitor.log").read_text()
        if expect_note:
            self.assertIn("the state file was damaged or of the wrong shape", after[len(before):])
        self.assertIsInstance(box.state_json()["alarms"], dict)
        return box.state_json()

    def test_a_state_that_is_not_a_mapping_starts_from_empty(self):
        for text in ("[]", "5", '"x"', "null", "true", '{"alarms": 5}', '{"alarms": []}', "{", "\x00\x01", "NaN",
                     '{"alarms": {"disk:main": {"since": 1}}}', "[" * 100000):
            with self.subTest(text=text[:30]):
                self.survives(text)
        self.survives("x" * 3_000_000)  # larger than a state file can be
        self.survives(json.dumps({"pad": "x" * 3_000_000}))  # valid, and still not a state file

    def test_every_part_of_the_state_of_the_wrong_shape_is_dropped_alone(self):
        rich = self.rich_state()
        self.box.probes.unit, self.box.probes.page_ok, self.box.probes.cgroup = "active", False, (10 ** 6, 10 ** 6)
        for name in rich:
            for wrong in WRONG:
                with self.subTest(part=name, wrong=repr(wrong)[:20]):
                    damaged = dict(rich, **{name: wrong})
                    text = json.dumps(damaged).replace("1e+300", "1e300")
                    self.survives(text, expect_note=False)

    def test_a_damaged_part_leaves_the_sound_ones(self):
        rich = self.rich_state()
        damaged = dict(rich, pushes="x", lab_samples=[["a"]])
        state = self.survives(json.dumps(damaged))
        self.assertIn("disk:main", state["alarms"])
        self.assertIn("main", state["clean"])
        self.assertEqual(state["pushes"], [])

    def test_a_bad_alarm_entry_is_skipped_and_a_good_one_kept(self):
        rich = self.rich_state()
        good = dict(rich["alarms"]["disk:main"])
        damaged = dict(rich, alarms={"disk:main": good, "memory": {"kind": "memory", "since": START}, "load": 5})
        box = self.box
        (box.state / "state.json").write_text(json.dumps(damaged))
        state = box.monitor().load_state()
        self.assertEqual(list(state["alarms"]), ["disk:main"])
        self.assertEqual(state["alarms"]["disk:main"]["since"], good["since"])
        self.assertEqual(state["clean"], rich["clean"])
        self.survives(json.dumps(damaged))

    def test_lines_of_the_readings_that_are_not_readings_are_dropped_at_thinning(self):
        box = self.box
        box.state.mkdir()
        old = START - 5 * DAY
        good = [json.dumps({"t": old + 60 * i, "load15": 2.0}) for i in range(3)]
        bad = ['{"t": "x", "load15": 1}', '{"t": null}', '{"t": [1]}', '{"t": NaN}', '{"t": 1e300}', "[1,2]", "5", "{",
               '{"load15": 1}', '{"t": %s, "fs": 5, "load15": "x"}' % old, '{"t": %s, "fs": {"a": {"b": 1}}}' % old,
               '{"t": %s, "a": ' % old + '{"a": ' * 1100 + "1" + "}" * 1100 + "}"]
        (box.state / "readings.jsonl").write_bytes(("\n".join(good + bad) + "\n").encode() + b"\xff\xfe not utf8\n")
        box.run()
        hourly = [json.loads(line) for f in box.state.glob("hourly-*.jsonl") for line in f.read_text().splitlines()]
        self.assertEqual(sum(h["n"] for h in hourly), 5)  # the three and the two with a good time but odd values; not the too deep one
        self.assertIn("unreadable line(s) dropped", (box.state / "monitor.log").read_text())
        box.run()  # and the round after is as sound

    def test_an_hourly_file_that_cannot_be_written_does_not_keep_the_old_readings(self):
        box = self.box
        box.state.mkdir()
        old = START - 5 * DAY
        (box.state / "readings.jsonl").write_text("".join(json.dumps({"t": old + 60 * i, "load15": 2.0}) + "\n" for i in range(3)))
        (box.state / f"hourly-{monitor.utc(int(old // 3600) * 3600).strftime('%Y-%m')}.jsonl").mkdir()
        box.run()
        self.assertNotIn(str(int(old)), (box.state / "readings.jsonl").read_text())
        self.assertIn("unreadable line(s) dropped", (box.state / "monitor.log").read_text())

    def test_a_readings_file_that_cannot_be_written_does_not_stop_the_round(self):
        box = self.box
        box.state.mkdir()
        (box.state / "readings.jsonl").mkdir()
        box.run()
        self.assertTrue((box.state / "state.json").exists())
        self.assertIn("the history could not be written", (box.state / "monitor.log").read_text())

    def test_an_outbox_that_is_a_file_does_not_stop_the_round(self):
        box = self.box
        box.state.mkdir()
        (box.state / "outbox").write_text("not a folder")
        box.probes.disks[box.home] = [38 * GB, 1 * GB]  # critical with nothing of ours to free: a person is asked
        box.run()
        self.assertIn("disk:main", box.state_json()["alarms"])
        self.assertIn("a request text could not be written", (box.state / "monitor.log").read_text())

    def test_odd_files_in_the_outbox_and_the_requests_do_not_stop_filing(self):
        box = self.box
        box.set_main(99)
        box.run()
        outbox = box.state / "outbox"
        (outbox / "x.md").mkdir()
        (outbox / "bad.md").write_bytes(b"\xff\xfe\x00 not utf8")
        (box.checkout / "admin" / "requests" / "2026-01-01-server-bad.md").write_bytes(b"\xff\xfe status: open")
        (box.checkout / "admin" / "requests" / "2026-01-01-server-x.md").mkdir()
        self.assertEqual(box.monitor().file_requests(str(box.checkout)), 0)
        self.assertIn("outbox", box.monitor().brief())
        (outbox / "bad.md").unlink(missing_ok=True)
        (outbox / "x.md").rmdir()
        self.assertEqual(box.monitor().file_requests(str(box.checkout)), 0)

    def test_a_topic_file_of_bytes_means_push_off(self):
        box = self.box
        box.topic.write_bytes(b"\xff\xfe\x80")
        os.chmod(box.topic, 0o600)
        self.assertIsNone(box.monitor().topic())
        box.set_main(99)
        box.run()

    def test_a_configuration_of_the_wrong_shape_is_named_without_its_path(self):
        base = (HERE / "thresholds.toml").read_text()
        for old, new in (("warning = 8", 'warning = "eight"'), ("[load]\n", "[loadx]\n"), ("tries = 3", "tries = []"),
                         ("holds = true", "holds = 1\nwarning_percent = 'x'"), ("[filesystems.main]", "[filesystems.Main]"),
                         ("critical_free_gb = 3 ", "critical_free_gb = 'a' "), ("url = ", "x = ")):
            text = base.replace(old, new, 1)
            self.assertNotEqual(text, base, old)
            path = Path(self.folder.name, "bad.toml")
            path.write_text(text)
            with self.subTest(change=old):
                with self.assertRaises(ValueError) as caught:
                    monitor.load_config(path)
                self.assertNotIn(self.folder.name, str(caught.exception))
        path.write_text(base)
        self.assertEqual(monitor.load_config(path)["load"]["warning"], 8)
        path.write_text(base.replace("warning = 8", 'warning = "eight"'))
        with mock.patch.object(monitor, "CONFIG", path), mock.patch.dict(os.environ, {"AGENT_PERCENT_MONITOR_STATE": self.folder.name}):
            with mock.patch.object(monitor.sys, "stdout", io.StringIO()) as out:
                self.assertEqual(monitor.main(["brief"]), 0)  # the session hook is never in the way
            self.assertEqual(out.getvalue(), "")


class Limits(Case):
    """Kind 2 of the round-1 test: the promised limits hold against abnormal input."""

    def readings(self, count, t0, pad=200):
        return "".join(json.dumps({"t": t0 + i, "load15": 1.0, "pad": "x" * pad}) + "\n" for i in range(count))

    def total(self):
        return sum(p.stat().st_size for p in self.box.state.rglob("*") if p.is_file())

    def test_recent_minute_readings_beyond_the_cap_are_trimmed_oldest_first(self):
        box = self.box
        box.state.mkdir()
        count = 150_000  # about 30 MB, all within the 48 hours: nothing is old enough to average
        (box.state / "readings.jsonl").write_text(self.readings(count, int(START) - count))
        box.run()
        self.assertLess(self.total(), 20 * 10 ** 6)
        kept = (box.state / "readings.jsonl").read_text().splitlines()
        self.assertEqual(json.loads(kept[-2])["t"], int(START) - 1)
        self.assertGreater(json.loads(kept[0])["t"], int(START) - count)

    def test_a_readings_file_far_beyond_the_cap_is_read_by_its_tail_only(self):
        box = self.box
        box.config["history"]["cap_mb"] = 1
        box.state.mkdir()
        (box.state / "readings.jsonl").write_text(self.readings(25_000, int(START) - 25_000))  # about 5 MB
        box.run()
        self.assertLess(self.total(), 10 ** 6)
        self.assertLess((box.state / "readings.jsonl").stat().st_size, 600_000)

    def test_leftovers_and_a_huge_current_log_are_removed_last(self):
        box = self.box
        box.state.mkdir()
        (box.state / "left-over.tmp").write_text("y" * 25_000_000)
        box.run()
        self.assertFalse((box.state / "left-over.tmp").exists())
        (box.state / "alarms.log").write_text("z" * 30_000_000)
        box.probes.t += 3700  # the next thinning
        box.run()
        self.assertLess(self.total(), 20 * 10 ** 6)

    def test_a_request_text_stops_growing(self):
        box = self.box
        box.set_main(99)
        box.run()
        text = box.state / "outbox" / "disk-main.md"
        text.write_text(text.read_text() + "x" * 30_000)
        before = text.stat().st_size
        box.set_main(50)
        box.run()
        box.set_main(99)
        box.run()
        self.assertEqual(text.stat().st_size, before)

    def test_a_round_started_during_a_round_skips_and_the_push_goes_once(self):
        stand_in = _StandIn()
        self.addCleanup(stand_in.close)
        box = self.box
        box.config["push"]["base"] = stand_in.url
        box.topic.write_text("ap40-test-topic\n")
        os.chmod(box.topic, 0o600)
        box.probes.load = 20.0
        box.config["load"]["warning"] = 1
        outputs = []

        class Overlap(Fake):
            nesting = False

            def load15(inner):
                for _ in range(0 if inner.nesting else 4):
                    inner.nesting = True
                    out = io.StringIO()
                    nested = monitor.Monitor(box.config, box.state, inner, topic_file=box.topic, out=out)
                    nested.run()
                    outputs.append(out.getvalue())
                    inner.nesting = False
                return Fake.load15(inner)

        overlap = Overlap(box)
        overlap.__dict__.update({k: v for k, v in box.probes.__dict__.items() if k != "box"})
        box.probes = overlap
        for _ in range(6):
            box.run()
        self.assertTrue(all("skipped: another round is still running" in o for o in outputs), outputs[:2])
        self.assertEqual(len(stand_in.received), 1)
        log = (box.state / "alarms.log").read_text()
        self.assertEqual(log.count('"event": "opened"'), 1)

    def test_a_round_after_a_skipped_one_runs(self):
        box = self.box
        box.state.mkdir()
        import fcntl
        with open(box.state / "lock", "a") as held:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertIsNone(box.monitor().run())
            self.assertIn("skipped", box.out.getvalue())
            self.assertFalse((box.state / "state.json").exists())
        self.assertIsNotNone(box.monitor().run())
        self.assertTrue((box.state / "state.json").exists())

    def test_every_command_of_a_round_ends_before_the_unit_does(self):
        unit = int(re.search(r"(?m)^TimeoutStartSec=(\d+)$", (HERE / "agent-percent-monitor.service").read_text())[1])
        source = (HERE / "monitor.py").read_text()
        longest = max([int(n) for n in re.findall(r"timeout=(\d+)", source)] + [monitor.PRUNE_SECONDS, monitor.PROBE_SECONDS])
        self.assertLessEqual(2 * longest, unit)  # two of the slowest commands, and the rest of the round, fit
        self.assertNotRegex(source, r"timeout=(?!\d{1,3}\b)\d+")


class Room(Case):
    """The room a lab build needs (AP-57): one need for the deploy and the monitor, a clean-up under the deploy's lock, an
    alarm before the deploy holds. The disk is 38 GB, so the critical level is the percentage rule's 3.04 GB; with the
    lab image at 1 GB and the headroom 1.5, the need is 4.54 GB and, with the margin of 1 GB, the target 5.54 GB."""

    def room(self, free_gb, image=GB, dangling=0, cache=0):
        box = self.box
        box.config["filesystems"]["main"].update(build_headroom_images=1.5, build_room_margin_gb=1)
        box.probes.lab_image = image
        box.probes.image_bytes, box.probes.cache_bytes = dangling, cache
        box.probes.disks[box.home] = [38 * GB, int(free_gb * GB)]
        return box

    def prunes(self):
        return [c[1] for c in self.box.probes.calls if c[0] == "docker" and "prune" in c[1]]

    def inspects(self):
        return [c for c in self.box.probes.calls if c[0] == "docker" and c[1][:2] == ("image", "inspect")]

    def cleanup_kinds(self):
        return json.loads((self.box.state / "cleanup.log").read_text().splitlines()[-1].split(" ", 1)[1])["kinds"]

    def hold_deploy_lock(self):
        """The deploy's lock, held through another open file description (it conflicts, as another process would)."""
        folder = Path(os.environ["AGENT_PERCENT_DEPLOY_STATE"])
        folder.mkdir(exist_ok=True)
        fd = os.open(folder / "lock", os.O_RDWR | os.O_CREAT, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.addCleanup(os.close, fd)
        return fd

    def test_the_need_is_the_stricter_critical_level_plus_the_headroom(self):
        config = copy.deepcopy(self.box.config)
        config["filesystems"]["main"].update(build_headroom_images=1.5, build_room_margin_gb=1)
        big = monitor.build_need(config, 38 * GB, GB)
        self.assertEqual((big["rule"], big["critical"], big["need"], big["margin"]),
                         ("percent used", 38 * GB * 8 / 100, 38 * GB * 8 / 100 + 1.5 * GB, GB))
        small = monitor.build_need(config, 10 * GB, 2 * GB)  # 8 % of 10 GB is below the absolute 3 GB
        self.assertEqual((small["rule"], small["critical"], small["need"]), ("free space", 3 * GB, 6 * GB))

    def test_a_need_that_cannot_be_worked_out_is_an_error_not_a_default(self):
        config = copy.deepcopy(self.box.config)
        config["filesystems"]["main"].update(build_headroom_images=1.5, build_room_margin_gb=1)
        for name in ("build_headroom_images", "build_room_margin_gb", "critical_percent", "critical_free_gb"):
            broken = copy.deepcopy(config)
            del broken["filesystems"]["main"][name]
            with self.assertRaises(Exception, msg=name):
                monitor.build_need(broken, 38 * GB, GB)
        for bad in ("1.5", None, True, float("nan"), -1):
            broken = copy.deepcopy(config)
            broken["filesystems"]["main"]["build_headroom_images"] = bad
            with self.assertRaises(Exception, msg=repr(bad)):
                monitor.build_need(broken, 38 * GB, GB)
        with self.assertRaises(Exception):
            monitor.build_need(config, 0, GB)
        with self.assertRaises(Exception):
            monitor.build_need(config, 38 * GB, "1")

    def test_an_image_that_cannot_be_read_counts_as_one_gigabyte(self):
        box = self.room(4.0)
        box.probes.lab_image = None
        self.assertEqual(box.monitor().room(), 1)
        self.assertIn("lab image 1000 MB", box.out.getvalue())

    def test_the_units_time_covers_a_round_that_cleans_up_for_room(self):
        unit = int(re.search(r"(?m)^TimeoutStartSec=(\d+)$", (HERE / "agent-percent-monitor.service").read_text())[1])
        self.assertGreaterEqual(unit, monitor.INSPECT_SECONDS + 3 * monitor.PRUNE_SECONDS + 60)

    def test_the_levels_file_names_the_room_and_a_wrong_value_is_named_by_section(self):
        config = monitor.load_config()
        main = config["filesystems"]["main"]
        self.assertEqual((main["build_headroom_images"], main["build_room_margin_gb"]), (1.5, 1))
        text = (HERE / "thresholds.toml").read_text()
        for bad in ('build_headroom_images = "x"', "build_room_margin_gb = -1"):
            name = bad.split(" ")[0]
            changed = re.sub(rf"(?m)^{name} = .*$", bad, text)
            self.assertNotEqual(changed, text)
            path = Path(self.folder.name, "bad.toml")
            path.write_text(changed)
            with self.assertRaises(ValueError) as caught:
                monitor.load_config(path)
            self.assertNotIn(self.folder.name, str(caught.exception))

    def test_with_room_nothing_is_pruned_and_the_image_is_not_looked_at(self):
        box = self.room(8)
        for _ in range(5):
            box.run()
        self.assertEqual(self.prunes(), [])
        self.assertEqual(self.inspects(), [])
        self.assertNotIn("room", box.state_json()["alarms"])

    def test_the_image_is_looked_at_once_in_fifteen_minutes_while_room_is_short(self):
        box = self.room(5.0)  # above the need, below need and margin
        for _ in range(15):
            box.run()
        self.assertEqual(len(self.inspects()), 1)
        box.run()
        self.assertEqual(len(self.inspects()), 2)

    def test_the_room_clean_up_removes_the_projects_dangling_images_and_nothing_else(self):
        box = self.room(4.8, dangling=int(1.0 * GB), cache=GB)
        box.run()
        self.assertEqual(self.prunes(), [("image", "prune", "--force", "--filter", "label=agent-percent.project=1")])
        self.assertNotIn("room", box.state_json()["alarms"])
        self.assertEqual(list(self.cleanup_kinds()), ["images"])
        self.assertEqual(json.loads((box.state / "cleanup.log").read_text().split(" ", 1)[1])["for"], "room")

    def test_the_other_projects_entries_are_never_removed_not_even_a_look_alike(self):
        # A dangling image of the other project (its name may even look like ours) carries no label of ours; a build
        # cache cannot be told apart at all, so none is pruned. The fake daemon takes the other's image only when a
        # prune comes without the label filter.
        box = self.room(4.0, dangling=int(0.2 * GB), cache=GB)
        box.probes.other_image_bytes = GB
        for _ in range(3):
            box.run(minutes=16)
        box.monitor().make_room()
        self.assertFalse(box.probes.other_removed, "an image of the other project was pruned")
        self.assertTrue(self.prunes())
        for args in self.prunes():
            self.assertEqual(args, ("image", "prune", "--force", "--filter", "label=agent-percent.project=1"))
        critical = self.box
        critical.set_main(95)
        critical.run(minutes=16)
        self.assertFalse(box.probes.other_removed)
        self.assertEqual([a for a in self.prunes() if a[0] == "builder"], [])

    def test_only_the_projects_own_rebuildable_data_is_ever_asked_for(self):
        box = self.room(4.0, dangling=1, cache=1)
        versions = box.root / "home" / ".local" / "share" / "claude" / "versions" / "1.0"
        versions.mkdir(parents=True)
        (versions / "tool").write_text("the agent tool")
        self.with_film("shown", days=30)
        for _ in range(3):
            box.run(minutes=16)
        self.assertTrue(self.prunes())
        for args in self.prunes():
            self.assertEqual(args[:2], ("image", "prune"), args)
            self.assertNotIn("-a", args)
            self.assertNotIn("--all", args)
            self.assertIn("label=agent-percent.project=1", args)
            self.assertNotIn("volume", args)
            self.assertNotIn("system", args)
        self.assertEqual((versions / "tool").read_text(), "the agent tool")
        self.assertTrue((box.films / "shown" / "complete").exists())
        self.assertEqual((box.other / "precious.txt").read_text(), "not ours")

    def test_no_clean_up_while_another_process_holds_the_deploys_lock(self):
        box = self.room(4.8, dangling=GB)
        self.hold_deploy_lock()
        box.run()
        self.assertEqual(self.prunes(), [])
        self.assertEqual(box.state_json()["counters"]["room_clean_skipped"], 1)
        self.assertEqual(box.state_json()["alarms"]["room"]["level"], "warning")

    def test_the_clean_up_holds_the_deploys_lock_until_its_last_prune_ends(self):
        box = self.room(4.8, dangling=int(0.1 * GB))
        folder = Path(os.environ["AGENT_PERCENT_DEPLOY_STATE"])
        folder.mkdir()
        refused = []

        def deploy_tries(args):
            fd = os.open(folder / "lock", os.O_RDWR | os.O_CREAT, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                refused.append(False)
            except OSError:
                refused.append(True)
            finally:
                os.close(fd)
        box.probes.on_prune = deploy_tries
        box.run()
        self.assertEqual(refused, [True])
        fd = os.open(folder / "lock", os.O_RDWR)  # and it is let go afterwards
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        os.close(fd)

    def test_without_a_deploy_folder_there_is_no_deploy_to_wait_for(self):
        box = self.room(4.8, dangling=GB)
        self.assertFalse(Path(os.environ["AGENT_PERCENT_DEPLOY_STATE"]).exists())
        box.run()
        self.assertEqual(self.prunes(), [("image", "prune", "--force", "--filter", "label=agent-percent.project=1")])
        self.assertFalse(Path(os.environ["AGENT_PERCENT_DEPLOY_STATE"]).exists(), "the monitor made no deploy folder")

    def test_the_deploys_state_folder_is_found_by_the_deploys_own_rule(self):
        home = Path.home()
        self.assertEqual(monitor.deploy_state_folder({"AGENT_PERCENT_DEPLOY_STATE": "/x/y"}), Path("/x/y"))
        self.assertEqual(monitor.deploy_state_folder({"XDG_STATE_HOME": "/s"}), Path("/s/agent-percent-deploy"))
        self.assertEqual(monitor.deploy_state_folder({}), home / ".local" / "state" / "agent-percent-deploy")

    def test_make_room_with_the_flag_cleans_under_a_held_lock_and_without_it_does_not(self):
        box = self.room(4.8, dangling=GB)
        self.hold_deploy_lock()
        self.assertEqual(box.monitor().make_room(), 4)
        self.assertEqual(self.prunes(), [])
        self.assertIn("a deploy holds its lock", box.out.getvalue())
        self.assertEqual(box.monitor().make_room(locked=True), 0)
        self.assertEqual(self.prunes(), [("image", "prune", "--force", "--filter", "label=agent-percent.project=1")])
        self.assertIn("target reached", box.out.getvalue())

    def test_make_room_writes_no_state_and_says_when_it_falls_short(self):
        box = self.room(4.0)
        self.assertEqual(box.monitor().make_room(), 1)
        self.assertFalse((box.state / "state.json").exists())
        self.assertIn("short by 1540 MB", box.out.getvalue())

    def test_room_reads_and_changes_nothing(self):
        box = self.room(4.0, dangling=GB)
        self.assertEqual(box.monitor().room(), 1)
        self.assertEqual(self.prunes(), [])
        self.assertFalse(box.state.exists() and any(box.state.iterdir()))
        text = box.out.getvalue()
        for part in ("free 4000 MB of 38000 MB", "the stricter rule: percent used", "lab image 1000 MB",
                     "need 4540 MB", "short of the room"):
            self.assertIn(part, text)
        box.probes.disks[box.home] = [38 * GB, 8 * GB]
        self.assertEqual(box.monitor().room(), 0)

    def test_the_commands_are_wired(self):
        box = self.room(4.8, dangling=GB)
        ours, levels = box.monitor(), box.config
        with mock.patch.object(monitor, "Monitor", lambda *given: ours), \
                mock.patch.object(monitor, "load_config", lambda: levels):
            self.assertEqual(monitor.main(["room"]), 1)
            self.hold_deploy_lock()  # the deploy's own call: it holds the lock and says so with --locked
            self.assertEqual(monitor.main(["make-room"]), 4)
            self.assertEqual(self.prunes(), [])
            self.assertEqual(monitor.main(["make-room", "--locked"]), 0)
            self.assertEqual(self.prunes(), [("image", "prune", "--force", "--filter", "label=agent-percent.project=1")])

    def test_a_daemon_that_is_not_the_users_is_not_pruned_and_the_alarm_says_so(self):
        for setting in ("rootless", "socket_ok"):
            with self.subTest(setting):
                self.tearDown()
                self.setUp()
                box = self.room(4.8, dangling=GB, cache=GB)
                setattr(box.probes, setting, False)
                box.run()
                self.assertEqual(self.prunes(), [])
                self.assertEqual(box.state_json()["alarms"]["room"]["level"], "warning")

    def test_the_alarm_warns_before_a_hold_and_says_critical_below_the_need(self):
        box = self.room(5.0)  # nothing to prune; 0.46 GB above the need
        with _StandIn() as stand_in:
            box.config["push"]["base"] = stand_in.url
            box.topic.write_text("ap57-test-topic")
            os.chmod(box.topic, 0o600)
            for _ in range(3):
                box.run()
            alarm = box.state_json()["alarms"]["room"]
            self.assertEqual((alarm["level"], alarm["human"], alarm["value"], alarm["threshold"]),
                             ("warning", True, 460, 1000))
            box.probes.disks[box.home] = [38 * GB, int(4.0 * GB)]
            for _ in range(3):
                box.run()
            self.assertEqual(box.state_json()["alarms"]["room"]["level"], "critical")
            box.probes.disks[box.home] = [38 * GB, 8 * GB]
            for _ in range(3):
                box.run()
            self.assertNotIn("room", box.state_json()["alarms"])
            received = [item for item in stand_in.received if "room" in item["headers"]["Title"]]
        self.assertEqual([item["headers"]["Title"] for item in received],
                         ["Agent% room for a lab build: warning", "Agent% room for a lab build: critical",
                          "Agent% room for a lab build: back to normal"])
        self.assertRegex(received[0]["body"], r"^460 MB above the need, \d\d:\d\d UTC$")
        self.assertRegex(received[1]["body"], r"^540 MB below the need, \d\d:\d\d UTC$")

    def test_the_alarm_knows_its_words_on_the_page_in_the_brief_and_in_the_request(self):
        box = self.room(5.0)
        box.run()
        public = json.loads((box.state / "alarms-public.json").read_text())["lines"]
        self.assertIn("little room for a lab build: the project frees its own caches; a person is asked to look", public)
        brief = box.monitor().brief()
        self.assertIn("room for a lab build warning since", brief)
        self.assertIn("460 MB above the need", brief)
        self.assertIn("a person is asked to look", brief)
        request = (box.state / "outbox" / "room.md").read_text()
        self.assertIn("room for a lab build warning", request)
        self.assertIn("Make room on the server's disk for a lab build", request)
        self.assertNotIn("restarts the show", request)
        self.assertEqual(monitor.message("room", "warning", 460, START),
                         ("Agent% room for a lab build: warning", "460 MB above the need, 08:00 UTC"))
        self.assertEqual(monitor.message("room", "critical", -540, START)[1], "540 MB below the need, 08:00 UTC")

    def test_a_warning_that_comes_back_files_one_request_and_adds_seen_again(self):
        box = self.room(5.0)
        box.run()
        for free in (8, 5.0, 8, 5.0):
            box.probes.disks[box.home] = [38 * GB, int(free * GB)]
            box.run()
        self.assertEqual([p.name for p in (box.state / "outbox").glob("*.md")], ["room.md"])
        self.assertEqual((box.state / "outbox" / "room.md").read_text().count("seen again"), 2)
        self.assertEqual(box.monitor().file_requests(box.checkout), 0)
        self.assertEqual(len(list((box.checkout / "admin" / "requests").glob("*-server-room.md"))), 1)
        for free in (8, 5.0):
            box.probes.disks[box.home] = [38 * GB, int(free * GB)]
            box.run()
        self.assertEqual(len(list((box.checkout / "admin" / "requests").glob("*-server-room.md"))), 1)
        self.assertTrue(box.state_json()["alarms"]["room"].get("seen_again"))
        self.assertIn("Seen again; its request is already filed.", box.monitor().brief())

    def test_a_critical_disk_is_left_to_the_disk_alarm(self):
        box = self.room(5.0)
        box.run()
        box.set_main(95)
        box.run()
        self.assertEqual(box.state_json()["alarms"]["room"]["level"], "warning")  # kept as it was
        self.assertEqual(box.state_json()["alarms"]["disk:main"]["level"], "critical")

    def test_a_room_part_of_the_state_of_the_wrong_shape_is_dropped_alone(self):
        box = self.room(8)
        box.run()
        state = box.state_json()
        state["room"] = "x"
        (box.state / "state.json").write_text(json.dumps(state))
        loaded = box.monitor().load_state()
        self.assertEqual(loaded["room"], {})
        self.assertIn("alarms", loaded)
        state["room"] = {"image": GB, "image_at": START}
        (box.state / "state.json").write_text(json.dumps(state))
        self.assertEqual(box.monitor().load_state()["room"]["image"], GB)

    def test_no_private_value_reaches_the_room_outputs(self):
        box = self.room(4.0, dangling=1)
        box.probes.fail = {"docker": LEAK}
        for _ in range(3):
            box.run(minutes=16)
        box.monitor().make_room()
        box.monitor().room()
        box.monitor().file_requests(box.checkout)
        texts = box.outputs()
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
                self.assertNotIn(str(box.root), text, place)


class Kill(BaseException):
    """What a killed program leaves behind: no clean-up runs, because it is not an Exception."""


class Whole(Case):
    """AP-48: a file another program reads is whole under its final name or not there. A write is stopped half-way
    by a stand-in for `Path.write_text`: it writes half of the text to whatever file of the stopped kind it is asked to
    write (the final name or any temporary name) and raises. It counts how often it fired, and every test asserts
    that it did, so a test cannot pass with nothing stopped."""

    def attempt(self, call, match, folder, error):
        real, fired = Path.write_text, []

        def stopped(path, data, *args, **kwargs):
            if match in path.name and (folder is None or path.parent.name == folder):
                real(path, data[:len(data) // 2], *args, **kwargs)
                fired.append(path.name)
                raise error("stopped half-way")
            return real(path, data, *args, **kwargs)

        with mock.patch.object(Path, "write_text", stopped):
            try:
                call()
            except (OSError, Kill):
                pass
        self.assertGreaterEqual(len(fired), 1, "the stop never fired: nothing was tested")
        return fired

    def others(self, folder, final):
        return sorted(p.name for p in Path(folder).iterdir() if p.name != final and final.split(".")[0] in p.name)

    def test_alarms_public_is_whole_when_the_write_is_stopped(self):
        box = self.box
        final = box.state / "alarms-public.json"
        box.set_main(99)
        box.run()
        before = final.read_bytes()
        self.assertTrue(json.loads(before)["lines"])
        box.set_main(50)
        self.attempt(box.run, "alarms-public", None, OSError)
        self.assertEqual(final.read_bytes(), before)
        box.run()
        self.assertNotEqual(final.read_bytes(), before)
        self.assertEqual(json.loads(final.read_text())["lines"], [])

    def test_alarms_public_after_a_kill(self):
        box = self.box
        final = box.state / "alarms-public.json"
        box.set_main(99)
        box.run()
        before = final.read_bytes()
        box.set_main(50)
        self.attempt(box.run, "alarms-public", None, Kill)
        self.assertTrue(self.others(box.state, "alarms-public.json") or final.read_bytes() != before,
                        "the kill left nothing")
        self.assertEqual(final.read_bytes(), before)  # a leftover is only beside the file, never in its place
        json.loads(final.read_text())
        box.run()
        self.assertEqual(json.loads(final.read_text())["lines"], [])
        self.assertEqual(self.others(box.state, "alarms-public.json"), [])
        self.assertEqual(list(box.state.glob("*.tmp")), [])

    def test_state_json_is_whole_when_the_write_is_stopped(self):
        box = self.box
        final = box.state / "state.json"
        box.run()
        before = final.read_bytes()
        self.attempt(box.run, "state", None, OSError)
        self.assertEqual(final.read_bytes(), before)
        json.loads(before)
        box.run()
        self.assertNotEqual(final.read_bytes(), before)

    def test_state_json_after_a_kill(self):
        box = self.box
        final = box.state / "state.json"
        box.run()
        before = final.read_bytes()
        self.attempt(box.run, "state", None, Kill)
        self.assertEqual(final.read_bytes(), before)
        box.run()
        json.loads(final.read_text())
        self.assertNotEqual(final.read_bytes(), before)
        self.assertEqual(self.others(box.state, "state.json"), [])
        self.assertEqual(list(box.state.glob("*.tmp")), [])

    def test_a_request_text_is_whole_when_the_write_is_stopped(self):
        box = self.box
        box.set_main(99)
        self.attempt(box.run, "disk-main", "outbox", OSError)  # the round carries on: a failed text is logged
        self.assertEqual(list((box.state / "outbox").iterdir()), [])
        self.assertEqual(box.monitor().file_requests(box.checkout), 0)
        self.assertEqual(list((box.checkout / "admin" / "requests").iterdir()), [])
        box.run()
        self.assertEqual([p.name for p in (box.state / "outbox").iterdir()], ["disk-main.md"])

    def test_a_request_text_after_a_kill_is_never_filed_half(self):
        box = self.box
        requests = box.checkout / "admin" / "requests"
        box.set_main(99)
        self.attempt(box.run, "disk-main", "outbox", Kill)
        self.assertEqual(box.monitor().file_requests(box.checkout), 0)
        self.assertEqual(list(requests.iterdir()), [])
        self.assertNotIn("written:", box.out.getvalue())
        box.run()
        outbox = box.state / "outbox"
        self.assertEqual([p.name for p in outbox.iterdir()], ["disk-main.md"])
        text = (outbox / "disk-main.md").read_text()
        self.assertTrue(text.rstrip().endswith("## Seen again"))
        box.monitor().file_requests(box.checkout)
        filed = list(requests.iterdir())
        self.assertEqual(len(filed), 1)
        self.assertEqual(filed[0].read_text(), text)

    def test_the_request_file_is_whole_when_the_write_is_stopped(self):
        for error in (OSError, Kill):
            with self.subTest(error=error.__name__):
                self.tearDown()
                self.setUp()
                box = self.box
                requests = box.checkout / "admin" / "requests"
                box.set_main(99)
                box.run()
                waiting = box.state / "outbox" / "disk-main.md"
                text = waiting.read_text()
                self.attempt(lambda: box.monitor().file_requests(box.checkout), "server-disk-main", "requests", error)
                self.assertEqual(list(requests.glob("*.md")), [])  # nothing under a final name
                self.assertEqual(waiting.read_text(), text)  # the text is still waiting
                box.out.truncate(0)
                self.assertEqual(box.monitor().file_requests(box.checkout), 0)
                filed = list(requests.glob("*.md"))
                self.assertEqual(len(filed), 1)
                self.assertEqual(filed[0].read_text(), text)
                self.assertEqual([p.name for p in requests.iterdir()], [filed[0].name])
                self.assertFalse(waiting.exists())

    def test_a_stopped_write_leaves_no_temporary_file_behind(self):
        box = self.box
        box.set_main(99)
        box.run()
        box.set_main(50)
        self.attempt(box.run, "alarms-public", None, OSError)
        self.attempt(box.run, "state", None, OSError)
        self.attempt(lambda: box.monitor().file_requests(box.checkout), "server-disk-main", "requests", OSError)
        left = [str(p.relative_to(box.root)) for p in box.root.rglob("*") if p.is_file() and p.name.endswith(".tmp")]
        self.assertEqual(left, [])
        box.state.joinpath("outbox", "gone.md").unlink(missing_ok=True)
        self.assertEqual(self.others(box.state, "alarms-public.json"), [])

    def test_an_old_leftover_in_the_outbox_is_deleted_and_a_new_one_is_not(self):
        box = self.box
        box.set_main(99)
        box.run()
        outbox = box.state / "outbox"
        old, new = outbox / "disk-main.md.tmp", outbox / "memory-main.md.tmp"
        old.write_text("half"), new.write_text("half")
        long_ago = time.time() - 3600
        os.utime(old, (long_ago, long_ago))
        box.monitor().file_requests(box.checkout)
        self.assertFalse(old.exists())
        self.assertTrue(new.exists())  # a write may be under way
        self.assertEqual(sorted(p.name for p in (box.checkout / "admin" / "requests").iterdir()),
                         [p.name for p in (box.checkout / "admin" / "requests").glob("*-server-disk-main.md")])


if __name__ == "__main__":
    unittest.main()
