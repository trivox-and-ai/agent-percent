"""The check of the live board's lag from a push to the page, against a loopback server of the test's own (AP-63).

The script is run as a program, from the path named by BOARD_LAG (default: board-lag beside this file), with a stub
`systemctl` first on PATH. The page it reads is the clone's own index.html, or a scripted answer; for the timer-stopped
cases the server answers /board with the real board_answer of services/web/live/board.py over the clone's own board.
Nothing here touches the live page, the live units or their state: every port is the test's own, every state folder a
scratch one. Each case's broken version is applied by runs/AP-63/seen_to_fail.py.

    python3 -B infra/prod-server/test_board_lag.py
"""
import contextlib
import datetime
import http.server
import importlib.util
import json
import os
import re
import shutil
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = Path(os.environ.get("BOARD_LAG") or HERE / "board-lag")
ROOT = HERE.parents[1]
INDEX = ROOT / "services" / "web" / "live" / "index.html"
BOARD_PAGE = ROOT / "services" / "web" / "live" / "board.py"
HARNESS = ROOT / "services" / "runner" / "test_show.py"
CAP = 1024 * 1024
MARKER = "MARKER-AP63-zq"
HOSTS = {"127.0.0.1", "localhost"}  # serve.py's rule for the Host header

# Every line the check may print: closed words, numbers, the key, the column words and a commit hash.
STATE = r"(in progress|in review|other|no row|no page), source (branches|main|other), (columns [0-9]+ s old|columns age unknown)"
CLOSED = re.compile("|".join([
    r"timer: [a-z-]+, [a-z-]+",
    r"page: head ([0-9a-f]{40}|unknown)",
    r"\+[0-9]+ s: " + STATE,
    r"look: " + STATE,
    r"shown AP-[0-9]+ (in progress|in review)( after [0-9]+ s)?",
    r"not shown AP-[0-9]+ (in progress|in review)",
    r"not shown within [0-9]+ s",
    r"cannot render",
    r"cannot measure: (error|pushed-at in the future|bad port|bad (limit|poll|request|render)"
    r"|(limit|poll|request|render) above [0-9]+ or not above 0|usage: .*)",
]))

SYSTEMCTL = """#!/bin/sh
echo "$*" >> "$STUB_LOG"
case "$2" in
  is-active) printf '%s\\n' "$STUB_ACTIVE" ;;
  is-enabled) printf '%s\\n' "$STUB_ENABLED" ;;
esac
exit 0
"""
NODE_HANGS = """#!/bin/sh
echo start >> "$NODE_LOG"
exec sleep 30
"""
NODE_READS_STDIN_ONLY = """#!/bin/sh
echo start >> "$NODE_LOG"
cat > /dev/null
exit 1
"""
NODE_FAILS_LOUDLY = """#!/bin/sh
echo start >> "$NODE_LOG"
page=$(cat "$3")
printf '%s' "$page"
printf '%s' "$page" >&2
exit 1
"""
# The script imported by its path, with one thing patched, then run as the program would be.
WRAP = r"""
import importlib.machinery, importlib.util, sys, time
loader = importlib.machinery.SourceFileLoader("board_lag", sys.argv[1])
spec = importlib.util.spec_from_loader("board_lag", loader)
lag = importlib.util.module_from_spec(spec)
loader.exec_module(lag)
if sys.argv[2] == "step":
    real, calls = time.time, [0]
    def stepped():
        calls[0] += 1
        return real() if calls[0] == 1 else real() - 600
    time.time = stepped
elif sys.argv[2] == "error":
    def broken(self):
        raise RuntimeError("MARKER-AP63-zq " + sys.argv[1])
    lag.Page.head = broken
sys.exit(lag.main(sys.argv[3:]))
"""


def stamp(seconds):
    return datetime.datetime.fromtimestamp(int(seconds), datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def item(key="AP-63", status="in-review", **fields):
    return {"kind": "ticket", "key": key, "title": "One", "type": "Task", "side": "product", "priority": "P2",
            "status": status, "rank": 1, "blocked_by": [], "blocked_by_request": False,
            "file": f"board/todo/001-{key}.md", "kitchen": f"runs/{key}", **fields}


def board(*items, source="branches", age=30):
    return {"fetched": 100.0, "now": 100.0, "stale": False, "statuses": {"source": source, "age": age},
            "items": list(items)}


def ok(body):
    return 200, body if isinstance(body, bytes) else json.dumps(body).encode(), "plain"


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class Site:
    """A loopback server of the test's own. `answer(path, query, n, t)` gives (status, body, mode) for the n-th request of
    a path, t seconds after the start; it counts every request and, per connection, the bytes it sent."""

    def __init__(self, answer):
        self.answer, self.counts, self.sent, self.lock = answer, {}, [], threading.Lock()
        site = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                path, _, query = self.path.partition("?")
                with site.lock:
                    site.counts[path] = site.counts.get(path, 0) + 1
                    n = site.counts[path]
                if (self.headers.get("Host") or "").rsplit(":", 1)[0] not in HOSTS:
                    return self.send_error(403)
                status, body, mode = site.answer(path, query, n, time.monotonic() - site.began)
                if mode == "drop":
                    self.close_connection = True
                    return
                if status != 200:
                    return self.send_error(status)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                if mode != "endless":
                    self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                sent = 0
                try:
                    if mode == "plain":
                        self.wfile.write(body)
                        sent = len(body)
                    elif mode == "trickle":
                        for start in range(0, len(body), 1024):
                            self.wfile.write(body[start:start + 1024])
                            self.wfile.flush()
                            sent += 1024
                            time.sleep(0.2)
                    elif mode == "endless":
                        piece = b" " * 65536
                        while sent < 64 * CAP:
                            self.wfile.write(piece)
                            sent += len(piece)
                except OSError:
                    pass
                with site.lock:
                    site.sent.append(sent)

            def log_message(self, *_):
                pass

        class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
            daemon_threads = True

        self.server = Server(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.began = time.monotonic()
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def count(self, path=None):
        with self.lock:
            return sum(self.counts.values()) if path is None else self.counts.get(path, 0)

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def page_of(text=None):
    return (INDEX.read_text() if text is None else text).encode()


def serving(board_for, page=None):
    """An answer function: the page for /, a version, and board_for(t) for /board."""
    html = page_of() if page is None else page

    def answer(path, query, n, t):
        if path == "/":
            return 200, html, "plain"
        if path == "/version":
            return ok({"head": "a" * 40, "started": "b" * 40})
        if path == "/board":
            found = board_for(t)
            return found if isinstance(found, tuple) else ok(found)
        return 404, b"", "plain"
    return answer


class Case(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="board-lag-"))
        self.stubs = self.folder / "bin"
        self.stubs.mkdir()
        self.stub("systemctl", SYSTEMCTL)
        self.log = self.folder / "systemctl.log"
        self.node_log = self.folder / "node.log"
        self.sites = []

    def tearDown(self):
        for site in self.sites:
            site.close()
        shutil.rmtree(self.folder, ignore_errors=True)

    def stub(self, name, text):
        path = self.stubs / name
        path.write_text(text)
        path.chmod(0o755)

    def site(self, answer):
        site = Site(answer)
        self.sites.append(site)
        return site

    def args(self, port, key="AP-63", column="in-review", pushed=None, limit="3", more=()):
        pushed = stamp(time.time()) if pushed is None else pushed
        return [key, column, pushed, "--port", str(port), "--limit", limit, "--poll", "0.2", "--request", "1",
                "--render", "10", *more]

    def run_check(self, args, active="active", enabled="enabled", path=None, timeout=25, script=None, wrap=None):
        env = {**os.environ, "STUB_LOG": str(self.log), "STUB_ACTIVE": active, "STUB_ENABLED": enabled,
               "NODE_LOG": str(self.node_log), "PYTHONDONTWRITEBYTECODE": "1",
               "PATH": f"{self.stubs}{os.pathsep}{os.environ.get('PATH', '')}" if path is None else path}
        script = str(script or SCRIPT)
        command = ([sys.executable, "-B", "-c", WRAP, script, wrap, *args] if wrap
                   else [sys.executable, "-B", script, *args])
        began = time.monotonic()
        try:
            done = subprocess.run(command, capture_output=True, text=True, timeout=timeout, env=env,
                                  stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            self.fail(f"the check did not end within {timeout} s")
        seconds = time.monotonic() - began
        out = done.stdout + done.stderr
        self.assertNotIn(MARKER, out)
        self.assertNotIn("Traceback", out)
        for line in out.splitlines():
            self.assertIsNotNone(CLOSED.fullmatch(line), line)
        return done.returncode, out, seconds

    def calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def starts(self):
        return len(self.node_log.read_text().splitlines()) if self.node_log.exists() else 0

    def polls(self, out):
        return len(re.findall(r"^\+[0-9]+ s: ", out, re.M))


class Timer(Case):
    """Item 1: the timer is active and enabled, and the row counts only from the branches."""

    def test_an_inactive_timer_fails_before_the_page_is_read(self):
        site = self.site(serving(lambda t: board(item())))
        code, out, _ = self.run_check(self.args(site.port), active="inactive")
        self.assertEqual(code, 1, out)
        self.assertEqual(out, "timer: inactive, enabled\n")
        self.assertEqual(site.count(), 0)

    def test_an_active_but_disabled_timer_fails(self):
        site = self.site(serving(lambda t: board(item())))
        code, out, _ = self.run_check(self.args(site.port), enabled="disabled")
        self.assertEqual(code, 1, out)
        self.assertEqual(out, "timer: active, disabled\n")
        self.assertEqual(self.calls(), ["--user is-active agent-percent-board-status.timer",
                                        "--user is-enabled agent-percent-board-status.timer"])
        self.assertEqual(site.count(), 0)

    def test_an_odd_answer_of_the_user_manager_is_printed_as_other(self):
        site = self.site(serving(lambda t: board(item())))
        code, out, _ = self.run_check(self.args(site.port), active=f"active {MARKER}", enabled=f"enabled\n{MARKER}")
        self.assertEqual(code, 1, out)
        self.assertEqual(out, "timer: other, other\n")
        self.assertEqual(site.count(), 0)

    def test_a_row_in_review_from_main_does_not_count(self):
        site = self.site(serving(lambda t: board(item(), source="main", age=None)))
        code, out, seconds = self.run_check(self.args(site.port))
        self.assertEqual(code, 1, out)
        self.assertIn("in review, source main, columns age unknown", out)
        self.assertTrue(out.endswith("not shown within 3 s\n"), out)
        self.assertGreaterEqual(self.polls(out), 2)


class RealBoard(Case):
    """Item 1, the real way with the timer stopped: the clone's own page and board tool behind the test's server, with a
    state folder of the test's own in which nothing writes."""

    def setUp(self):
        super().setUp()
        self.state = self.folder / "state"
        self.state.mkdir()
        spec = importlib.util.spec_from_file_location("ap63_board_page", BOARD_PAGE)
        self.page = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.page)
        self.before = os.environ.get("AGENT_PERCENT_BOARD_STATE")
        os.environ["AGENT_PERCENT_BOARD_STATE"] = str(self.state)
        status, answer = self.page.board_answer("", time.monotonic())
        self.assertEqual(status, 200)
        self.key = next(i["key"] for i in answer["items"] if i["status"] == "backlog")
        self.page._kept.update(tried=None, data=None, at=None, stale=False)

    def tearDown(self):
        if self.before is None:
            os.environ.pop("AGENT_PERCENT_BOARD_STATE", None)
        else:
            os.environ["AGENT_PERCENT_BOARD_STATE"] = self.before
        super().tearDown()

    def columns(self, age):
        (self.state / "columns.json").write_text(json.dumps(
            {"version": 1, "at": stamp(time.time() - age), "ok": True, "columns": {self.key: "in-review"}}))

    def real(self):
        def answer(path, query, n, t):
            if path == "/":
                return 200, page_of(), "plain"
            if path == "/board":
                status, found = self.page.board_answer(query, time.monotonic())
                return (status, json.dumps(found).encode(), "plain")
            return 404, b"", "plain"
        return self.site(answer)

    def test_with_no_columns_file_main_has_the_ticket_in_backlog_and_it_fails(self):
        code, out, _ = self.run_check(self.args(self.real().port, key=self.key))
        self.assertEqual(code, 1, out)
        self.assertIn(": other, source main", out)
        self.assertTrue(out.endswith("not shown within 3 s\n"), out)

    def test_a_columns_file_13_minutes_old_fails(self):
        self.columns(13 * 60)
        code, out, _ = self.run_check(self.args(self.real().port, key=self.key))
        self.assertEqual(code, 1, out)
        self.assertIn(": other, source main", out)

    def test_a_fresh_columns_file_naming_the_ticket_shows_it(self):
        self.columns(5)
        code, out, _ = self.run_check(self.args(self.real().port, key=self.key))
        self.assertEqual(code, 0, out)
        self.assertRegex(out, rf"\+[0-9]+ s: in review, source branches, columns [0-9]+ s old\nshown {self.key} in review after [0-9]+ s\n$")


class Timing(Case):
    """Item 2: at most the limit from the push, measured to the rendered row."""

    def later(self, at, early=None, late=None):
        early = board(item(status="backlog")) if early is None else early
        late = board(item()) if late is None else late
        return lambda t: late if t >= at else early

    def test_a_row_shown_at_one_second_passes_and_says_when(self):
        site = self.site(serving(self.later(1.0)))
        code, out, _ = self.run_check(self.args(site.port))
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"shown AP-63 in review after [12] s\n$")
        self.assertIn("page: head " + "a" * 40, out)

    def test_a_row_shown_only_after_the_limit_fails_at_the_limit(self):
        site = self.site(serving(self.later(6.0)))
        code, out, seconds = self.run_check(self.args(site.port))
        self.assertEqual(code, 1, out)
        self.assertTrue(out.endswith("not shown within 3 s\n"), out)
        self.assertLess(seconds, 5.5)
        self.assertGreaterEqual(site.count("/board"), 2)

    def test_the_time_counts_from_the_push_not_from_the_start(self):
        site = self.site(serving(self.later(1.5)))
        code, out, _ = self.run_check(self.args(site.port, pushed=stamp(time.time() - 2)))
        self.assertEqual(code, 1, out)
        self.assertTrue(out.endswith("not shown within 3 s\n"), out)

    def test_the_rendered_cell_counts_not_the_jsons_status(self):
        old = INDEX.read_text()
        shown = "if (work) words.push(work.status);"  # AP-60: the cell's word, after the board's column is read
        self.assertEqual(old.count(shown), 1)
        site = self.site(serving(lambda t: board(item()), page=page_of(old.replace(shown, 'words.push("in work");'))))
        code, out, _ = self.run_check(self.args(site.port))
        self.assertEqual(code, 1, out)
        self.assertIn(": other, source branches", out)

    def test_a_row_in_progress_is_not_in_review(self):
        site = self.site(serving(lambda t: board(item(status="in-progress"))))
        code, out, _ = self.run_check(self.args(site.port))
        self.assertEqual(code, 1, out)
        self.assertIn(": in progress, source branches", out)

    def test_a_row_in_review_and_blocked_counts(self):
        site = self.site(serving(lambda t: board(item(blocked_by=["AP-1"], blocked_by_request=True))))
        code, out, _ = self.run_check(self.args(site.port))
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"shown AP-63 in review after [01] s\n$")

    def test_a_row_of_a_longer_key_with_the_same_start_does_not_count(self):
        site = self.site(serving(lambda t: board(item(key="AP-630"))))
        code, out, _ = self.run_check(self.args(site.port))
        self.assertEqual(code, 1, out)
        self.assertIn(": no row, source branches", out)

    def test_a_push_more_than_five_minutes_ahead_is_refused_and_four_is_measured(self):
        site = self.site(serving(lambda t: board(item())))
        code, out, _ = self.run_check(self.args(site.port, pushed=stamp(time.time() + 6 * 60)))
        self.assertEqual((code, out), (2, "cannot measure: pushed-at in the future\n"))
        self.assertEqual(self.calls(), [])
        code, out, _ = self.run_check(self.args(site.port, pushed=stamp(time.time() + 4 * 60)))
        self.assertEqual(code, 0, out)
        self.assertTrue(out.endswith("shown AP-63 in review after 0 s\n"), out)

    def test_a_step_of_the_wall_clock_does_not_move_the_end(self):
        site = self.site(serving(lambda t: board(item(status="backlog"))))
        code, out, seconds = self.run_check(self.args(site.port), wrap="step", timeout=15)
        self.assertEqual(code, 1, out)
        self.assertTrue(out.endswith("not shown within 3 s\n"), out)
        self.assertLess(seconds, 6)

    def test_a_push_already_past_the_limit_fails_without_a_read(self):
        site = self.site(serving(lambda t: board(item())))
        code, out, _ = self.run_check(self.args(site.port, pushed=stamp(time.time() - 10)))
        self.assertEqual(code, 1, out)
        self.assertTrue(out.endswith("not shown within 3 s\n"), out)
        self.assertEqual(site.count("/board"), 0)

    def test_a_limit_above_900_is_refused(self):
        code, out, _ = self.run_check(self.args(free_port(), limit="901"))
        self.assertEqual((code, out), (2, "cannot measure: limit above 900 or not above 0\n"))
        self.assertEqual(self.calls(), [])

    def test_a_poll_above_30_s_is_refused(self):
        code, out, _ = self.run_check(self.args(free_port(), more=("--poll", "31")))
        self.assertEqual((code, out), (2, "cannot measure: poll above 30 or not above 0\n"))

    def test_a_request_timeout_above_10_s_is_refused(self):
        code, out, _ = self.run_check(self.args(free_port(), more=("--request", "10.5")))
        self.assertEqual((code, out), (2, "cannot measure: request above 10 or not above 0\n"))

    def test_a_render_timeout_above_30_s_is_refused(self):
        code, out, _ = self.run_check(self.args(free_port(), more=("--render", "31")))
        self.assertEqual((code, out), (2, "cannot measure: render above 30 or not above 0\n"))

    def test_look_reads_once_without_a_time(self):
        site = self.site(serving(lambda t: board(item())))
        code, out, _ = self.run_check(["--look", "AP-63", "in-review", "--port", str(site.port)])
        self.assertEqual(code, 0, out)
        self.assertEqual(out, "timer: active, enabled\npage: head " + "a" * 40 +
                         "\nlook: in review, source branches, columns 30 s old\nshown AP-63 in review\n")
        self.assertEqual(site.count("/board"), 1)
        code, out, _ = self.run_check(["--look", "AP-63", "in-progress", "--port", str(site.port)])
        self.assertEqual(code, 1, out)
        self.assertTrue(out.endswith("not shown AP-63 in progress\n"), out)


class Output(Case):
    """Item 3: nothing of the page, the title or the tools' own text reaches the output."""

    def test_a_state_cell_with_a_title_in_it_is_a_closed_word(self):
        old = INDEX.read_text()
        state = "function labState(item, work) {\n"
        self.assertEqual(old.count(state), 1)
        page = page_of(old.replace(state, state + "  return item.title;\n") + f"<!-- {MARKER} -->")
        site = self.site(serving(lambda t: board(item(title=f"{MARKER} in review"), item(key="AP-1", title=MARKER)),
                                 page=page))
        code, out, _ = self.run_check(self.args(site.port))
        self.assertEqual(code, 1, out)
        self.assertIn(": other, source branches", out)

    def test_a_node_that_fails_after_reading_the_page_says_nothing_of_it(self):
        self.stub("node", NODE_FAILS_LOUDLY)
        site = self.site(serving(lambda t: board(item(title=MARKER)), page=page_of(INDEX.read_text() + MARKER)))
        code, out, _ = self.run_check(self.args(site.port))
        self.assertEqual(code, 2, out)
        self.assertTrue(out.endswith("cannot render\n"), out)
        self.assertEqual(self.starts(), 1)

    def test_an_error_of_any_other_kind_is_a_fixed_phrase(self):
        site = self.site(serving(lambda t: board(item())))
        code, out, _ = self.run_check(self.args(site.port), wrap="error")
        self.assertEqual((code, out), (2, "timer: active, enabled\ncannot measure: error\n"))


class Inputs(Case):
    """Input the check did not write: answers that grow, never end, trickle or stand in, and a node that hangs or is
    missing."""

    def padded(self, size):
        empty = json.dumps(board(item(title=""))).encode()
        return json.dumps(board(item(title="x" * (size - len(empty))))).encode()

    def test_an_answer_at_the_cap_is_read_and_one_byte_more_is_not(self):
        for size, expected in ((CAP, 0), (CAP + 1, 1)):
            with self.subTest(size=size):
                body = self.padded(size)
                self.assertEqual(len(body), size)
                site = self.site(serving(lambda t: ok(body)))
                code, out, _ = self.run_check(self.args(site.port))
                self.assertEqual(code, expected, out)
                if expected:
                    self.assertIn(": no page, source other", out)

    def test_an_answer_without_end_is_dropped_just_above_the_cap(self):
        site = self.site(serving(lambda t: (200, b"", "endless")))
        code, out, seconds = self.run_check(self.args(site.port))
        self.assertEqual(code, 1, out)
        self.assertIn(": no page, source other", out)
        self.assertLess(seconds, 6)
        time.sleep(0.5)
        with site.lock:
            self.assertTrue(site.sent)
            self.assertLess(max(site.sent), 16 * CAP, site.sent)

    def test_an_answer_that_trickles_ends_at_the_polls_deadline(self):
        body = json.dumps(board(item(title="x" * 200_000))).encode()
        site = self.site(serving(lambda t: (200, body, "trickle")))
        code, out, seconds = self.run_check(self.args(site.port))
        self.assertEqual(code, 1, out)
        self.assertIn(": no page, source other", out)
        self.assertLess(seconds, 3 + 1 + 2)  # the limit, one poll's requests, a margin; no render was due

    def test_a_stand_in_or_a_broken_answer_is_not_shown_and_the_next_poll_comes(self):
        answers = {
            "503": (503, b"", "plain"),
            "updating": ok({"updating": True}),
            "not json": ok(b"<html>updating</html>"),
            "dropped": (200, b"", "drop"),
        }
        for name, found in answers.items():
            with self.subTest(answer=name):
                site = self.site(serving(lambda t, found=found: found))
                code, out, _ = self.run_check(self.args(site.port))
                self.assertEqual(code, 1, out)
                self.assertGreaterEqual(self.polls(out), 2, out)
                self.assertNotIn(": in review", out)
        with self.subTest(answer="a page with no startLab"):
            site = self.site(serving(lambda t: board(item()), page=b"<html><p>updating</p></html>"))
            code, out, _ = self.run_check(self.args(site.port))
            self.assertEqual(code, 1, out)
            self.assertGreaterEqual(self.polls(out), 2, out)
        with self.subTest(answer="refused"):
            code, out, _ = self.run_check(self.args(free_port()))
            self.assertEqual(code, 1, out)
            self.assertGreaterEqual(self.polls(out), 2, out)
            self.assertIn("page: head unknown", out)

    def test_a_node_that_hangs_ends_at_the_render_timeout(self):
        self.stub("node", NODE_HANGS)
        site = self.site(serving(lambda t: board(item())))
        code, out, seconds = self.run_check(self.args(site.port, more=("--render", "1")), timeout=15)
        self.assertEqual(code, 2, out)
        self.assertTrue(out.endswith("cannot render\n"), out)
        self.assertLess(seconds, 5)
        self.assertEqual(self.starts(), 1)

    def test_a_page_larger_than_a_pipe_is_rendered_and_a_node_that_never_reads_it_ends(self):
        large = page_of(INDEX.read_text() + "<!-- " + "y" * 100_000 + " -->")
        self.assertGreater(len(large), 64 * 1024)
        site = self.site(serving(lambda t: board(item()), page=large))
        code, out, _ = self.run_check(self.args(site.port))
        self.assertEqual(code, 0, out)
        self.stub("node", NODE_READS_STDIN_ONLY)
        code, out, seconds = self.run_check(self.args(site.port, more=("--render", "2")), timeout=15)
        self.assertEqual(code, 2, out)
        self.assertTrue(out.endswith("cannot render\n"), out)
        self.assertLess(seconds, 5)
        self.assertEqual(self.starts(), 1)

    def test_node_missing_is_cannot_render(self):
        site = self.site(serving(lambda t: board(item())))
        code, out, _ = self.run_check(self.args(site.port), path=str(self.stubs))
        self.assertEqual((code, out), (2, "timer: active, enabled\ncannot render\n"))
        self.assertEqual(site.count(), 0)


class Harness(Case):
    """The one file the check reads, services/runner/test_show.py, in a copied tree: anything but a regular file with
    LAB_NODE as a string is `cannot render`, at once, and never a wait."""

    def tree(self, write):
        top = self.folder / "tree"
        (top / "infra" / "prod-server").mkdir(parents=True)
        (top / "services" / "runner").mkdir(parents=True)
        shutil.copy2(SCRIPT, top / "infra" / "prod-server" / "board-lag")
        write(top / "services" / "runner" / "test_show.py")
        return top / "infra" / "prod-server" / "board-lag"

    def check(self, write, expected=2):
        script = self.tree(write)
        site = self.site(serving(lambda t: board(item())))
        code, out, seconds = self.run_check(self.args(site.port), script=script, timeout=10)
        self.assertEqual(code, expected, out)
        if expected == 2:
            self.assertEqual(out, "timer: active, enabled\ncannot render\n")
            self.assertLess(seconds, 2)
        return out

    def test_a_copy_of_the_real_harness_renders(self):
        self.check(lambda path: shutil.copy2(HARNESS, path), expected=0)

    def test_bytes_that_do_not_decode(self):
        self.check(lambda path: path.write_bytes(HARNESS.read_bytes() + b"\n# \xff\xfe\n"))

    def test_a_file_without_lab_node(self):
        self.check(lambda path: path.write_text("OTHER = 'x'\n"))

    def test_lab_node_that_is_not_a_string(self):
        self.check(lambda path: path.write_text("LAB_NODE = 5\n"))

    def test_a_folder(self):
        self.check(lambda path: path.mkdir())

    def test_a_named_pipe_with_no_writer(self):
        self.check(lambda path: os.mkfifo(path))

    def test_a_link_to_nowhere(self):
        self.check(lambda path: path.symlink_to(self.folder / "nowhere"))

    def test_a_link_to_a_good_harness(self):
        good = self.folder / "good.py"
        shutil.copy2(HARNESS, good)
        self.check(lambda path: path.symlink_to(good))

    def test_a_file_over_1_mib(self):
        def write(path):
            text = HARNESS.read_bytes() + b"\n#" + b"z" * CAP + b"\n"
            path.write_bytes(text)
        self.check(write)


if __name__ == "__main__":
    unittest.main()
