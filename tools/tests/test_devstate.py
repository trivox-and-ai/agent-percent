"""Checks of the development state's exporter and its route (AP-25). Temporary Git repositories, a fake /proc, a fake
usage memory and alarm files made by the real monitor class with fake probes; nothing real is read or changed but the
checkout's own documents and run records. A failure names the kind of value and the input, never the value
(condition 8 of runs/AP-25/06-plan-decision.md)."""
import builtins
import configparser
import contextlib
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
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "tools"))
import check_private  # noqa: E402
import devstate  # noqa: E402

WORKFLOW = REPO / "docs" / "workflow.md"
TEMPLATE = REPO / "docs" / "templates" / "run-record.md"
# Files under runs/ that open with frontmatter but are evidence, not a run record (AP-62, condition 3).
NOT_RECORDS = {"runs/AP-18/reference-episode.md"}
WORD = re.compile(r"[a-z][a-z0-9-]{0,30}")
UNITS = REPO / "infra" / "prod-server"
RESULTS_CHECK = UNITS / "results-check"
UNDER_TEST = None  # the markers folder of this whole module, set by setUpModule (AP-82, condition 2)
SAVED = {}


def setUpModule():
    """Every test runs with AGENT_PERCENT_DEV_STATE set to a temporary folder: since AP-82 the user's default markers
    folder holds the live page's file, and no test may reach it."""
    global UNDER_TEST
    UNDER_TEST = Path(tempfile.mkdtemp())
    SAVED["value"] = os.environ.get("AGENT_PERCENT_DEV_STATE")
    os.environ["AGENT_PERCENT_DEV_STATE"] = str(UNDER_TEST / "marks")


def tearDownModule():
    if SAVED.get("value") is None:
        os.environ.pop("AGENT_PERCENT_DEV_STATE", None)
    else:
        os.environ["AGENT_PERCENT_DEV_STATE"] = SAVED["value"]
    subprocess.run(["rm", "-rf", str(UNDER_TEST)])


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def frontmatter(path):
    """The lines of a file's frontmatter, between its first two `---` lines; None when it has none."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        return None
    return lines[1:lines.index("---", 1)]


def records():
    """{repository-relative path: {"stage": value or None, "role": value or None}} for every record under runs/."""
    found = {}
    for path in sorted((REPO / "runs").glob("*/*.md")):
        lines = frontmatter(path)
        if lines is None:
            continue
        values = {}
        for key in ("stage", "role"):
            line = next((line for line in lines if re.match(rf"{key}:", line)), None)
            values[key] = line.split(":", 1)[1].strip() if line is not None else None
        found[path.relative_to(REPO).as_posix()] = values
    return found


def shown(values):
    """Values as a failing test may print them: a plain word, or a fixed stand-in (a record is public input)."""
    return sorted(value if WORD.fullmatch(value) else "(not a plain word)" for value in values)


def leak_message(kind, place, value):
    """What a failing privacy check says: the kind and the input, never the value (condition 8)."""
    return f"{kind} in {place} reached the file"


def private_values():
    """Known test values of every kind, made when the test runs (this file is scanned too): {kind: value}."""
    values = {
        "a made-up host name": "devhost" + "qzx",
        "a made-up login": "devlogin" + "qzx",
        "a home path": "/ho" + "me/devuserqz/secret.txt",
        "an IPv4 address": "10.66" + ".21.7",
        "an IPv6 address": "fd00:12" + ":34::9",
        "an email address": "dev.leak" + "@" + "qzmail.org",
        "a GitHub login": "qzgit" + "hubber",
        "a GitHub token": "ghp_" + "Ab3" * 12,
    }
    for number, name in enumerate(sorted(devstate.own_names())):  # the login is left out when it is a public word
        values[f"a real name of this computer ({number})"] = name
    return values


CHAT = "viewer" + "chatqz says go faster"


class World:
    """A development repository with one ticket and two agent files, a work folder, a fake /proc, a markers' folder, a
    usage memory, a monitor folder and a results folder, all temporary."""

    def __init__(self, test):
        self.box = Path(tempfile.mkdtemp())
        test.addCleanup(subprocess.run, ["rm", "-rf", str(self.box)])
        self.repo, self.work = self.box / "dev", self.box / "work"
        self.proc, self.marks = self.box / "proc", self.box / "marks"
        self.cache, self.monitor, self.results = self.box / "cache", self.box / "monitor", self.box / "results"
        for folder in (self.repo, self.work, self.proc, self.cache, self.monitor, self.results):
            folder.mkdir()
        self.now = time.time()
        self.git("init", "-q", "-b", "main")
        self.write("board/in-progress/001-AP-900.md", "---\nkey: AP-900\ntitle: A made-up ticket for the test\n---\n")
        self.write(".claude/agents/reviewer.md", "---\nname: reviewer\ndescription: Reviews a change. More words.\n---\n")
        self.write(".claude/agents/tester.md", "---\nname: tester\ndescription: Tests a change.\n---\n")
        self.commit("start", self.now - 3600)
        self.pid = 1000

    def write(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def git(self, *args, when=None):
        when = int(when or self.now)
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
               "GIT_COMMITTER_EMAIL": "t@example.com", "GIT_AUTHOR_DATE": f"@{when} +0000",
               "GIT_COMMITTER_DATE": f"@{when} +0000"}
        return subprocess.run(["git", "-C", str(self.repo), *args], env=env, check=True, capture_output=True).stdout

    def commit(self, message, when=None):
        self.git("add", "-A")
        self.git("commit", "-q", "--no-verify", "-m", message, when=when)

    def record(self, key, name, stage, when=None):
        self.write(f"runs/{key}/{name}", f"---\nticket: {key}\nstage: {stage}\n---\n\nbody\n")
        self.commit(f"record {name}", when)

    def session(self, args=("claude",), cwd=None, name="claude"):
        self.pid += 1
        folder = self.proc / str(self.pid)
        folder.mkdir()
        (folder / "comm").write_text(name + "\n")
        (folder / "cmdline").write_bytes(b"\0".join(arg.encode() for arg in args) + b"\0")
        os.symlink(str(cwd or self.work), folder / "cwd")
        return folder

    def begin(self, key="AP-900", stage="build", role="developer", ago=60):
        self.assert_true(devstate.begin(key, stage, role, folder=self.marks, now=self.now - ago))

    def assert_true(self, value):
        if not value:
            raise AssertionError("begin refused a valid marker")

    def usage(self, percent, reset_in=3600):
        windows = {"five_hour": {"utilization": percent / 100, "resetsAt": self.now + reset_in},
                   "seven_day": {"utilization": 0.1, "resetsAt": self.now + 86400}}
        (self.cache / "usage.json").write_text(json.dumps({"asked": self.now, "windows": windows, "cost_usd": 0}))

    def alarms(self, lines, at=None, **more):
        body = {"at": devstate.iso(self.now if at is None else at), "lines": lines, **more}
        (self.monitor / "alarms-public.json").write_text(json.dumps(body))

    def given(self, **changed):
        given = dict(now=self.now, results=self.results, repo=self.repo, work=str(self.work), proc=str(self.proc),
                     uid=os.getuid(), marks=self.marks, cache=self.cache, monitor=self.monitor)
        given.update(changed)
        return given

    def state(self, **changed):
        return devstate.state(**self.given(**changed))

    def export(self, **changed):
        data = devstate.export(**self.given(**changed))
        return data, json.loads((self.marks / devstate.NAME).read_text())


DISK_HELD = "disk nearly full: the lab records no new films and builds no images"
MEMORY = "memory low on the server: the show may be slow"


class Item1OneLine(unittest.TestCase):
    """DoD 1: one line, working on which ticket and stage, resting for a human decision, or waiting for tokens."""

    def setUp(self):
        self.world = World(self)

    def test_three_states(self):
        world = self.world
        found = world.state()
        self.assertEqual((found["state"], found["line"]), ("resting", devstate.LINES["away"]))
        world.session()
        found = world.state()
        self.assertEqual((found["state"], found["line"]), ("resting", devstate.LINES["idle"]))
        world.begin()
        found = world.state()
        self.assertEqual(found["state"], "working")
        self.assertEqual(found["line"], "Development works: AP-900, build (developer), since "
                         f"{devstate.hhmm(world.now - 60)} UTC.")
        world.usage(85)
        found = world.state()
        self.assertEqual((found["state"], found["line"]),
                         ("tokens", f"Development waits for some tokens until {devstate.hhmm(world.now + 3600)} UTC."))

    def test_tokens_win_over_working(self):
        world = self.world
        world.session()
        world.begin()
        world.usage(90)
        self.assertEqual(world.state()["state"], "tokens")

    def test_a_reset_window_is_not_waiting(self):
        world = self.world
        world.usage(95, reset_in=-10)
        self.assertEqual(world.state()["state"], "resting")

    def test_unknown_never_guessed(self):
        world = self.world
        world.session()
        world.begin()
        cases = {
            "an unreadable /proc": dict(proc=str(world.box / "no-proc")),
            "no development repository given": dict(repo=None),
            "a development repository that is not there": dict(repo=world.box / "gone"),
            "no work folder given": dict(work=""),
            "a markers' folder that is a file": dict(marks=world.box / "dev" / "board" / "in-progress" /
                                                     "001-AP-900.md"),
        }
        for case, given in cases.items():
            with self.subTest(case=case):
                if case == "no development repository given":
                    with mock.patch.dict(os.environ, {"AGENT_PERCENT_DEV_REPO": ""}):
                        found = world.state(**given)
                else:
                    found = world.state(**given)
                self.assertEqual((found["state"], found["line"]), ("unknown", devstate.LINES["unknown"]), case)

    def test_a_missing_repository_is_unknown_also_with_no_stage_marked(self):
        world = self.world
        world.session()
        self.assertEqual(world.state(repo=world.box / "gone")["state"], "unknown")
        with mock.patch.dict(os.environ, {"AGENT_PERCENT_DEV_REPO": ""}):
            self.assertEqual(world.state(repo=None)["state"], "unknown")

    def test_an_unreadable_working_folder_of_a_session_is_unknown(self):
        world = self.world
        folder = world.session()
        os.unlink(folder / "cwd")
        (folder / "cwd").write_text("not a link")  # readlink fails with another error than "gone"
        self.assertEqual(world.state()["state"], "unknown")

    def test_a_damaged_usage_memory_is_unknown(self):
        world = self.world
        (world.cache / "usage.json").write_text("{not json")
        self.assertEqual(world.state()["state"], "unknown")

    def test_a_print_session_or_one_elsewhere_or_of_another_user_is_no_session(self):
        world = self.world
        world.begin()
        world.session(args=("claude", "-p", "Reply with: ok"))
        world.session(args=("claude", "--print"))
        world.session(cwd=world.box)
        world.session(name="claudex")
        self.assertEqual(world.state()["state"], "resting")
        world.session()
        self.assertEqual(world.state(uid=os.getuid() + 1)["state"], "resting")
        self.assertEqual(world.state()["state"], "working")

    def test_a_session_that_ended_is_no_session(self):
        world = self.world
        world.begin()
        folder = world.session()
        self.assertEqual(world.state()["state"], "working")
        os.unlink(folder / "cwd")  # a zombie, or a process that ends while it is read: its working folder is gone
        self.assertEqual(world.state()["state"], "resting")


class Item2RecordsAndScan(unittest.TestCase):
    """DoD 2: from the run records and the usage guard, through a file with nothing private; the scan runs on it."""

    longMessage = False  # a failure says only the message given, never the values compared (condition 8)

    def setUp(self):
        self.world = World(self)
        self.world.session()

    def test_the_private_data_scan_runs_on_every_text_field_and_the_whole_file(self):
        world = self.world
        world.begin()
        seen = []

        class Recorder(check_private.Scan):
            def text(self, place, text):
                seen.append(text)
                super().text(place, text)

        with mock.patch.object(check_private, "Scan", Recorder):
            data, found = world.export()
        self.assertIn(data.decode(), seen, "the whole file did not pass the scan")
        self.assertIn("A made-up ticket for the test", seen)
        self.assertIn("Reviews a change.", seen)
        self.assertEqual(found["state"], "working")

    def test_the_whole_file_is_scanned_again_and_a_finding_makes_it_not_known(self):
        world = self.world
        world.begin()
        world.write("board/in-progress/001-AP-900.md", "---\ntitle: mail " + "dev.leak" + "@" + "qzmail.org\n---\n")
        check = devstate.Filter()
        check.text = lambda value: value  # as if a field had been missed
        data, found = world.export(check=check)
        self.assertNotIn(b"qzmail", data, leak_message("an email address", "the board title", None))
        self.assertEqual(found["state"], "unknown")
        self.assertGreater(found["refused"], 0)

    def test_a_marker_is_ended_by_a_record_of_its_stage(self):
        world = self.world
        world.begin(stage="build", ago=120)
        self.assertEqual(world.state()["state"], "working")
        world.record("AP-900", "07-build.md", "build")
        self.assertEqual(world.state()["state"], "resting")

    def test_a_record_named_retro_ends_a_retro_and_10_pm_ends_a_product_review(self):
        world = self.world
        world.begin(stage="retro", role="supervisor", ago=120)
        world.begin(stage="product-review", role="pm", ago=100)
        world.record("AP-900", "retro.md", "retro")
        self.assertEqual([work["stage"] for agent in world.state()["agents"] for work in agent["work"]],
                         ["product-review"])
        world.record("AP-900", "10-pm.md", "product-review")
        self.assertEqual(world.state()["state"], "resting")

    def test_the_stage_comes_from_the_frontmatter_never_from_the_file_name(self):
        world = self.world
        world.begin(stage="build", ago=120)
        world.record("AP-900", "07-build.md", "review")
        self.assertEqual(world.state()["state"], "working")

    def test_a_record_older_than_the_marker_does_not_end_it(self):
        world = self.world
        world.record("AP-900", "07-build.md", "build", when=world.now - 600)
        world.begin(stage="build", ago=120)
        self.assertEqual(world.state()["state"], "working")

    def test_a_record_on_another_local_branch_ends_it(self):
        world = self.world
        world.begin(stage="build", ago=120)
        world.git("checkout", "-q", "-b", "agent/AP-900-topic")
        world.record("AP-900", "07-build.md", "build")
        world.git("checkout", "-q", "main")
        self.assertEqual(world.state()["state"], "resting")

    def test_the_state_is_read_from_the_development_repository_not_from_a_checkout_of_main(self):
        world = self.world
        world.begin(stage="build", ago=120)
        world.git("checkout", "-q", "-b", "agent/AP-900-topic")
        world.record("AP-900", "07-build.md", "build")
        world.git("checkout", "-q", "main")
        show = world.box / "show"
        subprocess.run(["git", "clone", "-q", "--single-branch", "-b", "main", str(world.repo), str(show)], check=True)
        self.assertEqual(world.state(repo=show)["state"], "working")  # it cannot see the branch
        self.assertEqual(world.state()["state"], "resting")

    def test_the_guard_judges_the_usage_and_is_never_asked_for_it(self):
        world = self.world
        world.usage(85)
        guard = load("devstate_test_guard", devstate.GUARD)
        guard.current = mock.Mock(side_effect=AssertionError("current() was called"))
        guard.ask = mock.Mock(side_effect=AssertionError("ask() was called"))
        self.assertEqual(world.state(guard=guard)["state"], "tokens")
        guard.current.assert_not_called()
        guard.ask.assert_not_called()

    def test_every_stage_of_the_run_records_is_accepted(self):
        stages = {values["stage"] for values in records().values() if values["stage"]}
        self.assertTrue(stages)
        self.assertEqual(shown(stages - set(devstate.STAGES)), [])

    def test_every_role_of_the_run_records_is_accepted(self):
        roles = {values["role"] for values in records().values() if values["role"]}
        self.assertTrue(roles)
        self.assertEqual(shown(roles - set(devstate.ROLES)), [])

    def test_every_record_names_its_stage_and_role(self):
        found = records()
        self.assertTrue(set(found) >= NOT_RECORDS, "a file of the named list is gone: take it off the list")
        lacking = sorted(path for path, values in found.items()
                         if path not in NOT_RECORDS and not (values["stage"] and values["role"]))
        self.assertEqual(lacking, [])

    def test_every_stage_and_role_pair_of_the_records_is_marked_by_begin(self):
        marks = Path(tempfile.mkdtemp())  # the test's own state folder, never the real one
        self.addCleanup(subprocess.run, ["rm", "-rf", str(marks)])
        pairs = {(values["stage"], values["role"]) for values in records().values() if values["stage"]}
        self.assertTrue(pairs)
        refused = [f"{shown([stage])[0]} by {shown([role or '-'])[0]}" for stage, role in sorted(pairs, key=str)
                   if not devstate.begin("AP-900", stage, role or "", folder=marks, now=time.time())]
        self.assertEqual(refused, [])
        self.assertTrue((marks / "AP-900.close.json").is_file())


class Item4Agents(unittest.TestCase):
    """DoD 4: every agent listed; for each at work its line, ticket, stage, since, the next steps and the expected one."""

    def setUp(self):
        self.world = World(self)

    def names(self, found):
        return [agent["name"] for agent in found["agents"]]

    def test_every_agent_is_listed(self):
        world = self.world
        world.write(".claude/agents/designer.md", "---\nname: designer\ndescription: Designs.\n---\n")
        names = self.names(world.state())
        for name in ("designer", "reviewer", "tester", "developer", "decider", "speedrun-agent"):
            self.assertIn(name, names)
        self.assertEqual(len(names), len(set(names)))

    def test_the_listed_agent_files_are_the_real_ones(self):
        found = devstate.state(now=time.time(), results=Path(tempfile.mkdtemp()), repo=REPO, work="", proc="/proc",
                               marks=Path(tempfile.mkdtemp()), cache=Path(tempfile.mkdtemp()),
                               monitor=Path(tempfile.mkdtemp()))
        self.assertEqual(found["state"], "unknown")  # no work folder given
        found = devstate.state(now=time.time(), results=Path(tempfile.mkdtemp()), repo=REPO,
                               work=tempfile.mkdtemp(), proc="/proc", marks=Path(tempfile.mkdtemp()),
                               cache=Path(tempfile.mkdtemp()), monitor=Path(tempfile.mkdtemp()))
        files = sorted(path.stem for path in (REPO / ".claude" / "agents").glob("*.md"))
        self.assertEqual(sorted(a["name"] for a in found["agents"] if a["has_file"]), files)

    def test_a_working_entry_has_every_field(self):
        world = self.world
        world.session()
        world.begin(stage="review", role="reviewer")
        reviewer = next(a for a in world.state()["agents"] if a["name"] == "reviewer")
        self.assertTrue(reviewer["at_work"])
        self.assertEqual(reviewer["work"], [{
            "ticket": "AP-900", "title": "A made-up ticket for the test", "stage": "review",
            "action": "reviews the change against its Definition of Done", "since": devstate.iso(round(world.now - 60, 1)),
            "next": [{"step": "test", "if": "merge"}, {"step": "build", "if": "change"}, {"step": "park", "if": "park"}],
            "expected": "test"}])
        self.assertEqual(reviewer["role"], "Reviews a change.")
        idle = next(a for a in world.state()["agents"] if a["name"] == "tester")
        self.assertEqual((idle["at_work"], idle["work"]), (False, []))

    def test_the_workflow_table_and_the_mapping_agree(self):
        rows = []
        table = False
        for line in WORKFLOW.read_text().splitlines():
            if line.startswith("| # | Stage |"):
                table = True
                continue
            if table and not line.startswith("|"):
                break
            if table and not line.startswith("|---"):
                rows.append(re.sub(r"\s*\(.*\)\s*$", "", line.split("|")[2].strip()))
        self.assertEqual(rows, list(devstate.WORKFLOW))
        mapped = {stage for stage in devstate.WORKFLOW.values() if stage} | set(devstate.DECIDED)
        self.assertEqual(sorted(mapped ^ set(devstate.STAGES)), [])
        self.assertEqual(sorted(set(devstate.STEPS) ^ set(devstate.STAGES)), [])
        for row in devstate.DECIDED.values():
            self.assertIn(row, devstate.WORKFLOW)
        for stage, (action, steps, expected) in devstate.STEPS.items():
            self.assertIn(expected, [step for step, _ in steps], stage)
            for step, _ in steps:
                self.assertIn(step, (*devstate.STAGES, "park", "done"), stage)

    def test_the_template_the_workflow_and_devstate_name_the_same_stages(self):
        line = next(line for line in TEMPLATE.read_text().splitlines() if line.startswith("stage:"))
        template = {word.strip() for word in line.split("#", 1)[1].split("|")}
        mapped = {stage for stage in devstate.WORKFLOW.values() if stage} | set(devstate.DECIDED)
        self.assertEqual(shown(template ^ mapped), [])
        self.assertEqual(shown(template ^ set(devstate.STAGES)), [])

    def test_a_verdict_the_page_shows_is_a_result_value_of_the_template(self):
        line = next(line for line in TEMPLATE.read_text().splitlines() if line.startswith("result:"))
        listed = {}  # stage group -> the result values the template lists for it
        for part in line.split("#", 1)[1].split(";"):
            group, values = part.split(":")
            listed[group.strip()] = {value.strip() for value in values.split("|")}
        groups = {"compliance": "compliance", "compliance-plan": "compliance", "review": "review", "test": "test",
                  "plan-decision": "decider", "decision": "decider"}
        # "parked" of the decider has no value in the template; it is a finding for the pm (runs/AP-62/07-build.md).
        outside = {("plan-decision", "parked")}
        for stage, group in groups.items():
            for _, verdict in devstate.STEPS[stage][1]:
                if (stage, verdict) not in outside:
                    self.assertIn(verdict.replace(" ", "-"), listed[group], (stage, verdict))

    def test_the_roles_table_of_the_workflow_names_every_role(self):
        text = WORKFLOW.read_text()
        table = text.split("\n## Roles\n", 1)[1].split("\n## ", 1)[0]
        named = set(re.findall(r"^\| `([a-z-]+)` \|", table, re.M))
        self.assertEqual(shown(named ^ set(devstate.ROLES)), [])

    def test_after_the_test_come_the_retro_the_close_and_the_deploy(self):
        chain, stage = ["test"], "test"
        while stage in devstate.STEPS and len(chain) < 20:
            stage = devstate.STEPS[stage][2]
            chain.append(stage)
        self.assertEqual(chain, ["test", "retro", "close", "deploy", "done"])

    def test_at_most_50_agent_files_and_the_rest_counted(self):
        world = self.world
        for number in range(100):
            world.write(f".claude/agents/agent{number:03d}.md", f"---\ndescription: Agent {number}.\n---\n")
        found = world.state()
        self.assertEqual(sum(agent["has_file"] for agent in found["agents"]), 50)
        self.assertGreaterEqual(found["refused"], 52)

    def test_a_long_role_is_cut(self):
        world = self.world
        world.write(".claude/agents/reviewer.md", "---\ndescription: " + "word " * 2000 + "\n---\n")
        role = next(a for a in world.state()["agents"] if a["name"] == "reviewer")["role"]
        self.assertLessEqual(len(role), devstate.TEXT_MOST)
        self.assertTrue(role.endswith("..."))


class Item5NothingPrivate(unittest.TestCase):
    """DoD 5: no host name, outside path, address, account or viewer chat reaches the file, put into every input."""

    longMessage = False  # a failure says only the message given, never the values compared (condition 8)

    def setUp(self):
        self.world = World(self)
        self.world.session()
        self.values = private_values()
        more = self.world.box / "more.txt"
        more.write_text(self.values["a GitHub login"] + "\n")
        names = mock.patch.object(devstate, "own_names", lambda: [self.values["a made-up host name"],
                                                                  self.values["a made-up login"],
                                                                  *self.real()])
        names.start()
        self.addCleanup(names.stop)
        environment = mock.patch.dict(os.environ, {check_private.MORE: str(more)})
        environment.start()
        self.addCleanup(environment.stop)

    def real(self):
        return [value for kind, value in self.values.items() if kind.startswith("a real name")]

    def assert_absent(self, data, place):
        for kind, value in self.values.items():
            self.assertNotIn(value.lower().encode(), data.lower(), leak_message(kind, place, value))
        self.assertNotIn(CHAT.encode(), data, leak_message("a chat line", place, CHAT))

    def each(self, place, put):
        """Puts each value into an input with `put` and exports; asserts no value reached the file; [(kind, state)]."""
        results = []
        for kind, value in self.values.items():
            with self.subTest(kind=kind):
                put(value)
                data, found = self.world.export()
                results.append((kind, found))
                self.assert_absent(data, place)
        return results

    def test_the_failing_message_never_holds_the_value(self):
        for kind, value in self.values.items():
            self.assertNotIn(value, leak_message(kind, "the board title", value))

    def test_in_the_board_title(self):
        self.world.begin()
        for kind, found in self.each("the board title", lambda value: self.world.write(
                "board/in-progress/001-AP-900.md", f"---\ntitle: Ticket of {value} here\n---\n")):
            self.assertEqual(found["state"], "working", kind)  # the field was refused, not the whole file
            title = next(a for a in found["agents"] if a["name"] == "developer")["work"][0]["title"]
            self.assertEqual(title, devstate.HIDDEN, kind)

    def test_in_an_agent_description(self):
        for kind, found in self.each("an agent description", lambda value: self.world.write(
                ".claude/agents/reviewer.md", f"---\ndescription: Reviews for {value} today.\n---\n")):
            self.assertEqual(found["state"], "resting", kind)
            self.assertEqual(next(a for a in found["agents"] if a["name"] == "reviewer")["role"], devstate.HIDDEN)

    def test_in_the_story(self):
        story = self.world.results / "story.jsonl"
        for kind, found in self.each("the story", lambda value: story.write_text(
                json.dumps({"kind": "rest", "why": value, "text": value}) + "\n")):
            self.assertEqual(found["operational"]["state"], "fault", kind)
        for kind, found in self.each("the story", lambda value: story.write_text(
                json.dumps({"kind": "rest", "why": "away", "text": value}) + "\n")):
            self.assertEqual(found["operational"]["line"], devstate.OPERATIONAL["away"][1], kind)

    def test_in_the_usage_memory(self):
        def put(value):
            windows = {name: {"utilization": 0.9, "resetsAt": self.world.now + 600, "note": value}
                       for name in ("five_hour", "seven_day")}
            (self.world.cache / "usage.json").write_text(json.dumps({"asked": self.world.now, "windows": windows,
                                                                    "who": value}))
        for kind, found in self.each("the usage memory", put):
            self.assertEqual(found["state"], "tokens", kind)

    def test_in_the_alarm_file(self):
        world = self.world
        for kind, found in self.each("an alarm line", lambda value: world.alarms([MEMORY, f"disk full: {value}"])):
            self.assertEqual(found["alarms"], [MEMORY], kind)
        for kind, found in self.each("an extra key of the alarm file", lambda value: world.alarms(
                [MEMORY], extra=value, path=str(world.monitor / "alarms-public.json"))):
            self.assertEqual((found["alarms"], found["monitor"]), ([MEMORY], "fresh"), kind)
        for kind, found in self.each("the time of the alarm file", lambda value: (
                world.monitor / "alarms-public.json").write_text(json.dumps({"at": value, "lines": [MEMORY]}))):
            self.assertEqual(found["monitor"], "stale", kind)

    def test_the_monitor_folder_path_is_never_written(self):
        world = self.world
        for kind, value in self.values.items():
            with self.subTest(kind=kind):
                folder = world.box / ("monitor-" + re.sub(r"[^A-Za-z0-9]", "-", value))
                folder.mkdir(exist_ok=True)
                for content in (None, "{torn"):
                    if content:
                        (folder / "alarms-public.json").write_text(content)
                    data, _ = world.export(monitor=folder)
                    self.assert_absent(data, "the monitor folder")
                    self.assertNotIn(str(folder).encode(), data, leak_message(kind, "the monitor folder", value))

    def test_in_a_session_process(self):
        world = self.world
        world.begin()
        for kind, value in self.values.items():
            with self.subTest(kind=kind):
                folder = world.work / re.sub(r"[^A-Za-z0-9]", "-", value)
                folder.mkdir(exist_ok=True)
                world.session(args=("claude", "--resume", value), cwd=folder)
                data, found = world.export()
                self.assert_absent(data, "a session process")
                self.assertEqual(found["state"], "working", kind)

    def test_in_a_branch_name_and_a_record_name(self):
        world = self.world
        world.begin(ago=120)
        for kind, value in self.values.items():
            with self.subTest(kind=kind):
                branch = "agent/AP-900-" + re.sub(r"[^A-Za-z0-9]", "-", value)
                world.git("checkout", "-q", "-b", branch)
                world.record("AP-900", re.sub(r"[^A-Za-z0-9.]", "-", value) + ".md", "plan")
                world.git("checkout", "-q", "main")
                data, found = world.export()
                self.assert_absent(data, "a branch or record name")
                self.assertEqual(found["state"], "working", kind)  # nothing was refused as a whole

    def test_viewer_chat_beside_the_results_is_not_read(self):
        (self.world.results / "chat.jsonl").write_text(json.dumps({"text": CHAT, "kind": "rest", "why": "away"}) + "\n")
        data, _ = self.world.export()
        self.assert_absent(data, "the chat file")

    def test_begin_refuses_a_bad_value_and_never_repeats_it(self):
        token = self.values["a GitHub token"]
        for arguments in (["begin", token, "build", "developer"], ["begin", "AP-900", token, "developer"],
                          ["begin", "AP-900", "build", token], ["end", "AP-900", token]):
            with self.subTest(place=arguments.index(token)):
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                        mock.patch.dict(os.environ, {"AGENT_PERCENT_DEV_STATE": str(self.world.marks)}):
                    code = devstate.main(arguments)
                self.assertEqual(code, 2)
                said = out.getvalue() + err.getvalue()
                self.assertNotIn(token, said, leak_message("a token", "the output of begin", token))
                self.assertNotIn(str(Path.home()), said, "a home path in the output of begin")
                self.assertTrue(said.startswith("refused:"))

    def test_a_failing_export_prints_fixed_words_only(self):
        token = self.values["a GitHub token"]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                mock.patch.object(devstate, "export", side_effect=OSError(f"{token} {Path.home()}/x")):
            self.assertEqual(devstate.main(["export"]), 1)
        said = out.getvalue() + err.getvalue()
        self.assertNotIn(token, said, leak_message("a token", "the output of a failing export", token))
        self.assertNotIn(str(Path.home()), said, "a home path in the output of a failing export")
        self.assertEqual(said, "the export failed (OSError)\n")

    def test_the_file_and_the_markers_stay_out_of_git(self):
        # AP-82: the file a default export writes is marker_folder() / NAME, outside the repository; nothing is written
        with mock.patch.dict(os.environ, {"AGENT_PERCENT_DEV_STATE": "", "XDG_STATE_HOME": ""}):
            folder = devstate.marker_folder().resolve()
        self.assertFalse(folder.is_relative_to(REPO.resolve()))
        self.assertFalse((folder / devstate.NAME).is_relative_to(REPO.resolve()))


class Item6Alarms(unittest.TestCase):
    """DoD 6: one plain line per open alarm, and every case of the alarm file (the plan's table and condition 3)."""

    def setUp(self):
        self.world = World(self)
        self.world.session()
        self.world.begin()

    def test_the_lines_of_the_real_monitor(self):
        suite = load("devstate_test_monitor", REPO / "infra" / "monitor" / "test_monitor.py")
        box = suite.Box(self.world.box / "monitor-world")
        box.probes.t = self.world.now
        box.set_main(99)
        box.run()
        public = json.loads((box.state / "alarms-public.json").read_text())
        self.assertTrue(any(line.startswith("disk nearly full") for line in public["lines"]))
        found = self.world.state(monitor=box.state)
        self.assertEqual((found["monitor"], found["alarms"]), ("fresh", public["lines"]))
        self.assertEqual(found["state"], "working")

    def test_one_line_per_alarm_and_the_state_line_stays(self):
        self.world.alarms([DISK_HELD, MEMORY])
        found = self.world.state()
        self.assertEqual(found["alarms"], [DISK_HELD, MEMORY])
        self.assertEqual(found["state"], "working")
        self.assertTrue(found["line"].startswith("Development works: AP-900"))

    def test_no_file_no_line_and_no_change(self):
        found = self.world.state()
        self.assertEqual((found["monitor"], found["alarms"], found["state"]), ("absent", [], "working"))

    def test_fresh_and_stale_on_both_sides_of_the_limit(self):
        world = self.world
        for age, expected in ((299, "fresh"), (301, "stale"), (-59, "fresh"), (-61, "stale")):
            with self.subTest(age=age):
                world.alarms([MEMORY], at=world.now - age)
                found = world.state()
                self.assertEqual(found["monitor"], expected)
                self.assertEqual(found["alarms"], [MEMORY] if expected == "fresh" else [devstate.MONITOR_SILENT])
                self.assertEqual(found["state"], "working")

    def test_every_damaged_shape_says_the_monitor_sentence(self):
        world = self.world
        path = world.monitor / "alarms-public.json"
        whole = json.dumps({"at": devstate.iso(world.now), "lines": [MEMORY, DISK_HELD]})
        shapes = {
            "torn": whole[:len(whole) // 2],
            "lines a string": json.dumps({"at": devstate.iso(world.now), "lines": MEMORY}),
            "lines a dict": json.dumps({"at": devstate.iso(world.now), "lines": {"a": MEMORY}}),
            "lines of lists": json.dumps({"at": devstate.iso(world.now), "lines": [[MEMORY]]}),
            "lines of numbers": json.dumps({"at": devstate.iso(world.now), "lines": [1, 2]}),
            "a list": json.dumps([MEMORY]),
            "deep nesting": "[" * 10000 + "]" * 10000,
            "over 64 KB": json.dumps({"at": devstate.iso(world.now), "lines": [MEMORY] * 5000, "pad": "x" * 5_000_000}),
        }
        for shape, text in shapes.items():
            with self.subTest(shape=shape):
                path.write_text(text)
                found = world.state()
                self.assertEqual((found["monitor"], found["alarms"]), ("damaged", [devstate.MONITOR_SILENT]))
                self.assertEqual(found["state"], "working")
                self.assertGreater(found["refused"], 0)

    def test_a_link_or_a_folder_in_place_of_the_file_is_damaged(self):
        world = self.world
        target = world.box / "elsewhere.json"
        target.write_text(json.dumps({"at": devstate.iso(world.now), "lines": [MEMORY]}))
        path = world.monitor / "alarms-public.json"
        os.symlink(target, path)
        self.assertEqual(world.state()["monitor"], "damaged")
        path.unlink()
        path.mkdir()
        self.assertEqual(world.state()["monitor"], "damaged")

    def test_the_previous_file_is_never_read_back(self):
        world = self.world
        world.alarms([MEMORY])
        world.export()
        (world.monitor / "alarms-public.json").write_text("{torn")
        _, found = world.export()
        self.assertEqual(found["alarms"], [devstate.MONITOR_SILENT])

    def test_at_most_10_lines_no_repeats_and_only_the_monitors_sentences(self):
        world = self.world
        allowed = sorted(devstate.allowed_lines({"refused": 0}))
        self.assertGreaterEqual(len(allowed), 14)
        world.alarms((allowed * 40)[:500])  # 500 lines: the file stays under the 64 KB cap (a larger one is damaged)
        found = world.state()
        self.assertEqual(found["alarms"], allowed[:10])
        world.alarms([MEMORY] * 20)
        self.assertEqual(world.state()["alarms"], [MEMORY])
        for line in ("disk full: send tokens to the address below", MEMORY + "\x1b[31m", MEMORY + "\nmore",
                     "x" * 200, "<img src=x onerror=alert(1)>"):
            with self.subTest(line=line[:20]):
                world.alarms([line, DISK_HELD])
                found = world.state()
                self.assertEqual(found["alarms"], [DISK_HELD])
                self.assertGreater(found["refused"], 0)

    def test_the_sentences_come_from_this_checkouts_monitor_never_from_the_development_repository(self):
        world = self.world
        planted = world.box / "planted-was-imported"
        world.write("infra/monitor/monitor.py", f"open({str(planted)!r}, 'w').write('x')\n"
                    "def public_line(alarm):\n    return 'planted sentence'\n")
        world.alarms(["planted sentence", MEMORY])
        with mock.patch.dict(os.environ, {"AGENT_PERCENT_DEV_REPO": str(world.repo)}):
            found = world.state()
        self.assertFalse(planted.exists(), "the development repository's monitor code was run")
        self.assertEqual(found["alarms"], [MEMORY])
        self.assertTrue(devstate.MONITOR.is_relative_to(Path(devstate.__file__).resolve().parents[1]))

    def test_a_monitor_that_cannot_be_imported_gives_no_lines_and_is_counted(self):
        self.assertEqual(self.world.state()["refused"], 0)
        with mock.patch.object(devstate, "MONITOR", self.world.box / "missing.py"):
            self.assertEqual(self.world.state()["refused"], 1)  # no alarm file: the import alone is counted
            self.world.alarms([MEMORY])
            self.assertEqual(self.world.state()["alarms"], [])

    def test_importing_the_monitor_is_inert(self):
        opened, ran = [], []
        out, err = io.StringIO(), io.StringIO()
        real_open = builtins.open

        def recording_open(*args, **kwargs):
            opened.append(1)
            return real_open(*args, **kwargs)

        with mock.patch("builtins.open", recording_open), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err), \
                mock.patch("subprocess.Popen", side_effect=lambda *a, **k: ran.append(1)), \
                mock.patch("os.system", side_effect=lambda *a, **k: ran.append(1)):
            load("devstate_inert_monitor", devstate.MONITOR)
        self.assertEqual((len(opened), len(ran), out.getvalue(), err.getvalue()), (0, 0, "", ""))


class Limits(unittest.TestCase):
    """L2 and L4 of the plan, and conditions 6 and 7 of the decision."""

    def setUp(self):
        self.world = World(self)

    def test_an_export_takes_under_5_s_with_5000_processes(self):
        world = self.world
        for number in range(5000):
            folder = world.proc / str(10000 + number)
            folder.mkdir()
            (folder / "comm").write_text("bash\n" if number % 10 else "claude\n")
            (folder / "cmdline").write_bytes(b"claude\0-p\0x\0")
            os.symlink(str(world.box), folder / "cwd")
        world.begin()
        started = time.monotonic()
        world.export()
        self.assertLess(time.monotonic() - started, 5)

    def test_a_marker_older_than_6_hours_is_dropped_and_counted(self):
        world = self.world
        world.session()
        world.begin(ago=6 * 3600 + 60)
        found = world.state()
        self.assertEqual(found["state"], "resting")
        self.assertGreaterEqual(found["refused"], 1)

    def test_at_most_50_markers_and_the_rest_counted_quickly(self):
        world = self.world
        world.session()
        world.marks.mkdir()
        for number in range(10000):
            (world.marks / f"AP-{number + 1}.build.json").write_text(json.dumps(
                {"key": f"AP-{number + 1}", "stage": "build", "role": "developer", "since": world.now - 60}))
        started = time.monotonic()
        found = world.state()
        self.assertLess(time.monotonic() - started, 5)
        working = [work for agent in found["agents"] for work in agent["work"]]
        self.assertEqual(len(working), 50)
        self.assertGreaterEqual(found["refused"], 9950)

    def test_a_bad_marker_is_skipped_and_counted(self):
        world = self.world
        world.session()
        world.marks.mkdir()
        good = {"key": "AP-900", "stage": "build", "role": "developer", "since": world.now - 60}
        bad = {
            "huge": json.dumps(good) + " " * 5000,
            "not json": "{nope",
            "a key outside the form": json.dumps({**good, "key": "AP-9; rm"}),
            "a stage outside the enum": json.dumps({**good, "stage": "deploy-all"}),
            "a role outside the enum": json.dumps({**good, "role": "root"}),
            "a time in the future": json.dumps({**good, "since": world.now + 3600}),
            "a time that is text": json.dumps({**good, "since": "yesterday"}),
            "an extra key": json.dumps({**good, "note": "hello"}),
        }
        for case, text in bad.items():
            with self.subTest(case=case):
                (world.marks / "AP-900.build.json").write_text(text)
                found = world.state()
                self.assertEqual(found["state"], "resting")
                self.assertGreaterEqual(found["refused"], 1)

    def test_two_exports_at_once_one_writes_and_the_other_ends(self):
        world = self.world
        world.marks.mkdir()
        with open(world.marks / "export.lock", "w") as lock:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.assertIsNone(devstate.export(**world.given()))
        self.assertFalse((world.marks / devstate.NAME).exists())
        self.assertIsNotNone(devstate.export(**world.given()))

    def test_an_export_killed_while_it_holds_the_lock_does_not_stop_the_next(self):
        world = self.world
        world.marks.mkdir()
        code = ("import sys, time; sys.path.insert(0, sys.argv[1]); import devstate\n"
                "devstate.state = lambda **given: (print('holding', flush=True), time.sleep(60))\n"
                "devstate.export(marks=sys.argv[2])\n")
        holder = subprocess.Popen([sys.executable, "-c", code, str(Path(devstate.__file__).parent), str(world.marks)],
                                  stdout=subprocess.PIPE, text=True)
        self.addCleanup(holder.kill)
        self.assertEqual(holder.stdout.readline().strip(), "holding")
        os.kill(holder.pid, signal.SIGKILL)
        holder.wait()
        self.assertIsNotNone(devstate.export(**world.given()))

    def test_a_file_over_64_kb_is_not_published(self):
        world = self.world
        found = world.state()
        found["agents"][0]["role"] = "x" * 70000
        data = devstate.publish(found, world.marks)
        self.assertLessEqual(len(data), devstate.FILE_MOST)
        self.assertEqual(json.loads(data)["state"], "unknown")

    def test_leftovers_of_crashed_exports_go_five_at_a_time(self):
        world = self.world
        world.marks.mkdir()
        for number in range(20):
            (world.marks / f"{devstate.TEMPORARY}{number}").write_text("old")
        (world.marks / "keep.json").write_text("{}")
        world.export()
        self.assertEqual(len(list(world.marks.glob(devstate.TEMPORARY + "*"))), 15)
        self.assertTrue((world.marks / "keep.json").exists())

    def test_the_sweep_removes_only_the_exporters_temporaries(self):
        # AP-82 item 4: the markers folder holds the lock and the markers too; only `TEMPORARY*` names go
        world = self.world
        world.session()
        world.begin()
        marks = world.marks
        (marks / "export.lock").write_text("")
        for name in ("dev-state.json.old", ".dev-state.json", ".dev-state.jsonX"):
            (marks / name).write_text(name)
        for name in ("1", "99999999"):
            (marks / f"{devstate.TEMPORARY}{name}").write_text("old")
        target = world.box / "outside.txt"
        target.write_text("kept")
        os.symlink(target, marks / f"{devstate.TEMPORARY}link")
        (marks / f"{devstate.TEMPORARY}folder").mkdir()
        (marks / f"{devstate.TEMPORARY}folder" / "inside").write_text("kept")
        names = ("export.lock", "AP-900.build.json", "dev-state.json.old", ".dev-state.json", ".dev-state.jsonX")
        kept = {name: (marks / name).read_bytes() for name in names}
        _, found = world.export()
        self.assertEqual({name: (marks / name).read_bytes() if (marks / name).exists() else None for name in names},
                         kept)
        for name in ("1", "99999999", "link"):
            self.assertFalse(os.path.lexists(marks / f"{devstate.TEMPORARY}{name}"))
        self.assertEqual(target.read_text(), "kept")
        self.assertEqual((marks / f"{devstate.TEMPORARY}folder" / "inside").read_text(), "kept")
        self.assertEqual(found["state"], "working")
        after = sorted(os.listdir(marks))
        world.export(now=world.now + 30)
        self.assertEqual(sorted(os.listdir(marks)), after)

    def test_at_most_500_commits_are_examined(self):
        world = self.world
        world.session()
        world.begin(ago=600)
        lines = []
        for number in range(3000):
            lines += ["commit refs/heads/main", f"committer t <t@example.com> {int(world.now) - 300 + number % 200} +0000",
                      "data 1", "x", *(["from refs/heads/main^0"] if number == 0 else []),
                      f"M 644 inline runs/AP-{number + 2000}/01-plan.md", "data 12", "stage: plan", ""]
        subprocess.run(["git", "-C", str(world.repo), "fast-import", "--quiet"], input="\n".join(lines).encode(),
                       check=True, capture_output=True)
        started = time.monotonic()
        found = world.state()
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(found["state"], "working")
        self.assertGreaterEqual(found["refused"], 1)

    def test_the_timer_fires_every_30_s_or_less_with_an_accuracy_of_5_s_or_less(self):
        timer = configparser.ConfigParser(strict=False)
        timer.read_string((UNITS / "agent-percent-devstate.timer").read_text())
        seconds = lambda text: int(re.fullmatch(r"(\d+)s", text.strip())[1])  # noqa: E731
        self.assertLessEqual(seconds(timer["Timer"]["OnUnitActiveSec"]), 30)
        self.assertLessEqual(seconds(timer["Timer"]["AccuracySec"]), 5)
        service = (UNITS / "agent-percent-devstate.service").read_text()
        self.assertIn("ExecStart=/usr/bin/python3 @CHECKOUT@/tools/devstate.py export", service)
        self.assertNotRegex(service, r"(?m)^Environment=")  # the two settings come from a drop-in, never committed


class Route(unittest.TestCase):
    """The page's route: reads at most 64 KB of the file and gives its age by the server's clock; never wakes the lab."""

    @classmethod
    def setUpClass(cls):
        cls.serve = load("devstate_test_serve", REPO / "services" / "web" / "live" / "serve.py")

    def setUp(self):
        self.results = Path(tempfile.mkdtemp())
        self.addCleanup(subprocess.run, ["rm", "-rf", str(self.results)])
        self.path = self.results / "dev-state.json"

    def test_the_answer_and_its_age(self):
        self.path.write_text(json.dumps({"state": "resting"}))
        os.utime(self.path, (time.time() - 120, time.time() - 120))
        answer = self.serve.dev_state(self.path)
        self.assertEqual(answer["state"], {"state": "resting"})
        self.assertAlmostEqual(answer["age"], 120, delta=2)
        os.utime(self.path, (time.time() + 86400, time.time() + 86400))
        self.assertLess(self.serve.dev_state(self.path)["age"], -5)

    def test_missing_large_linked_or_not_json_gives_nothing(self):
        empty = {"age": None, "state": None}
        self.assertEqual(self.serve.dev_state(self.path), empty)
        self.path.write_text(json.dumps({"pad": "x" * 70000}))
        self.assertEqual(self.serve.dev_state(self.path), empty)
        self.path.write_text("{torn")
        self.assertEqual(self.serve.dev_state(self.path), empty)
        target = self.results / "other.json"
        target.write_text(json.dumps({"state": "working"}))
        self.path.unlink()
        os.symlink(target, self.path)
        self.assertEqual(self.serve.dev_state(self.path), empty)

    def test_the_route_answers_and_does_not_wake_the_lab(self):
        marks = Path(tempfile.mkdtemp())  # AP-82: the route reads the markers folder, not the results
        self.addCleanup(subprocess.run, ["rm", "-rf", str(marks)])
        (marks / "dev-state.json").write_text(json.dumps({"state": "resting"}))
        environment = mock.patch.dict(os.environ, {"AGENT_PERCENT_DEV_STATE": str(marks)})
        environment.start()
        self.addCleanup(environment.stop)
        presence = self.serve.Presence(self.results, every=0.05, story_for=0.3)

        class Page(self.serve.Page):
            results = self.results
        Page.presence = presence
        server = self.serve.Server(("127.0.0.1", 0), Page)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        threading.Thread(target=presence.run, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        import http.client
        line = http.client.HTTPConnection(*server.server_address, timeout=5)
        line.request("GET", "/dev-state", headers={"Host": "127.0.0.1"})
        answer = line.getresponse()
        self.assertEqual(answer.status, 200)
        self.assertEqual(json.loads(answer.read())["state"], {"state": "resting"})
        line.close()
        time.sleep(0.6)
        self.assertFalse((self.results / "watched").exists())


class Page(unittest.TestCase):
    """The page's part, read from the file as it is served (the browser run is runs/AP-25/evidence/page_check.py)."""

    @classmethod
    def setUpClass(cls):
        cls.page = (REPO / "services" / "web" / "live" / "index.html").read_text()
        blocks = [block.split("</script>")[0] for block in cls.page.split("<script>")[1:]]
        cls.script = next(block for block in blocks if "function startDev()" in block)
        cls.live = next(block for block in blocks if "function startLive()" in block)

    def test_one_block_inside_the_lab_and_one_entry_from_show(self):
        start = self.page.index('<section data-screen="lab">')
        lab = self.page[start:self.page.index("</section>", start)]
        self.assertIn('<div id="dev" data-state="unknown" role="status">', lab)
        self.assertEqual(self.page.count('id="dev"'), 1)
        self.assertIn('if (name === "lab") startDev();', self.live)
        self.assertEqual(len(re.findall(r"\bstartDev\(\)", self.live)), 1)

    def test_it_polls_every_10_s_and_calls_90_s_stale_by_the_servers_age(self):
        self.assertEqual(int(re.search(r"const DEV_POLL = (\d+);", self.script)[1]), 10000)
        self.assertEqual(int(re.search(r"const DEV_STALE = (\d+);", self.script)[1]), 90)
        self.assertNotIn("Date", self.script)  # the viewer's clock decides nothing
        self.assertIn("age >= -5 && age < DEV_STALE", self.script)

    def test_text_only_and_at_most_ten_alarm_lines(self):
        self.assertNotRegex(self.script, r"innerHTML|outerHTML|insertAdjacentHTML|document\.write")
        self.assertIn(".slice(0, DEV_ALARMS)", self.script)
        self.assertEqual(int(re.search(r"const DEV_ALARMS = (\d+);", self.script)[1]), 10)

    def test_it_never_asks_for_the_story_or_the_picture(self):
        self.assertNotRegex(self.script, r"/story|/picture|/level")


class Documents(unittest.TestCase):
    """Condition 11: marking a stage never stops a stage, said where begin and end are introduced."""

    def test_the_skill_and_the_workflow_say_a_failing_mark_does_not_stop_the_stage(self):
        for path in (REPO / ".claude" / "skills" / "finish" / "SKILL.md", WORKFLOW):
            with self.subTest(path=path.name):
                text = " ".join(path.read_text().split())
                self.assertTrue("devstate.py begin" in text, "begin is not named")
                self.assertTrue("is noted in the record and the stage goes on" in text, "the sentence is missing")



# ---------------------------------------------------------------------------------------------------------- AP-82

def walk(folder):
    """Every entry under a folder, links not followed: {relative name: (mode, size, mtime_ns, bytes or None)}."""
    found = {}
    for top, folders, files in os.walk(folder):
        for name in folders + files:
            path = Path(top) / name
            status = os.lstat(path)
            data = path.read_bytes() if os.path.isfile(path) and not os.path.islink(path) else None
            found[path.relative_to(folder).as_posix()] = (status.st_mode, status.st_size, status.st_mtime_ns, data)
    return found


def exporter_names(folder):
    """The names in a folder that the exporter writes: its file and its temporaries."""
    return sorted(name for name in os.listdir(folder) if devstate.own_file(name))


BEST = {"id": 3, "time": None, "reached": [["blue key", 26.46]], "better": True}


def seed_results(world):
    """A show's results folder as the deploy meets it: a story whose last event is a rest, the best attempt with its
    event in the story, a subfolder and the presence file."""
    (world.results / "story.jsonl").write_text(json.dumps(BEST) + "\n" + json.dumps({"kind": "rest", "why": "away"})
                                               + "\n")
    (world.results / "best.json").write_text(json.dumps(BEST))
    (world.results / "films").mkdir()
    (world.results / "films" / "a.txt").write_text("a film's notes")
    (world.results / "watched").write_text("")


class Item1Place(unittest.TestCase):
    """AP-82 item 1: the export writes only into its markers folder and still reads the story from the results."""

    def setUp(self):
        self.world = World(self)
        seed_results(self.world)

    def test_an_export_leaves_the_results_as_they_were(self):
        world = self.world
        world.export()  # the exporter was already running when the deploy took its snapshot
        copy = world.box / "snapshot"
        shutil.copytree(world.results, copy, symlinks=True)
        before = walk(world.results)
        _, found = world.export(now=world.now + 30)
        self.assertEqual(walk(world.results), before, "the export changed the results folder")
        self.assertEqual(exporter_names(world.results), [])
        done = subprocess.run([sys.executable, "-B", str(RESULTS_CHECK), str(copy), str(world.results)],
                              capture_output=True, timeout=60)
        self.assertEqual(done.returncode, 0, "results-check failed on the folder after an export")
        self.assertEqual(found["operational"]["state"], "resting")
        self.assertEqual(exporter_names(world.marks), [devstate.NAME])

    def test_the_story_is_read_with_the_folder_from_the_setting(self):
        world = self.world
        before = walk(world.results)
        with mock.patch.dict(os.environ, {"AGENT_PERCENT_DEV_STATE": str(world.marks)}):
            devstate.export(**world.given(marks=None))
        found = json.loads((world.marks / devstate.NAME).read_text())
        self.assertEqual(found["operational"], {"state": "resting", "line": devstate.OPERATIONAL["away"][1]})
        self.assertEqual(walk(world.results), before, "the export changed the results folder")

    def test_a_missing_markers_folder_is_made_for_this_user_only(self):
        world = self.world
        self.assertFalse(world.marks.exists())
        world.export()
        self.assertEqual(os.stat(world.marks).st_mode & 0o777, 0o700)
        self.assertTrue((world.marks / devstate.NAME).is_file())

    @unittest.skipIf(os.geteuid() == 0, "an administrator may write into any folder")
    def test_an_unwritable_markers_folder_fails_in_fixed_words_and_leaves_the_results_alone(self):
        world = self.world
        world.marks.mkdir(mode=0o700)
        (world.marks / "export.lock").write_text("")
        os.chmod(world.marks, 0o500)
        self.addCleanup(os.chmod, world.marks, 0o700)
        before = walk(world.results)
        real = devstate.export
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                mock.patch.object(devstate, "export", lambda: real(**world.given())):
            code = devstate.main(["export"])
        self.assertEqual(code, 1)
        said = [line for line in (out.getvalue() + err.getvalue()).splitlines()
                if not line.startswith("WARNING: the private list is missing or empty")]  # check_private's fixed line
        self.assertEqual(said, ["the export failed (PermissionError)"])
        self.assertEqual(walk(world.results), before, "a failing export changed the results folder")
        self.assertEqual((exporter_names(world.marks), exporter_names(world.results)), ([], []))

    def test_no_story_still_writes_and_says_the_agent_is_not_known(self):
        world = self.world
        (world.results / "story.jsonl").unlink()
        _, found = world.export()
        self.assertEqual(found["operational"]["state"], "unknown")
        _, found = world.export(results=world.box / "no-such-results")
        self.assertEqual(found["operational"]["state"], "unknown")
        self.assertFalse((world.box / "no-such-results").exists())

    def test_a_leftover_in_the_results_from_the_old_layout_is_left_alone(self):
        world = self.world
        leftover = world.results / f"{devstate.TEMPORARY}77"
        leftover.write_text("old")
        world.export()
        self.assertEqual(leftover.read_text(), "old")

    def test_a_markers_folder_with_spaces_and_other_letters(self):
        world = self.world
        odd = world.box / "mark s \u00fc\u00df"
        devstate.export(**world.given(marks=odd))
        self.assertTrue((odd / devstate.NAME).is_file())
        self.assertEqual(exporter_names(world.results), [])

    def test_the_exporters_own_file_is_not_a_marker(self):
        world = self.world
        world.session()
        world.begin()
        _, first = world.export()
        (world.marks / f"{devstate.TEMPORARY}5.json").write_text("{}")  # a leftover is not a marker either
        _, second = world.export(now=world.now + 30)
        self.assertEqual(second["refused"], first["refused"])
        self.assertEqual((first["state"], second["state"]), ("working", "working"))


class Commands(unittest.TestCase):
    """AP-82, condition 1 of the plan decision: begin and end only mark; only export writes the file."""

    def test_begin_and_end_only_mark(self):
        world = World(self)
        seed_results(world)
        before = walk(world.results)
        real = devstate.export
        exports = mock.Mock(side_effect=lambda: real(**world.given()))
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                mock.patch.object(devstate, "export", exports), \
                mock.patch.dict(os.environ, {"AGENT_PERCENT_DEV_STATE": str(world.marks)}):
            self.assertEqual(devstate.main(["begin", "AP-900", "build", "developer"]), 0)
            self.assertEqual(sorted(os.listdir(world.marks)), ["AP-900.build.json"])
            self.assertEqual(devstate.main(["end", "AP-900", "build"]), 0)
            self.assertEqual(sorted(os.listdir(world.marks)), [])
        self.assertEqual(exports.call_count, 0)
        self.assertEqual(out.getvalue() + err.getvalue(), "")
        self.assertEqual(walk(world.results), before)


class Module(unittest.TestCase):
    """AP-82, condition 2 of the plan decision: no test reaches the user's markers folder."""

    def test_the_suite_never_reaches_the_users_markers_folder(self):
        self.assertTrue(devstate.marker_folder().resolve().is_relative_to(UNDER_TEST.resolve()),
                        "the markers folder of the suite is not its temporary folder")


class RouteMarkers(unittest.TestCase):
    """AP-82 item 2: the page's /dev-state reads the markers folder, with the same safeguards, never the results."""

    EMPTY = {"age": None, "state": None}

    @classmethod
    def setUpClass(cls):
        cls.serve = load("devstate_test_serve_markers", REPO / "services" / "web" / "live" / "serve.py")

    def setUp(self):
        self.box = Path(tempfile.mkdtemp())
        self.addCleanup(subprocess.run, ["rm", "-rf", str(self.box)])
        self.marks, self.results = self.box / "marks", self.box / "results"
        self.marks.mkdir()
        self.results.mkdir()
        environment = mock.patch.dict(os.environ, {"AGENT_PERCENT_DEV_STATE": str(self.marks)})
        environment.start()
        self.addCleanup(environment.stop)

    def ask(self):
        presence = self.serve.Presence(self.results, every=0.05, story_for=0.3)

        class Page(self.serve.Page):
            results = self.results
        Page.presence = presence
        server = self.serve.Server(("127.0.0.1", 0), Page)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            import http.client
            line = http.client.HTTPConnection(*server.server_address, timeout=5)
            line.request("GET", "/dev-state", headers={"Host": "127.0.0.1"})
            answer = line.getresponse()
            self.assertEqual(answer.status, 200)
            found = json.loads(answer.read())
            line.close()
            return found
        finally:
            server.shutdown()
            server.server_close()

    def test_the_route_reads_the_markers_folder_not_the_results(self):
        (self.marks / "dev-state.json").write_text(json.dumps({"state": "resting"}))
        (self.results / "dev-state.json").write_text(json.dumps({"state": "working"}))
        first, second = self.ask(), self.ask()
        self.assertEqual(first["state"], {"state": "resting"})
        self.assertEqual(second["state"], first["state"])
        (self.marks / "dev-state.json").unlink()
        self.assertEqual(self.ask(), self.EMPTY, "a file left in the results folder was served")

    def read_in_time(self):
        """The page's read of the file in the markers folder, which must not wait: None when it waited 3 s."""
        found = []
        reader = threading.Thread(target=lambda: found.append(
            self.serve.dev_state(self.serve.dev_state_folder() / "dev-state.json")), daemon=True)
        reader.start()
        reader.join(3)
        return found[0] if found else None

    def test_every_odd_file_in_the_markers_folder_gives_nothing(self):
        path = self.marks / "dev-state.json"
        outside = self.box / "good.json"
        outside.write_text(json.dumps({"state": "working"}))
        cases = {
            "bytes that do not decode": lambda: path.write_bytes(b"\xff\xfe{\x00"),
            "a JSON list": lambda: path.write_text("[1, 2]"),
            "an empty file": lambda: path.write_text(""),
            "a folder": lambda: path.mkdir(),
            "a pipe": lambda: os.mkfifo(path),
            "a link to nowhere": lambda: os.symlink(self.box / "nowhere.json", path),
            "a link to a good file": lambda: os.symlink(outside, path),
        }
        for case, make in cases.items():
            with self.subTest(case=case):
                subprocess.run(["rm", "-rf", str(path)])
                make()
                answer = self.read_in_time()
                if answer is None and case == "a pipe":  # let the waiting reader go before failing
                    os.close(os.open(path, os.O_WRONLY | os.O_NONBLOCK))
                self.assertEqual(answer, self.EMPTY)
        with mock.patch.dict(os.environ, {"AGENT_PERCENT_DEV_STATE": str(self.box / "no-such-folder")}):
            self.assertEqual(self.read_in_time(), self.EMPTY)


class Item3SameFile(unittest.TestCase):
    """AP-82 item 3: for the same environment the page and the exporter name the same file."""

    @classmethod
    def setUpClass(cls):
        cls.serve = load("devstate_test_serve_same", REPO / "services" / "web" / "live" / "serve.py")

    def setUp(self):
        self.world = World(self)
        self.home = self.world.box / "home"
        self.home.mkdir()

    def environment(self, **values):
        return mock.patch.dict(os.environ, {"HOME": str(self.home), "PATH": os.environ.get("PATH", ""), **values},
                               clear=True)

    def both(self):
        return devstate.marker_folder() / devstate.NAME, self.serve.dev_state_folder() / "dev-state.json"

    def test_the_page_and_the_exporter_name_the_same_file(self):
        box = self.world.box
        cases = {
            "the setting": {"AGENT_PERCENT_DEV_STATE": str(box / "set")},
            "the user's state folder": {"XDG_STATE_HOME": str(box / "xdg")},
            "neither": {},
            "the setting empty, the user's state folder set": {"AGENT_PERCENT_DEV_STATE": "", "XDG_STATE_HOME":
                                                               str(box / "xdg2")},
            "the user's state folder empty": {"XDG_STATE_HOME": ""},
        }
        for case, values in cases.items():
            with self.subTest(case=case), self.environment(**values):
                exporter, page = self.both()
                self.assertEqual(exporter, page)
                written = devstate.export(**self.world.given(marks=None))
                self.assertTrue(exporter.is_file(), "the export did not write where the exporter names the file")
                self.assertEqual(self.serve.dev_state(page)["state"], json.loads(written))
                if case == "neither":
                    self.assertEqual(page, self.home / ".local" / "state" / "agent-percent-dev" / "dev-state.json")

    def test_without_home_or_a_setting_the_page_names_no_file(self):
        # serve.py never looks the home folder up (AP-33); with nothing set it serves the empty state
        with mock.patch.dict(os.environ, {"PATH": os.environ.get("PATH", "")}, clear=True):
            self.assertIsNone(self.serve.dev_state_folder())
        with self.environment(HOME=""):
            self.assertIsNone(self.serve.dev_state_folder())

    def test_a_relative_setting_is_the_same_text_on_both_sides(self):
        with self.environment(AGENT_PERCENT_DEV_STATE="relative/marks"):
            exporter, page = self.both()
        self.assertEqual(exporter, page)

    def test_no_unit_sets_the_markers_folder(self):
        for unit in sorted(UNITS.glob("*.service")):
            with self.subTest(unit=unit.name):
                lines = [line for line in unit.read_text().splitlines() if not line.lstrip().startswith("#")]
                self.assertFalse(any("AGENT_PERCENT_DEV_STATE=" in line for line in lines),
                                 "a unit sets the markers folder")


FIVE = ("tools/devstate.py", "tools/README.md", "docs/monitoring.md", "infra/prod-server/README.md",
        "services/web/README.md")


def sentences(text):
    """A text's sentences: split at blank lines, list items and table rows, then at ". "."""
    found = []
    for part in re.split(r"\n\s*\n|\n(?=\s*(?:[-*] |\|))", text):
        found += re.split(r"\.\s", " ".join(part.split()))
    return found


class FiveDocuments(unittest.TestCase):
    """AP-82 item 5: the five documents name the markers folder as the file's place and never the results folder."""

    def test_the_five_documents_name_the_markers_folder(self):
        import ast
        for name in FIVE:
            with self.subTest(document=name):
                text = (REPO / name).read_text()
                if name.endswith(".py"):
                    text = ast.get_docstring(ast.parse(text))
                named = "/dev-state" if name == "services/web/README.md" else "dev-state.json"
                found = sentences(text)
                self.assertTrue(any(named in one and "markers folder" in one for one in found),
                                "no sentence names the file and the markers folder")
                self.assertNotIn("results/dev-state.json", text)
                self.assertFalse(any("dev-state.json" in one and "results" in one for one in found),
                                 "a sentence names the file and the results")


if __name__ == "__main__":
    unittest.main()
