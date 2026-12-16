"""Tests of the show's reusable checks: public-check, downtime, results-check and show-log (AP-43).

Every program the checks call is a stub (curl, systemctl, journalctl); the public name is a reserved example name in a
temporary settings file of a temporary home, so no test reads the server's settings or reaches the show.
PROD_SERVER_DIR names another folder of the scripts: that is how a broken copy is seen to fail.
"""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = Path(os.environ.get("PROD_SERVER_DIR") or HERE)
NAME = "test-show.example.org"
OTHER = "second.example.org"
# In pieces, because this file is scanned like any other.
SECRET = "fake-" + "value-4711"  # in a line of the settings file the checks must not echo or pass on

CURL = r"""#!/bin/sh
# Stub: the code in CURL_CODE; a failure prints what the real curl prints, with the host name in it, to stderr.
for last in "$@"; do :; done
echo "$last" >> "$CALLS.curl"
env > "$CALLS.curl-env"
if [ "${CURL_CODE:-}" = fail ]; then
    echo "curl: (6) Could not resolve host: ${last#https://}" >&2
    printf 000
    exit 6
fi
printf "%s" "${CURL_CODE:-200}"
"""
SYSTEMCTL = r"""#!/bin/sh
echo "ActiveState=failed"
echo "Result=exit-code"
"""
JOURNALCTL = r"""#!/bin/sh
echo "Dec 16 10:00:00 host agent-percent-show[1]: The show is on: https://$NAME"
echo "Dec 16 10:00:01 host agent-percent-show[1]: starting from $HOME/show/agent-percent"
echo "Dec 16 10:00:02 host agent-percent-show[1]: the lab did not start (exit 125)"
"""


def stub_environment(root, home):
    """The environment of a run: the stubs first on the path, a temporary home, nothing of the real one."""
    stubs = root / "bin"
    stubs.mkdir()
    for name, text in (("curl", CURL), ("systemctl", SYSTEMCTL), ("journalctl", JOURNALCTL)):
        (stubs / name).write_text(text)
        (stubs / name).chmod(0o755)
    return {"PATH": f"{stubs}:{os.environ['PATH']}", "HOME": str(home), "CALLS": str(root / "calls"), "NAME": NAME,
            "LANG": "C"}


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.home = self.root / "home" / "testuser"
        self.home.mkdir(parents=True)
        self.env = stub_environment(self.root, self.home)

    def settings(self, text=f"AGENT_PERCENT_HOST={NAME}\nSECRET_TOKEN={SECRET}\n"):
        (self.home / "show.env").write_text(text)

    def run_script(self, name, *args, **env):
        return subprocess.run([str(SCRIPTS / name), *args], env=dict(self.env, **env), capture_output=True, text=True,
                              timeout=60, cwd=self.home)


class PublicCheckTest(Base):
    def assertQuiet(self, done):
        everything = done.stdout + done.stderr
        for private in (NAME, OTHER, SECRET, str(self.home)):
            self.assertNotIn(private, everything)

    def test_it_prints_the_code_and_nothing_else(self):
        self.settings()
        done = self.run_script("public-check")
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "200\n", ""))
        self.assertEqual((self.root / "calls.curl").read_text(), f"https://{NAME}/\n")

    def test_a_failing_curl_prints_000_and_never_the_name_in_its_error_text(self):
        self.settings()
        done = self.run_script("public-check", CURL_CODE="fail")
        self.assertEqual(done.stdout, "000\n")
        self.assertQuiet(done)

    def test_a_page_that_answers_with_an_error_code_shows_the_code(self):
        self.settings()
        self.assertEqual(self.run_script("public-check", CURL_CODE="502").stdout, "502\n")

    def test_the_first_name_of_a_list_is_asked_and_quotes_are_dropped(self):
        self.settings(f'AGENT_PERCENT_HOST="{NAME}, {OTHER}"\n')
        self.assertEqual(self.run_script("public-check").stdout, "200\n")
        self.assertEqual((self.root / "calls.curl").read_text(), f"https://{NAME}/\n")

    def test_without_a_name_it_says_so_and_prints_no_line_of_the_file(self):
        for text in (None, f"SECRET_TOKEN={SECRET}\n garbage ' unterminated {SECRET}\n", "AGENT_PERCENT_HOST=\n"):
            if text is not None:
                self.settings(text)
            done = self.run_script("public-check")
            self.assertEqual((done.returncode, done.stdout, done.stderr), (2, "", "name not set\n"))

    def test_the_settings_file_is_not_handed_to_curl_as_environment(self):
        self.settings()
        self.run_script("public-check")
        handed = (self.root / "calls.curl-env").read_text()
        self.assertNotIn(SECRET, handed)
        self.assertNotIn("SECRET_TOKEN", handed)


class ShowLogTest(Base):
    def test_the_name_and_the_home_folder_are_taken_out(self):
        self.settings()
        done = self.run_script("show-log")
        everything = done.stdout + done.stderr
        self.assertEqual(done.returncode, 0, everything)
        self.assertNotIn(NAME, everything)
        self.assertNotIn(str(self.home), everything)
        self.assertIn("~/show/agent-percent", everything)
        self.assertIn("the lab did not start (exit 125)", everything, "the reason a start failed is still there")
        self.assertIn("ActiveState=failed", everything)


class DowntimeTest(Base):
    def count(self, lines):
        log = self.root / "probe.log"
        log.write_text("".join(f"{line}\n" for line in lines))
        return self.run_script("downtime", str(log))

    def test_a_sample_that_hangs_counts_as_the_seconds_it_took(self):
        done = self.count(["10:00:03 200", "10:00:04 200", "10:00:05 000", "10:00:07 200", "10:00:08 200"])
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(done.stdout.startswith("2 seconds down in 1 outages"), done.stdout)

    def test_a_bad_gateway_counts_as_down(self):
        done = self.count(["10:00:03 200", "10:00:04 502", "10:00:05 502", "10:00:06 503", "10:00:07 200"])
        self.assertTrue(done.stdout.startswith("3 seconds down in 1 outages"), done.stdout)

    def test_no_answer_counts_as_down(self):
        done = self.count(["10:00:03 200", "10:00:04 000", "10:00:05 000", "10:00:06 200"])
        self.assertTrue(done.stdout.startswith("2 seconds down in 1 outages"), done.stdout)

    def test_two_outages_are_added_up(self):
        done = self.count(["10:00:01 200", "10:00:02 000", "10:00:04 200", "10:00:05 200", "10:00:06 502",
                           "10:00:07 502", "10:00:08 502", "10:00:09 200"])
        self.assertTrue(done.stdout.startswith("5 seconds down in 2 outages"), done.stdout)

    def test_a_log_that_ends_while_the_page_is_down_says_so(self):
        done = self.count(["10:00:01 200", "10:00:02 000", "10:00:03 502"])
        self.assertEqual(done.returncode, 1)
        self.assertIn("still down", done.stderr)

    def test_the_still_down_message_has_a_number_and_the_right_plural(self):
        done = self.count(["10:00:01 200", "10:00:02 000", "10:00:03 502"])
        self.assertIn("(1 outage so far, 0 seconds before the last)", done.stderr)
        done = self.count(["10:00:01 000", "10:00:02 200", "10:00:03 000", "10:00:05 000"])
        self.assertIn("(2 outages so far, 1 seconds before the last)", done.stderr)

    def test_a_trailing_blank_line_and_windows_line_endings_are_read(self):
        log = self.root / "probe.log"
        for text in ("10:00:01 200\n10:00:02 000\n10:00:04 200\n\n", "10:00:01 200\r\n10:00:02 000\r\n10:00:04 200\r\n",
                     "\n10:00:01 200\n \n10:00:02 000\n10:00:04 200\r\n\r\n"):
            log.write_text(text)
            done = self.run_script("downtime", str(log))
            self.assertEqual(done.returncode, 0, (text, done.stderr))
            self.assertTrue(done.stdout.startswith("2 seconds down in 1 outages"), done.stdout)

    def test_a_log_across_midnight_is_counted_right(self):
        done = self.count(["23:59:57 200", "23:59:58 000", "23:59:59 000", "00:00:00 000", "00:00:02 200", "00:00:03 200"])
        self.assertTrue(done.stdout.startswith("4 seconds down in 1 outages"), done.stdout)

    def test_a_healthy_log_is_zero_and_a_log_that_is_not_one_is_refused_without_quoting_it(self):
        self.assertTrue(self.count(["10:00:01 200", "10:00:02 200"]).stdout.startswith("0 seconds down in 0 outages"))
        done = self.count([f"10:00:01 200 {SECRET}"])
        self.assertEqual(done.returncode, 2)
        self.assertNotIn(SECRET, done.stdout + done.stderr)
        self.assertEqual(self.count([]).returncode, 2)


def story(events, best_at=3):
    """A story of `events` events, the best attempt's event the one at `best_at`."""
    lines = []
    for number in range(events):
        event = {"id": number, "time": None, "reached": [["blue key", 26.46]] if number == best_at else [],
                 "better": number == best_at or number % 7 == 0, "end": f"event text that must never be printed {number}"}
        lines.append(json.dumps(event))
    return "\n".join(lines) + "\n"


class ResultsCheckTest(Base):
    def folders(self, appended=0):
        """An old results folder, and a new one that is a copy of it plus a show's later events and files."""
        old, new = self.root / f"old{appended}", self.root / f"new{appended}"
        for folder in (old, new):
            (folder / "films" / "1").mkdir(parents=True)
        self.best = {"id": 3, "time": None, "reached": [["blue key", 26.46]], "better": True}
        text = story(1678)
        for folder in (old, new):
            (folder / "story.jsonl").write_text(text)
            (folder / "best.json").write_text(json.dumps(self.best))
            (folder / "films" / "1" / "film.mp4").write_bytes(b"film" * 1000)
            (folder / "films" / "1" / "complete").write_text("")
        with open(new / "story.jsonl", "a") as file:
            file.write("".join(json.dumps({"id": 10000 + n, "better": False}) + "\n" for n in range(appended)))
        # what a running show rewrites at once, and handles of live processes: never compared, never read
        (old / "page.pid").write_text("1\n")
        (new / "page.pid").write_text("2\n")
        (old / "level.json").write_text("{}")
        (new / "level.json").write_text('{"other": 1}')
        (old / "in").mkdir()
        (new / "in").mkdir()
        (new / "in" / "keys").write_text("x")
        return old, new

    def run_check(self, old, new):
        return self.run_script("results-check", str(old), str(new))

    def test_the_same_answer_whatever_came_after_the_copy(self):
        for appended in (0, 500, 3000):
            old, new = self.folders(appended)
            done = self.run_check(old, new)
            self.assertEqual((done.returncode, done.stderr), (0, ""), done.stdout)
            self.assertTrue(done.stdout.startswith("ok:"), done.stdout)

    def test_the_best_is_found_where_the_page_would_not_show_it(self):
        old, new = self.folders(appended=500)  # the best event is at 3 of 2178: far outside the last 400
        self.assertEqual(self.run_check(old, new).returncode, 0)

    def test_a_best_attempt_that_is_in_no_event_fails(self):
        old, new = self.folders()
        for folder in (old, new):
            (folder / "best.json").write_text(json.dumps(dict(self.best, id=99999)))
        done = self.run_check(old, new)
        self.assertEqual(done.returncode, 1)
        self.assertIn("best attempt", done.stdout)

    def test_a_changed_old_file_fails_and_is_named(self):
        old, new = self.folders()
        (new / "films" / "1" / "film.mp4").write_bytes(b"film" * 999 + b"fil!")
        done = self.run_check(old, new)
        self.assertEqual(done.returncode, 1)
        self.assertIn("changed: films/1/film.mp4", done.stdout)

    def test_a_missing_old_file_fails(self):
        old, new = self.folders()
        (new / "films" / "1" / "complete").unlink()
        done = self.run_check(old, new)
        self.assertEqual(done.returncode, 1)
        self.assertIn("missing in the new folder: films/1/complete", done.stdout)

    def test_a_jsonl_that_is_not_a_continuation_fails_and_prints_no_event(self):
        old, new = self.folders(appended=5)
        text = (new / "story.jsonl").read_text()
        (new / "story.jsonl").write_text(text.replace('"id": 5,', '"id": 55,', 1))
        done = self.run_check(old, new)
        self.assertEqual(done.returncode, 1)
        self.assertIn("not a continuation of the old one: story.jsonl", done.stdout)
        self.assertNotIn("event text", done.stdout + done.stderr)

    def test_a_shorter_jsonl_fails(self):
        old, new = self.folders()
        lines = (new / "story.jsonl").read_text().splitlines(True)
        (new / "story.jsonl").write_text("".join(lines[:-1]))
        self.assertEqual(self.run_check(old, new).returncode, 1)

    def test_a_usage_error_exits_2(self):
        self.assertEqual(self.run_script("results-check").returncode, 2)


if __name__ == "__main__":
    unittest.main()
