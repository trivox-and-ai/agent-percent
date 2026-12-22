"""Serves the page on the loopback address only: the page (at three addresses, one per screen), the level, the story,
the picture, the development state and nothing else.

Viewers from outside come through the VPN's public-address service, which forwards to this address.
"""
import importlib.util
import json
import os
import re
import select
import signal
import socket
import stat
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parents[1] / "runner" / "results"
CHECKOUT = HERE.parents[2]
COMMIT = re.compile(r"[0-9a-f]{40}")

# The board list's module (AP-28), loaded by its path under a name of its own: `tools/board.py` is also called `board`
# and the show's agent puts `tools/` first on sys.path. Its root is the checkout this server runs from.
_made = importlib.util.spec_from_file_location("board_page", HERE / "board.py")
board_page = importlib.util.module_from_spec(_made)
_made.loader.exec_module(board_page)
board_page.ROOT = CHECKOUT

# The CV screen's data (AP-33), loaded the same way: it reads the folder that the setting AGENT_PERCENT_CV names, if any.
_made = importlib.util.spec_from_file_location("cv_page", HERE / "cv.py")
cv_page = importlib.util.module_from_spec(_made)
_made.loader.exec_module(cv_page)


def head(checkout=CHECKOUT):
    """The commit the checkout stands at, read from its git folder without running git, or None (AP-24)."""
    try:
        git = checkout / ".git"
        text = (git / "HEAD").read_text()[:200].strip()
        if text.startswith("ref: refs/"):
            ref = text[5:]
            path = git / ref
            if path.is_file():
                text = path.read_text()[:200].strip()
            else:
                found = [line.split(" ")[0] for line in (git / "packed-refs").read_text().splitlines()
                         if line.endswith(" " + ref)]
                text = found[0] if found else ""
        return text if COMMIT.fullmatch(text) else None
    except (OSError, UnicodeDecodeError):
        return None


STARTED = head()  # the commit this page server started from: open pages reload only when it changes


def page_port(text):
    """The page's port from AGENT_PERCENT_PORT, read as strictly as services/runner/guard reads it: not set or empty is
    8018, else digits only, no leading zero, 1 to 65535. Any other spelling stops the page, so that it never binds a port
    in a form the guard did not compare (int() would read 08018, " 8018" or "8_018" as 8018)."""
    if not text:
        return 8018
    if text.isascii() and text.isdigit() and not text.startswith("0") and int(text) <= 65535:
        return int(text)
    raise SystemExit("AGENT_PERCENT_PORT must be a plain port number such as 8028")


ADDRESS, PORT = "127.0.0.1", page_port(os.environ.get("AGENT_PERCENT_PORT"))
OPENING = 400  # events that a page gets when it opens
# Names the page answers to: this computer, and the public name when it is put on the internet (AGENT_PERCENT_HOST).
HOSTS = {"127.0.0.1", "localhost", *filter(None, os.environ.get("AGENT_PERCENT_HOST", "").split(","))}
# The addresses that are answered with index.html, one per screen; a path of data gets its own branch and its own check.
PAGES = {"/": "live", "/lab": "lab", "/cv": "cv"}
MOST_VIEWERS = 40  # pictures sent at once: each holds a thread; a setting may lower it, never raise it


def viewers(text):
    """The number of pictures sent at once, from the setting AGENT_PERCENT_VIEWERS: 1 to MOST_VIEWERS, else the most."""
    return int(text) if text and text.isascii() and text.isdigit() and 1 <= int(text) <= MOST_VIEWERS else MOST_VIEWERS


VIEWERS = threading.BoundedSemaphore(viewers(os.environ.get("AGENT_PERCENT_VIEWERS")))


def events(path, after):
    """(events from byte `after` on, where the next ones begin, damaged lines); a new page gets only the last ones.

    A line that is not one whole event is skipped and counted, and so is the rest of a line that `after` points into.
    """
    try:
        with open(path, "rb") as story:
            size = story.seek(0, 2)
            after = after if 0 <= after <= size else 0
            story.seek(max(0, after - 1))
            data = story.read()
    except FileNotFoundError:
        return [], 0, 0
    if after:  # begin at a line: the byte before `after` must end one
        cut = data.find(b"\n") + 1
        data = data[cut:] if cut else b""
        after += cut - 1 if cut else len(data)
    whole = data[:data.rfind(b"\n") + 1]
    found, damaged = [], 0
    for line in whole.splitlines() if after else whole.splitlines()[-OPENING:]:
        try:
            event = json.loads(line)
        except ValueError:
            event = None
        if isinstance(event, dict):
            found.append(event)
        else:
            damaged += 1
    if damaged:
        print(f"the story has {damaged} damaged line(s) after byte {after}", file=sys.stderr, flush=True)
    return found, after + len(whole), damaged


DEV_STATE_MOST = 64 * 1024  # the development state's file (AP-25); its writer refuses a larger one too


def dev_state_folder():
    """The exporter's markers folder, where it writes dev-state.json (AP-82), never the show's results folder. The same
    rule as `marker_folder()` in tools/devstate.py, copied, not imported, so that the page loads none of the exporter;
    a test holds the two together. Read from this process's environment at each call. The home folder is taken only
    from HOME, never looked up (AP-33's rule for this file); without it the answer is None and the route serves the
    empty state."""
    given = os.environ.get("AGENT_PERCENT_DEV_STATE")
    if given:
        return Path(given)
    home = os.environ.get("HOME")
    state = os.environ.get("XDG_STATE_HOME") or (home and str(Path(home) / ".local" / "state"))
    return Path(state) / "agent-percent-dev" if state else None


def dev_state(path, now=None):
    """The development state (AP-25) and its age by this server's clock, so that every viewer sees the same line,
    whatever the viewer's own clock says: {"age": seconds, "state": the file}, or both None when the file is missing,
    a link, not a regular file, larger than DEV_STATE_MOST or not JSON. Reads only; never wakes the lab."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError:
        return {"age": None, "state": None}
    try:
        status = os.fstat(descriptor)
        data = os.read(descriptor, DEV_STATE_MOST + 1) if stat.S_ISREG(status.st_mode) else b""
    except OSError:
        data = b""
    finally:
        os.close(descriptor)
    try:
        found = json.loads(data) if 0 < len(data) <= DEV_STATE_MOST else None
    except ValueError:
        found = None
    if not isinstance(found, dict):
        return {"age": None, "state": None}
    return {"age": round((time.time() if now is None else now) - status.st_mtime, 1), "state": found}


class Presence:
    """Tells the lab that someone watches, by touching results/watched while a picture is sent or the story was asked
    for lately. The file holds one word; nothing about who watches is kept anywhere."""

    def __init__(self, results, every=0.5, story_for=3):
        self.path, self.every, self.story_for = Path(results) / "watched", every, story_for
        self.streams, self.asked, self.lock = 0, float("-inf"), threading.Lock()

    def story(self):
        self.asked = time.monotonic()
        self.touch()

    def opened(self):
        with self.lock:
            self.streams += 1
        self.touch()

    def closed(self):
        with self.lock:
            self.streams -= 1

    def present(self):
        return self.streams > 0 or time.monotonic() - self.asked < self.story_for

    def touch(self):
        try:
            self.path.write_text("watched")
        except OSError:
            pass

    def run(self):
        while True:
            if self.present():
                self.touch()
            time.sleep(self.every)


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        """The standard one prints the viewer's address; this one names only the kind of fault."""
        print(f"a request failed ({sys.exc_info()[0].__name__})", file=sys.stderr, flush=True)


class Page(BaseHTTPRequestHandler):
    results = RESULTS
    timeout = 10  # seconds a client may stay silent, or not read, before it is let go
    presence = None

    def do_GET(self):
        # A page of another site that points its name at this computer does not get in.
        if (self.headers.get("Host") or "").rsplit(":", 1)[0] not in HOSTS:
            return self.send_error(403)
        address = urlsplit(self.path)
        if address.path in PAGES:
            self.answer((HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif address.path == "/level":
            path = self.results / "level.json"
            self.answer(path.read_bytes() if path.exists() else b"null", "application/json")
        elif address.path == "/story":
            try:
                after = int(parse_qs(address.query).get("after", ["0"])[0])
            except ValueError:
                return self.send_error(400)
            if self.presence:
                self.presence.story()
            found, following, damaged = events(self.results / "story.jsonl", after)
            self.answer(json.dumps({"now": time.time(), "next": following, "events": found, "damaged": damaged}).encode(),
                        "application/json")
        elif address.path == "/picture":
            self.picture()
        elif address.path == "/board":  # AP-28: the open tickets in the order they are taken; reads, never wakes the lab
            status, answer = board_page.board_answer(address.query, time.monotonic())
            if status == 200:
                self.answer(json.dumps(answer).encode(), "application/json")
            else:
                self.send_error(status)
        elif address.path == "/cv/text":  # AP-33: the CV from the private folder, read on every request; never wakes the lab
            self.answer(json.dumps(cv_page.answer()).encode(), "application/json")
        elif address.path == "/cv/email.png":  # AP-33: the email address drawn as a picture; 404 when there is none
            picture = cv_page.picture()
            if picture is None:
                self.send_error(404)
            else:
                self.answer(picture, "image/png")
        elif address.path == "/dev-state":  # AP-25, AP-82: the exporter's file in its markers folder; never wakes the lab
            folder = dev_state_folder()
            found = dev_state(folder / "dev-state.json") if folder else {"age": None, "state": None}
            self.answer(json.dumps(found).encode(), "application/json")
        elif address.path == "/version":  # AP-24: the checkout's commit and the one this server started from
            self.answer(json.dumps({"head": head(), "started": STARTED}).encode(), "application/json")
        elif address.path == "/deploys":  # AP-24: the deploy's public records, a file of fixed fields
            path = self.results / "deploys.json"
            self.answer(path.read_bytes() if path.is_file() else b"[]", "application/json")
        else:
            self.send_error(404)

    def answer(self, data, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Agent-Percent", "page")  # AP-24: the deploy's health check tells the page from the stand-in
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'")
        self.end_headers()
        self.wfile.write(data)

    def picture(self):
        """The picture as a row of JPEG files that the browser shows one after the other."""
        viewers = VIEWERS  # the slot goes back where it was taken from
        if not viewers.acquire(blocking=False):
            return self.send_error(503, "Too many viewers at once")
        if self.presence:
            self.presence.opened()
        try:
            self.stream()
        finally:
            if self.presence:
                self.presence.closed()
            viewers.release()

    def stream(self):
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=next")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        path, last, looked = self.results / "live.jpg", None, 0.0
        try:
            while True:
                if time.time() - looked > 0.2:  # a viewer who left is noticed without waiting for a new picture
                    looked = time.time()
                    if self.gone():
                        return
                try:
                    changed = path.stat().st_mtime_ns
                    if changed != last:
                        data, last = path.read_bytes(), changed
                        self.wfile.write(b"--next\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(data))
                        self.wfile.write(data + b"\r\n")
                except FileNotFoundError:
                    pass
                time.sleep(0.02)
        except OSError:  # the viewer left, or did not read for `timeout` seconds
            pass

    def gone(self):
        """True when the viewer closed the connection; a viewer sends nothing after its request."""
        if not select.select([self.connection], [], [], 0)[0]:
            return False
        try:
            return self.connection.recv(1, socket.MSG_PEEK) == b""
        except OSError:
            return True

    def log_message(self, *_):
        pass


def passed_socket():
    """The port handed over by the service manager (the page's socket unit, AP-24), or None outside it."""
    if os.environ.get("LISTEN_PID") != str(os.getpid()) or os.environ.get("LISTEN_FDS") != "1":
        return None
    for name in ("LISTEN_PID", "LISTEN_FDS", "LISTEN_FDNAMES"):
        os.environ.pop(name, None)
    return socket.socket(fileno=3)


def server(page=Page, port=PORT):
    passed = passed_socket()
    if passed is None:
        return Server((ADDRESS, port), page)
    made = Server((ADDRESS, port), page, bind_and_activate=False)
    made.socket.close()
    made.socket, made.server_name, made.server_port = passed, ADDRESS, port
    return made


def serve_until_stopped(made, settle=0.3):
    """Serves until SIGTERM; then accepts nothing more and lets the requests under way finish (AP-24). Under the page's
    socket unit a request not yet taken stays queued for the stand-in or the next page, so a hand-over refuses none."""
    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=made.shutdown, daemon=True).start())
    made.serve_forever(poll_interval=0.05)
    made.server_close()  # a port of its own is free at once; a handed-over one stays open in the service manager
    time.sleep(settle)


def main(arguments):
    print(f"http://{ADDRESS}:{PORT}", flush=True)
    Page.presence = Presence(RESULTS)
    threading.Thread(target=Page.presence.run, daemon=True).start()
    try:
        serve_until_stopped(server())
    except KeyboardInterrupt:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
