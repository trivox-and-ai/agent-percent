"""Checks of the show that need neither the game nor a model."""
import contextlib
import http.client
import importlib.machinery
import importlib.util
import inspect
import io
import ipaddress
import json
import math
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import zlib
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "agent"), str(HERE / "lab"), str(HERE.parent / "web" / "live")]
import agent  # noqa: E402
import check  # noqa: E402
import film  # noqa: E402
import lab  # noqa: E402
import serve  # noqa: E402
import ways  # noqa: E402

board_page = serve.board_page  # loaded by its path under that name: `agent` puts tools/ first, and tools/board.py is `board`
from pilot import Attempt, read_route, route_text  # noqa: E402

PATH = "/ho" + "me/x/file"  # in pieces, because this file is scanned like any other
FILM = {"level": 2, "steps": [bytes(4)] * 70, "first": 0, "id": 1, "path": [[0, 0]], "total": 2.0}
ENGINE = "dsda-doom 0.29.0+dfsg-1"

# A stand-in for the engine: it writes what dsda-doom writes (the ` adding` lines, the film through the encoder), as
# much as the demo asks for, and notes what it was given. `behaviour.json` beside it makes it misbehave.
FAKE_ENGINE = r'''#!/usr/bin/env python3
import json, os, struct, sys
from pathlib import Path
here = Path(__file__).resolve().parent
how = json.loads((here / "behaviour.json").read_text()) if (here / "behaviour.json").exists() else {}
arguments = sys.argv[1:]
(here / "ran.json").write_text(json.dumps({"arguments": arguments, "environment": sorted(os.environ),
                                           "config_writable": os.access("capture.cfg", os.W_OK),
                                           "nice": os.nice(0)}))
iwad = arguments[arguments.index("-iwad") + 1]
lines = [" adding " + iwad, " adding " + os.environ.get("FAKE_ENGINE_WAD", str(here / "dsda-doom.wad"))]
demo = Path("run.lmp").read_bytes()
end = demo.index(b"\x80", 13)
if b"-file " in demo[end:]:  # a footer that names a file: the engine would load it
    lines.append(" adding " + demo[end:].split(b"-file ")[1].split()[0].decode())
lines += [" adding " + name for name in how.get("more", [])]
print("\n".join(lines), flush=True)
steps = (end - 13) // 4 - int(arguments[arguments.index("-skiptic") + 1])
count = steps * 24 // 35 + how.get("frames", 0)
width, height = how.get("size", [960, 720])
with open("film.mjpeg", "wb") as film:
    for number in range(count):
        film.write(b"\xff\xd8\xff\xfe" + struct.pack(">H", 6) + struct.pack(">I", number)
                   + b"\xff\xc0\x00\x11\x08" + struct.pack(">HH", height, width) + bytes(12) + b"\xff\xd9")
sys.exit(how.get("exit", 0))
'''


class Engine:
    """Points film.py at a stand-in engine and stand-in files, each pinned as the real ones are."""

    def __init__(self, case, **behaviour):
        folder = tempfile.TemporaryDirectory()
        case.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.program = self.folder / "dsda-doom"
        self.program.write_text(FAKE_ENGINE)
        self.program.chmod(0o755)
        (self.folder / "freedoom1.wad").write_bytes(b"IWAD freedoom")
        (self.folder / "dsda-doom.wad").write_bytes(b"PWAD engine")
        self.config = self.folder / "capture.cfg"
        shutil.copyfile(film.CONFIG, self.config)
        if behaviour:
            (self.folder / "behaviour.json").write_text(json.dumps(behaviour))
        pins = {"freedoom1.wad": film.sha256(self.folder / "freedoom1.wad"),
                "dsda-doom.wad": film.sha256(self.folder / "dsda-doom.wad"), "capture.cfg": film.sha256(self.config)}
        for patch in (mock.patch("film.PROGRAM", str(self.program)), mock.patch("film.WAD", str(self.folder / "freedoom1.wad")),
                      mock.patch("film.ENGINE_WAD", str(self.folder / "dsda-doom.wad")),
                      mock.patch("film.CONFIG", self.config), mock.patch.dict("film.PINS", pins),
                      mock.patch("film.refused_screen", return_value=None)):
            patch.start()
            case.addCleanup(patch.stop)
        self.results = self.folder / "results"
        (self.results / "films").mkdir(parents=True)
        (self.results / "live.jpg").write_bytes(b"the picture before")

    def ran(self):
        path = self.folder / "ran.json"
        return json.loads(path.read_text()) if path.exists() else None

    def render(self, attempt=FILM, **hook):
        return film.render(attempt, self.results / "films", ENGINE, **hook)


class InputGuard(unittest.TestCase):
    """The engine gets only what is pinned, and a film is stored only when the picture says it got only that."""

    def refused(self, engine, code, **hook):
        with self.assertRaises(film.Refused) as refusal:
            engine.render(**hook)
        self.assertEqual(refusal.exception.code, code)
        self.assertEqual(list((engine.results / "films").iterdir()), [], "a refused render leaves nothing behind")
        self.assertEqual((engine.results / "live.jpg").read_bytes(), b"the picture before")

    def test_a_whole_film_is_stored_with_its_pins_and_marked_complete_last(self):
        engine = Engine(self)
        stored, _ = engine.render()
        frames = sorted(stored.glob("*.jpg"))
        self.assertEqual(len(frames), (70 + 3 * 35) * 24 // 35)
        self.assertEqual([path.name for path in frames[:3]], ["0000000.jpg", "0000041.jpg", "0000083.jpg"])
        self.assertTrue((stored / "complete").exists())
        told = json.loads((stored / "film.json").read_text())
        self.assertEqual(told["pins"], {**film.PINS, "engine": ENGINE})
        self.assertNotIn("steps", told["film"])
        self.assertEqual(sorted(path.name for path in stored.iterdir() if path.suffix != ".jpg"), ["complete", "film.json"])
        self.assertEqual([path.name for path in (engine.results / "films").iterdir()], [stored.name])

    def test_the_engine_runs_at_nice_10_with_no_display_and_a_read_only_config(self):
        engine = Engine(self)
        engine.render()
        ran = engine.ran()
        self.assertEqual(film.NICE, 10)
        self.assertEqual(ran["nice"], min(19, os.nice(0) + 10))  # 19 is the most there is
        self.assertEqual(film.command(5)[:3], ["nice", "-n", "10"])
        self.assertNotIn("DISPLAY", ran["environment"])
        self.assertFalse(ran["config_writable"])
        for option in ("-file", "-deh", "-bex", "-merge", "-pwad", "-aa", "-af", "-as"):
            self.assertNotIn(option, ran["arguments"])

    def test_an_added_input_is_refused_before_the_engine_runs(self):
        engine = Engine(self)
        self.refused(engine, "input", added=["-file", str(engine.folder / "freedoom2.wad")])
        self.refused(engine, "input", added=["-deh", "x.deh"])
        self.assertIsNone(engine.ran())

    def test_a_changed_byte_of_any_pinned_file_is_refused(self):
        for name in ("freedoom1.wad", "dsda-doom.wad", "capture.cfg"):
            engine = Engine(self)
            path = engine.folder / name
            data = bytearray(path.read_bytes())
            data[0] ^= 1
            path.write_bytes(bytes(data))
            self.refused(engine, "pin")
            self.assertIsNone(engine.ran(), name)

    def test_the_pins_are_the_projects_capture_config_and_full_hashes(self):
        self.assertEqual(film.sha256(Path(film.__file__).with_name("capture.cfg")), film.PINS["capture.cfg"])
        for value in film.PINS.values():
            self.assertRegex(value, r"^[0-9a-f]{64}$")
            self.assertNotEqual(value, "0" * 64)

    def test_a_display_or_an_x_server_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            sockets, processes = Path(folder, "x11"), Path(folder, "proc")
            (processes / "12").mkdir(parents=True)
            (processes / "12" / "comm").write_text("python3\n")
            self.assertIsNone(film.refused_screen({}, sockets, processes))
            self.assertEqual(film.refused_screen({"DISPLAY": ":9"}, sockets, processes), "screen")
            self.assertEqual(film.refused_screen({"WAYLAND_DISPLAY": "w"}, sockets, processes), "screen")
            sockets.mkdir()
            (sockets / "X9").write_text("")
            self.assertEqual(film.refused_screen({}, sockets, processes), "screen")
            (sockets / "X9").unlink()
            (processes / "13").mkdir()
            (processes / "13" / "comm").write_text("Xvfb\n")
            self.assertEqual(film.refused_screen({}, sockets, processes), "screen")

    def test_a_display_in_the_lab_stops_the_render(self):
        engine = Engine(self)
        with mock.patch("film.refused_screen", return_value="screen"):
            self.refused(engine, "screen")
        self.assertIsNone(engine.ran())

    def test_a_third_file_in_the_log_is_refused(self):
        self.refused(Engine(self, more=["/tmp/x.wad"]), "log")

    def test_a_demo_footer_that_names_a_file_is_refused(self):
        engine = Engine(self)
        self.refused(engine, "log", footer=b"DSDA -file " + str(engine.folder / "freedoom2.wad").encode() + b" \n")

    def test_a_film_cut_short_by_more_than_the_tolerance_is_refused(self):
        self.assertLessEqual(film.FRAME_TOLERANCE, 3)
        self.refused(Engine(self, frames=-film.FRAME_TOLERANCE - 1), "frames")
        Engine(self, frames=-film.FRAME_TOLERANCE).render()  # the engine's own shortfall passes

    def test_a_padded_film_is_refused(self):
        self.refused(Engine(self, frames=2), "frames")

    def test_a_frame_of_another_size_is_refused(self):
        self.refused(Engine(self, size=[640, 480]), "size")

    def test_an_engine_that_fails_is_refused(self):
        self.refused(Engine(self, exit=1), "exit")

    def test_the_hook_is_given_by_nothing_in_the_lab(self):
        defaults = {name: value.default for name, value in inspect.signature(film.render).parameters.items()}
        self.assertEqual((defaults["added"], defaults["footer"]), ((), b""))
        for path in (HERE / "lab" / "lab.py", HERE / "show", HERE / "lab" / "Dockerfile"):
            text = path.read_text()
            self.assertNotIn("added", text, path.name)
            self.assertNotIn("footer", text, path.name)
        self.assertNotIn("environ", inspect.getsource(film.render))
        projector = film.Projector(tempfile.mkdtemp(), lambda *_, **__: None, ENGINE)
        self.addCleanup(shutil.rmtree, projector.folder)
        projector.films.mkdir()
        projector.show(FILM, best=True)
        with mock.patch("film.render", return_value=(projector.films, 1.0)) as render:
            projector.render_turn()
        self.assertEqual(set(render.call_args.kwargs), {"stop"})
        self.assertEqual(len(render.call_args.args), 3)


def told():
    said = []
    return said, lambda kind, **facts: said.append((kind, facts))


def watching(folder, now=True):
    path = Path(folder, "watched")
    path.write_text("watched")
    if not now:
        os.utime(path, (time.time() - 60, time.time() - 60))


def stored_film(films, name="a", pins=None, frames=(0, 10, 20), at=None):
    folder = Path(films, name)
    folder.mkdir(parents=True)
    for ms in frames:
        (folder / f"{ms:07d}.jpg").write_bytes(b"frame %d" % ms)
    (folder / "film.json").write_text(json.dumps({"pins": pins or {**film.PINS, "engine": ENGINE},
                                                  "film": {"id": 7, "level": 2, "first": 0}}))
    (folder / "complete").write_text("")
    if at:
        os.utime(folder / "complete", (at, at))
    return folder


class Resting(unittest.TestCase):
    """At rest nothing runs for nobody; each best is rendered once, within the bounds, and replayed from its frames."""

    def projector(self, folder):
        said, tell = told()
        found = film.Projector(folder, tell, ENGINE)
        found.films.mkdir(exist_ok=True)
        return found, said

    def test_nothing_is_replayed_while_nobody_watches(self):
        for now in (None, False):  # never watched, or not for a minute
            with tempfile.TemporaryDirectory() as folder, mock.patch("film.subprocess.Popen") as start, \
                    mock.patch("film.time.sleep") as wait:
                if now is not None:
                    watching(folder, now)
                projector, said = self.projector(folder)
                stored_film(projector.films)
                projector.prepare()
                projector.turn()
                start.assert_not_called()
                wait.assert_called_with(film.CHECK)
                self.assertFalse(Path(folder, "live.jpg").exists())
                self.assertEqual(said, [])

    def test_a_stored_film_is_replayed_without_a_process(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch("film.subprocess.Popen") as start, \
                mock.patch("film.subprocess.run") as run:
            watching(folder)
            projector, said = self.projector(folder)
            stored_film(projector.films)
            projector.prepare()
            projector.turn()
            start.assert_not_called()
            run.assert_not_called()
            self.assertEqual(Path(folder, "live.jpg").read_bytes(), b"frame 20")
            self.assertEqual([(kind, facts["best"], facts["id"]) for kind, facts in said], [("film", True, 7)])

    def test_at_start_unfinished_films_and_films_of_other_inputs_go_and_the_newest_is_shown(self):
        with tempfile.TemporaryDirectory() as folder:
            projector, _ = self.projector(folder)
            stored_film(projector.films, "old", at=1000)
            newest = stored_film(projector.films, "new", at=2000)
            stored_film(projector.films, "other", pins={**film.PINS, "engine": "dsda-doom 0.30"}, at=3000)
            Path(projector.films, "cut.part").mkdir()
            Path(projector.films, "started").write_text("5")
            projector.prepare()
            self.assertEqual(sorted(path.name for path in projector.films.iterdir()), ["new", "started"])
            self.assertEqual(projector.present[0], newest)

    def test_only_a_new_best_gets_a_film_and_a_stored_one_is_not_made_again(self):
        with tempfile.TemporaryDirectory() as folder:
            projector, _ = self.projector(folder)
            projector.show(FILM, best=False)
            self.assertIsNone(projector.wanted)
            projector.show(FILM, best=True)
            self.assertEqual(projector.wanted[1], FILM)
            stored_film(projector.films, film.film_name(FILM, ENGINE))
            projector.show(dict(FILM, id=9), best=True)
            self.assertIsNone(projector.wanted)
            self.assertEqual(projector.present[1]["id"], 9)

    def test_one_render_start_in_five_minutes_also_across_restarts(self):
        self.assertEqual(film.RENDER_EVERY, 300)
        with tempfile.TemporaryDirectory() as folder, mock.patch("film.render", return_value=(Path(folder), 1.0)) as render:
            projector, _ = self.projector(folder)
            projector.show(FILM, best=True)
            projector.render_turn()
            self.assertEqual(render.call_count, 1)
            again, _ = self.projector(folder)  # a restart: the time of the last start is kept in films/started
            again.show(dict(FILM, steps=[bytes(4)] * 71), best=True)
            with mock.patch("film.time.sleep") as wait:
                again.render_turn()
            self.assertEqual(render.call_count, 1)
            self.assertGreater(wait.call_args.args[0], 0)
            later = time.time() + film.RENDER_EVERY + 1
            with mock.patch("film.time.time", return_value=later):
                again.render_turn()
            self.assertEqual(render.call_count, 2)

    def test_no_film_is_rendered_while_the_monitor_holds_writes_and_it_is_made_after(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch("film.render", return_value=(Path(folder), 1.0)) as render:
            projector, _ = self.projector(folder)
            projector.show(FILM, best=True)
            (Path(folder) / "disk-hold").write_text("")
            with mock.patch("film.time.sleep"):
                projector.render_turn()
            self.assertEqual(render.call_count, 0)
            self.assertFalse((projector.films / "started").exists(), "a held turn does not count as a render start")
            self.assertIsNotNone(projector.wanted, "the best waits for its film")
            (Path(folder) / "disk-hold").unlink()
            projector.render_turn()
            self.assertEqual(render.call_count, 1)

    def test_the_lab_and_the_monitor_name_the_same_marker_in_the_same_place(self):
        import tomllib
        config = tomllib.loads((HERE.parents[1] / "infra" / "monitor" / "thresholds.toml").read_text())["show"]
        self.assertEqual(config["hold_marker"], f"{config['results']}/{film.HOLD}")
        self.assertEqual(config["results"], "services/runner/results")

    def test_a_render_under_way_is_cut_when_the_hold_comes(self):
        with tempfile.TemporaryDirectory() as folder:
            projector, _ = self.projector(folder)
            projector.show(FILM, best=True)
            seen = []

            def render(film, films, engine, stop):
                seen.append(stop())
                (Path(folder) / "disk-hold").write_text("")
                seen.append(stop())
                raise film_module.Cut()

            film_module = film
            with mock.patch("film.render", side_effect=render):
                projector.render_turn()
            self.assertEqual(seen, [False, True])
            self.assertIsNotNone(projector.wanted)

    def test_a_newer_best_stops_the_render_and_its_output_goes(self):
        engine = Engine(self)
        slow = engine.folder / "dsda-doom"
        slow.write_text(FAKE_ENGINE.replace("import json,", "import time; time.sleep(30)\nimport json,"))
        projector, said = self.projector(engine.results)
        projector.show(FILM, best=True)
        turn = threading.Thread(target=projector.render_turn)
        turn.start()
        for _ in range(100):
            if list(projector.films.glob("*.part")):
                break
            time.sleep(0.02)
        projector.show(dict(FILM, steps=[bytes(4)] * 71), best=True)
        turn.join(5)
        self.assertFalse(turn.is_alive())
        self.assertEqual(list(projector.films.glob("*.part")), [])
        self.assertEqual([kind for kind, _ in said], [])

    def test_only_one_render_runs_at_a_time(self):
        self.assertEqual(len([name for name in dir(film.Projector) if name == "rendering"]), 1)
        with tempfile.TemporaryDirectory() as folder:
            projector, _ = self.projector(folder)
            running, most = [0], [0]

            def render(*_, **__):
                running[0] += 1
                most[0] = max(most[0], running[0])
                time.sleep(0.05)
                running[0] -= 1
                return Path(folder), 1.0
            with mock.patch("film.render", side_effect=render), mock.patch("film.RENDER_EVERY", 0):
                projector.start()
                for number in range(5):
                    projector.show(dict(FILM, steps=[bytes(4)] * (71 + number)), best=True)
                    time.sleep(0.03)
                time.sleep(0.3)
            self.assertEqual(most[0], 1)

    def test_at_most_two_film_folders(self):
        self.assertEqual(film.KEEP, 2)
        engine = Engine(self)
        projector, _ = self.projector(engine.results)
        for number in range(4):
            stored_film(projector.films, f"old{number}", at=1000 + number)
        Path(projector.films, "cut.part").mkdir()
        projector.prepare()
        with mock.patch("film.RENDER_EVERY", 0):
            for number in range(3):
                projector.show(dict(FILM, steps=[bytes(4)] * (70 + number)), best=True)
                projector.render_turn()
                self.assertLessEqual(len([path for path in projector.films.iterdir() if path.is_dir()]), 2)
        with mock.patch.object(film.shutil, "rmtree"), self.assertRaises(RuntimeError):
            Path(projector.films, "stray").mkdir()
            projector.tidy()

    def test_a_refused_render_is_not_tried_again_and_says_only_a_code(self):
        engine = Engine(self, exit=1)
        projector, said = self.projector(engine.results)
        with mock.patch("film.RENDER_EVERY", 0):
            projector.show(FILM, best=True)
            projector.render_turn()
            projector.show(FILM, best=True)
        self.assertIsNone(projector.wanted)
        self.assertEqual(said, [("stopped", {"why": "the film is refused (exit)"})])
        self.assertIsNone(projector.present)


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
                         "at 10.0" + ".0.7", "at fe80" + "::1", "write to a@example.org", "<b>bold</b>", "see `id`"):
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
        self.presence = serve.Presence(self.results, every=0.05, story_for=0.3)
        threading.Thread(target=self.presence.run, daemon=True).start()
        page = type("Page", (serve.Page,), {"results": self.results, "timeout": 0.5, "presence": self.presence})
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
        with mock.patch.object(serve, "Server") as made, mock.patch.object(serve, "Presence"), \
                mock.patch.object(serve.Page, "presence", None):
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

    def test_the_three_screens_have_an_address_each(self):
        index = (serve.HERE / "index.html").read_bytes()
        for path in ("/", "/lab", "/cv", "/lab?x=1"):
            line = http.client.HTTPConnection(*self.server.server_address, timeout=5)
            self.addCleanup(line.close)
            line.request("GET", path, headers={"Host": "127.0.0.1"})
            answer = line.getresponse()
            self.assertEqual(answer.status, 200, path)
            self.assertEqual(answer.read(), index, path)
            self.assertEqual(answer.getheader("X-Content-Type-Options"), "nosniff", path)
            self.assertEqual(answer.getheader("Cache-Control"), "no-store", path)
            self.assertIn("default-src 'self'", answer.getheader("Content-Security-Policy"), path)

    def test_only_the_named_addresses_answer_with_the_page(self):
        cases = {
            "a prefix of a named path": ("/labs", "/lab/x", "/cv.html"),
            "another case or a trailing slash": ("/LAB", "/Cv", "/lab/", "/cv/"),
            "a file next to the page": ("/serve.py", "/index.html", "/lab/../serve.py", "/%2e%2e/serve.py"),
        }
        for kind, paths in cases.items():
            for path in paths:
                with self.subTest(kind=kind, path=path):
                    status, text = self.get(path)
                    self.assertEqual(status, 404)
                    self.assertNotIn(b"Agent", text)  # neither the page nor the source of a file next to it
                    self.assertNotIn(b"import ", text)

    def test_the_new_addresses_are_not_answered_under_an_unknown_host(self):
        for path in ("/", "/lab", "/cv"):
            with self.subTest(path=path):
                self.assertEqual(self.get(path, "example.org")[0], 403)

    def test_the_page_alone_does_not_wake_the_lab(self):
        # Not the proof of the item (the browser run is): only that the server's page branch never touches presence.
        for path in ("/lab", "/cv"):
            self.get(path)
        time.sleep(self.presence.story_for + 0.3)
        self.assertFalse((self.results / "watched").exists())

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

    def test_watched_is_touched_while_a_picture_is_sent_and_not_after(self):
        watched = self.results / "watched"
        line = http.client.HTTPConnection(*self.server.server_address, timeout=5)
        line.request("GET", "/picture", headers={"Host": "127.0.0.1"})
        answer = line.getresponse()  # kept: the stream stays open while the answer is held
        time.sleep(0.5)  # longer than the story counts: only the open picture keeps it fresh
        first = watched.stat().st_mtime_ns
        time.sleep(0.2)
        self.assertGreater(watched.stat().st_mtime_ns, first)
        answer.close()
        line.close()
        time.sleep(0.5)
        left = watched.stat().st_mtime_ns
        time.sleep(0.3)
        self.assertEqual(watched.stat().st_mtime_ns, left)

    def test_watched_holds_no_address(self):
        self.get("/story")
        text = (self.results / "watched").read_text()
        self.assertEqual(text, "watched")
        self.assertFalse(any(sign.isdigit() or sign == ":" for sign in text))

    def test_a_failing_request_prints_no_address(self):
        written = io.StringIO()
        with mock.patch.object(serve.Page, "answer", side_effect=RuntimeError("broken")), \
                contextlib.redirect_stderr(written):
            line = http.client.HTTPConnection(*self.server.server_address, timeout=5)
            self.addCleanup(line.close)
            line.request("GET", "/", headers={"Host": "127.0.0.1"})
            with contextlib.suppress(http.client.HTTPException, OSError):
                line.getresponse()
            port = str(line.sock.getsockname()[1]) if line.sock else None
            time.sleep(0.2)
        self.assertIn("RuntimeError", written.getvalue())
        self.assertNotIn("127.0.0.1", written.getvalue())
        if port:
            self.assertNotIn(port, written.getvalue())


README = HERE.parents[1] / "README.md"


class Parts(HTMLParser):
    """The served page cut into its screens: for each part (the three screens and what lies outside them) the `href`s, the
    text and the attribute values, the tags, with what is inside <style> and <script> left out."""

    def __init__(self, page):
        super().__init__(convert_charrefs=True)
        self.parts = {name: {"hrefs": [], "text": [], "tags": []} for name in ("live", "lab", "cv", "outside", "nav")}
        self.screen, self.depth, self.skip, self.nav = None, 0, 0, False
        self.feed(page)

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        if tag in ("style", "script"):
            self.skip += 1
            return
        if tag == "section" and "data-screen" in attributes and self.screen is None:
            self.screen, self.depth = attributes["data-screen"], 0
        if tag == "section":
            self.depth += 1
        if tag == "nav":
            self.nav = True
        part = self.parts["nav" if self.nav else self.screen or "outside"]
        part["tags"].append(tag)
        if "href" in attributes:
            part["hrefs"].append(attributes["href"])
        part["text"] += [value or "" for name, value in attributes.items() if name != "href"] + [attributes.get("href") or ""]

    def handle_endtag(self, tag):
        if tag in ("style", "script"):
            self.skip -= 1
        if tag == "nav":
            self.nav = False
        if tag == "section":
            self.depth -= 1
            if not self.depth:
                self.screen = None

    def handle_data(self, data):
        if not self.skip:
            self.parts["nav" if self.nav else self.screen or "outside"]["text"].append(data)


class Screens(unittest.TestCase):
    """The page's three screens, read from the file as it is served."""

    @classmethod
    def setUpClass(cls):
        cls.page = (HERE.parent / "web" / "live" / "index.html").read_text()
        cls.parts = Parts(cls.page).parts
        blocks = [block.split("</script>")[0] for block in cls.page.split("<script>")[1:]]
        cls.script = next(block for block in blocks if "function startLive()" in block)
        cls.lab_script = next(block for block in blocks if "function startLab()" in block)
        cls.blocks = blocks

    def test_every_screen_has_a_link_to_all_three(self):
        self.assertEqual(self.parts["nav"]["hrefs"], ["/", "/lab", "/cv"])
        self.assertEqual(len(re.findall(r"<nav\b", self.page)), 1)  # one nav, above every screen, outside the three
        self.assertEqual(re.findall(r'<section data-screen="(\w+)"', self.page), ["live", "lab", "cv"])

    def test_the_cv_starts_as_the_placeholder_and_each_screen_has_one_heading(self):
        self.assertIn("The CV is being prepared.", " ".join(self.parts["cv"]["text"]))
        self.assertNotIn("being built", " ".join(self.parts["cv"]["text"]))
        self.assertEqual(self.parts["cv"]["tags"].count("h2"), 1)
        self.assertEqual(self.parts["lab"]["tags"].count("h2"), 1)
        self.assertNotIn("being built", " ".join(self.parts["lab"]["text"]))  # the list is there (AP-28)

    # The Lab list (AP-28): found by data-screen="lab" and #board, never by position, nav or a heading's text.
    def lab_section(self):
        start = self.page.index('<section data-screen="lab">')
        return self.page[start:self.page.index("</section>", start)]

    def test_the_lab_list_is_one_element_inside_the_lab_screen(self):
        self.assertEqual(self.page.count('id="board"'), 1)
        self.assertIn('<div id="board">', self.lab_section())
        self.assertEqual(len(re.findall(r'<section data-screen="lab"', self.page)), 1)

    def test_the_lists_css_is_scoped_under_board_and_leaves_the_rest_alone(self):
        style = self.page.split("<style>")[1].split("</style>")[0]
        rules = re.findall(r"^\s*([^{}@\n][^{}\n]*)\{", style, re.M)
        mine = [rule for rule in rules if "#board" in rule or ".b-" in rule]
        self.assertGreater(len(mine), 8)
        for rule in mine:
            for selector in rule.split(","):
                self.assertTrue(selector.strip().startswith("#board"), selector)
        for rule in rules:  # no other rule names the list's classes
            self.assertTrue(("#board" in rule) == (".b-" in rule or "#board" in rule), rule)

    def test_the_lab_has_one_entry_called_from_show_and_a_script_block_of_its_own(self):
        self.assertEqual(self.page.count("function startLab()"), 1)
        self.assertEqual(len(re.findall(r"\bstartLab\(\)", self.script)), 1)
        self.assertIn('if (name === "lab") startLab();', self.script)
        self.assertNotIn("startLab", self.script.replace('if (name === "lab") startLab();', ""))
        self.assertIsNone(re.search(r"\bstartLive\b|\blisten\b|\bdraw\b", self.lab_script))
        self.assertEqual(len(self.blocks), 4)  # the live part, the Lab's list, the development state (AP-25) and the CV

    def test_the_lab_script_never_reloads_never_sorts_and_polls_at_most_every_30_seconds(self):
        for banned in ("location.reload", ".sort(", "location.href", "location.assign"):
            self.assertNotIn(banned, self.lab_script)  # the page's own reload for a new commit is outside this block
        poll = int(re.search(r"const LAB_POLL = (\d+);", self.lab_script).group(1))
        self.assertLessEqual(poll, 30000)
        self.assertRegex(self.lab_script, r"setTimeout\(\(\) => \{[^}]*loop\(\); \}, LAB_POLL\)")  # it arms itself again
        self.assertLessEqual(board_page.CACHE * 1000 + poll, 55000)  # within a minute, with the server's own cache

    def test_no_html_sink_anywhere_in_the_page(self):
        for sink in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "createContextualFragment", "DOMParser"):
            self.assertNotIn(sink, self.page)

    def test_the_closed_tickets_switch_is_off_in_the_markup_and_the_repository_link_is_the_projects(self):
        self.assertRegex(self.lab_section(), r'<input type="checkbox" id="board-done">')
        profile = re.search(r"\((https://github\.com/[^)\s/]+)\)", README.read_text()).group(1)
        self.assertEqual(re.search(r'const LAB_REPO = "([^"]+)"', self.lab_script).group(1), profile + "/agent-percent")

    def test_the_cv_carries_only_the_two_public_links_of_the_readme_and_the_link_to_the_lab(self):
        readme = re.findall(r"\]\((https://(?:github\.com|www\.linkedin\.com)/[^)\s]+)\)", README.read_text())
        self.assertEqual(len(readme), 2)
        self.assertEqual(sorted(self.parts["cv"]["hrefs"]), sorted(readme + ["/lab"]))

    # The CV screen (AP-33): found by data-screen="cv" and #cv, its script by startCv, never by position.
    def cv_script(self):
        return next(block for block in self.blocks if "function startCv()" in block)

    def cv_section(self):
        start = self.page.index('<section data-screen="cv"')
        return self.page[start:self.page.index("</section>", start)]

    def test_the_cv_has_one_entry_called_from_show_once_and_a_script_block_of_its_own(self):
        self.assertEqual(self.page.count("function startCv()"), 1)
        self.assertIn('if (name === "cv") startCv();', self.script)
        self.assertNotIn("startCv", self.script.replace('if (name === "cv") startCv();', ""))
        self.assertIsNone(re.search(r"\bstartLive\b|\bstartLab\b|\blisten\b|\bdraw\b", self.cv_script()))
        self.assertEqual(self.cv_script().count('fetch("/cv/text")'), 1)
        self.assertEqual(self.cv_script().count("fetch("), 1)  # one read, no polling
        self.assertNotIn("setTimeout", self.cv_script())
        self.assertNotIn("setInterval", self.cv_script())

    def test_the_cvs_css_is_scoped_under_cv(self):
        style = self.page.split("<style>")[1].split("</style>")[0]
        rules = re.findall(r"^\s*([^{}@\n][^{}\n]*)\{", style, re.M)
        mine = [rule for rule in rules if "#cv" in rule or ".cv-" in rule]
        self.assertGreater(len(mine), 6)
        for rule in mine:
            for selector in rule.split(","):
                self.assertTrue(selector.strip().startswith("#cv"), selector)

    def test_the_cv_sets_no_cookie_and_loads_nothing_from_another_site(self):
        self.assertNotIn("document.cookie", self.page)
        self.assertNotIn("Set-Cookie", self.cv_script())
        for part in (self.cv_script(), self.cv_section()):
            for banned in ("http", "url(", "@import", "new Image", "XMLHttpRequest", "WebSocket", "sendBeacon", "localStorage"):
                self.assertNotIn(banned, part.replace('href="https://github.com/trivox-and-ai"', "")
                                 .replace('href="https://www.linkedin.com/in/alex-tikh/"', ""), banned)
        style = self.page.split("<style>")[1].split("</style>")[0]
        for rule in re.findall(r"^\s*(#cv[^{]*\{[^}]*\})", style, re.M):
            self.assertNotIn("url(", rule)
            self.assertNotIn("@import", rule)

    def test_the_only_picture_the_cv_makes_is_the_email_with_a_fixed_alt_text_and_the_markup_has_none(self):
        script = self.cv_script()
        self.assertEqual(re.findall(r'cvMake\("(\w+)"', script).count("img"), 1)
        self.assertEqual(re.findall(r"\.src\s*=\s*([^;]+);", script), ['"/cv/email.png"'])
        self.assertEqual(re.findall(r"\.alt\s*=\s*([^;]+);", script), ['"email address, shown as an image"'])
        self.assertNotRegex(self.cv_section(), r"<img\b")
        self.assertNotIn("mailto:", script)
        self.assertNotIn("phone", script.lower())

    def test_the_page_says_nowhere_that_the_picture_protects_the_address(self):
        for word in ("protect", "scraper", "safe", "hidden from", "spam", "bot"):
            self.assertNotRegex(self.page, r"(?i)\b" + word + r"\b", word)

    def test_nothing_personal_on_the_cv_or_outside_the_screens(self):
        for name in ("cv", "outside", "nav"):
            text = " ".join(self.parts[name]["text"])
            with self.subTest(screen=name):
                self.assertNotIn("@", text)
                self.assertNotIn("tel:", text.lower())
                self.assertNotIn("mailto:", text.lower())
                self.assertIsNone(re.search(r"\d{7,}", text.replace(" ", "")))
                self.assertNotIn("img", self.parts[name]["tags"])

    def test_the_links_outside_the_screens_are_the_nav_and_the_known_licence(self):
        self.assertEqual(self.parts["outside"]["hrefs"], ["https://github.com/freedoom/freedoom/blob/master/COPYING.adoc"])
        self.assertEqual(self.parts["live"]["hrefs"], [])
        self.assertEqual(self.parts["lab"]["hrefs"], [])  # the list's links are made by the script, from checked fields

    def test_the_live_part_starts_only_in_start_live_and_only_once(self):
        start = self.script.index("function startLive()")
        end = self.script.index("\n}\n", start) + 3
        body, rest = self.script[start:end], self.script[:start] + self.script[end:]
        self.assertIn("listen()", body)
        self.assertIn("if (started) return;", body)
        self.assertIn('.src = "/picture"', body)
        self.assertIsNone(re.search(r"(?<!function )\blisten\(\)", rest))  # not at load, not on a click
        self.assertIsNone(re.search(r"\.src\s*=", rest))
        self.assertIsNone(re.search(r"\bdraw\(\)", rest.replace("function draw()", "")))
        self.assertEqual(len(re.findall(r"\bstartLive\(\)", rest)), 1)  # shown once for the live screen, from show()
        self.assertNotRegex(self.page, r'<img[^>]*\bsrc=')  # the markup does not ask for the picture


class Statement(HTMLParser):
    """What the header says on the live screen (AP-21): the lead (`<p data-only="live">` in the header) and the statement
    (`id="statement"`), with the statement's items, tags and attributes. Found by id and data-only, never by position."""

    def __init__(self, page):
        super().__init__(convert_charrefs=True)
        self.lead, self.items, self.tags, self.attributes, self.text = [], [], [], [], []
        self.header, self.depth, self.in_lead, self.item = False, 0, False, None
        self.statement = None  # (tag, attributes) of the element with id="statement"
        self.order = []  # in the header: "nav", "lead" and "statement", in the order they open
        self.feed(page)

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        if tag == "header":
            self.header = True
        if self.header and tag == "nav":
            self.order.append("nav")
        if self.header and tag == "p" and attributes.get("data-only") == "live" and not self.depth:
            self.in_lead = True
            self.order.append("lead")
        if attributes.get("id") == "statement":
            self.statement = (tag, attributes, self.header)
            self.order.append("statement")
            self.depth = 0
        if self.statement and (self.depth or attributes.get("id") == "statement"):
            if tag not in ("br", "img", "input", "hr"):
                self.depth += 1
            self.tags.append(tag)
            self.attributes.append(attributes)
            if tag == "li":
                self.item = []

    def handle_endtag(self, tag):
        if tag == "header":
            self.header = False
        if tag == "p":
            self.in_lead = False
        if self.depth:
            if tag == "li" and self.item is not None:
                self.items.append(" ".join(" ".join(self.item).split()))
                self.item = None
            self.depth -= 1

    def handle_data(self, data):
        if self.in_lead:
            self.lead.append(data)
        if self.depth:
            self.text.append(data)
            if self.item is not None:
                self.item.append(data)


def whole_words(words, text):
    """The words of `words` found in `text` as whole words, case ignored."""
    return [word for word in words if re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", text, re.I)]


class FirstScreen(unittest.TestCase):
    """AP-21: the statement on the live screen and the header it sits in, read from the file as it is served. The words
    are fixed by condition 4 of runs/AP-21/06-plan-decision.md."""

    @classmethod
    def setUpClass(cls):
        cls.page = (HERE.parent / "web" / "live" / "index.html").read_text()
        cls.found = Statement(cls.page)
        cls.said = " ".join(" ".join(cls.found.text).split())
        cls.lead = " ".join(" ".join(cls.found.lead).split())

    def test_the_statement_is_one_div_for_the_live_screen_in_the_header_after_the_nav_and_the_lead(self):
        self.assertEqual(self.page.count('id="statement"'), 1)
        tag, attributes, in_header = self.found.statement
        self.assertEqual((tag, attributes.get("data-only"), in_header), ("div", "live", True))
        self.assertEqual(self.found.order, ["nav", "lead", "statement"])

    def test_the_statement_has_three_items(self):
        self.assertEqual(self.found.tags.count("li"), 3)
        self.assertEqual(len(self.found.items), 3)

    def test_the_first_item_is_the_extended_cv(self):
        self.assertIn("extended CV", self.found.items[0])
        self.assertIn("AI agents", self.found.items[0])

    def test_the_second_item_is_media_and_its_replays(self):
        self.assertIn("Media", self.found.items[1])
        self.assertIn("replays", self.found.items[1])

    def test_the_third_item_is_new_formats_for_speedrun_communities(self):
        self.assertIn("new formats", self.found.items[2])
        self.assertIn("speedrun communities", self.found.items[2])

    def test_the_statement_has_no_link_and_no_picture(self):
        self.assertNotIn("img", self.found.tags)
        self.assertEqual([found for found in self.found.attributes if "href" in found or "src" in found], [])

    def test_the_statement_uses_no_project_jargon(self):
        jargon = ("agentic", "kitchen", "foreman", "decider", "backlog", "ticket", "token", "LLM", "Doom")
        self.assertEqual(whole_words(jargon, self.said), [])

    def test_neither_the_statement_nor_the_lead_claims_what_is_not_always_true(self):
        claims = ("live", "on air", "right now", "you are watching", "no human")
        self.assertTrue(self.lead and self.said)
        self.assertEqual(whole_words(claims, self.said + " " + self.lead), [])

    def test_each_item_has_at_most_25_words(self):
        for item in self.found.items:
            self.assertLessEqual(len(item.split()), 25, item)

    # Nothing private and nothing new that the page loads (item 4, condition 8 of the decision).
    def test_the_page_keeps_no_cookie_and_no_storage(self):
        self.assertEqual(whole_words(("document.cookie", "localStorage", "sessionStorage", "indexedDB"), self.page), [])

    def test_the_page_loads_no_script_or_style_from_a_file(self):
        self.assertIsNone(re.search(r"<script\b[^>]*\bsrc\b", self.page, re.I))
        self.assertIsNone(re.search(r"<link\b", self.page, re.I))

    def test_the_only_picture_on_the_page_is_the_game(self):
        self.assertEqual(re.findall(r"<img\b[^>]*>", self.page, re.I), ['<img id="picture" alt="The game, live">'])

    def test_no_image_file_under_services(self):
        images = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico", ".bmp", ".avif")
        found = []
        for folder, names, files in os.walk(HERE.parent):
            names[:] = [name for name in names if not name.startswith("results") and name != "__pycache__"]
            found += [os.path.join(folder, name) for name in files if name.lower().endswith(images)]
        self.assertEqual(found, [])  # the results folders are ignored by git and hold the game's own picture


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
        turns, renders, done = [], [], threading.Event()

        def turn():
            turns.append(1)
            if len(turns) == 1:
                raise RuntimeError("the disk")
            done.set()
            threading.Event().wait()

        def render_turn():
            renders.append(1)
            if len(renders) == 1:
                raise RuntimeError("the engine")
            threading.Event().wait()

        def tell(*_, **__):
            raise OSError("the disk is full")
        with tempfile.TemporaryDirectory() as folder, mock.patch("film.time.sleep"):
            projector = film.Projector(folder, tell, ENGINE)
            with mock.patch.object(projector, "turn", side_effect=turn), \
                    mock.patch.object(projector, "render_turn", side_effect=render_turn):
                projector.start()
                self.assertTrue(done.wait(2), turns)
                for _ in range(100):
                    if len(renders) > 1:
                        break
                    threading.Event().wait(0.01)
                self.assertEqual(len(renders), 2)

    def test_only_a_better_attempt_is_given_for_a_film(self):
        with tempfile.TemporaryDirectory() as folder:
            laboratory = self.laboratory(folder)
            self.attempt(laboratory, {"id": 1})
            self.assertTrue(laboratory.projector.show.call_args.kwargs["best"])
            self.attempt(laboratory, {"id": 2, "against": [2, -100]})
            self.assertFalse(laboratory.projector.show.call_args.kwargs["best"])

    EVERY = frozenset({3, 17, 32, 34, 40})  # the groups of the stand-in level

    def judge(self, folder, used, every):
        """A lab whose level has a way of `used` units with the groups of USED opened and one of `every` units with
        every group opened (None: no way). `self.built` lists the walkers that were made."""
        laboratory, self.built = self.laboratory(folder), []

        def walker(keys, opened):
            self.built.append((keys, opened))
            length = {frozenset(lab.USED): used, self.EVERY: every}[opened]
            return mock.Mock(way=lambda place, goal: (length, []))
        laboratory.level = mock.Mock(walker=walker, lines=[(0, 0, 0, 0, tag, 0, 0) for tag in (0, *self.EVERY)])
        laboratory.ways = {}
        return laboratory

    PLACES = [(1504, -960, 0), (672, -2960, 0), (654, -2928, 0)]  # the blue key, the red key, the end

    def left(self, used, every):
        with tempfile.TemporaryDirectory() as folder:
            reached, left = self.judge(folder, used, every).judge(mock.Mock(time=None), self.PLACES)
        self.assertEqual([name for name, _ in reached], ["blue key", "red key"])
        return left

    def test_without_a_way_the_judge_measures_with_every_group_opened(self):
        self.assertEqual(self.left(None, 3341), 53341)

    def test_a_way_through_closed_doors_ranks_below_a_real_one(self):
        self.assertGreater(self.left(None, 3341), self.left(6024, 100))

    def test_no_way_at_all_is_99999(self):
        self.assertEqual(self.left(None, None), 99999)

    def test_the_longest_real_way_still_ranks_above_a_way_through_closed_doors(self):
        self.assertLess(self.left(60000, 100), self.left(None, 3341))

    def test_the_longest_way_through_closed_doors_still_ranks_above_no_way(self):
        self.assertLess(self.left(None, 60000), 99999)

    def test_a_real_way_costs_one_walker(self):
        self.left(6024, 100)
        self.assertEqual([opened for _, opened in self.built], [frozenset(lab.USED)])

    def test_the_second_measure_uses_a_walker_with_every_group(self):
        self.left(None, 3341)
        self.assertEqual([opened for _, opened in self.built], [frozenset(lab.USED), self.EVERY])

    def test_the_attempt_with_the_shorter_way_is_better(self):
        def fly(used, **order):
            died = Attempt([bytes(4)] * 70, None, "died at order 1 (go), (0, 0, 0)", [(70, 0, (0, 0, 0))])
            with tempfile.TemporaryDirectory() as folder, mock.patch("lab.fly", return_value=died), \
                    mock.patch("lab.play", return_value=(self.PLACES, None)):
                return self.judge(folder, used, 100).try_route(
                    {"id": 1, "route": "level 2\nstart 608 48 270\ngo 608 -300\n", **order})
        far, near = fly(6024), fly(3341)
        self.assertEqual((far["score"], near["score"]), ([2, -6024], [2, -3341]))
        self.assertEqual((fly(3341, against=far["score"])["better"], fly(6024, against=near["score"])["better"]),
                         (True, False))

    def test_the_readme_states_the_measure(self):
        text = (HERE / "README.md").read_text(encoding="utf-8")
        for name in ("USED", "CLOSED", "NO_WAY"):
            self.assertEqual(re.findall(rf"`{name} = ([^`]*)`", text), [str(getattr(lab, name))], name)

    def test_the_lab_has_no_screen(self):
        for path, words in ((HERE / "lab" / "lab.py", ("Xvfb", "DISPLAY", "start_screen", "xwininfo")),
                            (HERE / "lab" / "film.py", ('["Xvfb"', "x11grab", "xwininfo", "start_screen", "Gate", "windows(")),
                            (HERE / "lab" / "Dockerfile", ("xvfb", "x11-utils"))):
            text = path.read_text()
            for word in words:
                self.assertFalse(word in text, f"{path.name}: {word}")


class Ways(unittest.TestCase):
    """`ways.py` measures in a container of its own that is shut off, and says only fixed words when it cannot."""

    def line(self, part="check"):
        line = ways.command(part, "/lab-folder", "an-image", ways.LIMITS[part])
        return line[:line.index("an-image")], line[line.index("an-image"):]

    def after(self, option):
        options, _ = self.line()
        return [value for name, value in zip(options, options[1:]) if name == option]

    def test_the_container_has_no_network(self):
        self.assertEqual(self.after("--network"), ["none"])

    def test_the_lab_is_the_only_mount_and_read_only(self):
        self.assertEqual(self.after("--volume"), ["/lab-folder:/lab:ro"])

    def test_the_container_has_a_name_of_its_own(self):
        self.assertRegex(" ".join(self.after("--name")), r"^agent-percent-ways-\d+$")

    def test_the_container_removes_itself(self):
        self.assertIn("--rm", self.line()[0])

    def test_the_time_is_limited(self):
        self.assertEqual([self.line(part)[1][1:3] for part in ("groups", "check")], [["timeout", "3600"], ["timeout", "1200"]])

    def test_a_limit_or_a_crash_is_no_result(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual([ways.outcome(code) for code in (0, 1, 3, 124, 125, 137)], [0, 1, 2, 2, 2, 2])

    def test_a_missing_image_is_told_without_the_words_of_docker(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as told:
            docker = Path(folder, "docker")
            docker.write_text("#!/bin/sh\necho 'no such image in /a/private/folder' >&2\nexit 1\n")
            docker.chmod(0o755)
            with mock.patch.dict(os.environ, {"PATH": f"{folder}:{os.environ['PATH']}"}):
                code = ways.run(mock.Mock(part="check", image="none", lab=HERE / "lab"))
        self.assertEqual((code, told.getvalue()),
                         (2, "not run: the lab image is not there, or Docker does not answer\n"))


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
        with mock.patch("agent.think", side_effect=thoughts), mock.patch.object(found, "lab", side_effect=flights) as self.flown, \
                mock.patch.object(agent, "time", mock.Mock(time=time.time)):
            try:
                found.run(limit)
            except agent.Stop as stop:
                return found, stop

    def flights_after_a_stored_best(self):
        """The `try` orders of a start with a best.json whose score is of an older judge, and one idea."""
        results = self.history()
        (results / "best.json").write_text(json.dumps(dict(self.RESULT, score=[2, -99999], left=99999)))
        first = dict(self.RESULT, score=[2, -6024], left=6024)
        self.run_agent(results, [(self.WONDER, 1), (self.IDEA, 1)], [first, dict(self.RESULT, better=False)], 1)
        orders = [call.kwargs for call in self.flown.call_args_list]
        self.assertEqual([order["do"] for order in orders], ["try", "try"])
        return orders

    def test_the_first_flight_of_a_start_is_compared_with_nothing(self):
        self.assertNotIn("against", self.flights_after_a_stored_best()[0])

    def test_the_second_flight_is_compared_with_the_new_measure_of_the_best(self):
        self.assertEqual(self.flights_after_a_stored_best()[1].get("against"), [2, -6024])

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
                                  [dict(self.RESULT), dict(self.RESULT, better=False, end="the level was not left"), gone], 2)
        kept, _ = agent.lines(results / "ideas.jsonl")
        self.assertEqual([(idea["number"], idea.get("lesson"), idea["end"]) for idea in kept[3:]],
                         [(4, "The lift was too slow.", "done"), (5, None, "abandoned")])


PAGE = r"""
const vm = require("vm"), fs = require("fs");
const html = fs.readFileSync(process.argv[1], "utf8");
const code = html.split("<script>").map(b => b.split("</script>")[0]).find(b => b.includes("function startLive()"));
const make = () => { const e = { textContent: "", hidden: false, style: {}, className: "", children: [], clientWidth: 0,
  clientHeight: 0, classList: { toggle() {} }, replaceChildren(...c) { e.children = c; }, append(...c) { e.children.push(...c); },
  getContext: () => new Proxy({}, { get: () => () => {} }) }; return e; };
const elements = {}, mind = make(); mind.children = [make(), make(), make()]; elements.mind = mind;
const context = { document: { getElementById: id => elements[id] ||= make(), createElement: make, documentElement: {},
    querySelectorAll: () => [], addEventListener() {} }, addEventListener() {}, history: {},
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


FAKE_DOCKER = r'''#!/usr/bin/env python3
"""Stands in for docker: notes each call, and plays a lab that starts, writes its level and begins a render."""
import os, sys
from pathlib import Path
state = Path(os.environ["FAKE_STATE"])
with open(state / "calls", "a") as calls:
    calls.write(sys.argv[1] + "\n")
what = sys.argv[1]
if what == "info":
    print("rootless")
elif what == "run":
    results = Path(next(part.split(":")[0] for part in sys.argv if part.endswith(":/results")))
    (state / "lab").write_text("running")
    (results / "level.json").write_text("{}")
    (results / "films" / "begun.part").mkdir(parents=True, exist_ok=True)  # a render under way, as the lab would
elif what == "image":  # `docker image inspect`: the image exists only when the test says so
    sys.exit(0 if os.environ.get("FAKE_IMAGE") == "yes" else 1)
elif what == "inspect":
    print("true" if (state / "lab").exists() else "false")
elif what == "rm":
    (state / "lab").unlink(missing_ok=True)
'''

# The agent with --ideas 0 flies the best; this one notes that it ran and does what FAKE_AGENT says.
FAKE_AGENT = r'''import json, os, sys, time
from pathlib import Path
state, results = Path(os.environ["FAKE_STATE"]), Path(__file__).resolve().parents[1] / "results"
with open(state / "calls", "a") as calls:  # whether the page was served before the agent began
    calls.write("agent-after-page\n" if (results / "page.pid").exists() else "agent-before-page\n")
how = os.environ.get("FAKE_AGENT", "")
time.sleep(0.5)
if how == "film":
    (results / "films" / "done").mkdir(parents=True, exist_ok=True)
    (results / "films" / "done" / "complete").write_text("")
if how == "stopped":
    with open(results / "story.jsonl", "a") as story:
        story.write(json.dumps({"kind": "stopped", "why": "the film is refused (pin)"}) + "\n")
time.sleep(float(os.environ.get("FAKE_AGENT_STAYS", "0")))
'''

FAKE_PAGE = r'''import os, time
from pathlib import Path
with open(Path(os.environ["FAKE_STATE"]) / "calls", "a") as calls:
    calls.write("page\n")
time.sleep(60)
'''


TEST_SHOW = {"AGENT_PERCENT_PORT": "8099", "LAB_NAME": "agent-percent-lab-test"}  # never the public page or lab


class Start(unittest.TestCase):
    """`show start` serves the page only once a film is stored, within its deadline, and leaves nothing on failure."""

    def show(self, deadline=4, stored=False, hold=False, **settings):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        runner, state, binaries = root / "services" / "runner", root / "state", root / "bin"
        monitor = root / "infra" / "monitor"
        for path in (runner / "lab", runner / "agent", root / "services" / "web" / "live", state, binaries, monitor):
            path.mkdir(parents=True)
        text = (HERE / "show").read_text()
        self.assertIn("FIRST_FILM=840\n", text)
        (runner / "show").write_text(text.replace("FIRST_FILM=840\n", f"FIRST_FILM={deadline}\n"))
        shutil.copy(HERE / "guard", runner / "guard")  # show runs it first; a temporary folder may hold a test show only
        (runner / "agent" / "agent.py").write_text(FAKE_AGENT)
        (root / "services" / "web" / "live" / "serve.py").write_text(FAKE_PAGE)
        # The monitor's answer: 1 while it holds builds, as `monitor.py allows-build` does.
        (monitor / "monitor.py").write_text(f"import sys\nsys.exit({1 if hold else 0})\n")
        (binaries / "docker").write_text(FAKE_DOCKER)
        (binaries / "docker").chmod(0o755)
        results = runner / "results"
        if stored:
            (results / "films" / "kept").mkdir(parents=True)
            (results / "films" / "kept" / "complete").write_text("")
            (results / "films" / "killed.part").mkdir()  # left by a render that was killed
        environment = {key: value for key, value in os.environ.items() if not key.startswith(("LAB_", "FAKE_"))}
        environment |= {"PATH": f"{binaries}:{os.environ['PATH']}", "FAKE_STATE": str(state), **TEST_SHOW} | settings
        began = time.monotonic()
        done = subprocess.run(["sh", str(runner / "show"), "start"], env=environment, capture_output=True, text=True,
                              timeout=60)
        self.took = time.monotonic() - began
        self.addCleanup(subprocess.run, ["sh", str(runner / "show"), "stop"], env=environment, capture_output=True)
        calls = (state / "calls").read_text().split()
        return done, calls, results, state

    def left_behind(self, results, state):
        self.assertFalse((state / "lab").exists(), "the lab is still there")
        self.assertFalse((results / "page.pid").exists(), "the page is still there")
        self.assertEqual(list((results / "films").glob("*.part")), [], "an unfinished render is still there")

    def test_the_deadline_is_below_the_timeout_of_the_unit_that_runs_start(self):
        text = (HERE / "show").read_text()
        deadline = int(re.search(r"^FIRST_FILM=(\d+)$", text, re.M)[1])
        timeout = int(re.search(r"TimeoutStartSec=(\d+)", text)[1])
        self.assertEqual(deadline, 840)
        self.assertLessEqual(deadline + 30, timeout)  # and room for `stop` after it

    def test_a_missed_deadline_leaves_no_page_no_lab_and_no_unfinished_render(self):
        done, calls, results, state = self.show(deadline=3)
        self.assertEqual(done.returncode, 1)
        self.assertIn("the first film is not made (deadline)", done.stderr)
        self.assertIn("agent-before-page", calls)
        self.assertNotIn("The show is on", done.stdout)
        self.left_behind(results, state)

    def test_without_a_film_the_page_starts_once_the_first_one_is_complete(self):
        done, calls, results, _ = self.show(deadline=30, FAKE_AGENT="film")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("agent-before-page", calls)
        self.assertTrue((results / "page.pid").exists())
        self.assertIn("The show is on", done.stdout)
        self.assertTrue((results / "films" / "done" / "complete").exists())

    def test_with_a_stored_film_the_page_starts_before_the_best_is_flown(self):
        done, calls, results, _ = self.show(deadline=30, stored=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("agent-after-page", calls)
        self.assertTrue((results / "films" / "kept" / "complete").exists(), "a complete film is kept across a start")
        self.assertFalse((results / "films" / "killed.part").exists(), "an unfinished render goes at start")

    def test_a_build_is_made_when_the_monitor_allows_it(self):
        done, calls, results, _ = self.show(deadline=30, stored=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("build", calls)

    def test_under_hold_the_show_starts_from_the_image_it_has_and_builds_none(self):
        done, calls, results, _ = self.show(deadline=30, stored=True, hold=True, FAKE_IMAGE="yes")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn("build", calls)
        self.assertIn("run", calls)
        self.assertIn("starts from the image it has", done.stderr)

    def test_under_hold_without_an_image_the_show_refuses_in_plain_words_and_leaves_nothing(self):
        done, calls, results, state = self.show(deadline=30, stored=True, hold=True)
        self.assertEqual(done.returncode, 2)
        self.assertNotIn("build", calls)
        self.assertNotIn("run", calls)
        self.assertIn("the disk is nearly full", done.stderr)
        self.assertIn("no image to start from", done.stderr)
        self.assertFalse((state / "lab").exists())

    def test_a_refused_film_ends_the_wait_at_once_with_a_short_code(self):
        done, calls, results, state = self.show(deadline=40, FAKE_AGENT="stopped", FAKE_AGENT_STAYS="20")
        self.assertEqual(done.returncode, 1)
        self.assertLess(self.took, 15)
        self.assertEqual(done.stderr.strip().splitlines()[-1], "the first film is not made (stopped)")
        self.left_behind(results, state)

    def test_stop_keeps_complete_films_and_deletes_unfinished_ones(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "runner").mkdir()
            shutil.copy(HERE / "show", root / "runner" / "show")
            shutil.copy(HERE / "guard", root / "runner" / "guard")
            films = root / "runner" / "results" / "films"
            for name in ("whole", "cut.part", "cut"):
                (films / name).mkdir(parents=True)
            (films / "whole" / "complete").write_text("")
            (films / "started").write_text("1")
            binaries = root / "bin"
            binaries.mkdir()
            (binaries / "docker").write_text("#!/bin/sh\nexit 0\n")
            (binaries / "docker").chmod(0o755)
            done = subprocess.run(["sh", str(root / "runner" / "show"), "stop"], capture_output=True, text=True,
                                  env=os.environ | {"PATH": f"{binaries}:{os.environ['PATH']}", **TEST_SHOW}, timeout=30)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(sorted(path.name for path in films.iterdir()), ["started", "whole"])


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


class BoardFixture(unittest.TestCase):
    """A board of eight tickets in a folder of its own, set as the root of the page server's board answer."""

    TITLE = "<img src=x onerror=alert(1)>"

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "tools").mkdir()
        shutil.copy(HERE.parents[1] / "tools" / "board.py", self.root / "tools" / "board.py")
        for name in ("backlog", "todo", "in-progress", "in-review", "done", "cancelled", "epics"):
            (self.root / "board" / name).mkdir(parents=True)
        (self.root / "admin" / "requests").mkdir(parents=True)
        (self.root / "board" / "README.md").write_text("**Next free key: AP-99.**\n")
        (self.root / "board" / "epics" / "01-x.md").write_text(
            "---\nkey: EPIC-01\ntitle: X\ntype: Epic\nstatus: active\nside: product\n---\n\nAbout X.\n")
        # Names, keys and priorities all differ from the order the next one is taken in.
        self.put("todo", 1, 12, "P4", title=self.TITLE)
        self.put("todo", 2, 3, "P1", blocked_by="AP-30, request/secret-name")
        self.put("backlog", 1, 30, "P1")
        self.put("backlog", 2, 2, "P3", epic="EPIC-01")
        self.put("in-progress", 1, 8, "P4")
        self.put("in-review", 1, 15, "P4")
        self.put("done", 1, 1, "P1")
        self.put("cancelled", 1, 4, "P2")
        (self.root / "runs" / "AP-8").mkdir(parents=True)
        patch = mock.patch.object(board_page, "ROOT", self.root)
        patch.start()
        self.addCleanup(patch.stop)
        board_page._kept.update(data=None, at=None, tried=None, stale=False)
        self.addCleanup(board_page._kept.update, data=None, at=None, tried=None, stale=False)

    def put(self, column, rank, number, priority, epic="", blocked_by="", title=None):
        key = f"AP-{number}"
        done = "- [x] it stopped" if column == "done" else "- [ ] it stops"
        title = json.dumps(title or f"T{number}")
        (self.root / "board" / column / f"{rank:03d}-{key}.md").write_text(
            f"---\nkey: {key}\ntitle: {title}\ntype: Task\nstatus: {column}\npriority: {priority}\nepic: {epic}\n"
            f"ui: no\nestimate:\nblocked_by: {blocked_by}\nsource: maintainer\ncreated: 2026-12-16\n"
            f"updated: 2026-12-16\n---\n\n## Problem\n\nIt hurts {key}.\n\n## Definition of Done\n\n{done}\n\n"
            f"## Related\n\n## Comments\n\n- [x](javascript:alert(1))\n")

    def keys(self, query="", now=1000.0):
        status, answer = board_page.board_answer(query, now)
        self.assertEqual(status, 200, answer)
        return [item["key"] for item in answer["items"]]


class BoardList(BoardFixture):
    """The answer of /board, called directly: the board tool's order, passed on and never recomputed, read-only."""

    def test_the_order_is_the_one_written_by_hand(self):
        self.assertEqual(self.keys(), ["AP-15", "AP-8", "AP-12", "AP-3", "AP-30", "AP-2"])

    def test_done_and_cancelled_come_only_on_request_and_after_the_open_ones(self):
        self.assertEqual(self.keys("done=1")[6:], ["AP-1", "AP-4"])
        for query in ("done=0", "done=true", "done=1&done=0", "done"):
            with self.subTest(query=query):
                self.assertEqual(len(self.keys(query)), 6)

    def test_a_line_has_the_seven_fields_and_what_marks_it(self):
        status, answer = board_page.board_answer("", 1000.0)
        by_key = {item["key"]: item for item in answer["items"]}
        for name in ("key", "title", "type", "side", "priority", "status", "blocked_by"):
            self.assertIn(name, by_key["AP-2"])
        self.assertEqual((by_key["AP-2"]["side"], by_key["AP-3"]["side"]), ("product", ""))
        self.assertEqual(by_key["AP-8"]["kitchen"], "runs/AP-8")
        self.assertEqual(by_key["AP-8"]["file"], "board/in-progress/001-AP-8.md")
        self.assertEqual(by_key["AP-3"]["blocked_by"], ["AP-30"])
        self.assertTrue(by_key["AP-3"]["blocked_by_request"])
        self.assertEqual(by_key["AP-12"]["title"], self.TITLE)  # data, passed on as it is; the page sets it as text

    def test_a_request_is_a_flag_and_its_name_never_leaves(self):
        board_page.board_answer("", 1000.0)
        everything = json.dumps([board_page.board_answer(q, 1000.0) for q in ("", "done=1", "key=AP-3")])
        self.assertNotIn("secret-name", everything)
        self.assertNotIn("request/", everything)

    def test_a_key_is_one_full_match(self):
        for query in ("key=AP-1%0A", "key=ap-1", "key=AP-1&key=AP-2", "key=AP-1234567", "key=", "key=../../STATUS",
                      "key=AP-%D9%A1"):
            with self.subTest(query=query):
                self.assertEqual(board_page.board_answer(query, 1000.0)[0], 400)

    def test_a_ticket_text_by_key_and_an_unknown_key(self):
        status, answer = board_page.board_answer("key=AP-8", 1000.0)
        self.assertEqual((status, answer["problem"], len(answer["definition_of_done"])), (200, "It hurts AP-8.", 1))
        self.assertIn("javascript:", answer["comments"])  # shown as it is written, as text
        self.assertEqual(board_page.board_answer("key=AP-99999", 1000.0)[0], 404)
        self.assertNotIn("AP-99999", json.dumps(board_page.board_answer("key=AP-99999", 1000.0)))

    def test_a_change_to_the_board_shows_after_the_cache_and_not_before(self):
        self.keys(now=1000.0)
        (self.root / "board" / "backlog" / "002-AP-2.md").unlink()
        self.put("in-review", 2, 2, "P3")
        self.assertEqual(self.keys(now=1019.0)[:3], ["AP-15", "AP-8", "AP-12"])  # unchanged at 19 s
        self.assertEqual(self.keys(now=1021.0)[:3], ["AP-15", "AP-2", "AP-8"])  # changed at 21 s
        self.assertLessEqual(board_page.CACHE + 30, 55)  # with the page's 30 s poll, within a minute

    def test_a_failed_read_keeps_the_last_list_as_stale_and_none_is_503(self):
        self.assertEqual(board_page.board_answer("", 1000.0)[0], 200)
        with mock.patch.object(board_page, "_run", return_value=None):
            status, answer = board_page.board_answer("", 1100.0)
        self.assertEqual((status, answer["stale"], len(answer["items"])), (200, True, 6))
        board_page._kept.update(data=None, at=None, tried=None, stale=False)
        with mock.patch.object(board_page, "_run", return_value=None):
            self.assertEqual(board_page.board_answer("", 1000.0)[0], 503)

    def test_the_tools_own_words_stay_out_of_the_log(self):
        (self.root / "tools" / "board.py").write_text(
            "import sys\nprint('LEAKED-WORDS', file=sys.stderr)\nprint('LEAKED-WORDS')\nsys.exit(3)\n")
        log = io.StringIO()
        with contextlib.redirect_stderr(log):
            self.assertEqual(board_page.board_answer("", 1000.0)[0], 503)
        self.assertEqual(log.getvalue(), "board export failed (exit 3)\n")

    def test_a_link_is_made_only_from_a_file_and_a_kitchen_of_the_right_shape(self):
        item = {"key": "AP-1", "file": "board/todo/001-AP-1.md/../../../x", "kitchen": "runs/AP-1/../..", "open_blockers": []}
        line = board_page._line(item)
        self.assertEqual((line["file"], line["kitchen"]), ("", ""))
        item.update(file="board/todo/001-AP-1.md", kitchen="runs/AP-1")
        line = board_page._line(item)
        self.assertEqual((line["file"], line["kitchen"]), (item["file"], item["kitchen"]))

    def test_reading_writes_nothing_and_the_tool_runs_no_shell(self):
        before = sorted(str(path.relative_to(self.root)) for path in self.root.rglob("*"))
        with mock.patch.object(board_page.subprocess, "run", wraps=subprocess.run) as run:
            self.keys("done=1")
        self.assertEqual(sorted(str(path.relative_to(self.root)) for path in self.root.rglob("*")), before)
        self.assertIs(run.call_args.args[0].__class__, list)
        self.assertFalse(run.call_args.kwargs["shell"])


def load_private_scan():
    spec = importlib.util.spec_from_file_location("check_private_for_board", HERE.parents[1] / "tools" / "check_private.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BoardPath(BoardFixture):
    """/board through the loopback server of the page (a thread of this process, as class Server): the branch of serve.py."""

    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.results = Path(folder.name)
        self.presence = serve.Presence(self.results, every=0.05, story_for=0.3)
        threading.Thread(target=self.presence.run, daemon=True).start()
        page = type("Page", (serve.Page,), {"results": self.results, "timeout": 0.5, "presence": self.presence})
        self.server = serve.server(page, 0)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def get(self, path, host="127.0.0.1"):
        line = http.client.HTTPConnection(*self.server.server_address, timeout=10)
        self.addCleanup(line.close)
        line.request("GET", path, headers={"Host": host})
        answer = line.getresponse()
        return answer.status, answer.read(), answer

    def test_the_server_uses_the_module_of_its_own_name_and_the_checkout_it_runs_from(self):
        self.assertEqual(serve.board_page.__name__, "board_page")
        self.assertNotEqual(serve.board_page.__file__, str(HERE.parents[1] / "tools" / "board.py"))
        # In a process of its own, because the fixture of this class has replaced the root here.
        code = "import sys; sys.path.insert(0, sys.argv[1]); import serve; print(serve.board_page.ROOT == serve.CHECKOUT)"
        done = subprocess.run([sys.executable, "-I", "-c", code, str(serve.HERE)], capture_output=True, text=True, timeout=60)
        self.assertEqual(done.stdout.strip(), "True", done.stderr[-300:])

    def test_the_answer_is_the_list_in_order_with_the_markup_title_as_data(self):
        status, body, answer = self.get("/board")
        self.assertEqual(status, 200)
        self.assertEqual(answer.getheader("Content-Type"), "application/json")
        self.assertEqual(answer.getheader("X-Content-Type-Options"), "nosniff")
        self.assertEqual(answer.getheader("Cache-Control"), "no-store")
        self.assertIn("default-src 'self'", answer.getheader("Content-Security-Policy"))
        items = json.loads(body)["items"]
        self.assertEqual([item["key"] for item in items], ["AP-15", "AP-8", "AP-12", "AP-3", "AP-30", "AP-2"])
        self.assertEqual(items[2]["title"], self.TITLE)
        self.assertNotIn(b"secret-name", body)
        done = json.loads(self.get("/board?done=1")[1])["items"]
        self.assertEqual([item["key"] for item in done][6:], ["AP-1", "AP-4"])

    def test_a_bad_key_is_400_and_nothing_of_it_is_echoed(self):
        for query in ("key=AP-1%0A", "key=ap-1", "key=AP-1&key=AP-2", "key=AP-1234567", "key=", "key=../../STATUS"):
            with self.subTest(query=query):
                status, body, _ = self.get("/board?" + query)
                self.assertEqual(status, 400)
                self.assertNotIn(b"AP-1234567", body)
                self.assertNotIn(b"STATUS", body)
        self.assertEqual(self.get("/board?key=AP-8")[0], 200)
        self.assertEqual(self.get("/board?key=AP-99999")[0], 404)

    def test_only_the_one_address_answers_and_only_under_a_known_host(self):
        for path in ("/board/", "/BOARD", "/board.json", "/dist/board.json", "/board%2f", "/boards"):
            with self.subTest(path=path):
                self.assertEqual(self.get(path)[0], 404)
        self.assertEqual(self.get("/board", "example.org")[0], 403)
        self.assertEqual(self.get("/board?key=AP-8", "example.org")[0], 403)

    def test_the_outside_check_knows_the_new_path_and_the_look_alikes(self):
        port = self.server.server_address[1]
        self.assertIn("/board", check.KNOWN_PATHS)
        for path in ("/board/", "/BOARD", "/board.json", "/dist/board.json"):
            self.assertIn(path, check.OTHER_PATHS)
        self.assertEqual([check.status(port, path, "127.0.0.1") for path in check.KNOWN_PATHS], [200] * len(check.KNOWN_PATHS))
        self.assertEqual([check.status(port, path, "127.0.0.1") for path in check.OTHER_PATHS], [404] * len(check.OTHER_PATHS))
        self.assertEqual([check.status(port, path, check.UNKNOWN) for path in check.KNOWN_PATHS], [403] * len(check.KNOWN_PATHS))

    def test_reading_the_board_does_not_wake_the_lab(self):
        time.sleep(0.8)  # presence is over: nothing asked for a while
        watched = self.results / "watched"
        watched.unlink(missing_ok=True)
        for _ in range(3):
            self.assertEqual(self.get("/board")[0], 200)
        time.sleep(0.8)
        self.assertFalse(watched.exists())

    def test_the_servers_answers_over_the_real_board_hold_nothing_private(self):
        scan = load_private_scan().Scan()
        with mock.patch.object(board_page, "ROOT", serve.CHECKOUT):
            board_page._kept.update(data=None, at=None, tried=None, stale=False)
            for path in ("/board", "/board?done=1", "/board?key=AP-1", "/board?key=AP-28", "/board?key=AP-24"):
                status, body, _ = self.get(path)
                self.assertEqual(status, 200, path)
                scan.text(path, body.decode())
        self.assertEqual(scan.problems, [])

    def test_the_scan_sees_a_private_value_in_a_served_text(self):
        scan = load_private_scan().Scan()
        leak = "mail " + "me" + "@" + "gmail" + ".com and " + "/ho" + "me/someone-else/x"
        self.put("backlog", 3, 77, "P3")
        path = next((self.root / "board" / "backlog").glob("*AP-77.md"))
        path.write_text(path.read_text() + f"- {leak}\n")
        status, body, _ = self.get("/board?key=AP-77")
        scan.text("/board?key=AP-77", body.decode())
        self.assertTrue(scan.problems)


# The ticket columns of pushed branches (AP-61). The fetcher is infra/prod-server/board-status; the tests give it a
# local bare repository as the remote (file://) and a fake pull-request interface on loopback, never the real ones.
FETCHER = HERE.parents[1] / "infra" / "prod-server" / "board-status"
REPOSITORY = "example-owner/example-repo"
GIT_AS = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "init.defaultBranch=main",
          "-c", "commit.gpgsign=false"]


def load_fetcher(path=FETCHER):
    """The fetcher as a module, or None where it does not exist (as on main before AP-61)."""
    if not path.is_file():
        return None
    name = f"board_status_{time.monotonic_ns()}"
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    writes, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = writes
    return module


class FakePulls(BaseHTTPRequestHandler):
    """GitHub's list of pull requests, as much of it as the fetcher reads, with every request noted."""

    def do_GET(self):
        fake = self.server.fake
        query = parse_qs(urlsplit(self.path).query)
        fake.requests.append({"method": "GET", "path": urlsplit(self.path).path, "query": query,
                              "headers": {k.lower(): v for k, v in self.headers.items()},
                              "body": int(self.headers.get("Content-Length") or 0)})
        if fake.hang:
            time.sleep(fake.hang)
        if fake.raw:
            with contextlib.suppress(BrokenPipeError, ConnectionResetError):
                fake.raw(self)
            self.close_connection = True
            return
        if fake.status != 200:
            self.send_response(fake.status)
            for name, value in fake.extra.items():
                self.send_header(name, value)
            self.end_headers()
            return
        if "head" in query:
            ref = query["head"][0].split(":", 1)[-1]
            found = [pr for pr in fake.pulls if pr["head"]["ref"] == ref]
        else:
            found = [pr for pr in fake.pulls if pr["state"] == query.get("state", ["open"])[0]]
            found += [pr for pr in fake.filler if pr["state"] == query.get("state", ["open"])[0]]
        if query.get("sort") == ["updated"] and query.get("direction") == ["desc"]:
            found.sort(key=lambda pr: pr.get("updated_at") or "", reverse=True)
        found = found[:min(int(query.get("per_page", ["30"])[0]), 100)]  # as GitHub: 30 when not asked, 100 at most
        fake.gave.append([(pr.get("head") or {}).get("ref") for pr in found])
        body = json.dumps(found).encode()
        fake.sizes.append(len(body))
        with contextlib.suppress(BrokenPipeError, ConnectionResetError):  # a client that gave up at its deadline
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def do_POST(self):  # noqa: N802 - the fetcher never sends one; if it did, the request list shows it
        self.server.fake.requests.append({"method": "POST", "path": self.path, "headers": dict(self.headers),
                                          "body": int(self.headers.get("Content-Length") or 0)})
        self.send_response(405)
        self.end_headers()

    def log_message(self, *args):
        pass


class Fake:
    def __init__(self, case):
        self.pulls, self.filler, self.requests, self.status, self.extra, self.hang = [], [], [], 200, {}, 0
        self.gave, self.sizes, self.raw = [], [], None  # the branches and the bytes of each answer; an answer by hand
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), FakePulls)
        self.server.daemon_threads = True
        self.server.fake = self
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        case.addCleanup(self.server.server_close)
        case.addCleanup(self.server.shutdown)
        self.api = f"http://127.0.0.1:{self.server.server_address[1]}/repos/{REPOSITORY}"

    def pull(self, branch, state="open", merged_ago=None, repo=REPOSITORY, now=None, title="t", body="b",
             updated_ago=None):
        """A pull request, last updated at its merge or just now, unless told otherwise."""
        stamp = lambda ago: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime((now or time.time()) - ago))
        merged = None if merged_ago is None else stamp(merged_ago)
        updated = stamp(updated_ago if updated_ago is not None else merged_ago or 0)
        self.pulls.append({"head": {"ref": branch, "repo": {"full_name": repo} if repo else None}, "state": state,
                           "merged_at": merged, "updated_at": updated, "title": title, "body": body,
                           "number": len(self.pulls) + 1})

    def fill(self, count, ago, state="closed", now=None):
        """`count` pull requests of forks, updated `ago` seconds before now and one second apart: they fill a page."""
        stamp = lambda n: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime((now or time.time()) - ago - n))
        self.filler += [{"head": {"ref": "topic", "repo": {"full_name": "someone-else/example-repo"}}, "state": state,
                         "merged_at": None, "updated_at": stamp(n)} for n in range(count)]


class BoardStatusFixture(BoardFixture):
    """BoardFixture's board as `main` of a Git repository, a bare `origin` it is pushed to, ticket branches pushed
    there, the fake interface, and a state folder of the fetcher's own."""

    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.scratch = Path(folder.name)
        self.state = self.scratch / "state"
        self.origin = self.scratch / "origin.git"
        self.sh("init", "-q", str(self.root))
        self.sh("add", "-A", where=self.root)
        self.sh("commit", "-q", "-m", "main", where=self.root)
        self.sh("init", "-q", "--bare", str(self.origin))
        self.sh("config", "uploadpack.allowFilter", "true", where=self.origin)
        self.sh("push", "-q", str(self.origin), "HEAD:refs/heads/main", where=self.root)
        self.work = self.scratch / "work"
        self.sh("clone", "-q", str(self.origin), str(self.work))
        self.fake = Fake(self)
        patch = mock.patch.dict(os.environ, {"AGENT_PERCENT_BOARD_STATE": str(self.state)})
        patch.start()
        self.addCleanup(patch.stop)
        self.fetcher = load_fetcher()

    def sh(self, *args, where=None):
        done = subprocess.run(["git", *GIT_AS, *args], cwd=where, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr[-300:])
        return done.stdout

    def branch(self, name, moves, when=None, message="move", base="main", extra=None):
        """Push a branch made from main, on which each ticket of `moves` ({key: column}) is moved."""
        self.sh("checkout", "-q", "-B", name, f"origin/{base}" if base == "main" else base, where=self.work)
        for key, column in moves.items():
            old = next((self.work / "board").glob(f"*/[0-9][0-9][0-9]-{key}.md"))
            (self.work / "board" / column).mkdir(exist_ok=True)
            new = self.work / "board" / column / f"009-{key}.md"
            new.write_text(old.read_text().replace(f"status: {old.parent.name}", f"status: {column}"))
            old.unlink()
        for path, text in (extra or {}).items():
            (self.work / path).write_text(text)
        self.sh("add", "-A", where=self.work)
        env_date = {} if when is None else {"GIT_COMMITTER_DATE": f"@{int(when)} +0000",
                                             "GIT_AUTHOR_DATE": f"@{int(when)} +0000"}
        done = subprocess.run(["git", *GIT_AS, "commit", "-q", "-m", message], cwd=self.work, capture_output=True,
                              text=True, timeout=60, env={**os.environ, **env_date})
        self.assertEqual(done.returncode, 0, done.stderr[-300:])
        self.sh("push", "-q", "--force", "origin", f"{name}:refs/heads/{name}", where=self.work)

    def delete(self, name):
        self.sh("push", "-q", "origin", f":refs/heads/{name}", where=self.work)

    def fetch(self, now=None):
        """One run of the fetcher; on main before AP-61 there is none, so nothing is fetched (the page side only)."""
        if self.fetcher is None:
            return None
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.fetcher.run(self.state, f"file://{self.origin}", self.fake.api, REPOSITORY,
                             now=time.time() if now is None else now)
        self.printed = out.getvalue() + err.getvalue()
        return self.printed

    def shown(self, query="", now=1000.0):
        board_page._kept.update(data=None, at=None, tried=None, stale=False)
        status, answer = board_page.board_answer(query, now)
        self.assertEqual(status, 200, answer)
        return {item["key"]: item["status"] for item in answer["items"]}


class BoardStatus(BoardStatusFixture):
    """Check A (AP-61, DoD 1): moves on unmerged, pushed branches reach the page's /board."""

    def test_moves_on_unmerged_branches_show(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-progress"})
        self.branch("agent/AP-2-b", {"AP-2": "in-review"})
        self.fetch()
        shown = self.shown()
        self.assertEqual((shown["AP-30"], shown["AP-2"]), ("in-progress", "in-review"),
                         "a ticket moved on its pushed branch still shows main's column")


def statuses_of(answer):
    return answer.get("statuses", {}).get("source")


class BoardStatusRule(BoardStatusFixture):
    """Check C (AP-61, DoD 3): which branch counts, with the decision's numbers (90 min grace, 7 days, no guessing)."""

    def test_a_branch_that_says_done_shows_in_review(self):
        self.branch("agent/AP-30-a", {"AP-30": "done"})
        self.fetch()
        self.assertEqual(self.shown()["AP-30"], "in-review")

    def test_a_pull_request_closed_without_a_merge_gives_mains_column(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.fetch()
        self.assertEqual(self.shown()["AP-30"], "in-review")
        self.fake.pull("agent/AP-30-a", state="closed")
        self.fetch()
        self.assertEqual(self.shown()["AP-30"], "backlog")

    def test_a_deleted_branch_gives_mains_column(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.branch("agent/AP-2-b", {"AP-2": "in-progress"})
        self.fetch()
        self.assertEqual(self.shown()["AP-30"], "in-review")
        self.delete("agent/AP-30-a")
        self.fetch()
        self.assertEqual((self.shown()["AP-30"], self.shown()["AP-2"]), ("backlog", "in-progress"))
        self.delete("agent/AP-2-b")
        self.fetch()
        self.assertEqual(self.shown()["AP-2"], "backlog")

    def test_a_merge_counts_for_90_minutes_until_it_is_live(self):
        now = time.time()
        self.branch("agent/AP-30-a", {"AP-30": "done"})
        self.branch("agent/AP-2-b", {"AP-2": "done"})
        self.fake.pull("agent/AP-30-a", state="closed", merged_ago=31 * 60, now=now)
        self.fake.pull("agent/AP-2-b", state="closed", merged_ago=91 * 60, now=now)
        self.fetch(now)
        shown = self.shown()
        self.assertEqual((shown["AP-30"], shown["AP-2"]), ("in-review", "backlog"))

    def test_a_merge_that_is_live_shows_done(self):
        self.branch("agent/AP-1-a", {"AP-1": "done"})  # AP-1 is done on main already
        self.fake.pull("agent/AP-1-a", state="closed", merged_ago=60)
        self.fetch()
        self.assertNotIn("AP-1", self.shown())
        self.assertEqual(self.shown("done=1")["AP-1"], "done")

    def test_a_fork_or_a_head_of_no_repository_counts_for_nothing(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.branch("agent/AP-2-b", {"AP-2": "in-review"})
        self.fake.pull("agent/AP-30-a", state="closed")
        self.fake.pull("agent/AP-30-a", state="open", repo="someone-else/example-repo")
        self.fake.pull("agent/AP-2-b", state="closed")
        self.fake.pull("agent/AP-2-b", state="open", repo=None)
        self.fetch()
        shown = self.shown()
        self.assertEqual((shown["AP-30"], shown["AP-2"]), ("backlog", "backlog"))

    def test_only_the_tickets_own_branch_counts(self):
        self.branch("agent/pm-board-order", {"AP-30": "in-progress"})
        self.branch("agent/AP-2-b", {"AP-12": "in-review"})
        self.fetch()
        shown = self.shown()
        self.assertEqual((shown["AP-30"], shown["AP-12"], shown["AP-2"]), ("backlog", "todo", "backlog"))

    def test_a_branch_without_a_pull_request_counts_for_seven_days(self):
        for age, wanted in ((6 * 86400, "in-progress"), (8 * 86400, "backlog"), (-10 * 60, "backlog")):
            with self.subTest(head_commit_age=age):  # -10 minutes: a head commit from the future
                self.branch("agent/AP-30-a", {"AP-30": "in-progress"}, when=time.time() - age)
                self.fetch()
                self.assertEqual(self.shown()["AP-30"], wanted)

    def test_the_state_of_a_pull_request_is_never_guessed(self):
        """One question a run, to the newest head commit first (AP-69), and the second branch is settled a run later."""
        now = time.time()
        self.fake.fill(100, 3600)
        self.branch("agent/AP-2-b", {"AP-2": "in-review"}, when=now - 7200)
        self.branch("agent/AP-30-a", {"AP-30": "in-review"}, when=now - 60)
        owner = REPOSITORY.split("/")[0]
        self.fetch(now)
        shown = self.shown()
        # AP-30-a is settled by the one extra call (no pull request: it counts); AP-2-b is not settled in this run.
        self.assertEqual((shown["AP-2"], shown["AP-30"]), ("backlog", "in-review"))
        self.assertEqual(len(self.fake.requests), 3)
        self.assertEqual(self.fake.requests[2]["query"]["head"], [f"{owner}:agent/AP-30-a"])
        self.fetch(now + 300)
        shown = self.shown()
        self.assertEqual((shown["AP-2"], shown["AP-30"]), ("in-review", "in-review"))
        self.assertEqual(len(self.fake.requests), 6)
        self.assertEqual(self.fake.requests[5]["query"]["head"], [f"{owner}:agent/AP-2-b"])

    def test_the_furthest_of_mains_and_the_branchs_column_is_shown(self):
        self.branch("agent/AP-15-a", {"AP-15": "in-progress"})  # in review on main: a branch never moves it back
        self.branch("agent/AP-4-a", {"AP-4": "in-review"})  # cancelled on main: a branch never reopens it
        self.fetch()
        self.assertEqual(self.shown()["AP-15"], "in-review")
        self.assertEqual(self.shown("done=1")["AP-4"], "cancelled")


class BoardStatusPrivate(BoardStatusFixture):
    """Check D (AP-61, DoD 4) and compliance's conditions 1 to 3: only the column comes from outside main."""

    VALUES = {"an email address": "ap61" + ".someone" + "@" + "mail" + "box.example.org",
              "a home path": "/ho" + "me/ap61user/secret",
              "an IPv4 address": "10.61" + ".77.5",
              "a dotted host name": "ap61" + "secrethost" + ".example.net",
              "a token-shaped string": "gh" + "p_" + "A1b2C3d4E5" * 4,
              "a branch-name word": "ap61" + "branchword"}

    def assert_absent(self, places):
        for place, text in places.items():
            for kind, value in self.VALUES.items():
                if value in text:
                    self.fail(f"{kind} reached {place}")  # the kind, never the value

    def test_nothing_of_a_branch_or_a_pull_request_but_the_column_reaches_any_output(self):
        secret = " ".join(self.VALUES.values())
        self.branch(f"agent/AP-30-{self.VALUES['a branch-name word']}", {"AP-30": "in-review"}, message=secret,
                    extra={"board/in-review/009-AP-30.md": f"---\nkey: AP-30\ntitle: \"{secret}\"\ntype: Task\n"
                           f"status: in-review\n---\n\n## Problem\n\n{secret}\n\n## Definition of Done\n\n- [ ] {secret}\n"
                           f"\n## Related\n\n## Comments\n\n{secret}\n",
                           "board/in-review/x-AP-30-" + self.VALUES["a branch-name word"] + ".md": secret,
                           "notes.txt": secret})
        self.fake.pull(f"agent/AP-30-{self.VALUES['a branch-name word']}", title=secret, body=secret)
        printed = self.fetch()
        statuses = self.state / "columns.json"
        export = self.root / "dist" / "board.json"
        tool = [sys.executable, str(self.root / "tools" / "board.py"), "--root", str(self.root), "export"]
        done = subprocess.run([*tool, "--out", str(export), "--statuses", str(statuses)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        printed_export = subprocess.run([*tool, "--out", "-", "--statuses", str(statuses)], capture_output=True,
                                        text=True).stdout
        board_page._kept.update(data=None, at=None, tried=None, stale=False)
        answers = {q: json.dumps(board_page.board_answer(q, 1000.0)[1]) for q in ("", "key=AP-30", "done=1")}
        self.assert_absent({"columns.json": statuses.read_text(), "the export file": export.read_text(),
                            "the printed export": printed_export, "the fetcher's output": printed,
                            **{f"/board?{q}": a for q, a in answers.items()}})
        line = next(item for item in json.loads(answers[""])["items"] if item["key"] == "AP-30")
        self.assertEqual((line["status"], line["title"]), ("in-review", "T30"))  # the column from the branch, the title from main
        self.assertEqual(json.loads(statuses.read_text())["columns"], {"AP-30": "in-review"})
        kinds = self.sh("cat-file", "--batch-all-objects", "--batch-check=%(objecttype)", where=self.state / "branches.git")
        self.assertEqual(set(kinds.split()), {"commit", "tree"}, "only commits and trees are fetched: no file's content")

    def test_the_state_folder_and_the_file_are_private_and_the_output_is_fixed_words(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-progress"})
        printed = self.fetch()
        self.assertEqual(printed, "board status: read 1 branches\n")
        self.assertEqual(self.state.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.state / "columns.json").stat().st_mode & 0o777, 0o600)

    def test_an_origin_with_a_login_in_it_is_refused_and_never_printed(self):
        self.assertIsNotNone(self.fetcher)
        login = "ap61user:" + self.VALUES["a token-shaped string"]
        for number, url in enumerate((f"https://{login}" + "@github.com/o/r", "http://github.com/o/r", "git" + "@github.com:o/r.git",
                    "https://github.com/o/r/x", "https://github.com.evil.example/o/r", "https://github.com/o/..",
                    "file:///o/r", "")):
            with self.subTest(case=number):  # the number, never the address
                self.assertIsNone(self.fetcher.repository(url))
        self.assertEqual(self.fetcher.repository("https://github.com/o/r.git"),
                         ("https://github.com/o/r", "https://api.github.com/repos/o/r", "o/r"))
        checkout = self.scratch / "checkout"
        self.sh("init", "-q", str(checkout))
        self.sh("config", "remote.origin.url", f"https://{login}" + "@github.com/o/r", where=checkout)
        out = io.StringIO()
        with mock.patch.object(self.fetcher, "CHECKOUT", checkout), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(out):
            self.assertEqual(self.fetcher.main([]), 1)
        self.assertEqual(out.getvalue(), "board status: unreadable (origin)\n")
        self.assertEqual(json.loads((self.state / "columns.json").read_text())["ok"], False)
        self.assertEqual(self.fake.requests, [])


class BoardStatusFallback(BoardStatusFixture):
    """Check E (AP-61, DoD 5): when the columns cannot be read, main's columns and a sentence; no column is invented."""

    def write(self, text=None, **fields):
        self.state.mkdir(parents=True, exist_ok=True)
        data = {"version": 1, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "ok": True,
                "columns": {"AP-30": "in-review"}, **fields}
        (self.state / "columns.json").write_text(json.dumps(data) if text is None else text)

    def answer(self):
        board_page._kept.update(data=None, at=None, tried=None, stale=False)
        return board_page.board_answer("", 1000.0)[1]

    def assert_main(self, why):
        answer = self.answer()
        shown = {item["key"]: item["status"] for item in answer["items"]}
        self.assertEqual((statuses_of(answer), shown["AP-30"]), ("main", "backlog"), why)

    def test_a_good_file_is_used(self):
        self.write()
        answer = self.answer()
        self.assertEqual(statuses_of(answer), "branches")
        self.assertEqual({i["key"]: i["status"] for i in answer["items"]}["AP-30"], "in-review")

    def test_every_unusable_file_gives_mains_columns(self):
        old = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 13 * 60))
        ahead = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + 6 * 60))
        cases = {"ok is false": {"ok": False}, "13 minutes old": {"at": old}, "6 minutes ahead": {"at": ahead},
                 "an unknown column": {"columns": {"AP-30": "done"}}, "a key of another form": {"columns": {"AP-3x": "in-review"}},
                 "another version": {"version": 2}, "columns not a map": {"columns": ["AP-30"]}}
        for why, fields in cases.items():
            with self.subTest(why=why):
                self.write(**fields)
                self.assert_main(why)
        for why, fields in (("unparsable", None), ("over 64 KB", {"pad": "x" * 70000}), ("empty", None)):
            with self.subTest(why=why):
                self.write({"unparsable": "{not json", "empty": ""}.get(why), **(fields or {}))
                self.assert_main(why)
        (self.state / "columns.json").unlink()
        self.assert_main("missing")

    def test_a_key_not_on_main_adds_no_row(self):
        self.write(columns={"AP-30": "in-review", "AP-777": "in-progress"})
        answer = self.answer()
        self.assertNotIn("AP-777", json.dumps(answer))
        self.assertEqual(statuses_of(answer), "branches")

    def test_a_failed_fetch_writes_ok_false_at_once(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.fetch()
        self.assertEqual(statuses_of(self.answer()), "branches")
        shutil.rmtree(self.origin)
        self.assertIn("unreadable (fetch)", self.fetch())
        self.assertFalse(json.loads((self.state / "columns.json").read_text())["ok"])
        self.assert_main("a fetch failure")

    def test_a_refusal_of_the_interface_stops_asking_for_the_hour(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        for code, header in ((403, {"X-RateLimit-Reset": str(int(time.time()) + 1800)}), (429, {"Retry-After": "120"})):
            with self.subTest(code=code):
                (self.state / "wait.json").unlink(missing_ok=True)
                self.fake.status, self.fake.extra = code, header
                self.assertIn("unreadable (limit)", self.fetch())
                self.assert_main(f"a {code}")
                asked = len(self.fake.requests)
                self.fake.status, self.fake.extra = 200, {}
                self.assertIn("unreadable (limit)", self.fetch())  # still waiting: not asked again
                self.assertEqual(len(self.fake.requests), asked)
                self.assert_main(f"waiting after a {code}")
        self.assertIn("read 1 branches", self.fetch(time.time() + 3601))  # the hour is over

    def test_a_hanging_interface_ends_at_the_runs_deadline(self):
        """Check B (ii)'s cap: a run never takes longer than its deadline, whatever hangs."""
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.fetcher.DEADLINE, self.fake.hang = 2, 4
        began = time.monotonic()
        self.assertIn("unreadable", self.fetch())
        self.assertLess(time.monotonic() - began, 3.5)
        self.assert_main("a hanging interface")


def is_bare_store(path):
    return path.is_dir() and not path.is_symlink() and (path / "HEAD").is_file() and (path / "objects").is_dir()


class BoardStatusInputs(BoardStatusFixture):
    """AP-61 retro, proposal 3 (the `finish` skill: every file the code reads is fed bytes that do not decode, another
    shape, a folder, a pipe and a link to nowhere; one that cannot be read counts as missing, never a crash or a wait).
    Each run is bounded: a run still waiting is let go and fails the test."""

    SHAPES = ("a pipe with no writer", "a folder", "a link to nowhere", "undecodable bytes", "another shape")
    BOUND = 30  # seconds; a good run of the fetcher on the scratch origin takes about one

    @staticmethod
    def remove(path):
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        elif os.path.lexists(path):
            path.unlink()

    def make(self, path, shape, wrong=b"[]\n"):
        self.remove(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        if shape == "a pipe with no writer":
            os.mkfifo(path)
        elif shape == "a folder":
            path.mkdir()
            (path / "inside").write_text("x\n")
        elif shape == "a link to nowhere":
            path.symlink_to(self.scratch / f"nowhere-{path.name}")  # in a folder that exists: a create would land
        elif shape == "undecodable bytes":
            path.write_bytes(b"\xff\xfe\x80{\x00")
        else:
            path.write_bytes(wrong)

    def bounded(self, call, pipes):
        """call() in a thread; a thread still waiting after BOUND seconds waits on a pipe: it is let go, and the test
        fails. A call that raises fails it too: a crash is not a fallback."""
        result = {}
        thread = threading.Thread(target=lambda: result.update(value=call()), daemon=True)
        thread.start()
        thread.join(self.BOUND)
        if thread.is_alive():
            for pipe in pipes:
                for flags in (os.O_RDONLY | os.O_NONBLOCK, os.O_WRONLY | os.O_NONBLOCK):
                    with contextlib.suppress(OSError):
                        os.close(os.open(pipe, flags))
            thread.join(10)
            self.fail(f"waited on a pipe: {[p.name for p in pipes]}")
        self.assertIn("value", result, "the call raised")
        return result["value"]

    def export(self, statuses):
        """The page's own command, killed at the bound: (source, AP-30's column)."""
        try:
            done = subprocess.run([sys.executable, str(self.root / "tools" / "board.py"), "--root", str(self.root),
                                   "export", "--out", "-", "--statuses", str(statuses)], capture_output=True, text=True,
                                  timeout=self.BOUND, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            self.fail("the export waited on its statuses file")
        self.assertEqual(done.returncode, 0, done.stderr[-300:])
        data = json.loads(done.stdout)
        return data["statuses"]["source"], next(t["status"] for t in data["tickets"] if t["key"] == "AP-30")

    def test_a_statuses_file_of_another_kind_counts_as_missing_and_is_never_waited_on(self):
        path = self.state / "columns.json"
        good = json.dumps({"version": 1, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "ok": True,
                           "columns": {"AP-30": "in-review"}}).encode()
        self.state.mkdir(parents=True, exist_ok=True)
        aim = self.scratch / "good.json"
        aim.write_bytes(good)
        self.assertEqual(self.export(aim), ("branches", "in-review"))  # the good file itself is used
        for shape in (*self.SHAPES, "a link to a good file"):
            with self.subTest(shape=shape):
                if shape == "a link to a good file":
                    path.unlink(missing_ok=True)
                    path.symlink_to(aim)
                else:
                    self.make(path, shape, wrong=b'{"version": 1, "ok": true, "columns": "AP-30"}')
                began = time.monotonic()
                self.assertEqual(self.export(path), ("main", "backlog"), shape)
                self.assertLess(time.monotonic() - began, self.BOUND)
        self.make(path, "a pipe with no writer")
        board_page._kept.update(data=None, at=None, tried=None, stale=False)
        status, answer = self.bounded(lambda: board_page.board_answer("", 1000.0), [path])
        self.assertEqual((status, statuses_of(answer)), (200, "main"))  # the page's run is not killed at its timeout

    def test_a_board_file_of_another_kind_is_refused_by_name_and_never_waited_on(self):
        """The export the page runs reads every ticket, epic and request file and the README's counter: in any of them,
        a file that cannot be read stops the export with a refusal (the page answers 503), validate names it, and
        neither waits nor prints a traceback or a path."""
        for rel in ("board/backlog/099-AP-99.md", "board/epics/02-y.md", "board/README.md"):
            for shape in self.SHAPES:
                with self.subTest(file=rel, shape=shape):
                    path = self.root / rel
                    kept = path.read_bytes() if path.is_file() and not path.is_symlink() else None
                    self.make(path, shape, wrong=b"no frontmatter\n")
                    done = {}
                    try:
                        for command in (["validate"], ["export", "--out", "-"]):
                            done[command[0]] = subprocess.run(
                                [sys.executable, str(self.root / "tools" / "board.py"), "--root", str(self.root),
                                 *command], capture_output=True, text=True, timeout=self.BOUND, stdin=subprocess.DEVNULL)
                    except subprocess.TimeoutExpired as error:
                        self.fail(f"{error.cmd[4]} waited on {path.name}")
                    finally:
                        self.remove(path)
                        if kept is not None:
                            path.write_bytes(kept)
                    for command, run in done.items():
                        self.assertEqual(run.returncode, 1, (command, run.stdout[-200:]))
                        self.assertNotIn("Traceback", run.stderr)
                        self.assertNotIn(str(self.root), run.stderr + run.stdout)
                    self.assertIn(path.name, done["validate"].stdout + done["validate"].stderr)

    def test_a_state_file_of_another_kind_neither_stops_nor_hangs_the_fetcher(self):
        """wait.json, known.json, lock, columns.json and the store, each in every shape: the run ends within the bound, writes a file
        the page can use or one that says ok: false, and nothing is made through a link."""
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        expected = {  # (name, shape) -> the journal line; any other pair reads the branches
            ("lock", "a pipe with no writer"): "unreadable (lock)", ("lock", "a folder"): "unreadable (lock)",
            ("lock", "a link to nowhere"): "unreadable (lock)", ("columns.json", "a folder"): "unreadable (write)"}
        for name in ("wait.json", "known.json", "lock", "columns.json", "branches.git"):
            for shape in self.SHAPES:
                path = self.state / name
                with self.subTest(file=name, shape=shape):
                    try:
                        self.bounded(self.fetch, [])  # a good state first
                        self.make(path, shape, wrong=b'{"until": "soon"}')
                        printed = self.bounded(self.fetch, [path])
                        line = expected.get((name, shape), "read 1 branches")
                        self.assertEqual(printed, f"board status: {line}\n")
                        self.assertEqual(list(self.scratch.glob("nowhere-*")), [], "a file was made through a link")
                        if line == "read 1 branches":
                            self.assertEqual(self.shown()["AP-30"], "in-review")
                        elif name == "lock":
                            self.assertFalse(json.loads((self.state / "columns.json").read_text())["ok"])
                    finally:  # a failed case leaves no pipe behind for the next one to wait on
                        for made in self.scratch.glob("nowhere-*"):
                            made.unlink()
                        if name != "branches.git" or not is_bare_store(path):
                            self.remove(path)

    def test_a_state_folder_of_another_kind_is_refused_and_nothing_is_written_through_it(self):
        aim = self.scratch / "elsewhere"
        aim.mkdir(mode=0o755)
        for shape in ("a pipe with no writer", "a link to nowhere", "a link to a folder", "a file"):
            with self.subTest(shape=shape):
                self.remove(self.state)
                if shape == "a link to a folder":
                    self.state.symlink_to(aim)
                elif shape == "a file":
                    self.state.write_text("x\n")
                else:
                    self.make(self.state, shape)
                try:
                    printed = self.bounded(self.fetch, [self.state])
                finally:
                    made = [p.name for p in self.scratch.glob("nowhere-*")]
                    for name in made:
                        (self.scratch / name).unlink()
                self.assertEqual(made, [], "a file was made through a link")
                self.assertEqual(printed, "board status: unreadable (state)\n")
                self.assertEqual(os.listdir(aim), [])
                self.assertEqual(aim.stat().st_mode & 0o777, 0o755)
        self.remove(self.state)

    def test_a_scanner_of_another_kind_passes_nothing_and_is_never_waited_on(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        checkout = self.scratch / "checkout"
        path = checkout / "tools" / "check_private.py"
        for shape in self.SHAPES:
            with self.subTest(shape=shape):
                self.make(path, shape, wrong=b"Scan = None\n")
                with mock.patch.object(self.fetcher, "CHECKOUT", checkout):
                    printed = self.bounded(self.fetch, [path])
                self.assertEqual(printed, "board status: unreadable (scan)\n")
                self.assertFalse(json.loads((self.state / "columns.json").read_text())["ok"])
                self.assertEqual(statuses_of(self.bounded(lambda: board_page.board_answer("", 1000.0), [])[1]), "main")
                board_page._kept.update(data=None, at=None, tried=None, stale=False)


class BoardStatusSize(BoardStatusFixture):
    """AP-69, items 1, 2 and 4: a full page of the longest descriptions is read, a larger answer is refused with a word
    of its own, and a slow one ends with the run. Every description here is generated."""

    SIX, TWELVE = "\x01", "\U0001f600"  # bytes of one character in JSON: a control character, and a pair of escapes

    def long_ones(self, branch, state, character, count=100):
        """`count` pull requests of a branch as large as GitHub lets them be, the newest of them merged when closed."""
        for number in range(count):
            self.fake.pull(branch, state=state, merged_ago=600 + number if state == "closed" else None,
                           updated_ago=600 + number, title="t" * 256, body=character * 65536)
            self.fake.pulls[-1]["repeats"] = "r" * 17000

    def read(self, asked, listed, least):
        """One run, and that it asked for the list under test and that this answer was as large as the test means."""
        printed = self.fetch()
        queries = [request["query"] for request in self.fake.requests]
        self.assertEqual(len(queries), asked, printed)
        self.assertLessEqual(listed.items(), queries[-1].items(), printed)
        self.assertGreater(self.fake.sizes[-1], least)
        self.assertEqual(printed, "board status: read 1 branches\n")
        self.assertEqual(self.shown()["AP-30"], "in-review")

    def test_a_full_open_list_of_the_longest_descriptions_is_read(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.long_ones("agent/AP-30-a", "open", self.SIX)
        printed = self.fetch()
        self.assertEqual(self.fake.requests[0]["query"]["state"], ["open"])
        self.assertGreater(self.fake.sizes[0], 12_000_000)
        self.assertEqual(printed, "board status: read 1 branches\n")
        self.assertEqual(self.shown()["AP-30"], "in-review")

    def test_a_full_closed_list_of_the_longest_descriptions_is_read(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.long_ones("agent/AP-30-a", "closed", self.SIX)
        self.read(2, {"state": ["closed"]}, 12_000_000)

    def test_a_full_closed_list_with_every_character_escaped_twice_is_read(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.long_ones("agent/AP-30-a", "closed", self.TWELVE, count=30)
        self.read(2, {"state": ["closed"]}, 24_000_000)

    def test_a_full_list_of_one_branch_of_the_longest_descriptions_is_read(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.long_ones("agent/AP-30-a", "closed", self.SIX)
        self.fake.fill(100, 60)
        self.read(3, {"state": ["all"], "head": ["example-owner:agent/AP-30-a"]}, 12_000_000)
        self.assertEqual(self.fake.gave[1], ["topic"] * len(self.fake.gave[1]))  # the closed page was full of others,
        self.assertLess(self.fake.sizes[1], 1_000_000)  # and small enough for the script of 2455557 to get this far

    def test_every_query_asks_for_the_same_page_the_newest_first(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.fake.fill(100, 60)
        self.fetch()
        self.assertEqual([r["query"]["state"][0] for r in self.fake.requests], ["open", "closed", "all"])
        for request in self.fake.requests:
            with self.subTest(state=request["query"]["state"][0]):
                self.assertEqual([request["query"].get(name) for name in ("per_page", "sort", "direction")],
                                 [[str(self.fetcher.PAGE)], ["updated"], ["desc"]])

    @staticmethod
    def head(handler, **headers):
        handler.send_response(200)
        for name, value in headers.items():
            handler.send_header(name.replace("_", "-"), value)
        handler.end_headers()

    def test_an_answer_at_the_limit_is_read_and_one_byte_more_is_refused(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.fetcher.API_BYTES = 200_000
        for size, line in ((200_000, "read 1 branches"), (200_001, "unreadable (large)")):
            with self.subTest(size=size):
                def answer(handler, body=b"[" + b" " * (size - 2) + b"]"):
                    self.head(handler, Content_Length=str(len(body)))
                    handler.wfile.write(body)
                self.fake.raw = answer
                self.assertEqual(self.fetch(), f"board status: {line}\n")

    def test_an_answer_without_end_is_dropped_just_above_the_limit(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.fetcher.API_BYTES = 1_000_000
        sent, stop = [0], 80_000_000  # the fake stops too, so that a script without a limit fails and does not hang

        def answer(handler):
            self.head(handler)
            while sent[0] < stop:
                handler.wfile.write(b" " * 100_000)
                sent[0] += 100_000
        self.fake.raw = answer
        self.assertEqual(self.fetch(), "board status: unreadable (large)\n")
        self.assertGreater(sent[0], 1_000_000)
        self.assertLess(sent[0], 30_000_000)  # the limit and what the two sockets hold

    def test_an_answer_that_trickles_ends_at_the_runs_deadline(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.fetcher.DEADLINE = 3
        pieces = [0]

        def answer(handler):
            self.head(handler)
            for _ in range(80):  # 8 s, a byte at a time, with gaps far below API_SECONDS
                handler.wfile.write(b" ")
                pieces[0] += 1
                time.sleep(0.1)
        self.fake.raw = answer
        began = time.monotonic()
        printed = self.fetch()
        self.assertLess(time.monotonic() - began, 4.5)
        self.assertEqual(printed, "board status: unreadable (deadline)\n")
        self.assertGreater(pieces[0], 3)

    def test_too_large_has_a_word_of_its_own_and_no_or_a_broken_answer_stays_api(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.fetcher.API_BYTES = 1000

        def body(text, **headers):
            def answer(handler):
                self.head(handler, **headers)
                handler.wfile.write(text)
            return answer

        def error(handler):
            handler.send_response(500)
            handler.end_headers()
        cases = (("large", body(b"[" + b" " * 2000 + b"]"), "large"), ("no answer", lambda handler: None, "api"),
                 ("error 500", error, "api"), ("broken JSON", body(b"[{"), "api"), ("no list", body(b"{}"), "api"),
                 ("cut off", body(b"[", Content_Length="50"), "api"),
                 ("cut off in a chunk", body(b"32\r\n[", Transfer_Encoding="chunked"), "api"))
        for name, answer, word in cases:
            with self.subTest(answer=name), mock.patch.object(FakePulls, "protocol_version", "HTTP/1.1"):
                self.fake.raw = answer
                line = self.fetch().splitlines()[0]  # with warnings on, as here, Python adds one of its own on a 500
                self.assertEqual(line, f"board status: unreadable ({word})")
                self.assertFalse(json.loads((self.state / "columns.json").read_text())["ok"])


class BoardStatusMemory(BoardStatusFixture):
    """AP-69, items 3 and 5: with a page smaller than the project's history no branch gets a wrong column, a new branch
    is not held up by old ones, and no run asks more than three times. `now` is moved, never waited for."""

    DAY = 86400

    def setUp(self):
        super().setUp()
        self.now = time.time()

    def olds(self, count, when_ago=3600, pull=True):
        """`count` branches agent/AP-1xx-old, each in review on its own branch and merged three days ago, with GitHub's
        reference to its pull request's head: pushed at once."""
        numbers = range(100, 100 + count)
        self.sh("checkout", "-q", "-B", "olds", "origin/main", where=self.work)
        (self.work / "board" / "in-review").mkdir(exist_ok=True)
        for number in numbers:
            (self.work / "board" / "in-review" / f"009-AP-{number}.md").write_text("x\n")
        self.sh("add", "-A", where=self.work)
        tree = self.sh("write-tree", where=self.work).strip()
        self.sh("reset", "-q", "--hard", where=self.work)
        date = f"@{int(self.now - when_ago)} +0000"
        refs = []
        with mock.patch.dict(os.environ, GIT_COMMITTER_DATE=date, GIT_AUTHOR_DATE=date):
            for number in numbers:
                commit = self.sh("commit-tree", tree, "-m", str(number), where=self.work).strip()
                refs += [f"{commit}:refs/heads/agent/AP-{number}-old", f"{commit}:refs/pull/{number}/head"]
                self.fake.pull(f"agent/AP-{number}-old", state="closed", merged_ago=3 * self.DAY, now=self.now)
        self.sh("push", "-q", "origin", *refs, where=self.work)

    def run_at(self, after=0):
        """One good run `after` seconds from now: (the columns, the branches it asked about)."""
        before = len(self.fake.requests)
        printed = self.fetch(self.now + after)
        self.assertIn("board status: read ", printed)
        self.asked = self.fake.requests[before:]
        self.lists = self.fake.gave[before:]
        columns = json.loads((self.state / "columns.json").read_text())["columns"]
        return columns, [r["query"]["head"][0].split(":")[1] for r in self.asked if "head" in r["query"]]

    def known(self):
        return json.loads((self.state / "known.json").read_text())["branches"]

    def test_a_branch_whose_closed_pull_request_is_outside_the_page_shows_mains_column(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.fake.pull("agent/AP-30-a", state="closed", merged_ago=3 * self.DAY, now=self.now)
        self.fake.fill(100, 3600, now=self.now)
        self.branch("agent/AP-2-b", {"AP-2": "in-review"})  # it takes this run's question, so AP-30 stays unsettled
        self.sh("push", "-q", "origin", "agent/AP-30-a:refs/pull/1/head", where=self.work)
        columns, asked = self.run_at()
        self.assertNotIn("agent/AP-30-a", self.lists[1])
        self.assertEqual((columns, asked), ({"AP-2": "in-review"}, ["agent/AP-2-b"]))
        columns, asked = self.run_at(300)  # asked now: closed, and merged long ago
        self.assertEqual((columns, asked), ({"AP-2": "in-review"}, ["agent/AP-30-a"]))

    def test_a_new_branch_is_asked_about_before_old_ones(self):
        self.olds(5)
        self.fake.fill(100, 60, now=self.now)
        self.branch("agent/AP-30-new", {"AP-30": "in-progress"}, when=self.now - 60)
        self.assertEqual(self.run_at(), ({"AP-30": "in-progress"}, ["agent/AP-30-new"]))
        self.assertEqual(self.lists[1], ["topic"] * 30)  # none of the old branches is on the page

    def test_a_new_branch_with_an_older_head_commit_is_still_asked_about_first(self):
        self.olds(5)
        self.fake.fill(100, 60, now=self.now)
        self.branch("agent/AP-30-new", {"AP-30": "in-progress"}, when=self.now - 5 * self.DAY)
        self.assertEqual(self.run_at(), ({"AP-30": "in-progress"}, ["agent/AP-30-new"]))

    def test_two_new_branches_are_settled_in_two_runs_and_stay(self):
        self.fake.fill(100, 3600, now=self.now)
        self.branch("agent/AP-30-a", {"AP-30": "in-progress"}, when=self.now - 60)
        self.branch("agent/AP-2-b", {"AP-2": "in-review"}, when=self.now - 120)
        self.assertEqual(self.run_at()[0], {"AP-30": "in-progress"})
        both = {"AP-30": "in-progress", "AP-2": "in-review"}
        self.assertEqual(self.run_at(300)[0], both)
        self.assertEqual(self.run_at(600), (both, []))

    def test_old_branches_are_asked_about_once(self):
        self.olds(3)
        self.fake.fill(100, 3600, now=self.now)
        asked = []
        for number in range(3):
            columns, more = self.run_at(300 * number)
            asked += more
            self.assertEqual(columns, {})
        self.assertEqual(sorted(asked), [f"agent/AP-{n}-old" for n in (100, 101, 102)])
        for number in (3, 4):
            self.assertEqual(self.run_at(300 * number), ({}, []))
            self.assertEqual(len(self.asked), 2)

    def test_no_run_asks_more_than_three_times(self):
        self.olds(40)
        self.fake.fill(100, 3600, now=self.now)
        timer = (HERE.parents[1] / "infra" / "prod-server" / "agent-percent-board-status.timer").read_text()
        runs = 60 // int(re.search(r"^OnUnitActiveSec=(\d+)min$", timer, re.M)[1])
        for number in range(3):
            self.run_at(300 * number)
            self.assertEqual(len(self.asked), 3)
        self.assertLessEqual(len(self.asked) * runs, 36)

    def test_a_remembered_closed_branch_that_is_reopened_counts_whatever_the_clocks_say(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.fake.pull("agent/AP-30-a", state="closed", updated_ago=self.DAY, now=self.now)
        self.fake.fill(100, 3600, now=self.now)
        self.assertEqual(self.run_at(), ({}, ["agent/AP-30-a"]))
        self.fake.pulls.clear()
        self.fake.pull("agent/AP-30-a", updated_ago=600, now=self.now)  # GitHub's clock is more than 5 minutes behind
        self.assertEqual(self.run_at(300), ({"AP-30": "in-review"}, []))

    def test_a_remembered_branch_whose_pull_request_is_on_the_closed_page_is_judged_by_the_page(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.fake.fill(100, 3600, now=self.now)
        self.assertEqual(self.run_at(), ({"AP-30": "in-review"}, ["agent/AP-30-a"]))
        self.fake.pull("agent/AP-30-a", state="closed", updated_ago=600, now=self.now)  # the clock as above
        self.assertEqual(self.run_at(300), ({}, []))
        self.assertIn("agent/AP-30-a", self.lists[1])

    def test_a_memory_older_than_the_page_reaches_is_asked_again(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.fake.fill(100, 3600, now=self.now)
        self.assertEqual(self.run_at(), ({"AP-30": "in-review"}, ["agent/AP-30-a"]))
        later = self.now + self.DAY  # the job was down for a day, in which the branch was merged and 40 more were closed
        self.fake.pull("agent/AP-30-a", state="closed", merged_ago=12 * 3600, now=later)
        self.fake.fill(40, 3600, now=later)
        self.assertEqual(self.run_at(self.DAY), ({}, ["agent/AP-30-a"]))
        self.assertNotIn("agent/AP-30-a", self.lists[1])

    def test_a_full_page_with_an_entry_of_no_usable_time_reaches_nothing(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.fake.fill(100, 3600, now=self.now)
        self.run_at()
        self.fake.filler[0]["updated_at"] = "zz"  # text, so it sorts first and is on the page
        self.assertEqual(self.run_at(300), ({"AP-30": "in-review"}, ["agent/AP-30-a"]))

    def test_with_a_full_open_list_a_branch_missing_from_it_is_asked_about(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.fake.pull("agent/AP-30-a", state="closed", updated_ago=60, now=self.now)
        self.fake.pull("agent/AP-30-a", updated_ago=self.DAY, now=self.now)
        self.fake.fill(30, 3600, state="open", now=self.now)
        self.assertEqual(self.run_at(), ({"AP-30": "in-review"}, ["agent/AP-30-a"]))
        self.assertNotIn("agent/AP-30-a", self.lists[0])
        self.assertIn("agent/AP-30-a", self.lists[1])

    def test_with_a_full_open_list_a_remembered_open_branch_that_was_closed_ends(self):
        for name, ago in (("after the last run", 0), ("by a clock three minutes behind", 480)):
            with self.subTest(closed=name):
                self.fake.pulls.clear()
                self.fake.filler.clear()
                (self.state / "known.json").unlink(missing_ok=True)
                self.branch("agent/AP-30-a", {"AP-30": "in-review"})
                self.fake.pull("agent/AP-30-a", updated_ago=self.DAY, now=self.now)
                self.fake.fill(30, 3600, state="open", now=self.now)
                self.assertEqual(self.run_at(), ({"AP-30": "in-review"}, ["agent/AP-30-a"]))
                self.fake.pulls.clear()
                self.fake.pull("agent/AP-30-a", state="closed", updated_ago=ago, now=self.now + 300)
                self.assertEqual(self.run_at(300), ({}, ["agent/AP-30-a"]))

    def test_a_remembered_merge_ends_after_90_minutes(self):
        self.branch("agent/AP-30-a", {"AP-30": "done"})
        self.fake.pull("agent/AP-30-a", state="closed", merged_ago=3600, now=self.now)
        self.fake.fill(100, 1800, now=self.now)
        self.assertEqual(self.run_at(), ({"AP-30": "in-review"}, ["agent/AP-30-a"]))
        self.fake.filler.clear()
        self.fake.fill(100, 3000, now=self.now)  # the same page, reaching back beyond the first run
        self.assertEqual(self.run_at(29 * 60), ({"AP-30": "in-review"}, []))
        self.assertEqual(self.run_at(31 * 60), ({}, []))

    def test_a_remembered_branch_without_a_pull_request_ends_after_seven_days(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-progress"}, when=self.now - 7 * self.DAY + 600)
        self.fake.fill(100, 3600, now=self.now)
        self.assertEqual(self.run_at(), ({"AP-30": "in-progress"}, ["agent/AP-30-a"]))
        self.assertEqual(self.run_at(900), ({}, []))

    def test_a_forks_pull_request_with_the_same_commit_does_not_hide_a_branch(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-progress"})
        self.sh("push", "-q", "origin", "agent/AP-30-a:refs/pull/77/head", where=self.work)
        self.fake.fill(100, 3600, now=self.now)
        self.assertEqual(self.run_at(), ({"AP-30": "in-progress"}, ["agent/AP-30-a"]))

    def test_an_entry_that_is_dropped_still_fills_the_page(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.fake.pull("agent/AP-30-a", state="closed", merged_ago=3 * self.DAY, now=self.now)
        self.fake.fill(30, 3600, now=self.now)
        self.fake.filler[5]["head"] = None
        self.assertEqual(self.run_at(), ({}, ["agent/AP-30-a"]))

    def test_references_of_pull_requests_are_no_branches(self):
        self.sh("push", "-q", "origin", "HEAD:refs/pull/7/head", where=self.work)
        self.assertEqual(self.fetch(), "board status: read 0 branches\n")
        self.assertEqual(self.fake.requests, [])

    def test_what_is_not_sound_in_the_memory_is_asked_again(self):
        """Every entry here says that the branch has no pull request, which would show it; the interface says closed."""
        name, now = "agent/AP-30-a", int(self.now)
        self.branch(name, {"AP-30": "in-review"})
        self.fake.pull(name, state="closed", merged_ago=3 * self.DAY, now=self.now)
        self.fake.fill(100, 3600, now=self.now)
        whole = lambda entry, version=1: json.dumps({"version": version, "branches": {name: entry}})
        entries = {"another version": whole(["none", None, now], 2), "too large": whole(["none", None, now]) + " " * 300_000,
                   "no map": "[1]", "branches no map": '{"version": 1, "branches": ["agent/AP-30-a"]}',
                   "nested without end": "[" * 200_000, "an entry of another type": whole("none"),
                   "an entry that is a number": whole(7),
                   "an entry too short": whole(["none", None]), "a state of another word": whole(["merged", now, now]),
                   "a state of another type": whole([["open"], None, now]),
                   "a merge time as text": whole(["closed", "x", now]), "a merge time as a truth": whole(["closed", True, now]),
                   "a merge time from the future": whole(["closed", now + self.DAY, now]),
                   "a merge time out of range": whole(["closed", 10 ** 400, now]),
                   "a time as text": whole(["none", None, "x"]), "no time": whole(["none", None, None]),
                   "a time that is not a number": whole(["none", None, float("nan")]),
                   "a time without end": whole(["none", None, float("inf")]),
                   "a time out of range": whole(["none", None, 10 ** 400]),
                   "a merge time far below zero": whole(["closed", -10 ** 400, now]), "a time from the future": whole(["none", None, now + self.DAY])}
        self.state.mkdir(parents=True)
        for case, text in entries.items():
            with self.subTest(memory=case):
                (self.state / "known.json").write_text(text)
                self.assertEqual(self.run_at(), ({}, [name]))
                self.assertEqual(self.known(), {name: ["closed", int(self.now - 3 * self.DAY), now]})
        (self.state / "known.json").write_text(whole(["none", None, now]))
        self.assertEqual(self.run_at(), ({"AP-30": "in-review"}, []))  # a sound one is believed: the cases above bite

    def test_the_memory_is_small_private_and_loses_branches_that_are_gone(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-review"}, when=self.now - 60)
        self.branch("agent/AP-2-b", {"AP-2": "in-review"}, when=self.now - 120)
        self.run_at()
        self.assertEqual(set(self.known()), {"agent/AP-30-a", "agent/AP-2-b"})
        self.assertEqual((self.state / "known.json").stat().st_mode & 0o777, 0o600)
        with mock.patch.object(self.fetcher, "KNOWN_MAX", 1):
            self.run_at()
        self.assertEqual(set(self.known()), {"agent/AP-30-a"})  # the newest
        self.delete("agent/AP-30-a")
        self.run_at()
        self.assertEqual(set(self.known()), {"agent/AP-2-b"})
        run = self.fetcher.Run(self.state, "", "", REPOSITORY, self.now)
        longest = {f"agent/AP-{n:06d}-{'x' * 60}": ["closed", self.now, int(self.now)] for n in range(1200)}
        self.assertTrue(all(map(self.fetcher.BRANCH.fullmatch, longest)))
        run.remember(longest)
        self.assertEqual(run.memory(), dict(list(longest.items())[:1000]))  # as many as are kept can be read again


class BoardStatusAgree(BoardStatusFixture):
    """Check F (AP-61, DoD 6): the export and the page's /board show the same columns from the same file."""

    def test_the_export_and_the_page_agree_and_without_the_file_the_export_says_main(self):
        self.branch("agent/AP-30-a", {"AP-30": "in-progress"})
        self.branch("agent/AP-2-b", {"AP-2": "done"})
        self.fetch()
        tool = [sys.executable, str(self.root / "tools" / "board.py"), "--root", str(self.root), "export"]
        statuses = str(self.state / "columns.json")
        out = self.scratch / "board.json"
        subprocess.run([*tool, "--out", str(out), "--statuses", statuses], check=True, capture_output=True)
        filed = json.loads(out.read_text())
        printed = json.loads(subprocess.run([*tool, "--out", "-", "--statuses", statuses], check=True,
                                            capture_output=True, text=True).stdout)
        page = self.shown("done=1")
        for data in (filed, printed):
            self.assertEqual({t["key"]: t["status"] for t in data["tickets"]}, page)
            self.assertEqual(data["statuses"]["source"], "branches")
        self.assertEqual(page["AP-2"], "in-review")
        self.assertEqual(printed["queue"][:3], ["AP-15", "AP-2", "AP-8"])  # in review first, then in progress
        plain = json.loads(subprocess.run([*tool, "--out", "-"], check=True, capture_output=True, text=True).stdout)
        self.assertEqual(plain["statuses"], {"source": "main", "age": None})
        self.assertEqual({t["key"]: t["status"] for t in plain["tickets"]}["AP-30"], "backlog")


class BoardStatusShape(BoardStatusFixture):
    """Check G (AP-61, DoD 7) and the decision's condition 4: what the fetcher may send, statically and on the wire."""

    def test_the_fetcher_has_no_push_no_gh_no_login_and_no_token(self):
        source = FETCHER.read_text()
        for word in (r"\bpush\b", r"\bgh\b", r"(?i)authorization", r"(?i)token", r"(?i)password"):
            self.assertNotRegex(source, word)
        lines = [line for line in source.splitlines() if re.search(r"(?i)credential", line)]
        self.assertEqual(len(lines), 1, "credential appears only where it is cleared")
        self.assertIn('["git", "-c", "credential.helper=", ', lines[0])
        self.assertEqual(re.findall(r'"User-Agent": (\w+)', source), ["USER_AGENT"])
        self.assertIn('USER_AGENT = "agent-percent-board-status"', source)
        self.assertEqual(source.count("urllib.request.Request("), 1)
        self.assertEqual(source.count('f"{self.api}/pulls?{query}", method="GET"'), 1)

    def test_every_request_is_one_get_of_the_template_with_no_login(self):
        self.fake.filler = [{"head": {"ref": "agent/AP-500-x", "repo": {"full_name": REPOSITORY}}, "state": "closed",
                             "merged_at": None}] * 100
        self.branch("agent/AP-30-a", {"AP-30": "in-review"})
        self.fetch()
        self.assertEqual(len(self.fake.requests), 3)
        for request in self.fake.requests:
            self.assertEqual((request["method"], request["path"], request["body"]),
                             ("GET", f"/repos/{REPOSITORY}/pulls", 0))
            self.assertNotIn("authorization", request["headers"])
            self.assertNotIn("cookie", request["headers"])
            self.assertEqual(request["headers"]["user-agent"], "agent-percent-board-status")
            self.assertLessEqual(set(request["query"]), {"state", "sort", "direction", "per_page", "head"})


class BoardStatusPath(BoardStatusFixture):
    """Check B (ii) (AP-61, DoD 2): from a pushed move to the answer of /board over the page's own server."""

    def test_a_pushed_move_reaches_the_page_well_inside_15_minutes(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        page = type("Page", (serve.Page,), {"results": Path(folder.name), "timeout": 0.5,
                                            "presence": serve.Presence(Path(folder.name), every=0.05, story_for=0.3)})
        threading.Thread(target=page.presence.run, daemon=True).start()
        server = serve.server(page, 0)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        timer = (HERE.parents[1] / "infra" / "prod-server" / "agent-percent-board-status.timer").read_text()
        every = int(re.search(r"^OnUnitActiveSec=(\d+)min$", timer, re.M)[1]) * 60 + int(
            re.search(r"^AccuracySec=(\d+)s$", timer, re.M)[1])
        for number, (key, column) in enumerate((("AP-30", "in-progress"), ("AP-2", "in-review"), ("AP-12", "in-review"))):
            began = time.monotonic()
            self.branch(f"agent/{key}-move", {key: column})
            pushed = time.monotonic()
            self.fetch()
            fetched = time.monotonic()
            board_page._kept.update(data=None, at=None, tried=None, stale=False)
            line = http.client.HTTPConnection(*server.server_address, timeout=10)
            self.addCleanup(line.close)
            line.request("GET", "/board", headers={"Host": "127.0.0.1"})
            items = json.loads(line.getresponse().read())["items"]
            self.assertEqual({i["key"]: i["status"] for i in items}[key], column)
            shown = time.monotonic()
            projected = every + (fetched - pushed) + board_page.CACHE + (shown - fetched)
            print(f"\nB(ii) run {number + 1}: push {pushed - began:.2f} s, fetcher {fetched - pushed:.2f} s, "
                  f"page {shown - fetched:.2f} s; with the timer's {every} s and the cache's {board_page.CACHE} s: "
                  f"{projected:.0f} s of 900", file=sys.stderr)
            self.assertLess(projected, 900)


LAB_NODE = r"""
const vm = require("vm"), fs = require("fs");
const html = fs.readFileSync(process.argv[1], "utf8");
const blocks = html.split("<script>").map(b => b.split("</script>")[0]);
// The Lab's list and AP-25's development block, which hands the list its /dev-state answers (AP-60); neither is started
// unless a step says so.
const code = blocks.find(b => b.includes("function startLab()")) + "\n" + blocks.find(b => b.includes("function startDev()"));
const created = [], requests = [], timers = [], ids = {}, pending = [];
let clock = 0, hidden = false;
class Part {
  constructor(tag, track = true) {
    if (track) created.push(tag);
    Object.assign(this, { tag, children: [], dataset: {}, className: "", hidden: false, listeners: {}, open: false, checked: false, attrs: {} });
    this.text = "";
  }
  set textContent(value) { this.text = String(value); this.children = []; }
  get textContent() { return this.text; }
  set innerHTML(value) { for (const m of String(value).matchAll(/<(\w+)/g)) created.push(m[1]); this.text = String(value); }
  append(...c) { this.children.push(...c); }
  replaceChildren(...c) { this.children = c; this.text = ""; }
  addEventListener(name, f) { (this.listeners[name] ||= []).push(f); }
  fire(name) { (this.listeners[name] || []).forEach(f => f()); }
  setAttribute(name, value) { this.attrs[name] = String(value); }
  getAttribute(name) { return Object.hasOwn(this.attrs, name) ? this.attrs[name] : null; }
}
const flat = n => typeof n === "string" ? n : n.text + n.children.map(flat).join(" ");
const context = { document: { getElementById: id => ids[id] ||= new Part(id, false), createElement: t => new Part(t),
    querySelector: () => ({ hidden: false }), addEventListener() {}, get hidden() { return hidden; } },
  setTimeout: (f, ms) => { timers.push({ f, ms }); return 0; }, console,
  fetch: async url => {
    requests.push(url);
    const r = pending.shift();
    if (!r || r.throw) throw new TypeError("network");
    return { ok: r.status === 200, status: r.status, json: async () => { if (r.text !== undefined) throw new SyntaxError("not json"); return r.body; } };
  } };
vm.createContext(context);
vm.runInContext(code + "\nglobalThis.labNow = () => globalThis.__clock; globalThis.__clock = 0;" +
                 "\nglobalThis.labClock = () => globalThis.__mono; globalThis.__mono = 0;", context);
const settle = async () => { for (let i = 0; i < 20; i++) await new Promise(r => setImmediate(r)); };
// AP-60: a ticket is a tr.b-row of seven cells followed by its tr.b-more, the detail row (meta line, links, texts).
const part = c => typeof c === "string" ? c : { tag: c.tag, cls: c.className, text: c.text, attrs: c.attrs, parts: c.children.map(part) };
const rows = list => {
  const all = ids[list] ? ids[list].children : [], out = [];
  all.forEach((tr, i) => {
    if (!/\bb-row\b/.test(tr.className)) return;
    const more = all[i + 1], [cell] = more.children, [meta, links, text] = cell.children, button = tr.children[3].children[0];
    out.push({ cls: tr.className, tag: tr.tag, moreTag: more.tag, moreCls: more.className, moreId: more.id || "",
               open: !more.hidden, colspan: cell.getAttribute("colspan"),
               expanded: button.getAttribute("aria-expanded"), controls: button.getAttribute("aria-controls"),
               cells: tr.children.map(c => flat(c).trim()), parts: tr.children.map(part), meta: flat(meta),
               links: links.children.filter(c => typeof c !== "string").map(c => ({ text: c.text, href: c.href, rel: c.rel })), more: flat(text) });
  });
  return out;
};
const id = name => ids[name] ||= new Part(name, false);
const look = () => ({ state: id("board-state").text, list: rows("board-list"), closed: rows("board-closed"),
  closedTitleHidden: id("board-closed-title").hidden, closedFrameHidden: id("board-closed-frame").hidden,
  count: id("board-count").text, requests: requests.slice(), created: created.slice(),
  timers: timers.map(t => t.ms) });
(async () => {
  const out = [];
  for (const step of JSON.parse(fs.readFileSync(0, "utf8"))) {
    pending.push(...(step.respond || []));
    if (step.clock !== undefined) context.__clock = step.clock;
    if (step.mono !== undefined) context.__mono = step.mono;
    if (step.do === "value") { out.push(JSON.parse(JSON.stringify(vm.runInContext(step.expr, context)))); continue; }
    if (step.hidden !== undefined) hidden = step.hidden;
    if (step.do === "start") vm.runInContext("startLab()", context);
    if (step.do === "tick") { const t = timers.shift(); if (t) t.f(); }
    if (step.do === "open") { const tr = ids["board-list"].children.concat(ids["board-closed"].children)
      .find(tr => /\bb-row\b/.test(tr.className) && tr.children[1].text === step.key); tr.children[3].children[0].fire("click"); }
    if (step.do === "dev") { context.__answer = step.answer; vm.runInContext("labDev(globalThis.__answer)", context); }
    if (step.do === "devread") vm.runInContext("devRead()", context);
    if (step.do === "check") { ids["board-done"].checked = step.on; ids["board-done"].fire("change"); }
    await settle();
    out.push(JSON.parse(JSON.stringify(look())));
  }
  console.log(JSON.stringify(out));
})();
"""


class LabPage(unittest.TestCase):
    """The Lab list's script, run by node with a hand-made DOM and a scripted fetch: no browser, no server. These checks
    fail when node is missing: a runner without it must not make them silently absent."""

    PAGE = HERE.parent / "web" / "live" / "index.html"
    BAD = "<img src=x onerror=alert(1)>"
    ITEM = {"kind": "ticket", "key": "AP-1", "title": "One", "type": "Task", "side": "product", "priority": "P2",
            "status": "todo", "rank": 1, "blocked_by": [], "blocked_by_request": False,
            "file": "board/todo/001-AP-1.md", "kitchen": "runs/AP-1"}

    def item(self, **fields):
        return {**self.ITEM, **fields}

    def play(self, steps):
        self.assertIsNotNone(shutil.which("node"), "node is needed for the Lab page's checks")
        done = subprocess.run(["node", "-e", LAB_NODE, str(self.PAGE)], input=json.dumps(steps), capture_output=True,
                              text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr[-400:])
        return json.loads(done.stdout)

    def listing(self, *items, **more):
        return {"status": 200, "body": {"items": list(items), "stale": False, "now": 100.0, "fetched": 100.0,
                                        "statuses": {"source": "branches", "age": 30}, **more}}

    def test_a_title_with_markup_is_text_and_a_comment_with_a_link_is_text(self):
        titles = [self.BAD, "</details><script>x</script>"]
        text = {"status": 200, "body": {"key": "AP-1", "problem": self.BAD, "related": "", "definition_of_done": [
            {"done": True, "text": "</script>"}], "comments": "[x](javascript:alert(1))"}}
        seen = self.play([{"do": "start", "respond": [self.listing(self.item(title=titles[0]), self.item(key="AP-2", title=titles[1]))]},
                          {"do": "open", "key": "AP-1", "respond": [text]}])[-1]
        self.assertEqual([row["cells"][3] for row in seen["list"]], titles)  # AP-60: the title is the fourth cell
        self.assertEqual(seen["requests"], ["/board", "/board?key=AP-1"])
        self.assertTrue(set(seen["created"]) <= {"tr", "td", "button", "li", "span", "div", "p", "a", "h3", "ul"}, seen["created"])
        self.assertIn("javascript:alert(1)", seen["list"][0]["more"])  # as written, as text
        self.assertIn("[x] </script>", seen["list"][0]["more"])
        self.assertEqual([link["href"] for row in seen["list"] for link in row["links"]],
                         ["https://github.com/trivox-and-ai/agent-percent/blob/main/board/todo/001-AP-1.md",
                          "https://github.com/trivox-and-ai/agent-percent/tree/main/runs/AP-1"] * 2)
        self.assertTrue(all(link["rel"] == "noopener noreferrer" for row in seen["list"] for link in row["links"]))

    def test_a_link_is_made_only_from_a_file_and_a_kitchen_of_the_right_shape(self):
        odd = self.item(file="board/todo/001-AP-1.md/../../../x", kitchen="runs/AP-1/../..")
        wrong = self.item(key="AP-2", file="javascript:alert(1)", kitchen="https://example.org/x")
        seen = self.play([{"do": "start", "respond": [self.listing(odd, wrong)]}])[-1]
        self.assertEqual([row["links"] for row in seen["list"]], [[], []])

    def test_the_list_is_shown_as_received_with_its_rank_and_marks_only_what_is_in_work(self):
        items = [self.item(key="AP-9", status="in-review", priority="P4"), self.item(key="AP-3", status="in-progress"),
                 self.item(key="AP-7", blocked_by=["AP-30"], blocked_by_request=True, side="", priority="P1"),
                 self.item(key="AP-2", blocked_by=["javascript:1"]), self.item(key="AP-8", status="backlog")]
        seen = self.play([{"do": "start", "respond": [self.listing(*items)]}])[-1]
        self.assertEqual([row["cells"][1] for row in seen["list"]], ["AP-9", "AP-3", "AP-7", "AP-2", "AP-8"])  # not sorted
        self.assertEqual([row["cells"][0] for row in seen["list"]], ["1", "2", "3", "4", "5"])
        self.assertEqual([row["cells"][6] for row in seen["list"]],
                         ["in review", "in progress", "blocked by AP-30, a request", "", ""])
        self.assertEqual([("b-work" in row["cls"]) for row in seen["list"]], [True, True, False, False, False])
        for row in seen["list"]:  # a line (AP-60): rank, key, type, title, priority, side, work
            self.assertEqual(len(row["cells"]), 7)
        cells = seen["list"][2]["cells"]
        self.assertEqual([cells[2], cells[5], cells[4]], ["Task", "no epic", "P1"])
        self.assertEqual(seen["state"], "")
        self.assertNotIn("nothing", seen["state"].lower())

    def test_a_failed_or_stale_answer_keeps_the_list_and_never_clears_or_reloads(self):
        good = self.listing(self.item(), self.item(key="AP-2"))
        for name, bad in (("a 404 of the stand-in", {"status": 404, "text": "Not found"}),
                          ("an answer that is not JSON", {"status": 200, "text": "<html>"}),
                          ("an updating answer", {"status": 200, "body": {"updating": True}}),
                          ("a 503", {"status": 503, "text": ""}), ("no connection", {"throw": True}),
                          ("an answer without items", {"status": 200, "body": {"error": "x"}})):
            with self.subTest(failure=name):
                seen = self.play([{"do": "start", "respond": [good], "clock": 1000},
                                  {"do": "tick", "respond": [bad], "clock": 66000},
                                  {"do": "tick", "respond": [self.listing(self.item(key="AP-5"))], "clock": 90000}])
                self.assertEqual([row["cells"][1] for row in seen[0]["list"]], ["AP-1", "AP-2"])
                self.assertEqual([row["cells"][1] for row in seen[1]["list"]], ["AP-1", "AP-2"], name)
                self.assertIn("could not be read", seen[1]["state"])
                self.assertIn("65 s old", seen[1]["state"])
                self.assertEqual([row["cells"][1] for row in seen[2]["list"]], ["AP-5"])
                self.assertEqual(seen[2]["state"], "")

    def test_a_row_names_its_column_from_the_overlaid_answer(self):
        """AP-61, condition 6: AP-1 and AP-2 as the page's /board gives them over a board with pushed moves."""
        fixture = BoardStatusFixture("run")
        fixture.setUp()
        try:
            fixture.branch("agent/AP-30-a", {"AP-30": "in-progress"})
            fixture.branch("agent/AP-2-b", {"AP-2": "in-review"})
            fixture.fetch()
            board_page._kept.update(data=None, at=None, tried=None, stale=False)
            answer = board_page.board_answer("", 1000.0)[1]
        finally:
            fixture.doCleanups()
        seen = self.play([{"do": "start", "respond": [{"status": 200, "body": answer}]}])[-1]
        cells = {row["cells"][1]: row["cells"][6] for row in seen["list"]}
        self.assertEqual((cells["AP-30"], cells["AP-2"]), ("in progress", "in review"))
        self.assertEqual(seen["state"], "")

    def test_without_the_branches_columns_the_list_says_that_statuses_may_lag(self):
        lag = "Ticket statuses may lag: only merged moves are shown just now."
        for name, statuses in (("main", {"source": "main", "age": None}), ("missing", None), ("odd", {"source": "x"})):
            with self.subTest(statuses=name):
                listing = self.listing(self.item(status="in-review"))
                if statuses is None:
                    del listing["body"]["statuses"]
                else:
                    listing["body"]["statuses"] = statuses
                seen = self.play([{"do": "start", "respond": [listing]}])[-1]
                self.assertEqual(seen["state"], lag)
                self.assertEqual(len(seen["list"]), 1)
        stale = self.listing(self.item(), stale=True, now=500.0, fetched=300.0, statuses={"source": "main", "age": None})
        seen = self.play([{"do": "start", "respond": [stale]}])[-1]
        self.assertIn("3 min old", seen["state"])
        self.assertTrue(seen["state"].endswith(lag))
        self.assertIn("const LAB_LAG = " + json.dumps(lag) + ";", self.PAGE.read_text())

    def test_a_stale_list_from_the_server_is_shown_with_its_age(self):
        seen = self.play([{"do": "start", "respond": [self.listing(self.item(), stale=True, now=500.0, fetched=300.0)]}])[-1]
        self.assertEqual(len(seen["list"]), 1)
        self.assertIn("3 min old", seen["state"])  # 200 s on the server's clock

    def test_a_first_failure_says_so_and_a_later_success_clears_it(self):
        seen = self.play([{"do": "start", "respond": [{"status": 404, "text": "x"}]},
                          {"do": "tick", "respond": [self.listing(self.item())]}])
        self.assertEqual((seen[0]["list"], seen[0]["state"]), ([], "The board could not be read just now."))
        self.assertEqual((len(seen[1]["list"]), seen[1]["state"]), (1, ""))

    def test_done_and_cancelled_are_off_at_first_and_come_with_the_switch(self):
        closed = [self.item(key="AP-4", status="done"), self.item(key="AP-6", status="cancelled")]
        seen = self.play([{"do": "start", "respond": [self.listing(self.item())]},
                          {"do": "check", "on": True, "respond": [self.listing(self.item(), *closed)]},
                          {"do": "check", "on": False, "respond": [self.listing(self.item())]}])
        self.assertEqual(seen[0]["requests"], ["/board"])
        self.assertEqual((seen[0]["closed"], seen[0]["closedTitleHidden"]), ([], True))
        self.assertEqual(seen[1]["requests"][-1], "/board?done=1")
        self.assertEqual([row["cells"][1] for row in seen[1]["closed"]], ["AP-4", "AP-6"])
        self.assertEqual([row["cells"][6] for row in seen[1]["closed"]], ["done", "cancelled"])
        self.assertEqual((seen[1]["closedTitleHidden"], seen[1]["count"]), (False, "(2)"))
        self.assertEqual(len(seen[1]["list"]), 1)
        self.assertEqual((seen[2]["requests"][-1], seen[2]["closed"]), ("/board", []))

    def test_it_reads_again_by_itself_only_while_shown_and_a_ticket_left_open_stays_open(self):
        first = self.listing(self.item(), self.item(key="AP-2"))
        text = {"status": 200, "body": {"key": "AP-2", "problem": "p", "related": "", "definition_of_done": [], "comments": ""}}
        seen = self.play([{"do": "start", "respond": [first]},
                          {"do": "open", "key": "AP-2", "respond": [text]},
                          {"do": "tick", "respond": [self.listing(self.item(key="AP-0"), self.item(key="AP-2")), text]},
                          {"do": "tick", "hidden": True},
                          {"do": "tick", "hidden": False, "respond": [self.listing(self.item())]}])
        self.assertTrue(all(ms <= 30000 for ms in seen[0]["timers"]) and seen[0]["timers"])
        self.assertEqual(len(seen[2]["timers"]), 1)  # armed again after a read
        self.assertEqual([row["open"] for row in seen[2]["list"]], [False, True])
        self.assertIn("p", seen[2]["list"][1]["more"])
        self.assertEqual(len(seen[3]["requests"]), len(seen[2]["requests"]))  # hidden tab: no read
        self.assertEqual(len(seen[4]["requests"]), len(seen[2]["requests"]) + 1)
        self.assertEqual(len(seen[4]["timers"]), 1)


# AP-60: the Lab's backlog as a table (runs/AP-60/04-plan.md with 06- and 09-plan-decision.md). Static checks of the
# page's markup and styles, then the renderer run by node with the hand-made DOM above, then the contract with AP-25's
# real writer. Every check here was seen to fail: runs/AP-60/seen_to_fail.py.
TYPE_COLOURS = {"story": "#5fcf6f", "task": "#5aa9ff", "bug": "#ff5f56", "epic": "#b98cff"}  # condition 9


def css_rules(page):
    """[(selector, {property: value}, inside a media rule)] of the page's one <style>, in order."""
    style = page.split("<style>")[1].split("</style>")[0]
    found, depth, start, media = [], 0, 0, False
    for at, char in enumerate(style):
        if char == "{":
            head = style[start:at].strip()
            if head.startswith("@media"):
                media = True
            else:
                selector = head
            depth += 1
            start = at + 1
        elif char == "}":
            depth -= 1
            if depth == 0 and media and not style[start:at].strip():
                media = False
            elif style[start:at].strip() or depth >= 0:
                body = style[start:at]
                if not body.strip().startswith("@") and "{" not in body:
                    declarations = dict((name.strip(), value.strip()) for name, _, value in
                                        (part.partition(":") for part in body.split(";") if ":" in part))
                    found.append((selector, declarations, depth > 0))
                if depth == 0:
                    media = False
            start = at + 1
    return found


def css_top(page, selector):
    """The declarations of the top-level rules whose selector list holds `selector` exactly, merged in order."""
    merged = {}
    for selectors, declarations, media in css_rules(page):
        if not media and selector in [part.strip() for part in selectors.split(",")]:
            merged.update(declarations)
    return merged


def luminance(colour):
    value = colour.lstrip("#")
    channels = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(one, two):
    high, low = sorted((luminance(one), luminance(two)), reverse=True)
    return (high + 0.05) / (low + 0.05)


class LabTable(unittest.TestCase):
    """The view bar, the table, the widths and the colours, read from the page as it is served (checks A, B, E, G and
    conditions 2, 3 and 9, static part)."""

    @classmethod
    def setUpClass(cls):
        cls.page = (HERE.parent / "web" / "live" / "index.html").read_text()
        start = cls.page.index('<section data-screen="lab">')
        cls.lab = cls.page[start:cls.page.index("</section>", start)]

    def variables(self):
        found = {}
        for selector in (":root", "#board"):
            found.update({name: value for name, value in css_top(self.page, selector).items() if name.startswith("--")})
        return found

    def resolve(self, value):
        variables = self.variables()
        while value.startswith("var("):
            value = variables[value[4:-1].strip()]
        return value.lower()

    def test_a_the_view_bar_names_the_backlog_and_comes_right_before_the_board(self):
        self.assertRegex(self.lab, r'<div id="lab-views">\s*<h3 id="lab-view">Backlog</h3>\s*</div>\s*<div id="board">')
        self.assertEqual(self.page.count('id="lab-views"'), 1)
        self.assertLess(self.lab.index('id="dev"'), self.lab.index('id="lab-views"'))
        self.assertLess(self.lab.index('id="lab-agents"'), self.lab.index('id="lab-views"'))
        self.assertEqual(len(re.findall(r"<nav\b", self.page)), 1)
        rules = [selectors for selectors, _, _ in css_rules(self.page) if "lab-views" in selectors]
        self.assertTrue(rules)
        for selectors in rules:
            for selector in selectors.split(","):
                self.assertTrue(selector.strip().startswith("#lab-views"), selector)

    def test_b_the_board_is_two_tables_with_the_seven_columns_in_order(self):
        heads = re.findall(r"<thead><tr>(.*?)</tr></thead>", self.lab)
        self.assertEqual(len(heads), 2)  # the open tickets, and the done and cancelled ones
        for head in heads:
            self.assertEqual(re.findall(r"<th[^>]*>([^<]*)</th>", head), ["#", "Key", "Type", "Title", "Priority", "Side", "Work"])
            self.assertEqual(re.findall(r'<th scope="col" class="b-wide">(\w+)</th>', head), ["Priority", "Side"])
        self.assertEqual(len(re.findall(r'<tbody id="board-list"></tbody>', self.lab)), 1)
        self.assertEqual(len(re.findall(r'<tbody id="board-closed"></tbody>', self.lab)), 1)
        for colgroup in re.findall(r"<colgroup>(.*?)</colgroup>", self.lab):
            self.assertEqual(len(re.findall(r"<col\b", colgroup)), 7)
        table = css_top(self.page, "#board .b-table")
        self.assertEqual((table.get("table-layout"), table.get("width")), ("fixed", "100%"))
        self.assertEqual(css_top(self.page, "#board .b-frame").get("overflow-x"), "auto")

    def test_c3_the_lab_is_64rem_wide_and_the_cv_keeps_46rem(self):
        self.assertEqual(css_top(self.page, 'section[data-screen="lab"]').get("max-width"), "64rem")
        self.assertEqual(css_top(self.page, 'section[data-screen="cv"]').get("max-width"), "46rem")

    def test_e_the_type_colours_are_the_named_ones_and_meet_the_contrast(self):
        variables = self.variables()
        for kind, colour in TYPE_COLOURS.items():
            with self.subTest(type=kind):
                self.assertEqual(variables.get(f"--t-{kind}", "").lower(), colour)
        rows = {"ordinary row": self.resolve("var(--ground)"), "panel": self.resolve("var(--panel)"),
                "row in work": self.resolve(css_top(self.page, "#board .b-row.b-work")["background"])}
        for kind in TYPE_COLOURS:
            word = self.resolve(css_top(self.page, f"#board .b-{kind}")["color"])
            mark = css_top(self.page, f"#board .b-mark.b-{kind}")
            self.assertEqual(mark.get("background"), "currentColor")  # the mark is the word's colour
            for name, background in rows.items():
                with self.subTest(type=kind, background=name):
                    self.assertGreaterEqual(contrast(word, background), 4.5)  # the type word, and the mark (3:1) with it
        self.assertEqual(css_top(self.page, "#board .b-mark").get("border"), "1px solid currentColor")

    def test_g_a_row_in_work_has_its_own_background_and_an_edge_mark(self):
        edge = css_top(self.page, "#board .b-row.b-work > td:first-child").get("box-shadow", "")
        found = re.fullmatch(r"inset (\d+)px 0 0 (var\(--[a-z-]+\))", edge)
        self.assertIsNotNone(found, edge)
        self.assertGreaterEqual(int(found[1]), 3)
        ground = self.resolve("var(--ground)")
        self.assertGreaterEqual(contrast(self.resolve(found[2]), ground), 3)
        self.assertNotEqual(self.resolve(css_top(self.page, "#board .b-row.b-work")["background"]), ground)


def devstate_tests():
    """AP-25's own tests as a module, for its fixture `World` (condition 17); loaded under a name of its own."""
    path = HERE.parents[1] / "tools" / "tests" / "test_devstate.py"
    spec = importlib.util.spec_from_file_location("ap60_test_devstate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class LabWork(unittest.TestCase):
    """The ticket in work, its type and its row (checks C, F, G, H and I; conditions 5, 14 to 18), run by node."""

    PAGE, ITEM = LabPage.PAGE, LabPage.ITEM
    item, play, listing = LabPage.item, LabPage.play, LabPage.listing

    @staticmethod
    def agent(name, *jobs, at_work=True):
        return {"name": name, "at_work": at_work, "work": [{"ticket": key, "stage": stage} for key, stage in jobs]}

    @staticmethod
    def dev(*agents, state="working", age=0):
        return {"age": age, "state": {"state": state, "agents": list(agents)}}

    @staticmethod
    def work(row):
        """The Work cell's lines, as shown."""
        return [part["text"] for part in row["parts"][6]["parts"]]

    def board(self, *items):
        return self.listing(*(items or (self.item(key="AP-5", status="backlog"),)))

    def shown(self, answer, *items, before=()):
        seen = self.play([*before, {"do": "start", "respond": [self.board(*items)]}, {"do": "dev", "answer": answer}])
        return {row["cells"][1]: row for row in seen[-1]["list"]}, seen

    # F: the type in colour and shape, never by colour alone
    def test_f_each_type_has_its_word_and_a_hidden_mark_of_its_own(self):
        items = [self.item(key=f"AP-{n}", type=kind) for n, kind in enumerate(("Story", "Task", "Bug", "Epic", "Odd"), 1)]
        seen = self.play([{"do": "start", "respond": [self.listing(*items)]}])[-1]
        for row, kind in zip(seen["list"], ("Story", "Task", "Bug", "Epic", "Odd")):
            with self.subTest(type=kind):
                self.assertEqual(row["cells"][2], kind)  # the type in words, whatever its colour
                self.assertEqual(len(row["parts"][2]["parts"]), 2, "a mark and a word")
                mark, word = row["parts"][2]["parts"]
                self.assertEqual((mark["tag"], mark["text"], mark["attrs"].get("aria-hidden")), ("span", "", "true"))
                self.assertEqual((word["tag"], word["text"]), ("span", kind))
                shape = {"Story": "b-story", "Task": "b-task", "Bug": "b-bug", "Epic": "b-epic"}.get(kind)
                self.assertEqual(mark["cls"], "b-mark" + (" " + shape if shape else ""))
                self.assertEqual(word["cls"], "b-word" + (" " + shape if shape else ""))

    # B, renderer: one row of seven cells and its detail row
    def test_b_a_ticket_is_one_row_of_seven_cells_and_a_hidden_detail_row(self):
        blocked = self.item(key="AP-3", blocked_by=["AP-1"], blocked_by_request=True, side="")
        seen = self.play([{"do": "start", "respond": [self.listing(self.item(), self.item(key="javascript:1"), blocked)]},
                          {"do": "open", "key": "AP-1", "respond": [{"status": 404, "text": "x"}]}])
        first, second, third = seen[0]["list"]
        for row in seen[0]["list"]:  # every row, a blocked one too, has the seven cells of the header
            self.assertEqual([part["tag"] for part in row["parts"]], ["td"] * 7, row["cells"][1])
        self.assertEqual(third["cells"][5:], ["no epic", "blocked by AP-1, a request"])
        self.assertEqual((first["tag"], first["moreTag"], first["moreCls"], first["colspan"]), ("tr", "tr", "b-more", "7"))
        self.assertEqual([part["tag"] for part in first["parts"]], ["td"] * 7)
        self.assertEqual((first["open"], first["expanded"], first["controls"], first["moreId"]),
                         (False, "false", "board-more-AP-1", "board-more-AP-1"))
        self.assertEqual((second["controls"], second["moreId"]), (None, ""))  # an id only from a key of the right shape
        self.assertEqual(first["meta"], "Priority P2 · product")  # the cells dropped on a phone, in the detail row
        self.assertEqual((seen[1]["list"][0]["open"], seen[1]["list"][0]["expanded"]), (True, "true"))

    # G and H(1): the board and the file each mark a row in work
    def test_g_h1_a_row_in_work_by_the_board_or_by_the_file_and_an_ordinary_row(self):
        rows, _ = self.shown(self.dev(self.agent("developer", ("AP-5", "build"))),
                             self.item(key="AP-3", status="in-progress"), self.item(key="AP-5", status="backlog"),
                             self.item(key="AP-7", status="todo"))
        self.assertEqual(self.work(rows["AP-3"]), ["in progress"])
        self.assertEqual(self.work(rows["AP-5"]), ["in progress", "stage: build", "agent: developer"])
        self.assertEqual(self.work(rows["AP-7"]), [""])
        self.assertEqual([("b-work" in rows[key]["cls"]) for key in ("AP-3", "AP-5", "AP-7")], [True, True, False])

    def test_h1_the_board_word_wins_and_the_file_adds_stage_and_agent(self):
        rows, _ = self.shown(self.dev(self.agent("tester", ("AP-5", "test"))), self.item(key="AP-5", status="in-progress"))
        self.assertEqual(self.work(rows["AP-5"]), ["in progress", "stage: test", "agent: tester"])

    def test_h2_h3_without_a_fresh_file_the_status_is_shown_and_no_agent_invented(self):
        for name, answer in (("no file", {"age": None, "state": None}), ("no answer", None),
                             ("a file 120 s old", self.dev(self.agent("developer", ("AP-5", "build")), age=120)),
                             ("a file from the future", self.dev(self.agent("developer", ("AP-5", "build")), age=-30))):
            with self.subTest(file=name):
                rows, _ = self.shown(answer, self.item(key="AP-5", status="in-progress"), self.item(key="AP-6", status="todo"))
                self.assertEqual(self.work(rows["AP-5"]), ["in progress"])
                self.assertNotIn("developer", json.dumps(rows))
                self.assertNotIn("agent", " ".join(self.work(rows["AP-5"])))
                self.assertNotIn("b-work", rows["AP-6"]["cls"])

    def test_h4_a_resting_file_marks_nothing(self):
        rows, _ = self.shown(self.dev(self.agent("developer", ("AP-5", "build")), state="resting"))
        self.assertEqual((rows["AP-5"]["cls"], self.work(rows["AP-5"])), ("b-row", [""]))

    def test_h5_several_agents_on_one_ticket_show_all_stages_and_agents_in_the_files_order(self):
        answer = self.dev(self.agent("compliance", ("AP-5", "compliance")), self.agent("reviewer", ("AP-5", "review")),
                          self.agent("developer", ("AP-9", "build")), self.agent("tester", ("AP-5", "test")))
        rows, _ = self.shown(answer)
        self.assertEqual(self.work(rows["AP-5"]),
                         ["in review", "stages: compliance, review, test", "agents: compliance, reviewer, tester"])

    def test_h5_one_agent_at_two_stages_of_one_ticket_shows_both_stages_and_one_name(self):
        rows, _ = self.shown(self.dev(self.agent("developer", ("AP-5", "plan"), ("AP-5", "build"))))
        self.assertEqual(self.work(rows["AP-5"]), ["in progress", "stages: plan, build", "agent: developer"])

    def test_h6_a_name_not_shaped_like_a_role_is_dropped_and_makes_no_element(self):
        hostile = {"markup": "<img src=x onerror=alert(1)>", "an email address": "dev.leak" + "@" + "qzmail.zz",
                   "a dotted host name": "devhost" + "." + "example" + "." + "zz", "a path": "srv" + "/" + "x",
                   "a word of 41 letters": "a" * 41, "upper case": "Developer", "a number": 31337, "nothing": None}
        for kind, name in hostile.items():
            with self.subTest(kind=kind):
                rows, seen = self.shown(self.dev(self.agent(name, ("AP-5", "build"))))
                self.assertTrue(self.work(rows["AP-5"]) == ["in progress", "stage: build"], f"{kind}: the row's lines differ")
                self.assertFalse(str(name) in json.dumps(seen[-1]["list"]), f"{kind} reached the row")
                self.assertNotIn("img", seen[-1]["created"])

    def test_h6_a_plain_word_is_shown_by_its_shape_and_the_writer_is_the_gate_for_roles(self):
        word = "qz" + "word"  # not a role: the page checks the shape only; AP-25's writer refuses any marker of it
        rows, _ = self.shown(self.dev(self.agent(word, ("AP-5", "build"))))
        self.assertEqual(self.work(rows["AP-5"])[2], "agent: " + word)
        devstate = devstate_tests().devstate
        with tempfile.TemporaryDirectory() as folder:
            self.assertFalse(devstate.begin("AP-5", "build", word, folder=folder))
            self.assertTrue(devstate.begin("AP-5", "build", "developer", folder=folder))

    def test_h7_a_stage_outside_the_list_is_not_known(self):
        for stage in ("deploying", "<b>x</b>", None, 3):
            with self.subTest(stage=str(stage)):
                answer = self.dev({"name": "developer", "at_work": True, "work": [{"ticket": "AP-5", "stage": stage}]})
                rows, _ = self.shown(answer)
                self.assertEqual(self.work(rows["AP-5"]), ["in progress", "stage: stage not known", "agent: developer"])

    def test_h8_an_updating_answer_leaves_the_last_state_shown(self):
        fresh = {"status": 200, "body": self.dev(self.agent("developer", ("AP-5", "build")))}
        seen = self.play([{"do": "start", "respond": [self.board()]}, {"do": "devread", "respond": [fresh]},
                          {"do": "devread", "respond": [{"status": 200, "body": {"updating": True}}], "mono": 30000}])
        self.assertEqual(self.work(seen[1]["list"][0])[1:], ["stage: build", "agent: developer"])
        self.assertEqual(self.work(seen[2]["list"][0])[1:], ["stage: build", "agent: developer"])
        self.assertEqual(seen[2]["requests"], ["/board", "/dev-state", "/dev-state"])

    def test_h9_waiting_for_tokens_names_no_stage_and_no_agent(self):
        answer = self.dev(self.agent("developer", ("AP-5", "build"), ("AP-3", "build")), state="tokens")
        rows, _ = self.shown(answer, self.item(key="AP-3", status="in-progress"), self.item(key="AP-5", status="backlog"))
        self.assertEqual(self.work(rows["AP-3"]), ["in progress"])
        self.assertEqual((rows["AP-5"]["cls"], self.work(rows["AP-5"])), ("b-row", [""]))

    def test_the_speedrun_agent_and_odd_entries_mark_nothing_and_throw_nothing(self):
        cases = {"the speedrun agent at work with no work": {"name": "speedrun-agent", "at_work": True, "work": []},
                 "work not a list": {"name": "developer", "at_work": True, "work": {"ticket": "AP-5", "stage": "build"}},
                 "work missing": {"name": "developer", "at_work": True, "ticket": "AP-5", "stage": "build"},
                 "an item that is not an object": {"name": "developer", "at_work": True, "work": ["AP-5", None, 5]},
                 "another ticket": {"name": "developer", "at_work": True, "work": [{"ticket": "AP-55", "stage": "build"}]},
                 "a ticket of another shape": {"name": "developer", "at_work": True, "work": [{"ticket": " AP-5", "stage": "build"}]},
                 "not at work": {"name": "developer", "at_work": False, "work": [{"ticket": "AP-5", "stage": "build"}]},
                 "at work as a word": {"name": "developer", "at_work": "true", "work": [{"ticket": "AP-5", "stage": "build"}]},
                 "an entry that is not an object": "developer"}
        for name, entry in cases.items():
            with self.subTest(case=name):
                rows, _ = self.shown(self.dev(entry))
                self.assertEqual((rows["AP-5"]["cls"], self.work(rows["AP-5"])), ("b-row", [""]))
        rows, _ = self.shown({"age": 0, "state": {"state": "working", "agents": "developer"}})
        self.assertEqual(rows["AP-5"]["cls"], "b-row")

    def test_seven_agents_on_one_ticket_show_five_names_and_and_2_more(self):
        names = ["pm", "planner", "decider", "developer", "compliance", "reviewer", "tester"]
        rows, _ = self.shown(self.dev(*[self.agent(name, ("AP-5", "build")) for name in names]))
        self.assertEqual(self.work(rows["AP-5"])[2], "agents: pm, planner, decider, developer, compliance and 2 more")

    def test_the_closed_table_is_never_marked_from_the_file(self):
        answer = self.dev(self.agent("developer", ("AP-4", "build")))
        seen = self.play([{"do": "start", "respond": [self.board()]}, {"do": "dev", "answer": answer},
                          {"do": "check", "on": True, "respond": [self.board(self.item(key="AP-5", status="backlog"),
                                                                             self.item(key="AP-4", status="done"))]}])
        closed = seen[-1]["closed"][0]
        self.assertEqual((closed["cells"][1], closed["cls"], self.work(closed)), ("AP-4", "b-row", ["done"]))

    # Condition 5: the stored answer expires on the page's monotonic clock; rows are rebuilt only on a change
    def test_c5_a_fresh_answer_then_90_s_without_another_marks_nothing_at_the_next_poll(self):
        answer = self.dev(self.agent("developer", ("AP-5", "build")), age=10)
        seen = self.play([{"do": "start", "respond": [self.board()], "mono": 1000}, {"do": "dev", "answer": answer},
                          {"do": "tick", "respond": [self.board()], "mono": 80900},
                          {"do": "tick", "respond": [self.board()], "mono": 81000}])
        self.assertEqual([("b-work" in step["list"][0]["cls"]) for step in seen], [False, True, True, False])

    def test_c5_updating_answers_past_90_s_mark_nothing(self):
        fresh = {"status": 200, "body": self.dev(self.agent("developer", ("AP-5", "build")))}
        updating = {"status": 200, "body": {"updating": True}}
        seen = self.play([{"do": "start", "respond": [self.board()]}, {"do": "devread", "respond": [fresh]},
                          {"do": "devread", "respond": [updating], "mono": 60000},
                          {"do": "devread", "respond": [updating], "mono": 95000},
                          {"do": "tick", "respond": [{"status": 503, "text": ""}]}])
        self.assertEqual([("b-work" in step["list"][0]["cls"]) for step in seen], [False, True, True, True, False])

    def test_c5_the_same_answer_twice_makes_no_element_the_second_time(self):
        answer = self.dev(self.agent("developer", ("AP-5", "build")))
        seen = self.play([{"do": "start", "respond": [self.board()]}, {"do": "dev", "answer": answer},
                          {"do": "dev", "answer": answer, "mono": 5000},
                          {"do": "dev", "answer": self.dev(self.agent("reviewer", ("AP-5", "review"))), "mono": 6000}])
        self.assertGreater(len(seen[1]["created"]), len(seen[0]["created"]))
        self.assertEqual(len(seen[2]["created"]), len(seen[1]["created"]))
        self.assertGreater(len(seen[3]["created"]), len(seen[2]["created"]))

    def test_i_an_open_ticket_stays_open_when_the_file_rebuilds_the_rows(self):
        text = {"status": 200, "body": {"key": "AP-5", "problem": "p", "related": "", "definition_of_done": [], "comments": ""}}
        seen = self.play([{"do": "start", "respond": [self.board()]}, {"do": "open", "key": "AP-5", "respond": [text]},
                          {"do": "dev", "answer": self.dev(self.agent("developer", ("AP-5", "build"))), "respond": [text]}])
        row = seen[-1]["list"][0]
        self.assertEqual((row["open"], row["expanded"], "b-work" in row["cls"]), (True, "true", True))
        self.assertIn("p", row["more"])

    # Condition 16: the page knows exactly the writer's stages, each with one of the two words
    def test_c16_the_pages_stages_are_the_writers_and_each_has_one_of_the_two_words(self):
        stages = self.play([{"do": "value", "expr": "LAB_STAGES"}])[0]
        writer = devstate_tests().devstate.STAGES
        self.assertEqual(set(stages), set(writer))
        self.assertEqual(len(stages), len(writer))
        self.assertTrue(set(stages.values()) <= {"in progress", "in review"}, sorted(set(stages.values())))
        print(f"\ncondition 16: page stages == devstate.STAGES as a set ({len(writer)}): {set(stages) == set(writer)}",
              file=sys.stderr)

    # Check C (condition 17): a state file written by AP-25's own writer on a made-up repository
    def written(self, prepare):
        world = devstate_tests().World(self)
        prepare(world)
        found = world.state()
        devstate = devstate_tests().devstate
        devstate.publish(found, world.results, now=world.now)
        return json.loads((world.results / devstate.NAME).read_text())

    def through_the_page(self, file, *items):
        rows, _ = self.shown({"age": 0, "state": file}, *items)
        return rows

    def test_c17a_a_build_by_the_developer(self):
        def prepare(world):
            world.session()
            world.begin("AP-900", "build", "developer")
        file = self.written(prepare)
        self.assertEqual(file["state"], "working")
        rows = self.through_the_page(file, self.item(key="AP-900", status="backlog"))
        self.assertIn("b-work", rows["AP-900"]["cls"])
        self.assertEqual(self.work(rows["AP-900"]), ["in progress", "stage: build", "agent: developer"])

    def test_c17b_compliance_review_and_test_at_once(self):
        def prepare(world):
            world.session()
            for stage, role in (("compliance", "compliance"), ("review", "reviewer"), ("test", "tester")):
                world.begin("AP-900", stage, role)
        file = self.written(prepare)
        order = [(agent["name"], job["stage"]) for agent in file["agents"] if agent["at_work"] for job in agent["work"]
                 if job["ticket"] == "AP-900"]
        self.assertEqual(len(order), 3)
        rows = self.through_the_page(file, self.item(key="AP-900", status="backlog"))
        self.assertEqual(self.work(rows["AP-900"]), ["in review", "stages: " + ", ".join(stage for _, stage in order),
                                                     "agents: " + ", ".join(name for name, _ in order)])

    def test_c17c_one_role_on_two_tickets_marks_both(self):
        def prepare(world):
            world.session()
            world.begin("AP-900", "build", "developer")
            world.begin("AP-901", "plan", "developer")
        rows = self.through_the_page(self.written(prepare), self.item(key="AP-900", status="backlog"),
                                     self.item(key="AP-901", status="todo"))
        self.assertEqual(self.work(rows["AP-900"]), ["in progress", "stage: build", "agent: developer"])
        self.assertEqual(self.work(rows["AP-901"]), ["in progress", "stage: plan", "agent: developer"])

    def test_c17d_waiting_for_tokens_with_a_marker_open_marks_nothing_from_the_file(self):
        def prepare(world):
            world.session()
            world.begin("AP-900", "build", "developer")
            world.usage(90)
        file = self.written(prepare)
        self.assertEqual(file["state"], "tokens")
        self.assertTrue(any(agent["at_work"] for agent in file["agents"]))  # the writer keeps the work while waiting
        rows = self.through_the_page(file, self.item(key="AP-900", status="backlog"), self.item(key="AP-3", status="in-progress"))
        self.assertEqual((rows["AP-900"]["cls"], self.work(rows["AP-900"])), ("b-row", [""]))
        self.assertEqual(self.work(rows["AP-3"]), ["in progress"])

    def test_c17e_no_session_marks_nothing(self):
        def prepare(world):
            world.begin("AP-900", "build", "developer")
        file = self.written(prepare)
        self.assertEqual(file["state"], "resting")
        rows = self.through_the_page(file, self.item(key="AP-900", status="backlog"))
        self.assertEqual((rows["AP-900"]["cls"], self.work(rows["AP-900"])), ("b-row", [""]))


# The CV screen (AP-33). Every contact value below is made up and put together when the tests run, so that this file holds
# none whole: the email's top-level domain is not delegated and the phone is in the range set aside for fiction.
cv_page = serve.cv_page
FAKE_EMAIL = "ada" + ".made" + "@" + "nowhere" + ".zz"
AT = "@"  # the sign is kept out of the literals below, because this file is scanned like any other
FAKE_PHONE = "+1 202 " + "555 " + "0143"
GOOD_CV = {
    "format": 1, "name": "Ada Example", "headline": "Engineer who builds software with a team of AI agents",
    "approach": {"title": "How I work", "paragraphs": ["Every change starts as a ticket that a stranger can read."],
                 "points": ["An agent proposes, a different agent decides", "Checks are seen to fail before they count"]},
    "summary": ["One paragraph about me.", "A second one."],
    "sections": [
        {"title": "Experience", "entries": [
            {"what": "Lead engineer", "where": "Example Works", "when": "2021 - 2026",
             "paragraphs": ["What I did there."], "points": ["A result", "Another result"]}]},
        {"title": "Skills", "points": ["Python 3.12", "Agentic workflows"]},
        {"title": "Education", "entries": [{"what": "MSc Computer Science", "where": "Example University", "when": "2010"}]}]}


def with_change(change):
    """GOOD_CV as a copy, changed by a function."""
    made = json.loads(json.dumps(GOOD_CV))
    change(made)
    return made


class CvFolder(unittest.TestCase):
    """A made-up folder that the setting names, for the reader and for the server."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name) / "scratch-files"
        self.folder.mkdir()
        setting = mock.patch.dict(os.environ, {cv_page.SETTING: str(self.folder)})
        setting.start()
        self.addCleanup(setting.stop)

    def put(self, cv=GOOD_CV, email=FAKE_EMAIL + "\n"):
        if cv is not None:
            (self.folder / "cv.json").write_bytes(cv if isinstance(cv, bytes) else json.dumps(cv).encode())
        if email is not None:
            (self.folder / "email.txt").write_bytes(email if isinstance(email, bytes) else email.encode())

    def empty(self):
        for old in self.folder.iterdir():
            old.rmdir() if old.is_dir() and not old.is_symlink() else old.unlink()

    def quietly(self, call):
        """(what the call returned, what it printed to stdout and stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            result = call()
        return result, out.getvalue() + err.getvalue()

    def answered_within(self, seconds, call):
        found = []
        worker = threading.Thread(target=lambda: found.append(call()), daemon=True)
        started = time.monotonic()
        worker.start()
        worker.join(seconds)
        self.assertFalse(worker.is_alive(), f"no answer within {seconds} s")
        return found[0], time.monotonic() - started

    def fifo(self, name):
        path = self.folder / name
        os.mkfifo(path)

        def free():  # a reader blocked in open() is let go by a writer; with no reader there is nothing to free
            try:
                os.close(os.open(path, os.O_WRONLY | os.O_NONBLOCK))
            except OSError:
                pass
        self.addCleanup(free)


class CvReader(CvFolder):
    def test_a_good_folder_is_read_whole_and_an_edit_shows_on_the_next_request(self):
        self.put()
        first = cv_page.answer()
        self.assertEqual(first["state"], "ready")
        self.assertTrue(first["email"])
        self.assertEqual(first["cv"]["name"], "Ada Example")
        self.assertEqual(first["cv"]["sections"][0]["entries"][0]["when"], "2021 - 2026")
        self.assertEqual(first["cv"]["approach"]["points"][1], "Checks are seen to fail before they count")
        self.assertEqual(first["cv"]["sections"][2]["entries"][0]["where"], "Example University")
        self.put(with_change(lambda cv: cv.update(name="Ben Example")))
        self.assertEqual(cv_page.answer()["cv"]["name"], "Ben Example")
        (self.folder / "email.txt").unlink()
        self.assertFalse(cv_page.answer()["email"])

    def test_no_setting_no_default_and_every_bad_setting_gives_the_neutral_answer(self):
        self.put()
        dangling = self.folder.parent / "dangling"
        dangling.symlink_to(self.folder.parent / "nowhere")
        shut = self.folder.parent / "shut"
        shut.mkdir()
        (shut / "cv.json").write_text("{}")
        shut.chmod(0)
        self.addCleanup(shut.chmod, 0o700)
        self.assertNotEqual(os.geteuid(), 0, "the unreadable-folder case means nothing as root")
        for label, value in (("unset", None), ("empty", ""), ("relative", "cv"), ("a file", str(self.folder / "cv.json")),
                             ("no such folder", str(self.folder.parent / "nowhere")), ("a link to nowhere", str(dangling)),
                             ("an unreadable folder", str(shut))):
            with self.subTest(setting=label):
                env = {k: v for k, v in os.environ.items() if k != cv_page.SETTING}
                if value is not None:
                    env[cv_page.SETTING] = value
                with mock.patch.dict(os.environ, env, clear=True):
                    got, said = self.quietly(cv_page.answer)
                    self.assertEqual(got, {"state": "none", "email": False})
                    self.assertEqual(len(said.splitlines()), 1)
                    self.assertIsNone(self.quietly(cv_page.picture)[0])

    def test_an_empty_folder_gives_the_neutral_answer(self):
        self.assertEqual(self.quietly(cv_page.answer)[0], {"state": "none", "email": False})

    def bad_cv_files(self):
        """(label, a function that writes the bad shape into the folder)."""
        def raw(data):
            return lambda folder: (folder / "cv.json").write_bytes(data)

        def changed(change):
            return raw(json.dumps(with_change(change)).encode())

        def folder_in_place(folder):
            (folder / "cv.json").mkdir()

        def link_to_good(folder):
            (folder / "good.json").write_text(json.dumps(GOOD_CV))
            (folder / "cv.json").symlink_to(folder / "good.json")

        def dangling(folder):
            (folder / "cv.json").symlink_to(folder / "nowhere.json")

        def long(n):
            return "x" * n
        yield "missing", lambda folder: None
        yield "a folder", folder_in_place
        yield "a link to a good file", link_to_good
        yield "a link to nowhere", dangling
        yield "not utf-8", raw(b"\xff\xfe{\"format\": 1}")
        yield "empty", raw(b"")
        yield "null", raw(b"null")
        yield "a list", raw(b"[]")
        yield "a string", raw(b'"x"')
        yield "a trailing comma", raw(b'{"format": 1,}')
        yield "nested 50000 deep", raw(b"[" * 50000)
        yield "64 KiB and one byte of valid JSON", raw(json.dumps(GOOD_CV).encode() + b" " * (64 * 1024))
        yield "format 2", changed(lambda cv: cv.update(format=2))
        yield "format true", changed(lambda cv: cv.update(format=True))
        yield "no name", changed(lambda cv: cv.pop("name"))
        yield "a number as the name", changed(lambda cv: cv.update(name=7))
        yield "a phone key", changed(lambda cv: cv.update(phone="x"))
        yield "an unknown key at the top", changed(lambda cv: cv.update(extra="x"))
        yield "an unknown key in a section", changed(lambda cv: cv["sections"][1].update(extra="x"))
        yield "an unknown key in an entry", changed(lambda cv: cv["sections"][0]["entries"][0].update(extra="x"))
        yield "an unknown key in the approach", changed(lambda cv: cv["approach"].update(extra="x"))
        yield "a picture key", changed(lambda cv: cv["sections"][0]["entries"][0].update(picture="x"))
        yield "13 sections", changed(lambda cv: cv.update(sections=[{"title": "T", "points": ["p"]}] * 13))
        yield "41 entries", changed(lambda cv: cv["sections"][0].update(entries=[{"what": "w"}] * 41))
        yield "a section with nothing in it", changed(lambda cv: cv.update(sections=[{"title": "T"}]))
        yield "11 summary paragraphs", changed(lambda cv: cv.update(summary=["p"] * 11))
        yield "31 points", changed(lambda cv: cv["sections"][1].update(points=["p"] * 31))
        yield "a 301-character point", changed(lambda cv: cv["sections"][1].update(points=[long(301)]))
        yield "a 1501-character paragraph", changed(lambda cv: cv.update(summary=[long(1501)]))
        yield "a 121-character headline", changed(lambda cv: cv.update(headline=long(121)))
        yield "a 161-character `what`", changed(lambda cv: cv["sections"][0]["entries"][0].update(what=long(161)))
        yield "a blank title", changed(lambda cv: cv["sections"][1].update(title="   "))
        yield "a newline in a string", changed(lambda cv: cv.update(summary=["one\ntwo"]))
        yield "an invisible character", changed(lambda cv: cv.update(summary=["one" + "​" + "two"]))
        yield "an email form in a point", changed(lambda cv: cv["sections"][1].update(points=["write to " + FAKE_EMAIL]))
        yield "an example address in a point", changed(lambda cv: cv["sections"][1].update(points=["a" + "@" + "example" + ".com"]))
        yield "mailto in a point", changed(lambda cv: cv["sections"][1].update(points=["mail" + "to:x"]))
        yield "a phone in `when`", changed(lambda cv: cv["sections"][0]["entries"][0].update(when=FAKE_PHONE))
        yield "a phone as 7 digits with spaces in a paragraph", changed(lambda cv: cv.update(summary=["call 123 45 67"]))

    def test_every_bad_cv_file_gives_the_neutral_answer_and_never_hangs(self):
        for label, write in self.bad_cv_files():
            with self.subTest(file=label):
                self.empty()
                self.put(cv=None)
                write(self.folder)
                got, _ = self.answered_within(2, lambda: self.quietly(cv_page.answer))
                self.assertEqual(got[0], {"state": "none", "email": False}, label)

    def test_a_pipe_in_place_of_the_cv_file_is_refused_at_once(self):
        self.put(cv=None)
        self.fifo("cv.json")
        (got, _), seconds = self.answered_within(2, lambda: self.quietly(cv_page.answer))
        self.assertEqual(got, {"state": "none", "email": False})
        self.assertLess(seconds, 1)

    def test_every_bad_email_file_gives_no_address_and_no_picture_but_the_cv_stays(self):
        def folder_in_place(folder):
            (folder / "email.txt").mkdir()

        def link(folder):
            (folder / "a.txt").write_text(FAKE_EMAIL)
            (folder / "email.txt").symlink_to(folder / "a.txt")
        shapes = {"empty": b"", "two lines": FAKE_EMAIL.encode() + b"\nx\n", "spaces around": b" " + FAKE_EMAIL.encode() + b" ",
                  "not ascii": b"ad\xc3\xa1" + AT.encode() + b"nowhere.zz", "not utf-8": b"\xff\xfe", "65 characters": ("a" * 54 + AT + "nowhere.zz").encode(),
                  "no at sign": b"adamade.zz", "two at signs": b"a" + AT.encode() + b"b" + AT.encode() + b"nowhere.zz", "a phone": FAKE_PHONE.encode(),
                  "no dot": b"ada@nowhere", "a name before it": b"Ada <" + FAKE_EMAIL.encode() + b">"}
        for label, how in list(shapes.items()) + [("a folder", folder_in_place), ("a link", link)]:
            with self.subTest(email=label):
                self.empty()
                self.put(email=None)
                how(self.folder) if callable(how) else (self.folder / "email.txt").write_bytes(how)
                got, said = self.quietly(cv_page.answer)
                self.assertEqual((got["state"], got["email"]), ("ready", False))
                self.assertEqual(len(said.splitlines()), 1)
                picture, said = self.quietly(cv_page.picture)
                self.assertIsNone(picture)
                self.assertEqual(len(said.splitlines()), 1)

    def test_a_missing_email_file_gives_no_address_and_a_pipe_never_hangs(self):
        self.put(email=None)
        self.assertFalse(cv_page.answer()["email"])
        self.fifo("email.txt")
        got, _ = self.answered_within(2, lambda: self.quietly(cv_page.answer))
        self.assertFalse(got[0]["email"])

    def test_an_address_in_capitals_is_accepted_and_drawn_in_small_letters(self):
        self.put(email=FAKE_EMAIL.upper() + "\n")
        self.assertEqual(cv_page.email(self.folder), (FAKE_EMAIL, None))

    def test_dates_and_versions_get_through_and_phone_forms_do_not(self):
        for value in ("2021 - 2026", "2021-2026", "1998 - 2003, 2019 - 2026", "03.2021 - 05.2026", "03/2021", "2026-12-15",
                      "Python 3.12", "2021 – 2026", "2021–2026", "Lead, 2019 - 2022, then 2022 - 2026"):
            with self.subTest(accepted=value):
                self.put(with_change(lambda cv: cv["sections"][0]["entries"][0].update(when=value)))
                self.assertEqual(cv_page.answer()["state"], "ready")
                self.assertEqual(cv_page.answer()["cv"]["sections"][0]["entries"][0]["when"], value)  # whole, as written
        for value in ("123 45 67", "(030) 123-4567", "030.123.4567", "0301234567", "8 800 555 35 35", FAKE_PHONE, "12 34 56 78"):
            with self.subTest(refused=value):
                self.put(with_change(lambda cv: cv["sections"][0]["entries"][0].update(when=value)))
                self.assertEqual(self.quietly(cv_page.answer)[0]["state"], "none")

    def test_the_plans_example_passes_the_checker_and_a_bad_one_is_named_by_its_place(self):
        self.put()
        got, said = self.quietly(lambda: cv_page.main(["check"]))
        self.assertEqual(got, 0)
        self.assertEqual(said.splitlines(), ["cv.json: good (3 sections, 2 entries)", "email.txt: good"])
        self.put(with_change(lambda cv: cv["sections"][0]["entries"][0].update(when=FAKE_PHONE)))
        got, said = self.quietly(lambda: cv_page.main(["check", str(self.folder)]))
        self.assertEqual(got, 1)
        self.assertEqual(said.splitlines()[0], "cv.json: phone form at sections[0].entries[0].when")

    def test_markup_in_a_text_is_accepted_as_text(self):
        bad = "<img src=x onerror=alert(1)>"
        self.put(with_change(lambda cv: cv["sections"][1].update(title=bad)))
        self.assertEqual(cv_page.answer()["cv"]["sections"][1]["title"], bad)

    def test_the_fault_lines_and_the_checker_print_no_value_and_no_path(self):
        for label, write in self.bad_cv_files():
            with self.subTest(file=label):
                self.empty()
                self.put(email=FAKE_EMAIL + "\n", cv=None)
                write(self.folder)
                _, said = self.quietly(cv_page.answer)
                _, checked = self.quietly(lambda: cv_page.main(["check"]))
                _, picture = self.quietly(cv_page.picture)
                for output in (said, checked, picture):
                    for private in (FAKE_EMAIL, FAKE_EMAIL.split("@")[0], FAKE_PHONE, "555", str(self.folder), self.folder.name,
                                    str(self.folder.parent), "Ada Example"):
                        self.assertNotIn(private, output, label)
                    self.assertLess(len(output), 600)

    def test_an_unreadable_folder_prints_no_path_and_no_error_text(self):
        self.put()
        self.assertNotEqual(os.geteuid(), 0, "the unreadable-folder case means nothing as root")
        self.folder.chmod(0)
        self.addCleanup(self.folder.chmod, 0o700)
        got, said = self.quietly(cv_page.answer)
        _, checked = self.quietly(lambda: cv_page.main(["check"]))
        self.assertEqual(got, {"state": "none", "email": False})
        self.assertEqual(said, "cv: cv.json: unreadable\n")
        for output in (said, checked):
            for private in (str(self.folder), self.folder.name, "Errno", "Permission"):
                self.assertNotIn(private, output)

    def test_the_picture_is_a_png_of_three_chunks_that_follows_the_address_and_holds_no_text(self):
        def chunks(data):
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            at, found = 8, []
            while at < len(data):
                size = int.from_bytes(data[at:at + 4], "big")
                found.append((data[at + 4:at + 8], data[at + 8:at + 8 + size]))
                self.assertEqual(int.from_bytes(data[at + 8 + size:at + 12 + size], "big"), zlib.crc32(data[at + 4:at + 8 + size]))
                at += 12 + size
            return found
        short, long, other = (cv_page.png(a) for a in ("a" + AT + "b.zz", FAKE_EMAIL, FAKE_EMAIL.replace("ada", "bob")))
        for data in (short, long, other):
            self.assertEqual([kind for kind, _ in chunks(data)], [b"IHDR", b"IDAT", b"IEND"])
        self.assertGreater(int.from_bytes(long[16:20], "big"), int.from_bytes(short[16:20], "big"))
        self.assertNotEqual(long, other)
        pixels = zlib.decompress(chunks(long)[1][1])
        for data in (long, pixels):
            self.assertNotIn(FAKE_EMAIL.encode(), data)
            self.assertNotIn(FAKE_EMAIL.split("@")[0].encode(), data)
        self.assertEqual(len(pixels), (1 + 3 * int.from_bytes(long[16:20], "big")) * int.from_bytes(long[20:24], "big"))
        for char in "abcdefghijklmnopqrstuvwxyz0123456789._+-@":  # every character an address can hold has a shape
            self.assertIn(char, cv_page.GLYPHS)

    def test_no_path_is_written_in_the_code(self):
        source = (HERE.parent / "web" / "live" / "cv.py").read_text() + (HERE.parent / "web" / "live" / "serve.py").read_text()
        for banned in ("expanduser", "Path.home", "/ho" + "me", "getpwuid", "gethome"):
            self.assertNotIn(banned, source)
        self.assertEqual(re.findall(r"environ(?:\.get|\[)[^\n]*AGENT_PERCENT_CV", source), [])  # only through SETTING
        self.assertIn('os.environ.get(SETTING, "")', source)  # and with no other default than none


class CvTree(unittest.TestCase):
    def test_no_file_of_the_services_or_of_this_tickets_records_holds_a_made_up_contact_value(self):
        values = (FAKE_EMAIL, FAKE_EMAIL.split("@")[0], FAKE_PHONE, "202 555 " + "0143", "202" + "5550143")
        for folder in (HERE.parent, HERE.parents[1] / "runs" / "AP-33"):
            for path in folder.rglob("*"):
                if path.is_file() and "__pycache__" not in path.parts and "results" not in path.relative_to(folder).parts[:1]:
                    text = path.read_bytes().decode("utf-8", errors="replace")
                    for value in values:
                        self.assertNotIn(value, text, path.name)


class CvPath(CvFolder):
    """/cv/text and /cv/email.png through the loopback server of the page (a thread of this process, as class Server)."""

    def setUp(self):
        super().setUp()
        results = tempfile.TemporaryDirectory()
        self.addCleanup(results.cleanup)
        self.results = Path(results.name)
        self.presence = serve.Presence(self.results, every=0.05, story_for=0.3)
        threading.Thread(target=self.presence.run, daemon=True).start()
        page = type("Page", (serve.Page,), {"results": self.results, "timeout": 0.5, "presence": self.presence})
        self.server = serve.server(page, 0)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def get(self, path, host="127.0.0.1"):
        line = http.client.HTTPConnection(*self.server.server_address, timeout=5)
        self.addCleanup(line.close)
        line.request("GET", path, headers={"Host": host})
        answer = line.getresponse()
        return answer.status, answer.read(), answer

    def test_the_cv_and_the_picture_come_from_the_folder_with_the_page_servers_headers(self):
        self.put()
        status, body, _ = self.get("/cv/text")
        self.assertEqual((status, json.loads(body)["state"], json.loads(body)["email"]), (200, "ready", True))
        self.assertEqual(json.loads(body), cv_page.answer())
        for path in ("/cv", "/cv/text", "/cv/email.png"):
            status, body, answer = self.get(path)
            with self.subTest(path=path):
                self.assertEqual(status, 200)
                self.assertIsNone(answer.getheader("Set-Cookie"))
                self.assertTrue(answer.getheader("Content-Security-Policy").startswith("default-src 'self'"))
                self.assertEqual(answer.getheader("Cache-Control"), "no-store")
                self.assertEqual(answer.getheader("X-Content-Type-Options"), "nosniff")
        status, body, answer = self.get("/cv/email.png")
        self.assertEqual((answer.getheader("Content-Type"), body[:8]), ("image/png", b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(body, cv_page.png(FAKE_EMAIL))

    def test_without_the_setting_the_folder_or_the_address_there_is_a_neutral_answer_and_no_picture(self):
        env = {k: v for k, v in os.environ.items() if k != cv_page.SETTING}
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertEqual(json.loads(self.quietly(lambda: self.get("/cv/text"))[0][1]), {"state": "none", "email": False})
            self.assertEqual(self.quietly(lambda: self.get("/cv/email.png"))[0][0], 404)
        self.put(email=None)
        self.assertEqual(json.loads(self.get("/cv/text")[1]), cv_page.answer())
        self.assertFalse(json.loads(self.get("/cv/text")[1])["email"])
        self.assertEqual(self.quietly(lambda: self.get("/cv/email.png"))[0][0], 404)

    def test_other_spellings_stay_404_unknown_hosts_get_403_and_reading_never_wakes_the_lab(self):
        self.put()
        for path in ("/cv/", "/CV/text", "/cv/text/", "/cv/email", "/cv/cv.json", "/cv/email.txt", "/cv/../cv/text",
                     "/cv/email.png/", "/cv/cv.py", "/cv/text/../../serve.py"):
            self.assertEqual(self.get(path)[0], 404, path)
        for path in ("/cv/text", "/cv/email.png"):
            self.assertEqual(self.get(path, "unknown.example.org")[0], 403, path)
        self.get("/cv/text")
        self.get("/cv/email.png")
        time.sleep(0.4)
        self.assertFalse((self.results / "watched").exists())

    def test_the_page_as_served_holds_no_email_and_no_phone_and_a_page_that_has_one_is_refused(self):
        self.put()
        scan = load_private_scan()
        answers = {path: self.get(path)[1] for path in ("/", "/lab", "/cv", "/cv/text")}
        for path, body in answers.items():
            with self.subTest(path=path):
                self.assertEqual(scan.Scan().found(body.decode()), [])
                for value in (FAKE_EMAIL, FAKE_EMAIL.split("@")[0], FAKE_PHONE, "202 555"):
                    self.assertNotIn(value, body.decode())
        for path in ("/cv", "/cv/text"):  # the scan itself is seen to fail on a copy that has the values
            for put in (FAKE_EMAIL, FAKE_PHONE):
                self.assertTrue(scan.Scan().found(answers[path].decode() + "\n" + put), (path, "a copy with a value"))
        for banned in (b"mailto:", b"tel:"):
            self.assertNotIn(banned, answers["/cv"])

    def test_the_server_prints_no_value_and_no_path_for_good_and_bad_folders(self):
        for put in (lambda: self.put(), lambda: self.put(email=b"\xff"), lambda: self.put(cv=b"\xff"),
                    lambda: self.put(cv=with_change(lambda cv: cv.update(summary=[FAKE_EMAIL])))):
            self.empty()
            put()
            _, said = self.quietly(lambda: [self.get(p) for p in ("/cv/text", "/cv/email.png")])
            for private in (FAKE_EMAIL, FAKE_PHONE, str(self.folder), self.folder.name):
                self.assertNotIn(private, said)

    def test_the_outside_check_asks_for_the_cv_text_and_the_look_alikes(self):
        self.put()
        port = self.server.server_address[1]
        self.assertIn("/cv/text", check.KNOWN_PATHS)
        for path in ("/cv/text/", "/CV/text", "/cv/email", "/cv/cv.json", "/cv/email.txt", "/cv/../cv/text"):
            self.assertIn(path, check.OTHER_PATHS)
        self.assertEqual(check.status(port, "/cv/text", "127.0.0.1"), 200)
        self.assertEqual([check.status(port, path, "127.0.0.1") for path in check.OTHER_PATHS], [404] * len(check.OTHER_PATHS))

    def test_a_good_answer_of_the_largest_file_is_quick(self):
        self.put(with_change(lambda cv: cv.update(summary=["x" * 1500] * 10)))
        started = time.monotonic()
        for path in ("/cv/text", "/cv/email.png"):
            self.assertEqual(self.get(path)[0], 200)
        self.assertLess(time.monotonic() - started, 1)


class CvCommits(unittest.TestCase):
    """The private-data scan refuses a commit that holds a made-up contact value (each value is its own case), in a
    temporary repository of its own."""

    def commit(self, text, listed=None):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        repo = Path(folder.name) / "repo"
        env = {**os.environ, "GIT_AUTHOR_NAME": "x", "GIT_COMMITTER_NAME": "x", "CI": "1",
               "GIT_AUTHOR_EMAIL": "x@users.noreply.github.com", "GIT_COMMITTER_EMAIL": "x@users.noreply.github.com"}
        more = load_private_scan().MORE
        env.pop(more, None)
        if listed:
            (Path(folder.name) / "list.txt").write_text(listed + "\n")
            env[more] = str(Path(folder.name) / "list.txt")
        subprocess.run(["git", "init", "-q", str(repo)], capture_output=True, env=env, check=True)
        (repo / "note.txt").write_text(text)
        for args in (("add", "note.txt"), ("commit", "-q", "-m", "x")):
            self.assertEqual(subprocess.run(["git", "-C", str(repo), *args], capture_output=True, env=env).returncode, 0)
        done = subprocess.run([sys.executable, str(HERE.parents[1] / "tools" / "check_private.py"), "commits", "HEAD"],
                              capture_output=True, text=True, env=env, cwd=repo)
        return done.returncode, done.stderr

    def test_a_commit_of_the_made_up_email_is_refused(self):
        code, said = self.commit("write to " + FAKE_EMAIL + "\n")
        self.assertEqual(code, 1)
        self.assertNotIn(FAKE_EMAIL, said)

    def test_a_commit_of_the_made_up_phone_is_refused(self):
        code, said = self.commit("call " + FAKE_PHONE + "\n")
        self.assertEqual(code, 1)
        self.assertNotIn("0143", said)

    def test_a_commit_of_a_value_on_the_list_is_refused_and_the_same_text_without_the_list_is_not(self):
        text = "call 202 555 " + "0143" + " now\n"
        self.assertEqual(self.commit(text)[0], 0)
        self.assertEqual(self.commit(text, listed="202 555 " + "0143")[0], 1)


CV_NODE = r"""
const vm = require("vm"), fs = require("fs");
const html = fs.readFileSync(process.argv[1], "utf8");
const code = html.split("<script>").map(b => b.split("</script>")[0]).find(b => b.includes("function startCv()"));
const created = [], requests = [], ids = {};
class Part {
  constructor(tag, track = true) {
    if (track) created.push(tag);
    Object.assign(this, { tag, children: [], className: "", hidden: false, listeners: {}, text: "", style: {}, alt: "", src: "" });
  }
  set textContent(value) { this.text = String(value); this.children = []; }
  get textContent() { return this.text; }
  set innerHTML(value) { created.push("innerHTML"); }
  append(...c) { this.children.push(...c); }
  replaceChildren(...c) { this.children = c; this.text = ""; }
  addEventListener(name, f) { (this.listeners[name] ||= []).push(f); }
  fire(name) { (this.listeners[name] || []).forEach(f => f()); }
}
const dump = n => ({ tag: n.tag, text: n.text, cls: n.className, src: n.src, alt: n.alt, hidden: n.hidden, width: n.style.width, kids: n.children.map(dump) });
for (const [id, hidden] of [["cv-wait", false], ["cv-lab", true], ["cv-contact", true], ["cv-title", false], ["cv-body", false], ["cv-email", false]]) {
  ids[id] = new Part(id, false); ids[id].hidden = hidden;
}
ids["cv-title"].text = "CV"; ids["cv-wait"].text = "The CV is being prepared."; ids["cv-body"].children = [ids["cv-wait"], ids["cv-lab"]];
let reply = null;
const context = { document: { getElementById: id => ids[id], createElement: t => new Part(t) }, console,
  fetch: async url => { requests.push(url); if (!reply || reply.throw) throw new TypeError("network");
    return { ok: reply.status === 200, status: reply.status, json: async () => { if (reply.text !== undefined) throw new SyntaxError("x"); return reply.body; } }; } };
vm.createContext(context);
vm.runInContext(code, context);
const settle = async () => { for (let i = 0; i < 20; i++) await new Promise(r => setImmediate(r)); };
const look = () => ({ title: ids["cv-title"].text, wait: ids["cv-wait"].text, body: ids["cv-body"].children.map(dump),
  lab: ids["cv-lab"].hidden, contact: ids["cv-contact"].hidden, email: dump(ids["cv-email"]), created: created.slice(), requests: requests.slice() });
(async () => {
  const out = [];
  for (const step of JSON.parse(fs.readFileSync(0, "utf8"))) {
    if (step.respond) reply = step.respond;
    if (step.do === "start") vm.runInContext("startCv()", context);
    if (step.do === "error") ids["cv-email"].children[0].fire("error");
    if (step.do === "load") { ids["cv-email"].children[0].naturalWidth = step.width; ids["cv-email"].children[0].fire("load"); }
    await settle();
    out.push(JSON.parse(JSON.stringify(look())));
  }
  console.log(JSON.stringify(out));
})();
"""


class CvPage(unittest.TestCase):
    """The CV script, run by node with a hand-made DOM and a scripted fetch: no browser. Fails, not skips, without node."""

    PAGE = HERE.parent / "web" / "live" / "index.html"
    BAD = "<img src=x onerror=alert(1)>"

    def play(self, steps):
        self.assertIsNotNone(shutil.which("node"), "node is needed for the CV page's checks")
        done = subprocess.run(["node", "-e", CV_NODE, str(self.PAGE)], input=json.dumps(steps), capture_output=True, text=True,
                              timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr[-400:])
        return json.loads(done.stdout)

    def ready(self, cv=GOOD_CV, email=True):
        return {"status": 200, "body": {"state": "ready", "cv": cv, "email": email}}

    def test_the_screen_is_in_the_order_of_the_design(self):
        seen = self.play([{"do": "start", "respond": self.ready()}])[-1]
        self.assertEqual(seen["title"], "Ada Example")
        self.assertEqual([(part["tag"], part["text"]) for part in seen["body"]][:2], [("p", GOOD_CV["headline"]), ("h3", "How I work")])
        names = [part["tag"] + ":" + part["text"] for part in seen["body"]]
        names = ["cv-lab" if part["tag"] == "cv-lab" else name for part, name in zip(seen["body"], names)]
        order = [names.index(x) for x in ("h3:How I work", "cv-lab", "p:One paragraph about me.", "h3:Experience", "h3:Skills",
                                          "h3:Education")]
        self.assertEqual(order, sorted(order))  # the approach, the line about the lab, the summary, the sections as given
        self.assertFalse(seen["lab"])
        self.assertFalse(seen["contact"])
        article = next(part for part in seen["body"] if part["tag"] == "article")
        self.assertEqual([(kid["tag"], kid["text"]) for kid in article["kids"][:2]],
                         [("p", "Lead engineer"), ("p", "Example Works · 2021 - 2026")])
        self.assertEqual(seen["requests"], ["/cv/text"])

    def test_the_placeholder_stays_for_every_answer_but_a_good_one(self):
        for label, reply in (("none", {"status": 200, "body": {"state": "none", "email": False}}),
                             ("a 404", {"status": 404, "text": "x"}), ("no connection", {"throw": True}),
                             ("not json", {"status": 200, "text": "<html>"}),
                             ("a ready answer without a cv", {"status": 200, "body": {"state": "ready", "email": True}})):
            with self.subTest(answer=label):
                seen = self.play([{"do": "start", "respond": reply}])[-1]
                self.assertEqual((seen["title"], seen["wait"]), ("CV", "The CV is being prepared."))
                self.assertEqual([part["tag"] for part in seen["body"]], ["cv-wait", "cv-lab"])
                self.assertEqual((seen["lab"], seen["contact"]), (True, True))
                self.assertNotIn("img", seen["created"])

    def test_it_reads_once(self):
        seen = self.play([{"do": "start", "respond": self.ready()}, {"do": "start"}, {"do": "start"}])[-1]
        self.assertEqual(seen["requests"], ["/cv/text"])

    def test_markup_in_the_file_is_text_and_makes_no_element(self):
        cv = with_change(lambda c: (c.update(name=self.BAD, headline="</section><script>x</script>"),
                                    c["sections"][1].update(title=self.BAD, points=[self.BAD])))
        seen = self.play([{"do": "start", "respond": self.ready(cv, email=False)}])[-1]
        self.assertEqual(seen["title"], self.BAD)
        self.assertIn(self.BAD, [part["text"] for part in seen["body"]])
        self.assertTrue(set(seen["created"]) <= {"p", "h3", "ul", "li", "article", "div"}, seen["created"])

    def test_the_picture_is_made_only_when_the_server_says_there_is_an_address_and_its_alt_names_what_it_shows(self):
        seen = self.play([{"do": "start", "respond": self.ready(email=True)}, {"do": "load", "width": 1080}])
        picture = seen[0]["email"]["kids"][0]
        self.assertEqual((picture["tag"], picture["src"], picture["alt"]), ("img", "/cv/email.png", "email address, shown as an image"))
        self.assertEqual(seen[0]["created"].count("img"), 1)
        self.assertEqual(seen[1]["email"]["kids"][0]["width"], "540px")  # drawn at twice the size it is shown at
        gone = self.play([{"do": "start", "respond": self.ready(email=False)}])[-1]
        self.assertNotIn("img", gone["created"])
        self.assertEqual([(kid["tag"], kid["text"]) for kid in gone["email"]["kids"]], [("p", "Email address not available just now")])
        for value in ("yes", 1, None):  # only the value true counts
            seen = self.play([{"do": "start", "respond": self.ready(email=value)}])[-1]
            self.assertNotIn("img", seen["created"])

    def test_a_picture_that_fails_to_load_is_replaced_by_the_words(self):
        seen = self.play([{"do": "start", "respond": self.ready()}, {"do": "error"}])[-1]
        self.assertEqual([(kid["tag"], kid["text"]) for kid in seen["email"]["kids"]], [("p", "Email address not available just now")])



# The stuck agent (AP-52): the rule, the change of search, the refusal of repeats, the cost of a run, the page.
WALL_AT = (654, -2928)
HEAD = "level 2\nstart 608 48 270\n"
KEYS = ["blue key", "red key", "yellow key"]
BEST_ORDERS = [f"go {600 + n} {-20 * n}" for n in range(1, 116)]
BEST = {"route": HEAD + "\n".join(BEST_ORDERS) + "\n", "done": 109, "orders": 115, "length": 50.0, "place": [654, -2900, 0],
        "end": "died at order 109 (go), (654, -2900, 0)", "reached": [["blue key", 10.0], ["red key", 40.0]], "left": 6024,
        "times": [f"{n}: go 1 1 -> done at {n * 0.5:.1f} s at ({600 + n}, {-20 * n})" for n in range(1, 110)],
        "better": True, "died": True, "time": None, "tried": 1, "film_seconds": 0, "score": [2, -6024]}
SWITCHES = ["a door (group 3, the part near (1, 1)): at (1, 1)", "a lift (group 17, the part near (2, 2)): at (2, 2)",
            "a door (group 32, the part near (3, 3)): at (3, 3)", "a switch (group 40, the part near ?): at (4, 4)"]


def end_words(how, order, at):
    return {"died": f"died at order {order} (go), ({at[0]}, {at[1]}, 0)", "stood": f"order {order} (go) not done at "
            f"({at[0]}, {at[1]}, 0)", "ended": "the level was not left", "finished": "the level is finished"}[how]


def done_idea(number, at=WALL_AT, keys=2, left=6024, better=False, how="died", order=109, route=None, search=0, **more):
    names = KEYS[:keys]
    return {"number": number, "end": "done", "idea": f"Idea {number}.", "better": better, "left": left,
            "reached": [[name, 1.0] for name in names], "route": route or f"{HEAD}go {600 + number} -300\n", "search": search,
            "result": f"Died, no further than before. It ended: {end_words(how, order, at)}, reached {names}, {left} units left.",
            "end_at": list(at), **more}


def flight(route, at=WALL_AT, keys=2, left=6100, better=False, how="died", order=109):
    return {"route": route, "done": 3, "orders": 3, "length": 10.0, "place": [at[0], at[1], 0], "end": end_words(how, order, at),
            "reached": [[name, 1.0] for name in KEYS[:keys]], "left": left, "times": [], "better": better,
            "died": how == "died", "time": None, "tried": 1, "film_seconds": 0, "score": [keys, -left]}


def near_cells(count):
    """Places within 200 units of the wall, each in a square of its own and none in the wall's."""
    found, own = [], (WALL_AT[0] // agent.CELL, WALL_AT[1] // agent.CELL)
    for dx in range(-190, 191, 20):
        for dy in range(-190, 191, 20):
            at = (WALL_AT[0] + dx, WALL_AT[1] + dy)
            cell = (at[0] // agent.CELL, at[1] // agent.CELL)
            if math.dist(at, WALL_AT) <= 200 and cell != own and cell not in [c for _, c in found]:
                found.append((at, cell))
    return [at for at, _ in found][:count]


class StandInLab:
    """The lab, by hand: every order is logged; a try dies at the first order that the idea changed, at the next of
    `places`; a try of the code (changed 0) runs out of orders. A look finds a way only with the groups `way_with`."""

    def __init__(self, log, places=(), better=(), way_with=None):
        self.log, self.places, self.better, self.way_with = log, list(places), set(better), way_with
        self.tries, self.looks = [], []

    def __call__(self, **order):
        if order["do"] == "look":
            self.looks.append(order)
            self.log.append(("look", order.get("opened")))
            if self.way_with is not None and sorted(order.get("opened", [])) == sorted(self.way_with):
                return {"found": ["a way of 900 units through these corners: (700, -2800) (900, -2500)"]}
            return {"found": ["there is no way with these keys and opened groups; the nearest place ..."]}
        self.tries.append(order)
        self.log.append(("try", order.get("changed", 0)))
        if len(self.tries) == 1:
            return dict(BEST, route=order["route"])
        changed = order.get("changed", 0)
        at = self.places.pop(0) if self.places else WALL_AT
        how = "died" if changed else "ended"
        return flight(order["route"], at=at, how=how, order=changed + 1, better=len(self.tries) in self.better)


class StandInModel:
    """The model, by hand: the question asks for nothing; each idea appends one new order; every thought is logged."""

    def __init__(self, log, ideas=None, offset=0):
        self.log, self.ideas, self.prompts, self.thoughts, self.offset = log, list(ideas or []), [], 0, offset

    def __call__(self, prompt, schema):
        self.thoughts += 1
        self.prompts.append(prompt)
        self.log.append(("think", schema is agent.IDEA))
        if schema is agent.WONDER:
            return {"lesson": "", "question": "Where does it end?", "look": []}, 10
        if self.ideas:
            return self.ideas.pop(0), 20
        return {"idea": "I try a new corner.", "reason": "It may pass.", "base": "best", "replace_from": 200,
                "replace_to": 200, "orders": [f"go {700 + self.offset + self.thoughts} -2900"], "search_seconds": 0, "x": 1, "y": 2}, 20


def stuck_results(test, ideas, best=True):
    folder = tempfile.TemporaryDirectory()
    test.addCleanup(folder.cleanup)
    path = Path(folder.name)
    for name in ("in", "out"):
        (path / name).mkdir()
    (path / "level.json").write_text(json.dumps({"switches": SWITCHES, "versions": ["freedoom 0.13.0-2"]}))
    (path / "ideas.jsonl").write_text("".join(json.dumps(idea) + "\n" for idea in ideas))
    if best:
        (path / "best.json").write_text(json.dumps({"route": BEST["route"]}))
    return path


def story(results):
    return [json.loads(line) for line in (results / "story.jsonl").read_text().splitlines()]


class Stuck(unittest.TestCase):
    """The rule in code, what the agent does while stuck, the refusal of repeats and the cost of a run (AP-52)."""

    WALL = [done_idea(n) for n in range(1, 11)]

    def run_agent(self, results, limit, places=(), better=(), way_with=None, ideas=None, clock=time.time, offset=0):
        log = []
        self.lab, self.model = StandInLab(log, places, better, way_with), StandInModel(log, ideas, offset)
        with mock.patch.object(agent, "time", mock.Mock(time=clock)):
            found = agent.Agent(results)
            with mock.patch("agent.think", side_effect=self.model), mock.patch.object(found, "lab", side_effect=self.lab):
                with self.assertRaises(agent.Stop):
                    found.run(limit)
        self.log = log
        return found

    # DoD 1: the rule
    def test_ten_ideas_at_one_place_are_stuck(self):
        wall, _ = agent.spell(self.WALL)
        self.assertIsNotNone(wall)
        self.assertEqual((wall["keys"], wall["at"], wall["order"], wall["since"]), (2, list(WALL_AT), 109, 1))
        self.assertEqual(agent.place_name(wall["at"], 2), "near the red key, on the way to the yellow key")

    def test_given_up_ideas_count_neither_way(self):
        ideas = self.WALL[:9] + [{"number": 10, "end": "abandoned", "why": "Cut off."}]
        self.assertIsNone(agent.spell(ideas)[0])

    def test_nine_ideas_or_ten_far_apart_are_not_stuck(self):
        self.assertIsNone(agent.spell(self.WALL[:9])[0])
        apart = [done_idea(n, at=(n * 300, -2928)) for n in range(1, 11)]
        self.assertIsNone(agent.spell(apart)[0])

    def test_a_better_attempt_more_keys_or_a_new_place_further_along_end_the_spell(self):
        for last in (done_idea(11, better=True), done_idea(11, keys=3, at=(2000, 500)),
                     done_idea(11, at=(WALL_AT[0] + 400, WALL_AT[1]), left=3000)):
            self.assertIsNone(agent.spell(self.WALL + [last])[0], last)
        self.assertEqual(agent.spell(self.WALL + [done_idea(11, at=(WALL_AT[0] + 400, WALL_AT[1]), left=3000)])[1], [(11, "place")])

    def test_a_place_far_away_in_a_higher_band_is_not_further_along(self):
        # Condition 17: the judge's order, not the distance alone; a way through closed doors or none is never further.
        for left in (53341, 99999):
            last = done_idea(11, at=(WALL_AT[0] + 400, WALL_AT[1]), left=left)
            self.assertIsNotNone(agent.spell(self.WALL + [last])[0], left)

    def test_the_readme_states_every_number_of_the_rule_and_the_search(self):
        readme = (HERE / "README.md").read_text()
        for name in ("STUCK_IDEAS", "WALL_IDEAS", "WALL_RADIUS", "CELL", "MODE_IDEAS", "REFLIES", "STEP_BACK", "STUCK_CAP",
                     "WAY_CAP"):
            said = re.findall(rf"`{name} = (\d+)`", readme)
            self.assertEqual(said, [str(getattr(agent, name))], name)

    # DoD 2: the change of search, told on the page
    def test_the_modes_go_again_back_around_and_again_flies_the_furthest_first(self):
        results = stuck_results(self, self.WALL)
        found = self.run_agent(results, 9, places=near_cells(12), way_with=agent.USED)
        modes = [(idea["mode"], idea["step"]) for idea in found.ideas[10:]]
        self.assertEqual(modes, [("again", 0)] * 3 + [("back", 1)] * 3 + [("around", 2)] * 3)
        # Before the first thought, the routes of the three furthest ideas are flown again, without a model.
        self.assertEqual(self.log[:5], [("try", 0)] * 4 + [("think", False)])
        self.assertEqual(found.ideas[10]["reflown"], [10, 9, 8])
        self.assertEqual(self.model.thoughts, 18)
        self.assertEqual(len(self.lab.tries), 1 + 3 + 9)

    def test_back_replaces_the_best_from_ten_orders_before_the_wall(self):
        results = stuck_results(self, self.WALL + [done_idea(n, step=0, mode="again", at=at)
                                                   for n, at in zip((11, 12, 13), near_cells(3))])
        found = self.run_agent(results, 1, places=near_cells(6)[3:])
        self.assertEqual(found.ideas[-1]["mode"], "back")
        order = self.lab.tries[1]
        self.assertEqual(order["changed"], 109 - 10 - 1)
        self.assertEqual(order["route"].splitlines()[2:], BEST_ORDERS[:98] + ["go 702 -2900"])

    def test_an_attempt_flown_again_that_is_better_becomes_the_best_and_ends_the_spell(self):
        results = stuck_results(self, self.WALL)
        found = self.run_agent(results, 1, places=near_cells(5), better={3})
        kept = json.loads((results / "best.json").read_text())
        self.assertEqual(kept["route"], self.WALL[8]["route"])  # the second flown again: idea 9
        again = found.ideas[10]
        self.assertEqual((again["again"], again["tokens"], again["better"], again["end"]), (9, 0, True, "done"))
        self.assertNotIn("mode", found.ideas[11])
        kinds = [event["kind"] for event in story(results)]
        self.assertLess(kinds.index("stuck"), kinds.index("unstuck"))

    def test_the_story_says_where_it_is_stuck_and_what_it_tries(self):
        results = stuck_results(self, self.WALL)
        self.run_agent(results, 4, places=near_cells(8))
        told = [event for event in story(results) if event["kind"] in ("stuck", "unstuck")]
        self.assertEqual([event["mode"] for event in told], ["again", "back"])
        self.assertEqual(told[0]["text"], "I am stuck near the red key, on the way to the yellow key: 10 of my ideas "
                                          "ended there. Now I try my attempts that got furthest again.")
        self.assertEqual((told[0]["place"], told[0]["ideas"]), (list(WALL_AT), 10))

    def test_around_asks_with_the_labs_groups_first(self):
        self.assertIs(agent.USED, lab.USED)
        history = self.WALL + [done_idea(n, step=s, mode=m, at=at) for (n, s, m), at in
                               zip(((11, 0, "again"), (12, 0, "again"), (13, 0, "again"), (14, 1, "back"), (15, 1, "back"),
                                    (16, 1, "back")), near_cells(6))]
        results = stuck_results(self, history)
        self.run_agent(results, 1, places=near_cells(8)[6:], way_with=lab.USED)
        self.assertEqual([look["opened"] for look in self.lab.looks], [list(lab.USED)])
        self.assertIn("a way of 900 units", self.model.prompts[-1])
        results = stuck_results(self, history)
        self.run_agent(results, 1, places=near_cells(8)[6:], way_with=[3, 17, 32, 40])
        self.assertEqual([look["opened"] for look in self.lab.looks], [list(lab.USED), [3, 17, 32, 40]])
        self.assertIn("with every door opened", self.model.prompts[-1])

    # DoD 3: no repeats
    def repeats(self, how="died", search=0):
        orders = ["go 1 1", "go 2 2", "go 3 3", "go 4 4", "go 5 5"]
        found = agent.Agent(stuck_results(self, [done_idea(1, how=how, order=3, route=HEAD + "\n".join(orders) + "\n",
                                                           search=search)]))
        return lambda changed, seconds=0: found.repeat(HEAD + "\n".join(changed) + "\n", seconds), orders

    def test_a_route_with_the_same_orders_up_to_a_death_is_refused(self):
        repeat, orders = self.repeats()
        self.assertEqual(repeat(orders[:3] + ["go 9 9"]), (1, "died"))
        self.assertEqual(repeat(orders[:3] + ["go 9 9", "go 8 8"]), (1, "died"))

    def test_a_route_that_differs_at_or_before_the_stop_is_flown(self):
        repeat, orders = self.repeats()
        self.assertIsNone(repeat(orders[:2] + ["go 9 9"] + orders[3:]))
        self.assertIsNone(repeat(orders[:2]))

    def test_a_route_that_stood_at_an_order_is_refused(self):
        repeat, orders = self.repeats(how="stood")
        self.assertEqual(repeat(orders[:3] + ["go 9 9"]), (1, "stood"))

    def test_a_route_that_ran_out_of_orders_or_finished_is_never_refused(self):
        for how in ("ended", "finished"):
            repeat, orders = self.repeats(how=how)
            self.assertIsNone(repeat(orders + ["go 9 9"]), how)

    def test_a_longer_search_than_the_one_that_died_is_flown(self):
        repeat, orders = self.repeats(search=0)
        self.assertIsNone(repeat(orders[:3] + ["go 9 9"], 10))
        repeat, orders = self.repeats(search=20)
        self.assertEqual(repeat(orders[:3] + ["go 9 9"], 10), (1, "died"))

    def model_answer(self, *orders, replace_from=4):
        return {"idea": "I change the end.", "reason": "Why not.", "base": "best", "replace_from": replace_from,
                "replace_to": 200, "orders": list(orders), "search_seconds": 0, "x": 1, "y": 2}

    def test_a_repeat_is_not_flown_and_the_model_is_asked_again(self):
        orders = BEST_ORDERS[:3]
        results = stuck_results(self, [done_idea(1, order=3, route=HEAD + "\n".join(orders + ["go 9 9"]) + "\n")])
        found = self.run_agent(results, 1, ideas=[self.model_answer("go 8 8"), self.model_answer("go 7 7", replace_from=3)])
        self.assertEqual(self.model.thoughts, 3)
        self.assertEqual(len(self.lab.tries), 2)  # the start, and the second answer
        self.assertEqual(found.ideas[-1]["tokens"], 10 + 20 + 20)
        self.assertIn("the same as idea 1 up to where that one died", self.model.prompts[-1])

    def test_three_repeats_give_the_idea_up_without_an_attempt_and_the_next_follows(self):
        orders = BEST_ORDERS[:3]
        results = stuck_results(self, [done_idea(1, order=3, route=HEAD + "\n".join(orders + ["go 9 9"]) + "\n")])
        found = self.run_agent(results, 2, ideas=[self.model_answer("go 8 8")] * 3 + [self.model_answer("go 7 7", replace_from=3)])
        given = found.ideas[1]
        self.assertEqual((given["end"], given["tokens"]), ("abandoned", 10 + 3 * 20))
        self.assertEqual(given["why"], "Every route it wrote repeated idea 1 up to where that one ended.")
        self.assertEqual(found.ideas[2]["end"], "done")
        self.assertEqual(self.model.thoughts, 4 + 2)
        self.assertEqual(len(self.lab.tries), 2)  # the start and the second idea; none for the one given up

    def test_an_end_already_seen_in_the_spell_ends_the_mode_at_once(self):
        wall, _ = agent.spell(self.WALL + [done_idea(11, step=0)])
        self.assertEqual(agent.next_step(self.WALL + [done_idea(11, step=0)], wall), 1)
        at = near_cells(1)[0]
        self.assertEqual(agent.next_step(self.WALL + [done_idea(11, step=0, at=at)], wall), 0)

    # DoD 4: the cost of a run
    def test_each_run_has_a_number_and_its_rest_carries_its_own_tokens(self):
        results = stuck_results(self, [])
        seconds = iter([1000.0] * 40 + [1500.0] * 5 + [1000.0] * 40)  # the clock steps back between the two runs
        clock = lambda: next(seconds, 1000.0)  # noqa: E731
        first = self.run_agent(results, 2, clock=clock)
        self.assertEqual(first.totals()["tokens"], 2 * 30)
        second = self.run_agent(results, 1, clock=clock, offset=100)
        self.assertEqual([idea["run"] for idea in second.ideas], [1, 1, 2])
        self.assertEqual({key: second.totals()[key] for key in ("tokens", "uncounted", "ideas", "better")},
                         {"tokens": 30, "uncounted": 0, "ideas": 1, "better": 0})

    def test_the_rest_event_of_a_run_carries_its_totals(self):
        results = stuck_results(self, self.WALL)
        log = []
        with mock.patch.object(agent, "RESULTS", results), mock.patch.object(sys, "argv", ["agent.py", "--ideas", "2"]), \
                mock.patch("agent.signal.signal"), mock.patch("agent.think", side_effect=StandInModel(log)), \
                mock.patch.object(agent.Agent, "lab", side_effect=StandInLab(log, near_cells(6))), \
                mock.patch.object(agent, "time", mock.Mock(time=time.time)), contextlib.redirect_stdout(io.StringIO()):
            agent.main()
        rest = story(results)[-1]
        self.assertEqual({key: rest.get(key) for key in ("kind", "tokens", "ideas", "stuck", "modes")},
                         {"kind": "rest", "tokens": 60, "ideas": 2, "stuck": 2, "modes": ["again"]})

    def test_a_new_run_goes_on_where_the_last_one_stopped(self):
        history = self.WALL + [done_idea(n, step=1, mode="back", depth=10, run=1) for n in range(11, 26)]
        results = stuck_results(self, history)
        found = self.run_agent(results, 1, places=near_cells(3), way_with=agent.USED)
        self.assertEqual((found.ideas[-1]["mode"], found.ideas[-1]["step"], found.ideas[-1]["run"]), ("around", 2, 2))

    def prompts(self, history, off=False):
        results = stuck_results(self, history)
        if off:
            with mock.patch("agent.spell", return_value=(None, [])):
                self.run_agent(results, 1, places=near_cells(9)[6:], way_with=agent.USED)
        else:
            self.run_agent(results, 1, places=near_cells(9)[6:], way_with=agent.USED)
        return sum(len(prompt) for prompt in self.model.prompts)

    def test_a_stuck_ideas_prompts_grow_by_at_most_1500_characters(self):
        long = [dict(idea, idea="I go round the pillar on the left and wait for the lift. " * 4) for idea in self.WALL]
        again = [done_idea(n, step=0, mode="again", at=at) for n, at in zip((11, 12, 13), near_cells(3))]
        back = [done_idea(n, step=1, mode="back", at=at) for n, at in zip((14, 15, 16), near_cells(6)[3:])]
        for history in (long + again, long + again + back):
            grown = self.prompts(history) - self.prompts(history, off=True)
            self.assertGreater(grown, 0)
            self.assertLessEqual(grown, 1500)

    def test_the_stuck_block_keeps_its_cap_with_many_ideas_at_the_wall(self):
        wall, _ = agent.spell([done_idea(n) for n in range(1, 401)])
        self.assertEqual(len(wall["there"]), 400)
        for mode in agent.MODES:
            block = agent.Agent.stuck_block(None, {"wall": wall, "mode": mode, "cut": 99}, "near the red key")
            self.assertLessEqual(len(block), agent.STUCK_CAP)
            self.assertTrue(block.startswith("STUCK: you are stuck near the red key: 400 of your ideas ended there."))


class StuckFiles(unittest.TestCase):
    """Every file the agent reads, fed the shapes of the finish skill: missing, never a crash or a wait (AP-52)."""

    def odd(self, folder, name, shape):
        path = Path(folder) / name
        if shape == "folder":
            path.mkdir()
        elif shape == "pipe":
            os.mkfifo(path)
        elif shape == "link":
            path.symlink_to(Path(folder) / "nowhere")
        elif shape == "bytes":
            path.write_bytes(b"\xff\xfe\x00{\n")
        return path

    def test_a_history_that_is_not_a_regular_file_is_no_history(self):
        code = ("import sys; sys.path[:0] = sys.argv[2:4]; import agent; from pathlib import Path; "
                "print(agent.lines(Path(sys.argv[1])))")
        for shape in ("folder", "pipe", "link", "bytes"):
            with tempfile.TemporaryDirectory() as folder:
                path = self.odd(folder, "ideas.jsonl", shape)
                try:
                    done = subprocess.run([sys.executable, "-B", "-c", code, str(path), str(HERE / "agent"),
                                           str(HERE / "lab")], capture_output=True, text=True, timeout=10)
                except subprocess.TimeoutExpired:
                    self.fail(f"{shape}: the reading waited")
                self.assertEqual((done.returncode, done.stdout.strip()), (0, "([], [1])" if shape == "bytes" else "([], [])"), shape)

    def test_a_best_that_cannot_be_read_gives_the_first_route(self):
        for shape in ("folder", "pipe", "link", "bytes", '{"route": 5}', '{"route": ["go 1 1"]}', "[1]"):
            with tempfile.TemporaryDirectory() as folder:
                results = Path(folder)
                for name in ("in", "out"):
                    (results / name).mkdir()
                (results / "level.json").write_text(json.dumps({"switches": [], "versions": []}))
                if shape.startswith(("{", "[")):
                    (results / "best.json").write_text(shape)
                else:
                    self.odd(folder, "best.json", shape)
                found = agent.Agent(results)
                flown = []
                with mock.patch.object(found, "lab", side_effect=lambda **order: flown.append(order) or dict(BEST)), \
                        contextlib.redirect_stderr(io.StringIO()), self.assertRaises(agent.Stop):
                    found.run(0)
                self.assertEqual(flown[0]["route"], agent.FIRST_ROUTE, shape)

    def test_an_answer_of_the_lab_that_cannot_be_read_is_an_error(self):
        for shape in ("folder", "pipe", "link", "bytes", "[1]", '{"better": true}', '{"found": [1]}'):
            with tempfile.TemporaryDirectory() as folder:
                results = Path(folder)
                for name in ("in", "out"):
                    (results / name).mkdir()
                (results / "level.json").write_text(json.dumps({"switches": [], "versions": []}))
                found = agent.Agent(results)
                if shape.startswith(("{", "[")):
                    (results / "out" / "1.json").write_text(shape)
                else:
                    self.odd(results / "out", "1.json", shape)
                do = "look" if "found" in shape else "try"
                self.assertEqual(found.lab(do=do), {"error": "the answer of the game could not be read"}, shape)

    def test_an_end_that_cannot_be_read_is_no_stop(self):
        good = done_idea(1)
        self.assertEqual(agent.stop_of(good)["at"], list(WALL_AT))
        for bad in (dict(good, result="Not better."), dict(good, result="It ended: somewhere, reached [], 3 units left."),
                    dict(good, result=5), dict(good, end="abandoned"),
                    dict(done_idea(1, how="ended"), result=done_idea(1, how="ended")["result"].replace("was not left", "was gone"))):
            self.assertIsNone(agent.stop_of(bad), bad)
        ended = done_idea(1, how="ended")
        self.assertIsNotNone(agent.stop_of(ended))
        for at in (None, [1], ["a", 2], [True, float("nan")]):
            self.assertIsNone(agent.stop_of(dict(ended, end_at=at)), at)
        for left in (None, "6024", True):
            self.assertIsNone(agent.score_of(agent.stop_of(dict(good, left=left))), left)
        self.assertIsNotNone(agent.spell(Stuck.WALL + [dict(good, number=True), {"number": 12, "end": "done", "result": 5}])[0])


STUCK_NODE = r"""
const vm = require("vm"), fs = require("fs");
const html = fs.readFileSync(process.argv[1], "utf8");
const code = html.split("<script>").map(b => b.split("</script>")[0]).find(b => b.includes("function startLive()"));
const make = () => { const e = { textContent: "", hidden: false, style: {}, className: "", children: [], clientWidth: 0,
  clientHeight: 0, classList: { toggle() {} }, replaceChildren(...c) { e.children = c; }, append(...c) { e.children.push(...c); },
  getContext: () => new Proxy({}, { get: () => () => {} }) }; return e; };
const elements = {}, mind = make(); mind.children = [make(), make(), make()]; elements.mind = mind;
elements.stuck = make(); elements.stuck.hidden = true;
const context = { document: { getElementById: id => elements[id] ||= make(), createElement: make, documentElement: {},
    querySelectorAll: () => [], addEventListener() {} }, addEventListener() {}, history: {},
  getComputedStyle: () => ({ getPropertyValue: () => "" }), requestAnimationFrame: () => 0, setTimeout: () => 0,
  fetch: () => new Promise(() => {}), devicePixelRatio: 1, location: {} };
vm.createContext(context);
vm.runInContext(code + "\nglobalThis.feed = take; globalThis.look = () => ({ text: at('stuck').textContent, hidden: at('stuck').hidden, wall });", context);
console.log(JSON.stringify(JSON.parse(fs.readFileSync(0, "utf8")).map(e => { context.feed(e); return JSON.parse(JSON.stringify(context.look())); })));
"""


class StuckPage(unittest.TestCase):
    """The line under the goals and the ring on the map (AP-52). These checks fail when node is missing."""

    PAGE = HERE.parent / "web" / "live" / "index.html"

    def feed(self, events):
        self.assertIsNotNone(shutil.which("node"), "node is needed for the page's checks")
        done = subprocess.run(["node", "-e", STUCK_NODE, str(self.PAGE)], input=json.dumps(events), capture_output=True,
                              text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr[-400:])
        return json.loads(done.stdout)

    def test_the_line_is_under_the_goals_and_hidden_at_first(self):
        page = self.PAGE.read_text()
        self.assertRegex(page, r'<ul class="goals" id="goals"></ul>\s*<p class="stuck" id="stuck" role="status" hidden></p>\s*'
                               r'<canvas id="map">')

    def test_the_line_says_where_it_is_stuck_and_goes_when_it_is_out(self):
        text = "I am stuck near the red key: 10 of my ideas ended there. Now I go back to an earlier point."
        seen = self.feed([{"kind": "stuck", "text": text, "place": [654, -2928], "ideas": 10, "mode": "back"},
                          {"kind": "unstuck", "text": "Out of the wall: I got further."}])
        self.assertEqual(seen[0], {"text": text, "hidden": False, "wall": [654, -2928]})
        self.assertEqual(seen[1], {"text": "", "hidden": True, "wall": None})

    def test_a_stuck_event_without_text_or_with_markup_shows_no_markup(self):
        seen = self.feed([{"kind": "stuck", "place": [1, 2], "mode": "back"}, {"kind": "unstuck"},
                          {"kind": "stuck", "text": "<b>x</b>", "place": ["a", 2]}])
        self.assertEqual(seen[0], {"text": "", "hidden": True, "wall": None})
        self.assertEqual(seen[1], {"text": "", "hidden": True, "wall": None})
        self.assertEqual(seen[2], {"text": "<b>x</b>", "hidden": False, "wall": None})


def load_replay():
    spec = importlib.util.spec_from_file_location("replay_fixture", HERE / "replay_fixture.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ReplayFixture(unittest.TestCase):
    """The script that counts the live attempts and makes and seeds the replay's fixture (AP-52 conditions 13 and 15):
    it reads only regular files, never through a link, never waits, and writes only where it is told."""

    def setUp(self):
        self.replay = load_replay()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def live(self, path):
        try:
            done = subprocess.run([sys.executable, "-B", str(HERE / "replay_fixture.py"), "live", str(path)],
                                  capture_output=True, text=True, timeout=10)
        except subprocess.TimeoutExpired:
            self.fail(f"{path.name}: the reading waited")
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_live_counts_only_attempts_since_the_deploy(self):
        since = self.replay.SINCE
        events = [{"kind": "attempt", "at": since - 1, "left": 99999, "reached": [1, 2], "id": 1},
                  {"kind": "attempt", "at": since, "left": 6024, "reached": [1, 2], "better": True, "id": 2},
                  {"kind": "attempt", "at": since + 5, "left": 53341, "reached": [1, 2], "id": 3, "route": "go 1 1"},
                  {"kind": "attempt", "at": since + 6, "left": 99999, "reached": [1], "id": 4, "text": "secret words"},
                  {"kind": "attempt", "at": since + 7, "left": None, "reached": [], "id": 5, "withdrawn": True},
                  {"kind": "attempt", "at": since + 8, "left": 0, "time": 54.0, "reached": [1, 2, 3, 4], "id": 6},
                  {"kind": "idea", "at": since + 9, "text": "secret words"}]
        path = self.folder / "story.jsonl"
        path.write_text("".join(json.dumps(event) + "\n" for event in events) + "not json\n[1]\n")
        said = self.live(path)
        self.assertEqual(said.splitlines(), [
            f"attempts since {since} : 4", "unreadable lines (whole file): 2", "keys 1, left 99999: 1",
            "keys 2, left 50000-99998: 1", "keys 2, left <=49999: 1", "keys finished, left <=49999: 1", "better true: 1",
            "ids with left 99999: [4]", f"latest at: {since + 8}"])
        self.assertNotIn("secret", said)
        self.assertNotIn("go 1 1", said)

    def test_live_counts_a_file_that_cannot_be_read_as_missing(self):
        for shape in ("folder", "pipe", "link", "link to a file"):
            path = self.folder / shape.replace(" ", "-")
            if shape == "folder":
                path.mkdir()
            elif shape == "pipe":
                os.mkfifo(path)
            elif shape == "link":
                path.symlink_to(self.folder / "nowhere")
            else:
                (self.folder / "real").write_text(json.dumps({"kind": "attempt", "at": 1797936200, "left": 1}) + "\n")
                path.symlink_to(self.folder / "real")
            said = self.live(path)
            self.assertTrue(said.startswith("the file cannot be read: counted as missing\n"), shape)
            self.assertIn(f"attempts since {self.replay.SINCE} : 0", said)
        path = self.folder / "bytes"
        path.write_bytes(b"\xff\xfe\n" + json.dumps({"kind": "attempt", "at": 1797936200, "left": 1, "reached": []}).encode())
        self.assertIn("keys 0, left <=49999: 1", self.live(path))

    def test_the_fixture_keeps_only_its_fields_and_the_best_before_it(self):
        ideas = [{"number": n, "end": "done", "result": "r", "route": f"route {n}", "reached": [], "left": 1, "died": True,
                  "tokens": 9, "idea": "i", "better": n in (2, 5, 9), "reason": "private", "place": [1, 2], "lesson": "l"}
                 for n in range(1, 10)]
        source = self.folder / "ideas.jsonl"
        source.write_text("".join(json.dumps(idea) + "\n" for idea in ideas))
        with mock.patch.object(self.replay, "FIXTURE", self.folder / "fixture"), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.replay.fixture(str(source), 4, 7), 0)
        kept = [json.loads(line) for line in (self.folder / "fixture" / "ideas.jsonl").read_text().splitlines()]
        self.assertEqual([idea["number"] for idea in kept], [4, 5, 6, 7])
        self.assertEqual({key for idea in kept for key in idea}, set(self.replay.FIELDS))
        self.assertEqual(json.loads((self.folder / "fixture" / "best.json").read_text()), {"route": "route 5"})

    def test_the_fixture_is_not_written_from_a_file_that_cannot_be_read(self):
        for shape in ("folder", "pipe", "link"):
            path = self.folder / shape
            {"folder": path.mkdir, "pipe": lambda: os.mkfifo(path), "link": lambda: path.symlink_to(self.folder / "x")}[shape]()
            with mock.patch.object(self.replay, "FIXTURE", self.folder / "fixture"), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(self.replay.fixture(str(path), 1, 9), 1, shape)
            self.assertFalse((self.folder / "fixture").exists())

    def fixture(self, ideas, best):
        folder = self.folder / "fixture"
        folder.mkdir(exist_ok=True)
        (folder / "ideas.jsonl").write_text(ideas)
        (folder / "best.json").write_text(best)
        return folder

    def test_seed_makes_fresh_results_from_the_fixture_only(self):
        idea = {"number": 4, "end": "done", "route": "r", "result": "x", "reached": [], "left": 1, "better": False}
        folder = self.fixture(json.dumps(idea) + "\n", json.dumps({"route": "r"}))
        results = self.folder / "results"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.replay.seed(folder, results), 0)
            self.assertEqual(json.loads((results / "ideas.jsonl").read_text()), idea)
            self.assertEqual(json.loads((results / "best.json").read_text()), {"route": "r"})
            self.assertEqual(self.replay.seed(folder, results), 1)  # never over what an earlier run left

    def test_seed_refuses_a_fixture_of_another_shape(self):
        idea = {"number": 4, "end": "done", "route": "r", "result": "x", "reached": [], "left": 1, "better": False}
        for ideas, best in ((json.dumps(dict(idea, route=5)) + "\n", '{"route": "r"}'), (json.dumps(idea) + "\n", "[1]"),
                            ("\xff\n", '{"route": "r"}'), ("", '{"route": "r"}'), (json.dumps(idea) + "\n", "{")):
            folder = self.fixture(ideas, best)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(self.replay.seed(folder, self.folder / "results"), 1, (ideas, best))
            self.assertFalse((self.folder / "results").exists())
        for shape in ("folder", "pipe", "link"):
            folder = self.folder / f"odd-{shape}"
            folder.mkdir()
            path = folder / "ideas.jsonl"
            {"folder": path.mkdir, "pipe": lambda: os.mkfifo(path), "link": lambda: path.symlink_to(folder / "x")}[shape]()
            (folder / "best.json").write_text('{"route": "r"}')
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(self.replay.seed(folder, self.folder / "results"), 1, shape)


class StandInModelProgram(unittest.TestCase):
    """The stand-in for the model of the replay answers only the agent's thoughts and counts (AP-52 condition 10)."""

    def call(self, arguments, folder):
        environment = os.environ | {"STAND_IN_COUNTS": str(folder / "counts.json"), "STAND_IN_ANSWERS": str(folder / "answers.jsonl")}
        return subprocess.run([str(HERE / "stand_in" / "claude"), *arguments], input="the prompt", capture_output=True,
                              text=True, timeout=10, env=environment)

    def test_it_answers_thoughts_in_turn_and_refuses_every_other_call(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            answers = [{"idea": "one"}, {"idea": "two"}]
            (folder / "answers.jsonl").write_text("".join(json.dumps(answer) + "\n" for answer in answers))
            wonder = self.call(["-p", "--json-schema", json.dumps(agent.WONDER)], folder)
            self.assertEqual(json.loads(wonder.stdout)["structured_output"]["look"], [])
            got = [json.loads(self.call(["-p", "--json-schema", json.dumps(agent.IDEA)], folder).stdout) for _ in range(3)]
            self.assertEqual([answer["structured_output"]["idea"] for answer in got], ["one", "two", "one"])
            self.assertEqual(got[0]["usage"], {"input_tokens": 0, "output_tokens": 0})
            for other in (["-p", "--model", "haiku"], [], ["--json-schema"]):
                refused = self.call(other, folder)
                self.assertEqual((refused.returncode, refused.stdout), (1, ""), other)
            self.assertEqual(json.loads((folder / "counts.json").read_text()),
                             {"ideas": 3, "thoughts": 4, "refused_other": 3})

    def test_the_guards_question_is_counted_apart_from_any_other_refused_call(self):
        """Condition 24: the guard's own question, imported from the hook, is `refused_guard`; any other is not."""
        hooks = str(HERE.parents[1] / ".claude" / "hooks")
        sys.path.insert(0, hooks)
        try:
            import usage_guard
        finally:
            sys.path.remove(hooks)
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            guard = self.call(usage_guard.PROBE[1:], folder)
            self.assertEqual((guard.returncode, guard.stdout), (1, ""))
            self.assertEqual(json.loads((folder / "counts.json").read_text()), {"refused_guard": 1})
            for other in (usage_guard.PROBE[1:-1], ["-p", "Reply with: ok"], ["--json-schema", "not json", "-p"]):
                self.assertEqual(self.call(other, folder).returncode, 1, other)
            self.assertEqual(json.loads((folder / "counts.json").read_text()), {"refused_guard": 1, "refused_other": 3})
        text = (HERE / "stand_in" / "claude").read_text()
        for switch in usage_guard.SWITCHES:
            self.assertNotIn(switch, text)

    def odd(self, path, shape):
        if shape == "folder":
            path.mkdir()
        elif shape == "pipe":
            os.mkfifo(path)
        elif shape == "link":
            path.symlink_to(path.parent / "nowhere")
        elif shape == "bytes":
            path.write_bytes(b"\xff\xfe{\n")
        else:
            path.write_text(shape)

    def test_answers_and_counts_that_cannot_be_read_count_as_missing_and_never_wait(self):
        """Condition 23: each file of the stand-in fed the bad shapes; it says so, never crashes, never waits."""
        idea = ["-p", "--json-schema", json.dumps(agent.IDEA)]
        good = json.dumps({"idea": "one"}) + "\n"
        for shape in ("folder", "pipe", "link", "bytes", "[1]\n", "not json\n5\n", ""):
            with tempfile.TemporaryDirectory() as name:
                folder = Path(name)
                self.odd(folder / "answers.jsonl", shape)
                try:
                    done = self.call(idea, folder)
                except subprocess.TimeoutExpired:
                    self.fail(f"answers {shape!r}: the reading waited")
                self.assertNotIn("Traceback", done.stderr, shape)
                self.assertEqual((done.returncode, done.stdout), (1, ""), shape)
                self.assertIn("stand-in: ", done.stderr, shape)
                self.assertEqual(json.loads((folder / "counts.json").read_text()), {"unanswered": 1}, shape)
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "answers.jsonl").write_bytes(b"\xff\n[1]\n" + good.encode())
            done = self.call(idea, folder)
            self.assertNotIn("Traceback", done.stderr)
            self.assertEqual(json.loads(done.stdout)["structured_output"], {"idea": "one"})
            self.assertIn("2 lines of the answers of another shape skipped", done.stderr)
        for shape in ("folder", "pipe", "link", "bytes", "[1]", '{"ideas": "3", "thoughts": true, "refused_other": 2}', "{"):
            with tempfile.TemporaryDirectory() as name:
                folder = Path(name)
                (folder / "answers.jsonl").write_text(good)
                self.odd(folder / "counts.json", shape)
                try:
                    done = self.call(idea, folder)
                except subprocess.TimeoutExpired:
                    self.fail(f"counts {shape!r}: the reading waited")
                self.assertNotIn("Traceback", done.stderr, shape)
                self.assertEqual((done.returncode, json.loads(done.stdout)["structured_output"]), (0, {"idea": "one"}), shape)
                if shape in ("folder", "pipe", "link"):
                    self.assertIn("the counts cannot be written", done.stderr, shape)
                elif shape.startswith('{"ideas"'):
                    self.assertEqual(json.loads((folder / "counts.json").read_text()),
                                     {"refused_other": 2, "ideas": 1, "thoughts": 1}, shape)
                else:
                    self.assertIn("the counts are of another shape", done.stderr, shape)
                    self.assertEqual(json.loads((folder / "counts.json").read_text()), {"ideas": 1, "thoughts": 1}, shape)


REPLAY_CALL = ("import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); import replay_fixture as r; "
               "r.FIXTURE = Path(sys.argv[2]); r.RESULTS = Path(sys.argv[3]); sys.exit(r.main(sys.argv[4:]))")


class ReplayShapes(unittest.TestCase):
    """Condition 23 of runs/AP-52/10-plan-decision.md: every file each mode of replay_fixture.py reads, fed bytes that do
    not decode, JSON of another shape, a folder, a pipe and a link to nowhere, and a fixture with no wall: each counts
    as missing or is skipped, is said so, and nothing crashes or waits (10 s, as StuckFiles)."""

    IDEA = {"number": 4, "end": "done", "route": HEAD, "result": "x", "reached": [], "left": 1, "better": False}

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.fixture = self.folder / "fixture"
        self.fixture.mkdir()
        self.results = self.folder / "results"

    def mode(self, label, *arguments):
        try:
            done = subprocess.run([sys.executable, "-B", "-c", REPLAY_CALL, str(HERE), str(self.fixture), str(self.results),
                                   *arguments], capture_output=True, text=True, timeout=10,
                                  env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"})
        except subprocess.TimeoutExpired:
            self.fail(f"{label}: the reading waited")
        self.assertNotIn("Traceback", done.stderr, f"{label}: {done.stderr[-300:]}")
        return done.returncode, done.stdout

    def put(self, path, shape):
        """A file of a bad shape: a kind of file, bytes that do not decode, or a text as it is."""
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        elif os.path.lexists(path):
            path.unlink()
        if shape == "folder":
            path.mkdir()
        elif shape == "pipe":
            os.mkfifo(path)
        elif shape == "link":
            path.symlink_to(path.parent / "nowhere")
        elif shape == "bytes":
            path.write_bytes(b"\xff\xfe{\n")
        else:
            path.write_text(shape)

    def lines(self, *ideas):
        return "".join(json.dumps(idea) + "\n" for idea in ideas)

    def bad_ideas(self):
        idea = self.IDEA
        return ["folder", "pipe", "link", "bytes", "[1]\n", self.lines({k: v for k, v in idea.items() if k != "number"}),
                self.lines({k: v for k, v in idea.items() if k != "end"}), self.lines({k: v for k, v in idea.items() if k != "route"}),
                self.lines(dict(idea, number="4")), self.lines(dict(idea, end=5)), self.lines(dict(idea, route=5))]

    def test_live_skips_lines_and_fields_of_another_shape(self):
        import replay_fixture
        since = replay_fixture.SINCE
        story = self.folder / "story.jsonl"
        story.write_bytes(b"\xff\xfe{\n[1]\nnot json\n" + self.lines(
            {"kind": "attempt", "at": "x", "left": 1}, {"kind": "attempt", "at": [since], "left": 1},
            {"kind": "attempt", "at": since + 1, "reached": "ab", "left": "5", "id": "z", "better": "yes", "time": "1"}).encode())
        code, said = self.mode("story", "live", str(story))
        self.assertEqual(code, 0)
        self.assertIn(f"attempts since {since} : 1", said)
        self.assertIn("unreadable lines (whole file): 3", said)
        self.assertIn("keys ?, left no measure: 1", said)

    def test_fixture_skips_ideas_of_another_shape_and_says_so(self):
        ideas = [dict(self.IDEA, number=n, route=f"route {n}", better=n == 2) for n in (1, 2, 3)]
        source = self.folder / "source.jsonl"
        source.write_bytes(b"\xff\xfe{\n[1]\n" + "".join(self.bad_ideas()[5:]).encode() + self.lines(*ideas).encode()
                           + self.lines(dict(self.IDEA, number=7, route=5, better=True)).encode())
        code, said = self.mode("source", "fixture", str(source), "1", "9")
        self.assertEqual(code, 0, said)
        self.assertIn("7 ideas of another shape skipped", said)
        self.assertIn("2 unreadable lines skipped", said)
        kept = [json.loads(line) for line in (self.fixture / "ideas.jsonl").read_text().splitlines()]
        self.assertEqual([idea["number"] for idea in kept], [1, 2, 3])
        self.assertEqual(json.loads((self.fixture / "best.json").read_text()), {"route": "route 2"})

    def test_seed_answers_and_report_count_a_fixture_of_another_shape_as_missing(self):
        (self.folder / "done").mkdir()
        for mode in (["seed"], ["answers"], ["report", str(self.folder / "done")]):
            for ideas in self.bad_ideas():
                self.put(self.fixture / "ideas.jsonl", ideas)
                self.put(self.fixture / "best.json", '{"route": "r"}')
                code, said = self.mode(f"{mode[0]} ideas {ideas!r}", *mode)
                self.assertEqual(code, 1, (mode, ideas, said))
                self.assertIn("not of its shape", said, (mode, ideas))
            for best in ("folder", "pipe", "link", "bytes", "[1]", "{", '{"route": 5}'):
                self.put(self.fixture / "ideas.jsonl", self.lines(self.IDEA))
                self.put(self.fixture / "best.json", best)
                code, said = self.mode(f"{mode[0]} best {best!r}", *mode)
                self.assertEqual(code, 1, (mode, best, said))
                self.assertIn("best.json has no route", said, (mode, best))
            self.assertFalse(self.results.exists())
            self.assertFalse((self.fixture / "answers.jsonl").exists())

    def wall_fixture(self, best=f"{HEAD}go 600 -300\n"):
        ideas = [done_idea(n) for n in range(1, 11)]
        self.put(self.fixture / "ideas.jsonl", self.lines(*ideas))
        self.put(self.fixture / "best.json", json.dumps({"route": best}))

    def test_answers_and_report_on_a_fixture_with_no_wall_or_a_route_that_cannot_be_read(self):
        self.put(self.fixture / "ideas.jsonl", self.lines(done_idea(4)))
        self.put(self.fixture / "best.json", json.dumps({"route": f"{HEAD}go 600 -300\n"}))
        code, said = self.mode("no wall", "answers")
        self.assertEqual((code, said.strip()), (1, "the fixture has no wall; no answers are written"))
        self.results.mkdir()
        self.put(self.results / "ideas.jsonl", self.lines(dict(done_idea(61), run=1)))
        code, said = self.mode("no wall", "report", str(self.results))
        self.assertEqual(code, 0)
        self.assertIn("the fixture has no wall", said)
        self.assertIn("idea 61: done", said)
        self.assertIn("None units from the wall", said)
        self.wall_fixture(best="not a route")
        code, said = self.mode("best route", "answers")
        self.assertEqual((code, said.strip()), (1, "the best route cannot be read; no answers are written"))
        self.wall_fixture()
        lines = (self.fixture / "ideas.jsonl").read_text().splitlines()
        lines[0] = json.dumps(dict(json.loads(lines[0]), route="not a route"))
        self.put(self.fixture / "ideas.jsonl", "\n".join(lines) + "\n")
        code, said = self.mode("idea route", "answers")
        self.assertEqual(code, 0, said)
        self.assertIn("left out [1", said)

    def test_report_skips_results_of_another_shape_and_says_so(self):
        self.wall_fixture()
        self.results.mkdir()
        odd = [{"run": 1, "left": 5}, {"run": 1, "end": "done"}, {"run": 1, "number": "5", "end": "done"},
               {"run": 1, "number": 6}, {"run": 1, "number": 7, "end": 5}]
        self.put(self.results / "ideas.jsonl", "\ufffd{\n[1]\n" + self.lines(*odd, dict(done_idea(8), run=1)))
        self.put(self.results / "story.jsonl", "[1]\nnot json\n" + self.lines({"kind": "rest", "why": 5, "ideas": "x"}))
        self.put(self.results / "stand-in-counts.json", "[1]")
        code, said = self.mode("results", "report", str(self.results))
        self.assertEqual(code, 0, said)
        self.assertIn("ideas.jsonl: 2 unreadable lines and 5 ideas of another shape (number or end) skipped", said)
        self.assertIn("idea 8: done", said)
        self.assertIn("story.jsonl: 2 unreadable lines skipped", said)
        self.assertIn("stand-in-counts.json is of another shape: counted as missing", said)
        for name in ("ideas.jsonl", "story.jsonl", "stand-in-counts.json"):
            for shape in ("folder", "pipe", "link", "bytes"):
                self.put(self.results / name, shape)
                code, said = self.mode(f"{name} {shape}", "report", str(self.results))
                self.assertEqual(code, 0, said)
                if shape != "bytes":
                    self.assertIn(f"{name} cannot be read: counted as missing", said, shape)
                self.put(self.results / name, "")


if __name__ == "__main__":
    unittest.main()
