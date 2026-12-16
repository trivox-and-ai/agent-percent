"""Films the best attempt once, off-line and without a screen, and replays the film only while a page is open.

The engine renders a film from the attempt's demo with -viddump: it draws into its own buffer and pipes each frame to
the encoder named in the project's capture config, at 24 frames a second whatever else the computer does. There is no
screen in the lab, so nothing else can be drawn into the picture. What can still reach the picture is what the engine
is given, and that is guarded:

- before the render: the command line is the fixed one built here, with no option that loads a file; the Freedoom
  IWAD, the engine's own WAD and the capture config have the SHA-256 values pinned in PINS; no display is set and no X
  server runs;
- after it: the engine ended with 0, its log names exactly the two pinned files, the film holds the number of frames
  that the attempt makes (within FRAME_TOLERANCE short), each 960x720, and the config is unchanged.

Anything else deletes the output, and the story says "the film is refused" with a short code. A film is stored in
films/<name>/<ms>.jpg, named by what makes the picture, with film.json (its pins and what the page is told) and
`complete`, written last. It is made once for each new best attempt and kept across restarts.

Bounds: one render at a time, and a newer best stops it; at most one render start in RENDER_EVERY seconds, kept in
films/started across restarts; at most KEEP film folders; the engine runs at nice NICE, behind the lab's own work.

Nothing is replayed while nobody watches: the page server touches the file `watched` while a page is open, and the
projector rests when it is older than GRACE.
"""
import hashlib
import json
import math
import os
import re
import shutil
import signal
import struct
import subprocess
import sys
import threading
import time
from pathlib import Path

from engine import PROGRAM, STEPS_PER_SECOND, WAD, demo

ENGINE_WAD = "/usr/share/dsda-doom/dsda-doom.wad"
CONFIG = Path(__file__).resolve().with_name("capture.cfg")
# Set from the image that lab/Dockerfile builds (Debian's packages at their pinned versions, and capture.cfg), read
# there with sha256sum on 2026-12-15; a changed byte of any of them stops every render.
PINS = {
    "freedoom1.wad": "eacb07ab47aabb14a225d7084acfea1be6fb6a11172b20f0a1a10e4ef9cbf76d",
    "dsda-doom.wad": "22d3e290841567a8dec3426a7c1691b2ad10ec8efbf6811d8fc1beaf1457ace8",
    "capture.cfg": "7405daf5a55bc5d8cd68a361bc38058d1e83308739e5e69c69c6dce5caaae2ad",
}
FPS = 24
SIZE = (960, 720)
AFTER = 3  # seconds that the player stands still after the last step, so that the end can be seen
FRAME_TOLERANCE = 3  # frames that a whole film may be short of the attempt's count: the engine's first and last
NICE = 10  # the render runs behind the lab's own search
RENDER_EVERY = 300  # seconds at least between two render starts
KEEP = 2  # film folders at most: the one shown and the one being rendered
GRACE = 5  # seconds without a sign of a viewer before the projector rests; a reload of the page takes less
HOLD = "disk-hold"  # the monitor's marker in the results folder: while it exists no film is rendered
CHECK = 0.2  # seconds between two looks at `watched` while resting
X_SERVERS = {"Xvfb", "Xorg", "X", "Xwayland"}


class Refused(Exception):
    """The guard refused a render; `code` is short and names no path, option or log text."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


class Cut(Exception):
    """A newer best came while the render ran."""


def command(first):
    """The engine's whole command line: nothing in it is taken from outside, only the step to begin at."""
    return ["nice", "-n", str(NICE), PROGRAM, "-iwad", WAD, "-noautoload", "-nosound", "-geometry",
            f"{SIZE[0]}x{SIZE[1]}", "-vidmode", "sw", "-config", "capture.cfg", "-timedemo", "run.lmp",
            "-skiptic", str(int(first)), "-viddump", "film.mkv"]


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def refused_command(line, first):
    return None if line == command(first) else "input"


def refused_inputs(config):
    """'pin' unless the three files that make the picture are the pinned ones."""
    try:
        found = {"freedoom1.wad": sha256(WAD), "dsda-doom.wad": sha256(ENGINE_WAD), "capture.cfg": sha256(config)}
    except OSError:
        return "pin"
    return None if found == PINS else "pin"


def refused_screen(environ=None, sockets=Path("/tmp/.X11-unix"), processes=Path("/proc")):
    """'screen' when a display is set or an X server runs: the lab has no screen, and a film never comes from one."""
    environ = os.environ if environ is None else environ
    if environ.get("DISPLAY") or environ.get("WAYLAND_DISPLAY"):
        return "screen"
    if sockets.is_dir() and any(sockets.iterdir()):
        return "screen"
    for comm in processes.glob("[0-9]*/comm"):
        try:
            if comm.read_text().strip() in X_SERVERS:
                return "screen"
        except OSError:
            continue
    return None


def expected(film):
    """(fewest, most) frames of a whole film of this attempt."""
    exact = (len(film["steps"]) - film["first"] + AFTER * STEPS_PER_SECOND) * FPS / STEPS_PER_SECOND
    return math.floor(exact) - FRAME_TOLERANCE, math.ceil(exact)


def jpeg_size(data):
    """(width, height) from a JPEG's frame header, or None."""
    at = 2
    if data[:2] != b"\xff\xd8":
        return None
    while at + 9 <= len(data):
        if data[at] != 0xFF:
            return None
        marker = data[at + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[at + 5:at + 9])
            return width, height
        at += 2 + struct.unpack(">H", data[at + 2:at + 4])[0]
    return None


ADDING = re.compile(r"^\s*adding (\S.*?)\s*$")


def refused_result(code, log, frames, film):
    if code != 0:
        return "exit"
    added = sorted(found[1] for found in map(ADDING.match, log.splitlines()) if found)
    if added != sorted([WAD, ENGINE_WAD]):
        return "log"
    fewest, most = expected(film)
    if not fewest <= len(frames) <= most:
        return "frames"
    if any(jpeg_size(frame) != SIZE for frame in frames):
        return "size"
    return None


def cut(path):
    """The JPEG frames of an MJPEG file."""
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return []
    return [b"\xff\xd8\xff" + part for part in data.split(b"\xff\xd8\xff")[1:]]


def quiet(folder):
    """The engine's whole environment: no display, no sound, and its own folder for whatever it writes."""
    return {"PATH": "/usr/bin:/bin", "HOME": str(folder), "XDG_RUNTIME_DIR": str(folder), "SDL_VIDEODRIVER": "dummy",
            "SDL_AUDIODRIVER": "dummy"}


def finish(process, stop):
    """Wait for the engine, or kill it and all it started when `stop()` says so; its processor seconds."""
    try:
        while True:
            done, status, usage = os.wait4(process.pid, os.WNOHANG)
            if done:
                process.returncode = os.waitstatus_to_exitcode(status)
                return usage.ru_utime + usage.ru_stime
            if stop():
                raise Cut()
            time.sleep(0.1)
    finally:
        if process.returncode is None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            os.waitpid(process.pid, 0)
            process.returncode = -9


def facts(film):
    """What the page is told about a film: everything but the steps."""
    return {key: value for key, value in film.items() if key != "steps"}


def film_name(film, engine):
    """A name for what makes the picture: the attempt, the skip, the frame rate and every pinned input."""
    made = {"level": film["level"], "steps": b"".join(film["steps"]).hex(), "first": film["first"], "after": AFTER,
            "fps": FPS, "pins": PINS, "engine": engine}
    return hashlib.sha256(json.dumps(made, sort_keys=True).encode()).hexdigest()[:16]


def render(film, films, engine, stop=lambda: False, added=(), footer=b""):
    """Render a film behind the guard into films/<name>/ and return (that folder, the engine's processor seconds).

    `added` and `footer` exist only for the guard's own checks, from test_show.py and the one-off check on the server:
    they can only add an input (options after the fixed command line, bytes after the demo), never take one away or
    pass a check, and nothing in the lab or in `show` gives them. The guard refuses the render they make."""
    name = film_name(film, engine)
    work = Path(films) / (name + ".part")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    try:
        steps = list(film["steps"]) + [bytes(4)] * AFTER * STEPS_PER_SECOND
        (work / "run.lmp").write_bytes(demo(film["level"], steps) + bytes(footer))
        config = work / "capture.cfg"
        shutil.copyfile(CONFIG, config)
        config.chmod(0o444)
        line = command(film["first"]) + [str(part) for part in added]
        problem = refused_command(line, film["first"]) or refused_inputs(config) or refused_screen()
        if problem:
            raise Refused(problem)
        with open(work / "log.txt", "wb") as log:
            process = subprocess.Popen(line, cwd=work, env=quiet(work), stdin=subprocess.DEVNULL, stdout=log,
                                       stderr=subprocess.STDOUT, start_new_session=True)
        seconds = finish(process, stop)
        frames = cut(work / "film.mjpeg")
        log = (work / "log.txt").read_text(errors="replace")
        problem = refused_result(process.returncode, log, frames, film) or refused_inputs(config)
        if problem:
            raise Refused(problem)
        for path in list(work.iterdir()):  # the engine's log, the demo, the config and whatever else it wrote
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
        for number, picture in enumerate(frames):
            (work / f"{number * 1000 // FPS:07d}.jpg").write_bytes(picture)
        (work / "film.json").write_text(json.dumps({"pins": {**PINS, "engine": engine}, "film": facts(film),
                                                    "frames": len(frames)}))
        stored = Path(films) / name
        shutil.rmtree(stored, ignore_errors=True)
        work.rename(stored)
        (stored / "complete").write_text("")  # last: a film without it is never replayed and is deleted
        return stored, seconds
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise


class Projector:
    """Renders each new best once and replays the newest film while someone watches."""

    def __init__(self, folder, tell, engine):
        self.folder, self.tell, self.engine = Path(folder), tell, engine
        self.films = self.folder / "films"
        self.present = None  # (folder, facts) of the film that is replayed
        self.wanted = None  # (name, attempt): the newest best attempt that has no film yet
        self.refused = set()  # names whose render failed: never tried twice
        self.change = threading.Condition()

    def pins(self):
        return {**PINS, "engine": self.engine}

    def usable(self, folder):
        try:
            return (folder / "complete").exists() and json.loads((folder / "film.json").read_text())["pins"] == self.pins()
        except (OSError, ValueError, KeyError, TypeError):
            return False

    def prepare(self):
        """Before the page may start: unfinished films and films made from other inputs go; the newest is shown."""
        self.films.mkdir(parents=True, exist_ok=True)
        kept = []
        for path in self.films.iterdir():
            if path.is_dir():
                if self.usable(path):
                    kept.append(path)
                else:
                    shutil.rmtree(path, ignore_errors=True)
        kept.sort(key=lambda path: (path / "complete").stat().st_mtime)
        for old in kept[:-1]:
            shutil.rmtree(old, ignore_errors=True)
        if kept:
            self.present = (kept[-1], json.loads((kept[-1] / "film.json").read_text())["film"])

    def start(self):
        threading.Thread(target=self.replaying, daemon=True).start()
        threading.Thread(target=self.rendering, daemon=True).start()

    def show(self, film, best):
        """An attempt was judged. Only a new best gets a film; one that is stored already is shown at once."""
        if not best:
            return
        name = film_name(film, self.engine)
        with self.change:
            if (self.films / name / "complete").exists():
                self.present, self.wanted = (self.films / name, facts(film)), None
            elif name not in self.refused and (self.wanted or (None,))[0] != name:
                self.wanted = (name, film)
            self.change.notify_all()

    # Rendering

    def rendering(self):
        while True:
            try:
                self.render_turn()
            except Exception as error:  # whatever it is, the projector goes on with the film it has
                self.say(f"the film is not made ({type(error).__name__})")
                time.sleep(2)

    def last_start(self):
        try:
            return float((self.films / "started").read_text())
        except FileNotFoundError:
            return float("-inf")
        except (OSError, ValueError):
            return time.time()  # unreadable: as if a render had just begun

    def held(self):
        """Whether the resource monitor holds large writes (AP-40): its marker is in the results folder."""
        return (self.folder / HOLD).exists()

    def render_turn(self):
        with self.change:
            while self.wanted is None:
                self.change.wait()
            name, film = wanted = self.wanted
        if self.held():  # the disk is nearly full: no new film until the monitor lifts the hold; the best waits
            time.sleep(1.0)
            return
        left = self.last_start() + RENDER_EVERY - time.time()
        if left > 0:  # the newest best waits for its turn; a newer one may come meanwhile
            time.sleep(min(left, 1.0))
            return
        (self.films / "started").write_text(f"{time.time():.3f}")
        self.tidy()
        try:
            stored, seconds = render(film, self.films, self.engine, stop=lambda: self.wanted is not wanted or self.held())
        except Cut:
            return
        except Refused as refused:
            self.refused.add(name)
            self.say(f"the film is refused ({refused.code})")
            self.drop(wanted)
            return
        except Exception as error:
            self.refused.add(name)
            self.say(f"the film is not made ({type(error).__name__})")
            self.drop(wanted)
            return
        with self.change:
            self.present = (stored, facts(film))
            if self.wanted is wanted:
                self.wanted = None
        self.tell("rendered", frames=len(list(stored.glob("*.jpg"))), processor=round(seconds, 1))

    def drop(self, wanted):
        with self.change:
            if self.wanted is wanted:
                self.wanted = None

    def tidy(self):
        """Before a render: every folder but the film shown goes, so that at most KEEP are there while it runs."""
        shown = self.present[0] if self.present else None
        for path in self.films.iterdir():
            if path.is_dir() and path != shown:
                shutil.rmtree(path, ignore_errors=True)
        folders = [path for path in self.films.iterdir() if path.is_dir()]
        if len(folders) > KEEP - 1:
            raise RuntimeError("film folders are not deleted")

    # Replaying

    def replaying(self):
        while True:
            try:
                self.turn()
            except Exception as error:  # whatever it is, the page says so and the film gets its next chance
                self.say(f"the picture stands still ({type(error).__name__})")
                time.sleep(2)

    def turn(self):
        """Replays the present film once while someone watches; or rests."""
        present = self.present
        if present is None or not self.watched():
            time.sleep(CHECK)
            return
        self.replay(*present)

    def watched(self):
        """Whether a page was open in the last GRACE seconds."""
        try:
            return time.time() - (self.folder / "watched").stat().st_mtime < GRACE
        except FileNotFoundError:
            return False

    def replay(self, folder, told):
        """Copies the stored frames to the picture at their times; no engine and no encoder."""
        frames = sorted((int(path.stem), path) for path in folder.glob("*.jpg"))
        began = time.time()
        self.tell("film", began=began, seconds=round(len(frames) / FPS, 1), again=True, best=True, **told)
        for at, path in frames:
            while time.time() - began < at / 1000:
                if not self.watched():
                    return
                time.sleep(min(0.02, max(0.0, at / 1000 - (time.time() - began))))
            try:
                self.put(path.read_bytes())
            except FileNotFoundError:  # tidied away for a newer film: the next turn shows that one
                return

    def put(self, picture):
        new = self.folder / "live.new"
        new.write_bytes(picture)
        new.rename(self.folder / "live.jpg")

    def say(self, why):
        """Tell the story that the picture stopped; a story that cannot be written must not end the projector."""
        try:
            self.tell("stopped", why=why)
        except Exception as error:
            print(f"the story is not written: {type(error).__name__}", file=sys.stderr, flush=True)
