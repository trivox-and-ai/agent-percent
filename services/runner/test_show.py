"""Checks of the show that need neither the game nor a model."""
import http.client
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "agent"), str(HERE / "lab"), str(HERE.parent / "web" / "live")]
import agent  # noqa: E402
import film  # noqa: E402
import serve  # noqa: E402
from pilot import read_route, route_text  # noqa: E402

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
        with mock.patch("agent.subprocess.run") as run, self.assertRaises(agent.Stop):
            agent.think("read " + PATH, {})
        run.assert_not_called()

    def test_at_the_limit_nothing_is_sent(self):
        with mock.patch("agent.subprocess.run", return_value=mock.Mock(returncode=2)) as run, self.assertRaises(agent.Stop):
            agent.think("the lift", {})
        self.assertEqual(run.call_count, 1)  # the guard was asked, the model was not


class Route(unittest.TestCase):
    def test_only_known_orders_are_read(self):
        good = "level 2\nstart 608 48 270\ngo 665 -624 24\nshoot 1 2 0.5\n"
        self.assertEqual(route_text(read_route(good)), good)
        for order in ("run /bin/sh", "go 1", "go a b", "use 1 2 3", "go nan 1", "go inf 1", "shoot 1 2 1e9"):
            with self.assertRaises(ValueError, msg=order):
                read_route(good + order + "\n")


class Server(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.results = Path(folder.name)
        (self.results / "agent.log").write_text("inner words")
        (self.results / "story.jsonl").write_text('{"kind": "start"}\n{"kind": "half')
        page = type("Page", (serve.Page,), {"results": self.results})
        self.server = serve.ThreadingHTTPServer((serve.ADDRESS, 0), page)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def get(self, path, host="127.0.0.1"):
        line = http.client.HTTPConnection(*self.server.server_address, timeout=5)
        self.addCleanup(line.close)
        line.request("GET", path, headers={"Host": host})
        answer = line.getresponse()
        return answer.status, answer.read()

    def test_this_computer_only(self):
        self.assertEqual(serve.ADDRESS, "127.0.0.1")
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

    def test_the_story_holds_only_whole_events(self):
        story = json.loads(self.get("/story")[1])
        self.assertEqual([event["kind"] for event in story["events"]], ["start"])
        self.assertEqual(json.loads(self.get(f"/story?after={story['next']}")[1])["events"], [])


if __name__ == "__main__":
    unittest.main()
