"""Checks of the show that need neither the game nor a model."""
import http.client
import ipaddress
import json
import os
import socket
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
        laboratory.story, laboratory.projector, laboratory.known, laboratory.best = story, projector, {}, None
        laboratory.versions = ["dsda-doom 0.29.0+dfsg-1", "freedoom 0.13.0-2"]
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


if __name__ == "__main__":
    unittest.main()
