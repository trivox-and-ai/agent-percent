"""The stand-in that answers on the page's port while the show is being updated (AP-24). It runs in a user unit of its
own (agent-percent-updating), which the deploy starts and which the page's unit stops (they conflict), so that a viewer
gets a plain "being updated" page from the moment the page stops until it is back.

It is a server that viewers reach through the public page, so it is as small as it can be: fixed routes with fixed
bodies, every other path a fixed 404; a request is read within a time limit and a size cap; nothing of a request is
ever written to a log or put into an answer. Its one input besides the request is the deploy's marker
services/runner/results/updating: when the marker says that the update failed, the page says so instead.
"""
import json
import os
import socket
import signal
import socketserver
import sys
import stat
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
MARKER = HERE.parents[1] / "runner" / "results" / "updating"
ADDRESS = "127.0.0.1"
HEAD_SECONDS = 5       # the whole request head must arrive within this, however slowly it trickles
LINE_BYTES = 1024      # the request line
HEAD_BYTES = 8192      # the whole head
AT_ONCE = 64           # connections served at once; more are closed at once
BIND_SECONDS = 60      # the port may still be held by a page that is stopping: try again for this long
MARKER_BYTES = 4096

TEXTS = {
    False: ("The show is being updated", "A new version of the show is being started. This page comes back by itself."),
    True: ("The update failed", "The update of the show failed and was not undone. The show returns when a fix arrives."),
}


def page(failed):
    title, line = TEXTS[failed]
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="refresh" content="10">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>Agent% - {title}</title>'
            f'<style>body{{background:#111;color:#ddd;font:18px system-ui;display:grid;place-items:center;height:90vh}}'
            f'</style></head><body><main><h1>{title}</h1><p>{line}</p></main></body></html>').encode()


def failed():
    """Whether the deploy's marker says that the update failed; anything unreadable is "being updated"."""
    try:
        fd = os.open(MARKER, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)  # a pipe in its place is never waited on
    except OSError:
        return False
    try:
        with os.fdopen(fd, "rb") as marker:
            if not stat.S_ISREG(os.fstat(marker.fileno()).st_mode):
                return False
            data = json.loads(marker.read(MARKER_BYTES))
        return isinstance(data, dict) and data.get("failed") is True
    except (OSError, ValueError, RecursionError):
        return False


def port(text):
    """The port, read as strictly as serve.py and services/runner/guard read it."""
    if not text:
        return 8018
    if text.isascii() and text.isdigit() and not text.startswith("0") and int(text) <= 65535:
        return int(text)
    raise SystemExit("AGENT_PERCENT_PORT must be a plain port number such as 8028")


def answer(path):
    """(status, headers, body) for a path; the path chooses a branch and is never copied into the answer."""
    gone = failed()
    if path in ("/", "/lab", "/cv"):
        return 200, [("Content-Type", "text/html; charset=utf-8"), ("Retry-After", "10")], page(gone)
    if path in ("/story", "/level"):
        return 200, [("Content-Type", "application/json")], json.dumps({"updating": True, "failed": gone}).encode()
    if path == "/version":
        return 503, [("Content-Type", "application/json"), ("Retry-After", "10")], b'{"updating": true}'
    return 404, [("Content-Type", "text/plain")], b"Not found"


REASONS = {200: "OK", 400: "Bad Request", 404: "Not Found", 503: "Service Unavailable"}


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        if not self.server.slots.acquire(blocking=False):
            return
        try:
            path = self.read()
            if path is None:
                status, headers, body = 400, [("Content-Type", "text/plain")], b"Bad request"
            else:
                status, headers, body = answer(path)
            head = [f"HTTP/1.1 {status} {REASONS[status]}", *(f"{k}: {v}" for k, v in headers),
                    "X-Agent-Percent: updating", "Cache-Control: no-store", "X-Content-Type-Options: nosniff",
                    f"Content-Length: {len(body)}", "Connection: close", "", ""]
            self.request.settimeout(HEAD_SECONDS)
            self.request.sendall("\r\n".join(head).encode() + body)
        except OSError:
            pass
        finally:
            self.server.slots.release()

    def read(self):
        """The path of a GET, or None. The head is read until its blank line, within HEAD_SECONDS and HEAD_BYTES."""
        deadline, data = time.monotonic() + HEAD_SECONDS, b""
        while b"\r\n\r\n" not in data and b"\n\n" not in data:
            left = deadline - time.monotonic()
            if left <= 0 or len(data) > HEAD_BYTES:
                return None
            self.request.settimeout(left)
            try:
                chunk = self.request.recv(1024)
            except (socket.timeout, OSError):
                return None
            if not chunk:
                return None
            data += chunk
            if b"\n" not in data and len(data) > LINE_BYTES:
                return None
        ends = [i + len(mark) for mark in (b"\r\n\r\n", b"\n\n") if (i := data.find(mark)) >= 0]
        if min(ends) > HEAD_BYTES:  # the cap holds for the head however it arrived, also in its last piece
            return None
        line = data.split(b"\n", 1)[0].rstrip(b"\r")
        if len(line) > LINE_BYTES:
            return None
        parts = line.split(b" ")
        if len(parts) != 3 or parts[0] not in (b"GET", b"HEAD") or not parts[1].startswith(b"/"):
            return None
        return parts[1].split(b"?", 1)[0].decode("ascii", "replace")


class Server(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, passed=None):
        self.slots = threading.BoundedSemaphore(AT_ONCE)
        super().__init__(address, Handler, bind_and_activate=passed is None)
        if passed is not None:
            self.socket.close()
            self.socket = passed

    def handle_error(self, request, client_address):
        print(f"a request failed ({sys.exc_info()[0].__name__})", file=sys.stderr, flush=True)


def passed_socket():
    """The page's port handed over by the service manager (the page's socket unit), or None outside it."""
    if os.environ.get("LISTEN_PID") != str(os.getpid()) or os.environ.get("LISTEN_FDS") != "1":
        return None
    for name in ("LISTEN_PID", "LISTEN_FDS", "LISTEN_FDNAMES"):
        os.environ.pop(name, None)
    return socket.socket(fileno=3)


def server(number, bind_seconds=BIND_SECONDS):
    """The server on the port, tried again while the port is still taken by a page that is stopping."""
    passed = passed_socket()
    if passed is not None:
        return Server((ADDRESS, number), passed)
    deadline = time.monotonic() + bind_seconds
    while True:
        try:
            return Server((ADDRESS, number))
        except OSError:
            if time.monotonic() >= deadline:
                raise SystemExit("the port stayed taken: the stand-in did not start")
            time.sleep(0.1)


def main():
    stand_in = server(port(os.environ.get("AGENT_PERCENT_PORT")))
    print("the stand-in answers", flush=True)
    # On SIGTERM it accepts nothing more and lets the requests under way finish: a request not yet taken stays queued
    # on the page's socket for the page.
    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=stand_in.shutdown, daemon=True).start())
    stand_in.serve_forever(poll_interval=0.05)
    stand_in.server_close()
    time.sleep(0.3)


if __name__ == "__main__":
    main()
