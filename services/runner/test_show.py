"""Checks of the show that need neither the game nor a model."""
import http.client
import ipaddress
import json
import os
import shutil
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
sys.path[:0] = [str(HERE / "agent"), str(HERE / "lab"), str(HERE.parent / "web" / "live")]
import agent  # noqa: E402
import check  # noqa: E402
import film  # noqa: E402
import lab  # noqa: E402
import serve  # noqa: E402
from pilot import Attempt, read_route, route_text  # noqa: E402

PATH = "/ho" + "me/x/file"  # in pieces, because this file is scanned like any other
GAME = '     0x200003 "dsda-doom 0.29.0": ("dsda-doom" "dsda-doom")  960x720+0+0  +0+0\n'
OTHER = '     0x400001 "notes - editor": ("editor" "Editor")  300x200+0+0  +0+0\n'


class Picture(unittest.TestCase):
    def test_only_the_game_may_be_on_the_screen(self):
        head = "xwininfo: Window id: 0x50b (the root window)\n\n     1 child:\n"
        self.assertEqual(film.foreign(head + GAME), [])
        self.assertEqual(len(film.foreign(head + GAME + OTHER)), 1)

    def test_a_window_that_only_mentions_the_game_is_foreign(self):
        self.assertEqual(len(film.foreign('     0x400001 "how to play "dsda-doom": ("editor" "Editor")  9x9+0+0  +0+0\n')), 1)


    def test_a_frame_with_something_else_on_the_screen_is_not_shown(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch("film.time.sleep"):
            frame = Path(folder, "frame.jpg")
            frame.write_bytes(b"picture")
            projector = film.Projector(folder, lambda *_, **__: None)
            with mock.patch("film.windows", return_value=GAME + OTHER):
                self.assertFalse(projector.publish(frame))
            self.assertFalse(Path(folder, "live.jpg").exists())
            with mock.patch("film.windows", return_value=GAME):
                self.assertTrue(projector.publish(frame))
            self.assertTrue(Path(folder, "live.jpg").exists())


class Prompt(unittest.TestCase):
    def test_private_things_are_found(self):
        with mock.patch("agent.getpass.getuser", return_value="somebody"), \
                mock.patch("agent.socket.gethostname", return_value="kitchen-pc"):
            for text in ("see " + PATH, "at 10.0" + ".0.7", "write to a@example.org", "Somebody was here", "on kitchen-pc"):
                self.assertTrue(agent.unsafe("The lift. " + text), text)
            self.assertFalse(agent.unsafe("go 665 -624 24 -> done at 2.1 s at (663, -628)"))
            self.assertFalse(agent.unsafe(agent.RULES))

    def test_an_unsafe_prompt_is_never_sent(self):
        # Not even the guard is started: the prompt is refused before anything runs.
        self.assertEqual(self.commands(guard=0, prompt="read " + PATH), ["fault"])

    def commands(self, guard, prompt="the lift"):
        """Runs `think` with every outside program replaced; returns the programs it started, in order."""
        started = []

        def run(command, **_):
            started.append("guard" if command[-1].endswith("usage_guard.py") else command[0])
            if started[-1] == "guard":
                return mock.Mock(returncode=guard)
            return mock.Mock(returncode=0, stdout=json.dumps({"usage": {"input_tokens": 3}, "structured_output": {}}))
        with mock.patch("agent.subprocess.run", side_effect=run):
            try:
                agent.think(prompt, {})
            except agent.Stop as stop:
                started.append(stop.why)
        return started

    def test_at_the_limit_nothing_is_sent(self):
        # The model is never started when the guard says no, and the guard is asked before every thought.
        self.assertEqual(self.commands(guard=2), ["guard", "tokens"])
        self.assertEqual(self.commands(guard=0), ["guard", "claude"])

    def test_ordinary_words_are_not_private(self):
        # The login on the server is "agent": a word that the rules publish anyway gives nothing away.
        with mock.patch("agent.getpass.getuser", return_value="agent"), \
                mock.patch("agent.socket.gethostname", return_value="kitchen-pc"):
            self.assertEqual(agent.unsafe("I am the agent. The Agent opens the door."), [])
            self.assertEqual(agent.shown("I am the agent and I take the lift."), "I am the agent and I take the lift.")

    def test_the_page_shows_only_plain_sentences(self):
        with mock.patch("agent.getpass.getuser", return_value="somebody"), \
                mock.patch("agent.socket.gethostname", return_value="kitchen-pc"), \
                mock.patch.dict("agent.os.environ", {"AGENT_PERCENT_HOST": "show.example.net"}):
            plain = "I take the lift (the second one), then run 3 metres to the blue door; it opens!"
            self.assertEqual(agent.shown(plain), plain)
            for text in ("see /etc/passwd", "in /var/log", "under /ro" + "ot/z", "at ~/notes", "C:\\x", PATH,
                         "on kitchen-pc", "on Kitchen pc", "on kitchen\u200bpc", "at show.example.net", "at Show-Example.net",
                         "at 10.0" + ".0.7", "at fe80::1", "write to a@example.org", "<b>bold</b>", "see `id`"):
                self.assertEqual(agent.shown(text), agent.WITHHELD, text)

    def test_what_the_page_shows_never_stops_the_thinking(self):
        # A stored idea goes back into the prompt; what passed the page must pass the prompt too.
        with mock.patch("agent.getpass.getuser", return_value="agent"), \
                mock.patch("agent.socket.gethostname", return_value="kitchen-pc"):
            for text in ("I am the agent.", "The lift goes down at 2.5 s, 40 units early.", "Kitchen work: none!"):
                self.assertEqual(agent.unsafe("Result: " + agent.shown(text)), [], text)

    def test_numbers_from_the_model_are_checked(self):
        for good in (0, -32768, 1504.4):
            self.assertEqual(agent.coordinate(good), round(good))
        for bad in (float("nan"), float("inf"), -float("inf"), 1e9, "12", True, None):
            with self.assertRaises(ValueError, msg=repr(bad)):
                agent.coordinate(bad)


class Records(unittest.TestCase):
    """One damaged line never costs the rest of a file."""

    def results(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name)
        (path / "out").mkdir()
        (path / "level.json").write_text('{"switches": [], "versions": ["freedoom 0.13.0-2"]}')
        return path

    def test_a_damaged_idea_is_skipped_and_reported(self):
        results = self.results()
        (results / "ideas.jsonl").write_text('{"idea": "one"}\n{"idea": "tw\n[1, 2]\n{"idea": "three"}\n')
        found = agent.Agent(results)
        self.assertEqual([idea["idea"] for idea in found.ideas], ["one", "three"])
        self.assertEqual(found.damaged, [2, 3])

    def test_stored_text_is_checked_again(self):
        results = self.results()
        (results / "ideas.jsonl").write_text(json.dumps({"idea": "see /etc/passwd", "reason": "ok", "lesson": "fine"}) + "\n")
        idea = agent.Agent(results).ideas[0]
        self.assertEqual((idea["idea"], idea["reason"], idea["lesson"]), (agent.WITHHELD, "ok", "fine"))

    def test_a_damaged_order_gets_an_answer(self):
        with tempfile.TemporaryDirectory() as folder:
            order = Path(folder, "1.json")
            order.write_text('{"id": 1, "do": "try", "rou')
            self.assertIn("error", lab.answer(mock.Mock(), order))
            order.write_text("[1]")
            self.assertIn("error", lab.answer(mock.Mock(), order))


class Check(unittest.TestCase):
    def test_the_check_sees_where_a_process_listens(self):
        with socket.socket() as narrow, socket.socket() as wide:
            narrow.bind(("127.0.0.1", 0))
            wide.bind(("0.0.0.0", 0))
            narrow.listen()
            wide.listen()
            found = check.listening(os.getpid())
            self.assertIn((ipaddress.ip_address("127.0.0.1"), narrow.getsockname()[1]), found)
            self.assertIn((ipaddress.ip_address("0.0.0.0"), wide.getsockname()[1]), found)


class Timing(unittest.TestCase):
    def test_an_attempt_is_recorded_with_its_time_and_versions(self):
        steps = [bytes(4)] * 433
        finished = Attempt(steps, 12.37, "", [(433, 0, (0, 0, 0))])
        story, projector = mock.Mock(), mock.Mock()
        laboratory = lab.Lab.__new__(lab.Lab)
        laboratory.story, laboratory.projector, laboratory.known = story, projector, {}
        laboratory.versions = ["dsda-doom 0.29.0+dfsg-1", "freedoom 0.13.0-2"]
        laboratory.beat, laboratory.inbox = mock.Mock(), Path(tempfile.gettempdir(), "no-such-inbox")
        route = "level 1\nstart -416 256 0\ngo 128 256\n"
        with mock.patch("lab.fly", return_value=finished), mock.patch("lab.play", return_value=([(0, 0, 0)] * 433, 12.37)):
            facts = laboratory.try_route({"id": 7, "route": route})
        self.assertEqual(facts["time"], 12.37)
        self.assertEqual(facts["versions"], laboratory.versions)
        self.assertEqual(facts["route_version"], lab.route_version(route_text(read_route(route))))
        told = story.tell.call_args
        self.assertEqual(told.args[0], "attempt")
        self.assertEqual((told.kwargs["time"], told.kwargs["versions"], told.kwargs["route_version"]),
                         (12.37, laboratory.versions, facts["route_version"]))


class Route(unittest.TestCase):
    def test_only_known_orders_are_read(self):
        good = "level 2\nstart 608 48 270\ngo 665 -624 24\nshoot 1 2 0.5\n"
        self.assertEqual(route_text(read_route(good)), good)
        for order in ("run /bin/sh", "go 1", "go a b", "use 1 2 3", "go nan 1", "go inf 1", "shoot 1 2 1e9",
                      "go 1 2 -5", "go 1 2 0", "go 1 2 5000", "go \uff11 2", "go 1_0 2", "go 0x10 2", "go 1e3 2",
                      "wait below 1_0", "shoot 1 2 -1"):
            with self.assertRaises(ValueError, msg=order):
                read_route(good + order + "\n")
        for head in ("level 0\n", "level 10\n", "level \uff12\n"):
            with self.assertRaises(ValueError, msg=head):
                read_route(head + "start 608 48 270\ngo 1 2\n")


class Server(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.results = Path(folder.name)
        (self.results / "agent.log").write_text("inner words")
        (self.results / "story.jsonl").write_text('{"kind": "start"}\n{"kind": "half')
        page = type("Page", (serve.Page,), {"results": self.results, "timeout": 0.5})
        self.server = serve.server(page, 0)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def get(self, path, host="127.0.0.1", timeout=5, head=False):
        line = http.client.HTTPConnection(*self.server.server_address, timeout=timeout)
        self.addCleanup(line.close)
        line.request("GET", path, headers={"Host": host})
        answer = line.getresponse()
        return answer.status if head else (answer.status, answer.read())

    def test_it_listens_on_the_loopback_address_only(self):
        # The server that `serve.py` starts, not a constant beside it.
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        with mock.patch.object(serve, "ThreadingHTTPServer") as made:
            serve.main([])
        self.assertEqual(made.call_args.args[0], ("127.0.0.1", serve.PORT))
        self.assertEqual(self.get("/")[0], 200)
        self.assertEqual(self.get("/", "example.org")[0], 403)

    def test_the_public_name_only_when_it_is_set(self):
        self.assertEqual(self.get("/", "agent-percent.example.net")[0], 403)
        with mock.patch.object(serve, "HOSTS", serve.HOSTS | {"agent-percent.example.net"}):
            self.assertEqual(self.get("/", "agent-percent.example.net")[0], 200)

    def test_too_many_viewers_are_turned_away(self):
        with mock.patch.object(serve, "VIEWERS", serve.threading.BoundedSemaphore(1)):
            serve.VIEWERS.acquire()
            self.assertEqual(self.get("/picture")[0], 503)

    def test_no_other_file(self):
        for path in ("/agent.log", "/../agent.log", "/story/../agent.log", "/%2e%2e/agent.log", "/serve.py", "/../serve.py"):
            status, text = self.get(path)
            self.assertEqual(status, 404, path)
            self.assertNotIn(b"inner words", text)

    def raw(self, request):
        line = socket.create_connection(self.server.server_address, timeout=5)
        self.addCleanup(line.close)
        line.sendall(request)
        return line

    def test_a_viewer_who_leaves_frees_the_picture(self):
        # No live.jpg: nothing is ever written to a viewer, so leaving can only be seen by reading.
        with mock.patch.object(serve, "VIEWERS", serve.threading.BoundedSemaphore(1)):
            for _ in range(3):
                viewer = self.raw(b"GET /picture HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
                self.assertTrue(viewer.recv(100).startswith(b"HTTP/1.0 200"))
                viewer.close()
                time.sleep(1)  # the server looks every 0.2 s

    def test_a_client_that_says_nothing_is_let_go(self):
        self.assertLessEqual(serve.Page.timeout, 15)  # the page's own setting; the tests shorten it
        silent = self.raw(b"")
        silent.settimeout(5)
        self.assertEqual(silent.recv(100), b"")  # closed by the server, not timed out here

    def test_a_viewer_who_does_not_read_is_let_go(self):
        (self.results / "live.jpg").write_bytes(b"x" * 200_000)
        with mock.patch.object(serve, "VIEWERS", serve.threading.BoundedSemaphore(1)):
            stuck = socket.socket()
            stuck.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
            stuck.connect(self.server.server_address)
            self.addCleanup(stuck.close)
            stuck.sendall(b"GET /picture HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
            for tick in range(30):
                (self.results / "live.jpg").write_bytes(bytes([tick]) * 200_000)  # new frames, never read
                time.sleep(0.1)
            self.assertEqual(self.get("/picture", timeout=0.5, head=True), 200)

    def test_a_damaged_line_costs_only_itself(self):
        (self.results / "story.jsonl").write_text('{"kind": "start"}\n{"kind": "ha\n{"kind": "rest"}\n')
        story = json.loads(self.get("/story")[1])
        self.assertEqual([event["kind"] for event in story["events"]], ["start", "rest"])
        self.assertEqual(story["damaged"], 1)
        for after in range(1, story["next"]):  # an offset that the client chose, inside a line
            status, text = self.get(f"/story?after={after}")
            self.assertEqual(status, 200, after)
            self.assertEqual(json.loads(text)["next"], story["next"], after)

    def test_the_story_holds_only_whole_events(self):
        story = json.loads(self.get("/story")[1])
        self.assertEqual([event["kind"] for event in story["events"]], ["start"])
        self.assertEqual(json.loads(self.get(f"/story?after={story['next']}")[1])["events"], [])


class Clock:
    """Time that passes only when the agent sleeps; `lab(now)` plays the lab at each moment. Only the agent's clock is
    replaced, not the time of other threads; a wait that would never end fails after an hour of this time."""

    def __init__(self, lab):
        self.now, self.lab = 1000.0, lab

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.now += max(seconds, 0.1)
        if self.now > 1000 + 3600:
            raise AssertionError("the agent would wait for ever")
        self.lab(self.now)

    def __enter__(self):
        self.patch = mock.patch.object(agent, "time", self)
        self.patch.start()
        return self

    def __exit__(self, *_):
        self.patch.stop()


class Waiting(unittest.TestCase):
    """The agent waits as long as the lab works by its own bounds, not for a number of seconds."""

    def results(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name)
        for name in ("in", "out"):
            (path / name).mkdir()
        (path / "level.json").write_text('{"switches": [], "versions": ["freedoom 0.13.0-2"]}')
        return path

    def play(self, results, beat, answer_at=None):
        """The lab: beats with `beat(seconds since the order)` (None: silent), answers at `answer_at`."""
        began = []

        def lab(now):
            began[:] = began or [now]
            since = now - began[0]
            facts = beat(since)
            if facts is not None:
                (results / "beat.json").write_text(json.dumps({"at": now, **facts}))
            if answer_at is not None and since >= answer_at:
                (results / "out" / "1.json").write_text('{"found": ["done"]}')
        return lab

    def wait(self, beat, answer_at=None):
        results = self.results()
        found = agent.Agent(results)
        with Clock(self.play(results, beat, answer_at)) as clock:
            start = clock.now
            try:
                return found.lab(do="look", what="objects", at=[0, 0]), clock.now - start, results
            except agent.Stop as stop:
                return stop, clock.now - start, results

    def test_a_slow_lab_that_works_is_waited_for(self):
        # The live run: the lab answered after about 700 s on a loaded computer; the agent had left at 400 s.
        answer, _, _ = self.wait(lambda s: {"id": 1, "phase": "attempt", "runs": int(s // 5), "most": 10 ** 6}, 700)
        self.assertEqual(answer, {"found": ["done"]})

    def test_a_silent_lab_is_not_waited_for(self):
        stop, waited, _ = self.wait(lambda s: {"id": 1, "phase": "attempt", "runs": int(s), "most": 10 ** 6} if s < 30 else None)
        self.assertIsInstance(stop, agent.Stop)
        self.assertLessEqual(waited, 30 + agent.STALL + 1)

    def test_an_attempt_that_makes_no_progress_is_not_waited_for(self):
        stop, waited, _ = self.wait(lambda s: {"id": 1, "phase": "attempt", "runs": 7, "most": 10 ** 6})
        self.assertIsInstance(stop, agent.Stop)
        self.assertLessEqual(waited, agent.STALL + 1)

    def test_an_attempt_past_its_own_bound_is_not_waited_for(self):
        stop, waited, _ = self.wait(lambda s: {"id": 1, "phase": "attempt", "runs": 100 + int(s), "most": 120})
        self.assertIsInstance(stop, agent.Stop)
        self.assertLessEqual(waited, 22)

    def test_a_search_is_waited_for_until_its_own_end(self):
        search = lambda s: {"id": 1, "phase": "search", "runs": 0, "until": 1000 + 60}  # noqa: E731
        self.assertEqual(self.wait(search, 140)[0], {"found": ["done"]})
        stop, waited, _ = self.wait(search)
        self.assertIsInstance(stop, agent.Stop)
        self.assertLessEqual(waited, 60 + agent.STALL + 1)

    def test_an_order_given_up_is_withdrawn(self):
        stop, _, results = self.wait(lambda s: None)
        self.assertIsInstance(stop, agent.Stop)
        self.assertTrue((results / "in" / "1.withdrawn").exists())


class Address(unittest.TestCase):
    """`show open` prints the address a viewer opens, and works on a server without a desktop."""

    def open(self, host=None):
        env = {k: v for k, v in os.environ.items() if k not in ("AGENT_PERCENT_HOST", "DISPLAY", "WAYLAND_DISPLAY")}
        if host is not None:
            env["AGENT_PERCENT_HOST"] = host
        return subprocess.run(["sh", str(HERE / "show"), "open"], env=env, capture_output=True, text=True, timeout=30)

    def test_the_local_address_without_a_public_name(self):
        for host in (None, ""):
            done = self.open(host)
            self.assertEqual((done.returncode, done.stdout.strip()), (0, "http://127.0.0.1:8018"), repr(host))

    def test_the_first_public_name_over_https(self):
        for host in ("agent-percent.example.net", "agent-percent.example.net,other.example.net",
                     ",agent-percent.example.net"):
            done = self.open(host)
            self.assertEqual((done.returncode, done.stdout.strip()), (0, "https://agent-percent.example.net"), host)


class Lab(unittest.TestCase):
    """The lab keeps to its own bounds, and an order that nobody waits for any more is not shown as a result."""

    def laboratory(self, folder):
        found = lab.Lab.__new__(lab.Lab)
        found.story, found.projector, found.known = mock.Mock(), mock.Mock(), {}
        found.versions, found.inbox, found.beat = ["freedoom 0.13.0-2"], Path(folder), lab.Beat(Path(folder, "beat.json"))
        return found

    def attempt(self, laboratory, order, halted=False):
        steps = [bytes(4)] * 70
        died = Attempt(steps, None, lab.HALTED if halted else "died at order 1 (go), (0, 0, 0)", [(70, 0, (0, 0, 0))])
        judged = ([["blue key", 1.0]], 500)
        with mock.patch("lab.fly", return_value=died), mock.patch("lab.play", return_value=([(0, 0, 0)] * 70, None)), \
                mock.patch.object(laboratory, "judge", return_value=judged) as self.judged:
            return laboratory.try_route({"route": "level 2\nstart 608 48 270\ngo 608 -300\n", **order})

    def test_better_means_better_than_the_agents_best(self):
        # Not better than whatever the lab tried last, which may be an order that the agent gave up.
        with tempfile.TemporaryDirectory() as folder:
            laboratory = self.laboratory(folder)
            self.assertTrue(self.attempt(laboratory, {"id": 1})["better"])
            self.assertTrue(self.attempt(laboratory, {"id": 2})["better"])
            self.assertFalse(self.attempt(laboratory, {"id": 3, "against": [2, -100]})["better"])
            self.assertTrue(self.attempt(laboratory, {"id": 4, "against": [1, -900]})["better"])

    def test_a_withdrawn_order_is_not_begun(self):
        with tempfile.TemporaryDirectory() as folder:
            order = Path(folder, "5.json")
            order.write_text('{"id": 5, "do": "try", "route": "level 2"}')
            Path(folder, "5.withdrawn").touch()
            laboratory = mock.Mock()
            self.assertIn("withdrawn", lab.answer(laboratory, order)["error"])
            laboratory.try_route.assert_not_called()

    def test_an_attempt_withdrawn_while_it_runs_is_recorded_as_such(self):
        with tempfile.TemporaryDirectory() as folder:
            laboratory = self.laboratory(folder)
            Path(folder, "6.withdrawn").touch()
            facts = self.attempt(laboratory, {"id": 6}, halted=True)
            told = laboratory.story.tell.call_args
            self.assertEqual((told.args[0], told.kwargs["withdrawn"], told.kwargs["better"]), ("attempt", True, False))
            self.assertTrue(facts["withdrawn"])
            laboratory.projector.show.assert_not_called()
            self.judged.assert_not_called()  # no work for an answer that nobody reads

    def test_a_flight_stops_when_it_is_told(self):
        route = read_route("level 2\nstart 0 0 0\ngo 5000 0\n")
        asked = []

        def halt():
            asked.append(1)
            return len(asked) > 3
        with mock.patch("pilot.play", return_value=((0, 0, 0), True, None)):
            from pilot import HALTED, fly
            attempt = fly(route, halt=halt)
        self.assertEqual(attempt.reason, HALTED)
        self.assertEqual(len(asked), 4)

    def test_the_lab_beats_with_what_it_does(self):
        with tempfile.TemporaryDirectory() as folder:
            beat = lab.Beat(Path(folder, "beat.json"))
            beat.now(id=3, phase="search", until=1234.0)
            beat.write()
            written = json.loads(Path(folder, "beat.json").read_text())
            self.assertEqual((written["id"], written["phase"], written["until"]), (3, "search", 1234.0))
            self.assertIn("at", written)

    def test_workers_follow_the_cpu_limit_of_the_container(self):
        self.assertEqual(lab.workers("100000 100000\n", 8), 1)
        self.assertEqual(lab.workers("250000 100000\n", 8), 2)
        self.assertEqual(lab.workers("max 100000\n", 8), 6)
        self.assertEqual(lab.workers(None, 2), 1)

    def test_a_film_that_fails_never_stops_the_projector(self):
        played, done = [], threading.Event()

        def play(film, number, again):
            played.append(number)
            if number == 1:
                raise RuntimeError("the camera")
            done.set()
            threading.Event().wait()  # the second film plays on; the projector stays here until the tests end

        def tell(*_, **__):
            raise OSError("the disk is full")
        with tempfile.TemporaryDirectory() as folder, mock.patch("film.time.sleep"):
            projector = film.Projector(folder, tell)
            with mock.patch.object(projector, "play", side_effect=play):
                projector.start()
                projector.show({"id": 1})
                for _ in range(100):
                    if played:
                        break
                    threading.Event().wait(0.01)
                projector.show({"id": 2})
                self.assertTrue(done.wait(2), played)

    def test_the_screen_is_waited_for_while_it_starts(self):
        screen = mock.Mock()
        screen.poll.return_value = None
        answers = [mock.Mock(returncode=1)] * 80 + [mock.Mock(returncode=0)]
        with mock.patch("film.subprocess.Popen", return_value=screen), \
                mock.patch("film.subprocess.run", side_effect=answers), mock.patch("film.time.sleep"):
            self.assertIs(film.start_screen(), screen)
        screen.poll.return_value = 1
        with mock.patch("film.subprocess.Popen", return_value=screen), \
                mock.patch("film.subprocess.run", return_value=mock.Mock(returncode=1)) as run, \
                mock.patch("film.time.sleep"), self.assertRaises(RuntimeError):
            film.start_screen()
        self.assertLessEqual(run.call_count, 1)


class Ideas(unittest.TestCase):
    """Every idea, however it ends, has its own number, its tokens and an end."""

    def results(self, ideas="", story=""):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name)
        for name in ("in", "out"):
            (path / name).mkdir()
        (path / "level.json").write_text('{"switches": [], "versions": ["freedoom 0.13.0-2"]}')
        (path / "ideas.jsonl").write_text(ideas)
        (path / "story.jsonl").write_text(story)
        return path

    def history(self):
        old = "".join(json.dumps({"idea": f"Idea {n}.", "result": "Not better."}) + "\n" for n in (1, 2))
        told = "".join(json.dumps({"kind": "idea", "number": n, "text": f"Idea {n}.", "reason": ""}) + "\n" for n in (1, 2, 3, 3))
        return self.results(old, told + '{"kind": "film"}\n')

    def test_numbers_are_never_used_twice(self):
        # Two ideas were saved; a third was named twice and never saved (earlier versions).
        found = agent.Agent(self.history())
        self.assertEqual([idea["number"] for idea in found.ideas], [1, 2, 3])
        self.assertEqual(found.ideas[2]["end"], "abandoned")
        self.assertEqual(found.ideas[0]["end"], "done")

    def test_an_idea_left_open_is_closed_as_cut_off(self):
        # The agent was killed, or the power went, while it worked on idea 3.
        results = self.results(json.dumps({"number": 3, "end": "open", "tokens": 40, "uncounted": 1}) + "\n")
        idea = agent.Agent(results).ideas[0]
        self.assertEqual((idea["number"], idea["end"], idea["tokens"]), (3, "abandoned", 40))
        self.assertEqual(agent.lines(results / "ideas.jsonl")[0][0]["end"], "abandoned")

    RESULT = {"route": "level 2\nstart 608 48 270\ngo 608 -300\n", "done": 0, "orders": 1, "length": 3.0,
              "place": [608, 0, 0], "end": "died at order 1 (go), (608, 0, 0)", "reached": [], "left": 900, "times": [],
              "better": True, "died": True, "time": None, "tried": 1, "film_seconds": 0, "score": [0, -900]}
    WONDER = {"lesson": "", "question": "Where does the lift go?", "look": []}
    IDEA = {"idea": "I take the lift.", "reason": "It is shorter.", "base": "best", "replace_from": 2, "replace_to": 2,
            "orders": ["go 608 -400"], "search_seconds": 0, "x": 608, "y": -400}

    def run_agent(self, results, thoughts, flights, limit):
        found = agent.Agent(results)
        with mock.patch("agent.think", side_effect=thoughts), mock.patch.object(found, "lab", side_effect=flights), \
                mock.patch.object(agent, "time", mock.Mock(time=time.time)):
            try:
                found.run(limit)
            except agent.Stop as stop:
                return found, stop

    def test_an_idea_given_up_is_kept_with_its_tokens(self):
        results = self.history()
        gone = agent.Stop("The agent stops: the game does not answer.")
        found, stop = self.run_agent(results, [(self.WONDER, 100), (self.IDEA, 50)], [dict(self.RESULT), gone], 1)
        self.assertIs(stop, gone)
        kept, _ = agent.lines(results / "ideas.jsonl")
        self.assertEqual([idea["number"] for idea in kept], [1, 2, 3, 4])
        self.assertEqual((kept[3]["end"], kept[3]["tokens"], kept[3]["why"]), ("abandoned", 150, str(gone)))
        told = [json.loads(line) for line in (results / "story.jsonl").read_text().splitlines()]
        ended = [event for event in told if event.get("kind") == "result"]
        self.assertEqual((ended[-1]["number"], ended[-1]["end"]), (4, "abandoned"))
        self.assertEqual(agent.Agent(results).next_number(), 5)

    def test_tokens_of_a_thought_that_failed_are_counted(self):
        results = self.history()
        failed = agent.Stop("The agent stops: it got no answer to its thought.")
        failed.tokens = 30
        found, stop = self.run_agent(results, [(self.WONDER, 100), failed], [dict(self.RESULT)], 1)
        kept, _ = agent.lines(results / "ideas.jsonl")
        self.assertEqual((kept[-1]["number"], kept[-1]["tokens"], kept[-1]["end"]), (4, 130, "abandoned"))

    def test_a_thought_without_an_answer_reports_its_tokens(self):
        answer = mock.Mock(returncode=0, stdout=json.dumps({"usage": {"input_tokens": 7, "output_tokens": 2}}))
        with mock.patch("agent.subprocess.run", side_effect=[mock.Mock(returncode=0), answer]), \
                self.assertRaises(agent.Stop) as stop:
            agent.think("the lift", {})
        self.assertEqual(stop.exception.tokens, 9)

    def test_the_lesson_goes_to_the_idea_that_was_tried(self):
        results = self.history()
        lesson = dict(self.WONDER, lesson="The lift was too slow.")
        gone = agent.Stop("The agent stops: the game does not answer.")
        found, _ = self.run_agent(results, [(self.WONDER, 1), (self.IDEA, 1), (lesson, 1), (self.IDEA, 1)],
                                  [dict(self.RESULT), dict(self.RESULT, better=False), gone], 2)
        kept, _ = agent.lines(results / "ideas.jsonl")
        self.assertEqual([(idea["number"], idea.get("lesson"), idea["end"]) for idea in kept[3:]],
                         [(4, "The lift was too slow.", "done"), (5, None, "abandoned")])


PAGE = r"""
const vm = require("vm"), fs = require("fs");
const html = fs.readFileSync(process.argv[1], "utf8"), code = html.split("<script>")[1].split("</script>")[0];
const make = () => { const e = { textContent: "", hidden: false, style: {}, className: "", children: [], clientWidth: 0,
  clientHeight: 0, classList: { toggle() {} }, replaceChildren(...c) { e.children = c; }, append(...c) { e.children.push(...c); },
  getContext: () => new Proxy({}, { get: () => () => {} }) }; return e; };
const elements = {}, mind = make(); mind.children = [make(), make(), make()]; elements.mind = mind;
const context = { document: { getElementById: id => elements[id] ||= make(), createElement: make, documentElement: {} },
  getComputedStyle: () => ({ getPropertyValue: () => "" }), requestAnimationFrame: () => 0, setTimeout: () => 0,
  fetch: () => new Promise(() => {}), devicePixelRatio: 1, location: {} };
vm.createContext(context);
vm.runInContext(code + "\nglobalThis.feed = take; globalThis.look = () => ({ ideas, best, count: at('count').textContent, label: at('label').textContent });", context);
console.log(JSON.stringify(JSON.parse(fs.readFileSync(0, "utf8")).map(e => { context.feed(e); return JSON.parse(JSON.stringify(context.look())); })));
"""


@unittest.skipUnless(shutil.which("node"), "the page's own checks need node")
class Page(unittest.TestCase):
    """What the page says about an idea comes from the agent, which read the result; a late answer is not its result."""

    def feed(self, events):
        page = HERE.parent / "web" / "live" / "index.html"
        done = subprocess.run(["node", "-e", PAGE, str(page)], input=json.dumps(events), capture_output=True, text=True,
                              timeout=60, check=True)
        return json.loads(done.stdout)

    def test_an_idea_shows_only_what_the_agent_made_of_it(self):
        film_of = lambda n: {"kind": "film", "id": n, "again": False, "path": [[0, 0]], "began": 0, "first": 0, "total": 1}  # noqa: E731
        seen = self.feed([
            {"kind": "start", "ideas": 15, "thinking": True},
            {"kind": "idea", "number": 16, "text": "I take the lift.", "reason": "It is shorter."},
            {"kind": "attempt", "id": 5, "better": True, "died": True, "time": None, "end": "died at order 3", "reached": []},
            {"kind": "result", "number": 16, "end": "done", "better": True, "died": True, "time": None},
            {"kind": "idea", "number": 17, "text": "I run past the imps.", "reason": "They are slow."},
            film_of(6),
            {"kind": "result", "number": 17, "end": "abandoned", "why": "The agent stops: the game does not answer."},
            {"kind": "rest", "why": "fault", "text": "The agent stops: the game does not answer."},
            {"kind": "attempt", "id": 7, "better": True, "withdrawn": True, "died": True, "time": None, "end": "died",
             "reached": [["blue key", 3.0]]},
            film_of(8),
            {"kind": "result", "number": 18, "end": "abandoned", "why": "The maintainer left."},
        ])
        outcome = lambda step, number: next(i.get("outcome") for i in seen[step]["ideas"] if i["number"] == number)  # noqa: E731
        self.assertIsNone(outcome(2, 16))  # the lab's answer alone is not the idea's result
        self.assertEqual(outcome(3, 16), "Got further than ever, then died.")
        self.assertEqual(seen[5]["label"], "Trying idea 17")
        self.assertEqual(outcome(8, 17), "Given up: The agent stops: the game does not answer.")
        self.assertEqual(seen[8]["best"]["id"], 5)  # the late answer is not the best
        self.assertEqual(seen[9]["label"], "Best attempt so far")
        self.assertEqual([i["number"] for i in seen[10]["ideas"]], [16, 17, 18])
        self.assertEqual(str(seen[10]["count"]), "18")


class Limits(unittest.TestCase):
    """The lab's limits are safe when nobody sets them; only a lower one, or a higher one asked for in so many words."""

    def limits(self, **settings):
        environment = {key: value for key, value in os.environ.items() if not key.startswith("LAB_")} | settings
        done = subprocess.run(["sh", str(HERE / "show"), "limits"], env=environment, capture_output=True, text=True,
                              timeout=30)
        return done.stdout.strip() if done.returncode == 0 else None

    def test_one_core_and_one_gigabyte_by_default(self):
        self.assertEqual(self.limits(), "--cpus 1 --memory 1g")

    def test_lower_limits_are_taken(self):
        self.assertEqual(self.limits(LAB_CPUS="0.5", LAB_MEMORY="512m"), "--cpus 0.5 --memory 512m")
        self.assertEqual(self.limits(LAB_CPUS="1.0", LAB_MEMORY="1024M"), "--cpus 1.0 --memory 1024M")

    def test_higher_or_unknown_limits_are_refused(self):
        for settings in ({"LAB_CPUS": "0"}, {"LAB_CPUS": "2"}, {"LAB_CPUS": ""}, {"LAB_CPUS": "1;id"}, {"LAB_CPUS": ".5."},
                         {"LAB_MEMORY": "4g"}, {"LAB_MEMORY": "2000m"}, {"LAB_MEMORY": "abc"}, {"LAB_MEMORY": "0m"},
                         {"LAB_MEMORY": "1t"}):
            self.assertIsNone(self.limits(**settings), settings)

    def test_higher_limits_only_when_asked_for(self):
        self.assertEqual(self.limits(LAB_CPUS="2", LAB_MEMORY="4g", LAB_RAISE="yes"), "--cpus 2 --memory 4g")
        self.assertIsNone(self.limits(LAB_CPUS="0", LAB_RAISE="yes"))  # 0 is no limit at all

    def test_the_page_takes_no_more_viewers_than_its_own_limit(self):
        self.assertEqual(serve.viewers(None), 40)
        self.assertEqual(serve.viewers("10"), 10)
        for text in ("1000", "-1", "0", "many"):
            self.assertEqual(serve.viewers(text), 40, text)


class Guard(unittest.TestCase):
    """The public show goes on air only from the show's own checkout at a commit of main (AP-41).

    Each case runs `show` and `guard` in a throw-away clone of a throw-away repository in a temporary directory, with
    `docker` replaced by a stub that only writes down how it was called, and with no git settings of the user.
    """

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.folder = Path(folder.name)
        (cls.folder / "gitconfig").write_text("")
        stubs = cls.folder / "bin"
        stubs.mkdir()
        (stubs / "docker").write_text('#!/bin/sh\necho "$*" >> "$DOCKER_CALLS"\n')
        (stubs / "docker").chmod(0o755)
        cls.env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "TMPDIR")}
        cls.env.update(PATH=f"{stubs}:{os.environ['PATH']}", GIT_CONFIG_GLOBAL=str(cls.folder / "gitconfig"),
                       GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="test", GIT_AUTHOR_EMAIL="test@example.org",
                       GIT_COMMITTER_NAME="test", GIT_COMMITTER_EMAIL="test@example.org")
        work = cls.folder / "work"
        cls.git("init", "--quiet", "--initial-branch=main", str(work))
        runner = work / "services" / "runner"
        runner.mkdir(parents=True)
        for script in ("show", "guard"):
            shutil.copy2(HERE / script, runner / script)
        (work / ".gitignore").write_text("services/runner/results*/\n")
        cls.git("-C", str(work), "add", ".")
        cls.git("-C", str(work), "commit", "--quiet", "-m", "first")
        cls.older = cls.git("-C", str(work), "rev-parse", "HEAD").strip()
        (work / "README").write_text("second\n")
        cls.git("-C", str(work), "add", "README")
        cls.git("-C", str(work), "commit", "--quiet", "-m", "second")
        cls.origin = cls.folder / "origin.git"
        cls.git("clone", "--quiet", "--bare", str(work), str(cls.origin))

    @classmethod
    def git(cls, *args):
        return subprocess.run(["git", *args], env=cls.env, check=True, capture_output=True, text=True).stdout

    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=self.folder)
        self.addCleanup(folder.cleanup)
        self.calls = Path(folder.name) / "docker-calls"
        self.clone = Path(folder.name) / "clone"
        self.git("clone", "--quiet", str(self.origin), str(self.clone))

    def mark(self):
        self.git("-C", str(self.clone), "config", "agent-percent.checkout", "show")

    def show(self, *args, where=None, **settings):
        env = dict(self.env, DOCKER_CALLS=str(self.calls), **settings)
        return subprocess.run(["sh", str((where or self.clone) / "services" / "runner" / "show"), *args], env=env,
                              capture_output=True, text=True, timeout=60)

    def docker(self):
        return self.calls.read_text().splitlines() if self.calls.exists() else []

    def assertAllowed(self, done):
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("allowed", done.stdout)

    def assertRefused(self, done, reason):
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn(reason, done.stderr)

    def test_the_shows_own_checkout_at_main_is_allowed(self):
        self.mark()
        self.assertAllowed(self.show("check"))

    def test_an_older_commit_of_main_is_allowed_for_a_rollback(self):
        self.mark()
        self.git("-C", str(self.clone), "checkout", "--quiet", "--detach", self.older)
        self.assertAllowed(self.show("check"))

    def test_results_and_other_ignored_files_are_not_local_changes(self):
        self.mark()
        (self.clone / "services" / "runner" / "results").mkdir()
        (self.clone / "services" / "runner" / "results" / "best.json").write_text("{}")
        self.assertAllowed(self.show("check"))

    def test_a_development_checkout_is_refused(self):
        self.assertRefused(self.show("check"), "this is a development checkout")

    def test_a_worktree_of_the_shows_checkout_is_refused(self):
        self.mark()
        tree = self.clone.parent / "tree"
        self.git("-C", str(self.clone), "worktree", "add", "--quiet", "--detach", str(tree))
        self.assertRefused(self.show("check", where=tree), "a worktree of the show's clone")

    def test_a_changed_file_is_refused(self):
        self.mark()
        with open(self.clone / "README", "a") as file:
            file.write("changed\n")
        self.assertRefused(self.show("check"), "has local changes")

    def test_an_untracked_file_is_refused(self):
        self.mark()
        (self.clone / "services" / "runner" / "new.py").write_text("")
        self.assertRefused(self.show("check"), "has local changes")

    def test_a_commit_not_on_main_is_refused(self):
        self.mark()
        (self.clone / "README").write_text("not merged\n")
        self.git("-C", str(self.clone), "commit", "--quiet", "-am", "not merged")
        self.assertRefused(self.show("check"), "is on a commit that is not on main")

    def test_start_and_think_are_refused_before_anything_runs(self):
        for command in ("start", "think"):
            self.assertRefused(self.show(command), "this is a development checkout")
        self.assertEqual(self.docker(), [])
        self.assertFalse((self.clone / "services" / "runner" / "results").exists())

    def test_a_test_show_needs_its_own_port_and_its_own_lab(self):
        self.assertAllowed(self.show("check", AGENT_PERCENT_PORT="8028", LAB_NAME="agent-percent-lab-test"))
        for settings in ({"AGENT_PERCENT_PORT": "8028"}, {"LAB_NAME": "agent-percent-lab-test"},
                         {"AGENT_PERCENT_PORT": "8028", "LAB_NAME": "agent-percent-lab"},
                         {"AGENT_PERCENT_PORT": "8018", "LAB_NAME": "agent-percent-lab-test"}):
            self.assertRefused(self.show("check", **settings), "a test show needs both")

    # Ports that a reader of numbers takes for 8018, or that are no port at all. serve.py reads the port with int(),
    # Docker and git read names and paths in their own ways: the guard must not compare a spelling that its consumer
    # reads as the public identity, so it takes only one strict form of each and refuses every other.
    ODD_PORTS = ("08018", " 8018", "8018 ", "+8018", "8_018", "8018\n", "0x1f52", "٨٠١٨", "0", "65536", "8028a", "-1")
    ODD_NAMES = ("/agent-percent-lab", "agent-percent-lab/", "Agent-Percent-Lab", " agent-percent-lab",
                 "agent-percent-lab ", "agent-percent-lab-", "agent-percent-lab-Test", "agent-percent-lab-a b",
                 "agent-percent-lab-a/b", "abc123", "x")

    def test_a_port_in_any_other_spelling_than_plain_digits_is_refused(self):
        for port in self.ODD_PORTS:
            done = self.show("check", AGENT_PERCENT_PORT=port, LAB_NAME="agent-percent-lab-test")
            self.assertEqual(done.returncode, 2, repr(port))
            self.assertNotIn("allowed", done.stdout, repr(port))

    def test_a_lab_name_in_any_other_form_is_refused(self):
        for name in self.ODD_NAMES:
            done = self.show("check", AGENT_PERCENT_PORT="8028", LAB_NAME=name)
            self.assertEqual(done.returncode, 2, repr(name))
            self.assertNotIn("allowed", done.stdout, repr(name))

    def test_no_odd_lab_name_removes_a_lab_from_a_development_checkout(self):
        for name in self.ODD_NAMES:
            self.assertEqual(self.show("stop", LAB_NAME=name).returncode, 0, repr(name))
        self.assertEqual([call for call in self.docker() if call.startswith("rm")], [])

    def test_the_page_reads_the_port_as_strictly_as_the_guard(self):
        self.assertEqual([serve.page_port(text) for text in (None, "", "8028", "65535", "1")], [8018, 8018, 8028, 65535, 1])
        for port in self.ODD_PORTS:
            with self.assertRaises(SystemExit, msg=repr(port)):
                serve.page_port(port)

    def test_git_settings_in_the_environment_do_not_point_the_guard_at_another_checkout(self):
        self.mark()
        development = self.clone.parent / "development"
        self.git("clone", "--quiet", str(self.origin), str(development))
        clone, git = str(self.clone), "GIT_"
        for settings in ({git + "DIR": f"{clone}/.git", git + "WORK_TREE": clone}, {git + "DIR": f"{clone}/.git"},
                         {git + "COMMON_DIR": f"{clone}/.git"},
                         {git + "CONFIG_COUNT": "1", git + "CONFIG_KEY_0": "agent-percent.checkout",
                          git + "CONFIG_VALUE_0": "show"},
                         {git + "CONFIG_PARAMETERS": "'agent-percent.checkout'='show'"}):
            self.assertRefused(self.show("check", where=development, **settings), "this is a development checkout")

    def test_the_public_lab_is_not_removed_from_a_development_checkout(self):
        for command in ("stop", "forget"):
            done = self.show(command)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("the lab agent-percent-lab is left running", done.stderr)
        self.assertNotIn("rm --force agent-percent-lab", self.docker())

    def test_the_shows_own_checkout_and_a_test_show_stop_their_own_lab(self):
        self.mark()
        self.assertEqual(self.show("stop").returncode, 0)
        development = self.clone.parent / "development"
        self.git("clone", "--quiet", str(self.origin), str(development))
        self.assertEqual(self.show("stop", where=development, LAB_NAME="agent-percent-lab-test").returncode, 0)
        self.assertEqual(self.docker(), ["rm --force agent-percent-lab", "rm --force agent-percent-lab-test"])


if __name__ == "__main__":
    unittest.main()
