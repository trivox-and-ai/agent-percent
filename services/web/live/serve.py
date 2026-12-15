"""Serves the live page on this computer only: the page, the level, the story and the picture, and nothing else."""
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parents[1] / "runner" / "results"
ADDRESS, PORT = "127.0.0.1", 8018
OPENING = 400  # events that a page gets when it opens
# Names the page answers to: this computer, and the public name when it is put on the internet (AGENT_PERCENT_HOST).
HOSTS = {"127.0.0.1", "localhost", *filter(None, os.environ.get("AGENT_PERCENT_HOST", "").split(","))}
VIEWERS = threading.BoundedSemaphore(int(os.environ.get("AGENT_PERCENT_VIEWERS", "40")))  # pictures sent at once


def events(path, after):
    """(events from byte `after` on, where the next ones begin); a new page gets only the last ones."""
    try:
        with open(path, "rb") as story:
            size = story.seek(0, 2)
            after = after if 0 <= after <= size else 0
            story.seek(after)
            data = story.read()
    except FileNotFoundError:
        return [], 0
    whole = data[:data.rfind(b"\n") + 1]
    lines = whole.splitlines()
    return [json.loads(line) for line in (lines if after else lines[-OPENING:])], after + len(whole)


class Page(BaseHTTPRequestHandler):
    results = RESULTS

    def do_GET(self):
        # A page of another site that points its name at this computer does not get in.
        if (self.headers.get("Host") or "").rsplit(":", 1)[0] not in HOSTS:
            return self.send_error(403)
        address = urlsplit(self.path)
        if address.path == "/":
            self.answer((HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif address.path == "/level":
            path = self.results / "level.json"
            self.answer(path.read_bytes() if path.exists() else b"null", "application/json")
        elif address.path == "/story":
            try:
                after = int(parse_qs(address.query).get("after", ["0"])[0])
            except ValueError:
                return self.send_error(400)
            found, following = events(self.results / "story.jsonl", after)
            self.answer(json.dumps({"now": time.time(), "next": following, "events": found}).encode(), "application/json")
        elif address.path == "/picture":
            self.picture()
        else:
            self.send_error(404)

    def answer(self, data, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'")
        self.end_headers()
        self.wfile.write(data)

    def picture(self):
        """The picture as a row of JPEG files that the browser shows one after the other."""
        if not VIEWERS.acquire(blocking=False):
            return self.send_error(503, "Too many viewers at once")
        try:
            self.stream()
        finally:
            VIEWERS.release()

    def stream(self):
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=next")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        path, last = self.results / "live.jpg", None
        try:
            while True:
                try:
                    changed = path.stat().st_mtime_ns
                    if changed != last:
                        data, last = path.read_bytes(), changed
                        self.wfile.write(b"--next\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(data))
                        self.wfile.write(data + b"\r\n")
                except FileNotFoundError:
                    pass
                time.sleep(0.02)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    print(f"http://{ADDRESS}:{PORT}", flush=True)
    try:
        ThreadingHTTPServer((ADDRESS, PORT), Page).serve_forever()
    except KeyboardInterrupt:
        sys.exit(0)
