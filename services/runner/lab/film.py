"""Plays an attempt at real speed on the virtual screen and writes the picture as a JPEG file, again and again.

Only the game may be in the picture. Every frame is held back until a listing of the windows on the screen that began
after it was taken found only the game; with any other window it is thrown away, the picture stops, and the story says
why. The windows are listed a few times a second beside the grabber, not once for every frame.

An attempt is filmed once: the frames that were shown are kept in films/<n>/ under the millisecond they were taken at,
and the film is replayed from them, without the game and the grabber. Nothing is filmed or replayed while nobody watches:
the page server touches the file `watched` while a page is open, and the projector rests when it is older than GRACE.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections import deque
from pathlib import Path

from engine import PROGRAM, STEPS_PER_SECOND, WAD, demo

DISPLAY, SIZE = ":9", "960x720"
AFTER = 3  # seconds that the player stands still after the last step, so that the end can be seen
GRACE = 5  # seconds without a sign of a viewer before the projector rests; a reload of the page takes less
CHECK = 0.2  # seconds between two looks at `watched` while resting
LISTING = 0.15  # seconds between two listings of the windows while filming
SPACING = 0.03  # seconds at least between two frames put on the picture, so that the page sees each of them
OURS = re.compile(r': \("dsda-doom" "dsda-doom"\)  \d+x\d+\S*  \S+$')  # the program, which no title can imitate


def foreign(listing):
    """The windows that are not the game's, from the output of `xwininfo -root -children`."""
    windows = [line.strip() for line in listing.splitlines() if re.match(r"\s+0x[0-9a-f]+ ", line)]
    return [line for line in windows if not OURS.search(line)]


def windows():
    return subprocess.run(["xwininfo", "-display", DISPLAY, "-root", "-children"], capture_output=True, text=True,
                          timeout=5, check=True).stdout


SCREEN_START = 300  # seconds at most for the virtual screen to come up; it is waited for while it runs


def start_screen():
    """Start the virtual screen and wait while it comes up: as long as it runs, up to SCREEN_START seconds, because on a
    loaded computer that takes longer than on an idle one."""
    screen = subprocess.Popen(["Xvfb", DISPLAY, "-screen", "0", SIZE + "x24", "-nolisten", "tcp"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + SCREEN_START
    while time.time() < end and screen.poll() is None:
        if subprocess.run(["xwininfo", "-display", DISPLAY, "-root"], capture_output=True).returncode == 0:
            return screen
        time.sleep(0.2)
    screen.kill()
    raise RuntimeError("the virtual screen does not start")


class Gate:
    """Frames wait here until a listing of the windows that began after they were taken found only the game."""

    def __init__(self):
        self.held, self.cleared, self.foreign, self.last = deque(), float("-inf"), False, float("-inf")
        self.lock = threading.Lock()

    def hold(self, at, picture):
        with self.lock:
            self.held.append((at, picture))

    def listed(self, began, listing):
        with self.lock:
            if foreign(listing):
                self.foreign = True
                self.held.clear()
            elif not self.foreign:
                self.cleared = max(self.cleared, began)

    def ready(self, now):
        """The next frame that may be shown, as a list of none or one, one at least SPACING after the one before."""
        with self.lock:
            if self.foreign or not self.held or self.held[0][0] >= self.cleared or now - self.last < SPACING:
                return []
            self.last = now
            return [self.held.popleft()]


class Projector(threading.Thread):
    """Shows the present film over and over until it gets another one."""

    def __init__(self, folder, tell):
        super().__init__(daemon=True)
        self.folder, self.tell = Path(folder), tell
        self.film, self.number, self.change = None, 0, threading.Condition()
        self.films, self.shown = self.folder / "films", 0

    def show(self, film):
        """film: dict with level, steps, first (step to begin at), and whatever the page wants to know."""
        with self.change:
            self.film = film
            self.number += 1
            self.change.notify()

    def run(self):
        shutil.rmtree(self.films, ignore_errors=True)  # the numbers begin again with the lab: old films are not ours
        while True:
            self.turn()

    def turn(self):
        """Shows the present film once: from its frames when it was filmed whole, else by filming it; or rests."""
        with self.change:
            while self.film is None:
                self.change.wait()
            film, number = self.film, self.number
        if not self.watched():
            time.sleep(CHECK)
            return
        try:
            if (self.films / str(number) / "complete").exists():
                self.replay(film, number)
            else:
                self.play(film, number, again=number == self.shown)
        except Exception as error:  # whatever it is, the page says so and the next film gets its chance
            self.say(f"the picture stands still ({type(error).__name__})")
            time.sleep(2)
        self.shown = number

    def watched(self):
        """Whether a page was open in the last GRACE seconds."""
        try:
            return time.time() - (self.folder / "watched").stat().st_mtime < GRACE
        except FileNotFoundError:
            return False

    def replay(self, film, number):
        """Copies the kept frames to the picture at the times they were taken; no game, no grabber, no window list."""
        stored = self.films / str(number)
        frames = sorted((int(path.stem), path) for path in stored.glob("*.jpg"))
        length = (len(film["steps"]) - film["first"]) / STEPS_PER_SECOND
        began = time.time()
        self.tell("film", began=began, seconds=round(length, 1), again=True,
                  **{key: value for key, value in film.items() if key != "steps"})
        for at, path in frames:
            while time.time() - began < at / 1000:
                if not self.watched() or (number != self.number and time.time() - began > length + 1.5):
                    return
                time.sleep(min(0.02, max(0.0, at / 1000 - (time.time() - began))))
            self.put(path.read_bytes())

    def say(self, why):
        """Tell the story that the picture stopped; a story that cannot be written must not end the projector."""
        try:
            self.tell("stopped", why=why)
        except Exception as error:
            print(f"the story is not written: {type(error).__name__}", file=sys.stderr, flush=True)

    def play(self, film, number, again):
        length = (len(film["steps"]) - film["first"]) / STEPS_PER_SECOND
        for old in self.films.glob("*"):  # a recording that was cut short
            if not (old / "complete").exists():
                shutil.rmtree(old, ignore_errors=True)
        recording = self.films / str(number)
        shutil.rmtree(recording, ignore_errors=True)
        whole = False
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "run.lmp").write_bytes(demo(film["level"], list(film["steps"]) + [bytes(4)] * (AFTER + 2) * STEPS_PER_SECOND))
            settings = os.environ | {"DISPLAY": DISPLAY, "SDL_AUDIODRIVER": "dummy", "XDG_RUNTIME_DIR": folder}
            game = subprocess.Popen([PROGRAM, "-iwad", WAD, "-nosound", "-window", "-geometry", SIZE, "-vidmode", "sw",
                                     "-playdemo", "run.lmp", "-skiptic", str(film["first"])], cwd=folder, env=settings,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            camera = None
            try:
                for _ in range(60):  # the game's window is there
                    if '"dsda-doom' in windows():
                        break
                    time.sleep(0.1)
                time.sleep(0.2)
                if self.strangers():
                    return
                camera = subprocess.Popen(
                    ["ffmpeg", "-y", "-loglevel", "quiet", "-f", "x11grab", "-framerate", "24", "-video_size", SIZE,
                     "-draw_mouse", "0", "-i", DISPLAY, "-q:v", "5", "-update", "1", "-atomic_writing", "1",
                     "frame.jpg"], cwd=folder, stdin=subprocess.DEVNULL)
                began = time.time()
                recording.mkdir(parents=True)
                gate, done = Gate(), threading.Event()
                lister = threading.Thread(target=self.list_windows, args=(gate, done), daemon=True)
                lister.start()
                self.tell("film", began=began, seconds=round(length, 1), again=again,
                          **{key: value for key, value in film.items() if key != "steps"})
                frame, taken = Path(folder, "frame.jpg"), None
                try:
                    while time.time() - began < length + AFTER or gate.held:
                        time.sleep(0.01)
                        if camera.poll() is not None or game.poll() is not None:
                            raise OSError("the camera or the game ended too early")
                        changed = frame.stat().st_mtime_ns if frame.exists() else None
                        if changed not in (None, taken) and time.time() - began < length + AFTER:
                            taken = changed
                            gate.hold(time.time(), frame.read_bytes())
                        for at, picture in gate.ready(time.time()):
                            (recording / f"{round((at - began) * 1000):07d}.jpg").write_bytes(picture)
                            self.put(picture)
                        if gate.foreign:
                            self.tell("stopped", why="something other than the game was on the screen")
                            time.sleep(2)
                            return
                        if not self.watched() or (number != self.number and time.time() - began > length + 1.5):
                            return
                finally:
                    done.set()
                    lister.join()
                whole = True
            finally:
                for process in (camera, game):
                    if process:
                        process.kill()
                        process.wait()
                if whole:
                    (recording / "complete").write_text("")  # last, so that a film cut short is never replayed
                    for old in self.films.glob("*"):
                        if old != recording:
                            shutil.rmtree(old, ignore_errors=True)
                else:
                    shutil.rmtree(recording, ignore_errors=True)

    @staticmethod
    def list_windows(gate, done):
        """Lists the windows a few times a second while the grabber runs; each listing clears the frames before it."""
        while not done.is_set():
            began = time.time()
            try:
                gate.listed(began, windows())
            except (OSError, subprocess.SubprocessError):
                gate.listed(began, "  0x0 the windows could not be listed\n")  # not knowing counts as a stranger
            done.wait(LISTING)

    def put(self, picture):
        new = self.folder / "live.new"
        new.write_bytes(picture)
        new.rename(self.folder / "live.jpg")

    def strangers(self):
        found = foreign(windows())
        if found:
            self.say("something other than the game was on the screen")
            time.sleep(2)
        return bool(found)
