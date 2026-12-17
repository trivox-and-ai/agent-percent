"""Tests of the show's reusable checks: public-check, downtime, results-check and show-log (AP-43, AP-45).

Every program the checks call is a stub (curl, systemctl, journalctl, uname); the public name is a reserved example name
in a temporary settings file of a temporary home, and the machine's name is a made-up one, so no test reads the server's
settings, its real host name or reaches the show. PROD_SERVER_DIR names another folder of the scripts: that is how a
broken copy is seen to fail (seen_to_fail_checks.py).

The base records every run and, after each test, asserts that no output holds a public name, the made-up machine name,
the secret of the settings file, the test home or the content marker the tests write into the files they feed, in any
letter case, and that the test ran at least one check. Every run ends within BOUND seconds or the test fails.
"""
import json
import os
import signal
import socket
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = Path(os.environ.get("PROD_SERVER_DIR") or HERE)
NAME = "test-show.example.org"
OTHER = "second.example.org"
HOSTNAME_FAKE = "fakebox-7.example.org"  # what the stub uname answers; never the machine's real name
# In pieces, because this file is scanned like any other.
SECRET = "fake-" + "value-4711"  # in a line of the settings file the checks must not echo or pass on
CONTENT_MARKER = "content-" + "marker-5813"  # written into the files and logs the tests feed; never printed
# A normal run of any of the scripts took at most 1.1 s on the build machine, median 0.35 s (runs/AP-45/11-build.md); a
# case that is still running after BOUND seconds waits on something it must not wait on, and fails.
BOUND = 5.0
CHECKS = ("public-check", "public-name", "show-log", "downtime", "results-check")
# The wrong shapes of a file a script reads: each test feeds every one (finish skill; runs/AP-45/10-plan-decision.md 12).
SHAPES = ("missing", "link to nowhere", "folder", "pipe", "undecodable bytes", "another shape")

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
echo "$*" >> "$CALLS.systemctl"
echo "ActiveState=failed"
echo "Result=exit-code"
"""
# The journal in the `short` format: the machine's name is the fourth word of every line. JOURNAL_FILE replaces it.
JOURNALCTL = r"""#!/bin/sh
echo "$*" >> "$CALLS.journalctl"
if [ -n "${JOURNAL_FILE:-}" ]; then cat "$JOURNAL_FILE"; exit 0; fi
echo "Dec 16 10:00:00 $FAKE_HOST agent-percent-show[1]: The show is on: https://$NAME"
echo "Dec 16 10:00:01 $FAKE_HOST agent-percent-show[1]: starting from $HOME/show/agent-percent"
echo "Dec 16 10:00:02 $FAKE_HOST agent-percent-show[1]: the lab did not start (exit 125)"
"""
UNAME = r"""#!/bin/sh
echo "$*" >> "$CALLS.uname"
printf '%s\n' "$FAKE_UNAME"
"""


def stub_environment(root, home):
    """The environment of a run: the stubs first on the path, a temporary home, nothing of the real one."""
    stubs = root / "bin"
    stubs.mkdir()
    for name, text in (("curl", CURL), ("systemctl", SYSTEMCTL), ("journalctl", JOURNALCTL), ("uname", UNAME)):
        (stubs / name).write_text(text)
        (stubs / name).chmod(0o755)
    return {"PATH": f"{stubs}:{os.environ['PATH']}", "HOME": str(home), "CALLS": str(root / "calls"), "NAME": NAME,
            "LANG": "C", "FAKE_UNAME": HOSTNAME_FAKE, "FAKE_HOST": HOSTNAME_FAKE}


class Done:
    def __init__(self, returncode, stdout, stderr):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


def bounded(argv, env, cwd, seconds=BOUND):
    """(code, stdout, stderr) of a run, or None when it is still running after `seconds` (its whole group is killed)."""
    process = subprocess.Popen(argv, env=env, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, start_new_session=True)
    try:
        out, err = process.communicate(timeout=seconds)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.communicate()
        return None
    return process.returncode, out.decode("utf-8", "surrogateescape"), err.decode("utf-8", "surrogateescape")


def clear(path):
    if path.is_symlink() or path.is_file() or path.is_fifo():
        path.unlink()
    elif path.is_dir():
        path.rmdir()


def make_shape(path, shape, other=b'{"another": "shape"}\n'):
    """Put a wrong shape of a file at `path`: one of SHAPES."""
    clear(path)
    if shape == "link to nowhere":
        path.symlink_to(path.parent / "nowhere-at-all")
    elif shape == "folder":
        path.mkdir()
    elif shape == "pipe":
        os.mkfifo(path)
    elif shape == "undecodable bytes":
        path.write_bytes(b"\xff\xfe\xfd\n\x80AGENT_PERCENT_HOST=\xff\xfe\n")
    elif shape == "another shape":
        path.write_bytes(other)


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.home = self.root / "home" / "testuser"
        self.home.mkdir(parents=True)
        self.env = stub_environment(self.root, self.home)
        self.runs = []

    def tearDown(self):
        self.assert_nothing_private()

    def assert_nothing_private(self):
        """No run of the test printed a private value or a traceback, and the test ran at least one check."""
        self.assertGreater(len(self.runs), 0, "the test ran no check: the base saw nothing")
        for argv, text in self.runs:
            lower = text.lower()
            for private in (NAME, OTHER, HOSTNAME_FAKE, HOSTNAME_FAKE.split(".")[0], SECRET, CONTENT_MARKER,
                            str(self.home), str(self.root)):
                self.assertNotIn(private.lower(), lower, f"{Path(argv[0]).name} printed something private")
            self.assertNotIn("Traceback", text)

    def settings(self, text=f"AGENT_PERCENT_HOST={NAME}\nSECRET_TOKEN={SECRET}\n"):
        path = self.home / "show.env"
        (path.write_bytes if isinstance(text, bytes) else path.write_text)(text)

    def scripts(self):
        """A copy of the checks in a folder of the test, to replace one part of it."""
        folder = self.root / "scripts"
        folder.mkdir(exist_ok=True)
        for name in CHECKS:
            target = folder / name
            target.write_bytes((SCRIPTS / name).read_bytes())
            target.chmod(0o755)
        return folder

    def run_script(self, name, *args, folder=None, **env):
        argv = [str((folder or SCRIPTS) / name), *args]
        done = bounded(argv, dict(self.env, **env), self.home)
        if done is None:
            self.runs.append((argv, ""))
            self.fail(f"{name} was still running after {BOUND} s")
        self.runs.append((argv, done[1] + done[2]))
        return Done(*done)

    def calls(self, tool):
        path = self.root / f"calls.{tool}"
        return len(path.read_text().splitlines()) if path.exists() else 0

    def forget_calls(self):
        for tool in ("curl", "systemctl", "journalctl", "uname"):
            (self.root / f"calls.{tool}").unlink(missing_ok=True)


class TheBase(Base):
    def test_the_base_fails_a_test_that_leaks_and_a_test_that_runs_nothing(self):
        leaking = self.root / "leaking"
        leaking.write_text(f"#!/bin/sh\necho 'starting at {self.home}' >&2\necho '{CONTENT_MARKER}'\n")
        leaking.chmod(0o755)
        root = self.root

        class Leaks(Base):
            def test_leaks(inner):
                inner.run_script("leaking", folder=root)

        class RunsNothing(Base):
            def test_nothing(inner):
                pass

        for case in (Leaks("test_leaks"), RunsNothing("test_nothing")):
            result = unittest.TestResult()
            case.run(result)
            self.assertEqual(len(result.errors) + len(result.failures), 1, f"the base let {case.id()} pass")
        self.assertEqual(self.run_script("downtime").returncode, 2)  # this test's own run, which the base checks too


class PublicCheckTest(Base):
    def test_it_prints_the_code_and_nothing_else(self):
        self.settings()
        done = self.run_script("public-check")
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "200\n", ""))
        self.assertEqual((self.root / "calls.curl").read_text(), f"https://{NAME}/\n")

    def test_a_failing_curl_prints_000_and_never_the_name_in_its_error_text(self):
        self.settings()
        done = self.run_script("public-check", CURL_CODE="fail")
        self.assertEqual((done.stdout, done.stderr), ("000\n", ""))

    def test_a_page_that_answers_with_an_error_code_shows_the_code(self):
        self.settings()
        self.assertEqual(self.run_script("public-check", CURL_CODE="502").stdout, "502\n")

    def test_the_first_name_of_a_list_is_asked_and_quotes_are_dropped(self):
        self.settings(f'AGENT_PERCENT_HOST="{NAME}, {OTHER}"\n')
        self.assertEqual(self.run_script("public-check").stdout, "200\n")
        self.assertEqual((self.root / "calls.curl").read_text(), f"https://{NAME}/\n")

    def test_without_a_name_it_says_so_and_prints_no_line_of_the_file(self):
        refused = 0
        for text in (None, f"SECRET_TOKEN={SECRET}\n garbage ' unterminated {SECRET}\n", "AGENT_PERCENT_HOST=\n"):
            if text is not None:
                self.settings(text)
            done = self.run_script("public-check")
            self.assertEqual((done.returncode, done.stdout, done.stderr), (2, "", "name not set\n"))
            refused += 1
        self.assertEqual((refused, self.calls("curl")), (3, 0))

    def test_the_settings_file_is_not_handed_to_curl_as_environment(self):
        self.settings()
        self.run_script("public-check")
        handed = (self.root / "calls.curl-env").read_text()
        self.assertNotIn(SECRET, handed)
        self.assertNotIn("SECRET_TOKEN", handed)

    def test_a_settings_file_with_crlf_gives_the_name_without_cr(self):
        for text in (f"AGENT_PERCENT_HOST={NAME}\r\nSECRET_TOKEN={SECRET}\r\n", f"AGENT_PERCENT_HOST={NAME},{OTHER}\r\n"):
            self.settings(text)
            self.forget_calls()
            done = self.run_script("public-check")
            self.assertEqual((done.returncode, done.stdout), (0, "200\n"))
            self.assertEqual((self.root / "calls.curl").read_bytes(), f"https://{NAME}/\n".encode())
            # the same file feeds show-log: the line with the name is dropped, so a CR kept there would show there too
            done = self.run_script("show-log")
            self.assertEqual(done.returncode, 0)
            self.assertNotIn("The show is on", done.stdout)
            self.assertIn("the lab did not start", done.stdout)

    def test_both_scripts_ask_one_helper_and_hold_no_reading_of_their_own(self):
        for name in ("public-check", "show-log"):
            text = (SCRIPTS / name).read_text()
            self.assertNotIn("AGENT_PERCENT_HOST", text, f"{name} reads the settings itself")
            self.assertIn('names=$("$here/public-name" 2>/dev/null)', text)
        self.assertIn("AGENT_PERCENT_HOST", (SCRIPTS / "public-name").read_text())
        self.settings(f"AGENT_PERCENT_HOST={NAME},{OTHER}\n")
        done = self.run_script("public-name")
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, f"{NAME}\n{OTHER}\n", ""))
        self.runs.pop()  # the helper prints the names by design; only the two scripts are run where a person reads
        self.assertEqual(self.run_script("public-check").stdout, "200\n")

    def test_every_name_of_the_list_must_be_a_host_name(self):
        refused = 0
        for value in ("tést.example.org".encode(), b"\xff.example.org", b"name/with/slash", b"-lead.example.org",
                      b"$(touch x)", f"{NAME},bad_name".encode(), f"{NAME};{OTHER}".encode(), b"a\x00b"):
            self.settings(b"AGENT_PERCENT_HOST=" + value + b"\n")
            self.forget_calls()
            for script in ("public-check", "show-log"):
                done = self.run_script(script)
                self.assertEqual((done.returncode, done.stdout, done.stderr), (2, "", "name not set\n"), value)
                refused += 1
            self.assertEqual([self.calls(t) for t in ("curl", "systemctl", "journalctl")], [0, 0, 0], value)
        self.assertEqual(refused, 16)
        self.assertFalse((self.home / "x").exists())

    def test_the_helper_prints_nothing_for_a_list_that_holds_anything_but_host_names(self):
        printed = 0
        for value in ("t\u00e9st.example.org".encode(), b"name/with/slash", f"{NAME},bad_name".encode(), b",", b""):
            self.settings(b"AGENT_PERCENT_HOST=" + value + b"\n")
            done = self.run_script("public-name")
            self.assertEqual((done.returncode, done.stdout, done.stderr), (1, "", ""), value)
            printed += len(done.stdout)
        self.assertEqual(printed, 0)

    def test_a_settings_file_of_any_wrong_shape_means_no_name(self):
        refused = 0
        for where in ("show.env", "deploy.env"):  # ~/show.env, and ~/deploy.env as the deploy passes it in SHOW_ENV
            path = self.home / where
            env = {} if where == "show.env" else {"SHOW_ENV": str(path)}
            for shape in SHAPES:
                make_shape(path, shape, json.dumps({"AGENT_PERCENT_HOST": NAME}).encode())
                self.forget_calls()
                for script in ("public-check", "show-log"):
                    done = self.run_script(script, **env)
                    self.assertEqual((done.returncode, done.stdout, done.stderr), (2, "", "name not set\n"),
                                     (where, shape, script))
                    refused += 1
                self.assertEqual([self.calls(t) for t in ("curl", "systemctl", "journalctl")], [0, 0, 0], shape)
        self.assertEqual(refused, 2 * len(SHAPES) * 2)

    def test_the_helper_in_any_wrong_shape_fails_closed(self):
        self.settings()
        folder = self.scripts()
        helper = folder / "public-name"
        printing = {"prints a path": f"#!/bin/sh\necho '{self.home}/x'\n",
                    "prints nothing": "#!/bin/sh\nexit 0\n",
                    "prints a name, then something else": f"#!/bin/sh\necho {NAME}\necho 'not a name'\n",
                    "prints an empty line between names": f"#!/bin/sh\necho {NAME}\necho\necho {OTHER}\n"}
        refused = 0
        for shape in SHAPES[:-1] + tuple(printing):
            if shape in printing:
                clear(helper)
                helper.write_text(printing[shape])
            else:
                make_shape(helper, shape)
            if helper.is_file() and not helper.is_symlink():
                helper.chmod(0o755)
            self.forget_calls()
            for script in ("public-check", "show-log"):
                done = self.run_script(script, folder=folder)
                self.assertEqual((done.returncode, done.stdout, done.stderr), (2, "", "name not set\n"),
                                 (shape, script))
                refused += 1
            self.assertEqual([self.calls(t) for t in ("curl", "systemctl", "journalctl")], [0, 0, 0], shape)
        self.assertEqual(refused, 2 * (len(SHAPES) - 1 + len(printing)))


class ShowLogTest(Base):
    def journal(self, lines):
        path = self.root / "journal"
        path.write_bytes(b"".join((line if isinstance(line, bytes) else line.encode()) + b"\n" for line in lines))
        return str(path)

    def test_the_name_and_the_home_folder_are_taken_out(self):
        self.settings()
        done = self.run_script("show-log")
        everything = done.stdout + done.stderr
        self.assertEqual(done.returncode, 0, everything)
        self.assertIn("~/show/agent-percent", everything)
        self.assertIn("the lab did not start (exit 125)", everything, "the reason a start failed is still there")
        self.assertIn("ActiveState=failed", everything)

    def test_the_name_in_any_letter_case_is_dropped(self):
        self.settings("AGENT_PERCENT_HOST=Test-Show.Example.ORG\n")
        names = [NAME.lower(), NAME.upper(), "tEsT-sHoW.eXaMpLe.OrG"]
        kept = ["Dec 16 10:00:03 h u[1]: first kept", "Dec 16 10:00:04 h u[1]: second kept"]
        lines = [f"Dec 16 10:00:0{n} h u[1]: on at https://{name}/" for n, name in enumerate(names)]
        done = self.run_script("show-log", JOURNAL_FILE=self.journal(lines + kept))
        shown = done.stdout.splitlines()
        self.assertEqual(len(lines), 3, "three lines with the name were fed")
        self.assertEqual(sum("on at" in line for line in shown), 0, "and all three were dropped")
        self.assertEqual(shown[2:], [k.replace(" h ", " host ") for k in kept])

    def test_every_name_of_the_list_is_dropped(self):
        self.settings(f"AGENT_PERCENT_HOST={NAME}, {OTHER}\n")
        done = self.run_script("show-log", JOURNAL_FILE=self.journal([
            f"Dec 16 10:00:00 h u[1]: also at https://{OTHER}/", "Dec 16 10:00:01 h u[1]: kept"]))
        self.assertEqual(done.stdout.splitlines()[2:], ["Dec 16 10:00:01 host u[1]: kept"])

    def test_the_machines_name_is_replaced_on_every_line(self):
        self.settings()
        done = self.run_script("show-log", JOURNAL_FILE=self.journal([
            f"Dec 16 10:00:00 {HOSTNAME_FAKE} agent-percent-show[1]: on {HOSTNAME_FAKE.upper()} and FakeBox-7 too",
            f"Dec  6 10:00:01 {HOSTNAME_FAKE} agent-percent-show[1]: the lab did not start (exit 125)",
            "Dec 16 10:00:02 otherbox-3 agent-percent-show[1]: another name as the fourth word"]))
        self.assertEqual(done.returncode, 0)
        self.assertEqual(done.stdout.splitlines(), [
            "ActiveState=failed", "Result=exit-code",
            "Dec 16 10:00:00 host agent-percent-show[1]: on host and host too",
            "Dec  6 10:00:01 host agent-percent-show[1]: the lab did not start (exit 125)",
            "Dec 16 10:00:02 host agent-percent-show[1]: another name as the fourth word"])

    def test_an_empty_machine_name_changes_nothing_but_the_fourth_word(self):
        self.settings()
        lines = ["Dec 16 10:00:00 h1 u[1]: a line with no name", "not in the short format at all",
                 "Dec 16 10:00:02 h2 u[1]: host and hosts and a b c"]
        for answer in ("", ".example.org"):
            done = self.run_script("show-log", FAKE_UNAME=answer, JOURNAL_FILE=self.journal(lines))
            self.assertEqual(done.stdout.splitlines()[2:], [
                "Dec 16 10:00:00 host u[1]: a line with no name", "not in the short format at all",
                "Dec 16 10:00:02 host u[1]: host and hosts and a b c"], repr(answer))

    def test_a_machine_name_is_matched_as_text_whatever_it_holds(self):
        self.settings()
        for answer, line, expected in (
                ("x[y*z.example", "msg x[y*z.example end, X[Y*Z alone, xyyyz kept", "msg host end, host alone, xyyyz kept"),
                ("hé-box.example", "msg hé-box.example and hé-box", "msg host and host")):
            done = self.run_script("show-log", FAKE_UNAME=answer, JOURNAL_FILE=self.journal([line]))
            self.assertEqual(done.stdout.splitlines()[2:], [expected], answer)

    def test_odd_bytes_and_lines_not_in_the_short_format_leave_the_other_lines(self):
        self.settings()
        done = self.run_script("show-log", JOURNAL_FILE=self.journal([
            f"Dec 16 10:00:00 {HOSTNAME_FAKE} u[1]: before".encode(),
            f"Dec 16 10:00:01 {HOSTNAME_FAKE} u[1]: odd \xff byte".encode("latin-1"),
            f"Dec 16 10:00:02 {HOSTNAME_FAKE} u[1]: a nul \x00 inside {HOSTNAME_FAKE}".encode(),
            f"Dec 16 10:00:03 {HOSTNAME_FAKE} u[1]: \xff on https://{NAME}/".encode("latin-1"),
            b"-- No entries --",
            f"Dec 16 10:00:04 {HOSTNAME_FAKE} u[1]: after".encode()]))
        self.assertEqual(done.returncode, 0)
        self.assertNotIn("Binary file", done.stdout + done.stderr)
        shown = done.stdout.splitlines()
        self.assertEqual(shown[2], "Dec 16 10:00:00 host u[1]: before")
        self.assertEqual(shown[3], "Dec 16 10:00:01 host u[1]: odd \udcff byte")
        self.assertTrue(shown[4].startswith("Dec 16 10:00:02 host u[1]: a nul"), shown[4])
        self.assertEqual(shown[5:], ["-- No entries --", "Dec 16 10:00:04 host u[1]: after"])

    def test_without_a_name_it_shows_nothing(self):
        refused = 0
        for text in (None, "SECRET_TOKEN=x\n"):
            if text:
                self.settings(text)
            done = self.run_script("show-log")
            self.assertEqual((done.returncode, done.stdout, done.stderr), (2, "", "name not set\n"))
            refused += 1
        self.assertEqual((refused, self.calls("systemctl"), self.calls("journalctl")), (2, 0, 0))

    def test_the_line_argument_is_a_number_and_nothing_else(self):
        self.settings()
        refused = 0
        for args in (["--output=json"], ["-x"], ["1;touch x"], [""], ["5", "6"], ["5 "]):
            done = self.run_script("show-log", *args)
            self.assertEqual((done.returncode, done.stdout, done.stderr), (2, "", "usage: show-log [lines]\n"), args)
            refused += 1
        self.assertEqual((refused, self.calls("systemctl"), self.calls("journalctl")), (6, 0, 0))
        self.assertFalse((self.home / "x").exists())
        self.assertEqual(self.run_script("show-log", "5").returncode, 0)
        self.assertEqual((self.root / "calls.journalctl").read_text(),
                         "--user -u agent-percent-show --no-pager --output=short --lines=5\n")


class DowntimeTest(Base):
    def count(self, lines):
        log = self.root / "probe.log"
        log.write_text("".join(f"{line}\n" for line in lines))
        return self.run_script("downtime", str(log))

    def test_a_sample_that_hangs_counts_as_the_seconds_it_took(self):
        done = self.count(["10:00:03 200", "10:00:04 200", "10:00:05 000", "10:00:07 200", "10:00:08 200"])
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(done.stdout.startswith("2 seconds down in 1 outage,"), done.stdout)

    def test_a_bad_gateway_counts_as_down(self):
        done = self.count(["10:00:03 200", "10:00:04 502", "10:00:05 502", "10:00:06 503", "10:00:07 200"])
        self.assertTrue(done.stdout.startswith("3 seconds down in 1 outage,"), done.stdout)

    def test_no_answer_counts_as_down(self):
        done = self.count(["10:00:03 200", "10:00:04 000", "10:00:05 000", "10:00:06 200"])
        self.assertTrue(done.stdout.startswith("2 seconds down in 1 outage,"), done.stdout)

    def test_two_outages_are_added_up(self):
        done = self.count(["10:00:01 200", "10:00:02 000", "10:00:04 200", "10:00:05 200", "10:00:06 502",
                           "10:00:07 502", "10:00:08 502", "10:00:09 200"])
        self.assertTrue(done.stdout.startswith("5 seconds down in 2 outages,"), done.stdout)

    def test_one_outage_is_not_plural_in_either_message(self):
        for lines, expected in ((["10:00:01 200", "10:00:02 200"], "0 seconds down in 0 outages, 2 samples\n"),
                                (["10:00:01 000", "10:00:02 200"], "1 seconds down in 1 outage, 2 samples\n"),
                                (["10:00:01 000", "10:00:02 200", "10:00:03 000", "10:00:04 200"],
                                 "2 seconds down in 2 outages, 4 samples\n")):
            self.assertEqual(self.count(lines).stdout, expected)
        done = self.count(["10:00:01 200", "10:00:02 000", "10:00:03 502"])
        self.assertIn("(1 outage so far, 0 seconds before the last)", done.stderr)
        done = self.count(["10:00:01 000", "10:00:02 200", "10:00:03 000", "10:00:05 000"])
        self.assertIn("(2 outages so far, 1 seconds before the last)", done.stderr)

    def test_a_log_that_ends_while_the_page_is_down_says_so(self):
        done = self.count(["10:00:01 200", "10:00:02 000", "10:00:03 502"])
        self.assertEqual(done.returncode, 1)
        self.assertIn("still down", done.stderr)

    def test_a_trailing_blank_line_and_windows_line_endings_are_read(self):
        log = self.root / "probe.log"
        for text in ("10:00:01 200\n10:00:02 000\n10:00:04 200\n\n", "10:00:01 200\r\n10:00:02 000\r\n10:00:04 200\r\n",
                     "\n10:00:01 200\n \n10:00:02 000\n10:00:04 200\r\n\r\n"):
            log.write_text(text)
            done = self.run_script("downtime", str(log))
            self.assertEqual(done.returncode, 0, (text, done.stderr))
            self.assertTrue(done.stdout.startswith("2 seconds down in 1 outage,"), done.stdout)

    def test_a_log_across_midnight_is_counted_right(self):
        done = self.count(["23:59:57 200", "23:59:58 000", "23:59:59 000", "00:00:00 000", "00:00:02 200", "00:00:03 200"])
        self.assertTrue(done.stdout.startswith("4 seconds down in 1 outage,"), done.stdout)
        self.assertEqual(done.stderr, "", "midnight is not a clock step")

    def test_a_log_across_two_midnights_is_counted_right(self):
        done = self.count(["23:59:59 200", "00:00:00 000", "00:00:01 200", "11:00:00 200", "22:00:00 200",
                           "23:59:59 000", "00:00:01 200"])
        self.assertEqual((done.stdout, done.stderr), ("3 seconds down in 2 outages, 7 samples\n", ""))

    def test_a_clock_that_steps_back_is_a_short_gap_not_a_day(self):
        cases = [  # (log, seconds down, steps fed)
            # 3 s back inside an outage, and three samples after it still earlier than the one before the step
            (["10:00:00 200", "10:00:01 000", "10:00:05 000", "10:00:02 000", "10:00:03 000", "10:00:04 000",
              "10:00:05 200"], 7, 1),
            (["02:00:00 200", "02:00:01 000", "01:00:02 000", "01:00:03 200"], 1, 1),  # summer time ends
            (["18:00:00 200", "18:00:01 000", "06:00:01 000", "06:00:02 200"], 1, 1),  # exactly 12:00:00 back
            (["18:00:00 200", "18:00:01 000", "06:00:02 000", "06:00:03 200"], 1, 1),  # 11:59:59 back
            (["10:00:00 200", "10:00:01 000", "09:59:59 000", "10:00:00 200", "09:59:58 200"], 1, 2),  # two steps
            (["18:00:00 200", "18:00:01 000", "06:00:00 000", "06:00:01 200"], 43200, 0),  # 12:00:01 back: midnight
        ]
        notes = 0
        for lines, seconds, steps in cases:
            done = self.count(lines)
            self.assertEqual(done.returncode, 0, lines)
            self.assertTrue(done.stdout.startswith(f"{seconds} seconds down in 1 outage,"), (lines, done.stdout))
            expected = f"clock stepped back {steps} time{'' if steps == 1 else 's'}\n" if steps else ""
            self.assertEqual(done.stderr, expected, lines)
            notes += done.stderr.count("clock stepped back")
        self.assertEqual(notes, 5, "the note fired once for each log that stepped, and never for midnight")

    def test_a_time_that_is_not_a_time_is_refused_without_quoting_it(self):
        refused = 0
        for time in ("99:99:99", "24:00:00", "12:60:00", "12:00:61", "1:00:00", "10:00:0x"):
            done = self.count(["10:00:01 200", f"{time} 000", "10:00:03 200"])
            self.assertEqual((done.returncode, done.stdout, done.stderr),
                             (2, "", "not a probe log: lines of HH:MM:SS code expected\n"), time)
            refused += 1
        self.assertEqual(refused, 6)
        # a leap second is read; the second after it is counted as part of it (at most one second, 10-plan-decision 3)
        done = self.count(["23:59:59 200", "23:59:60 000", "00:00:01 200"])
        self.assertEqual((done.returncode, done.stdout), (0, "1 seconds down in 1 outage, 3 samples\n"), "a leap second")

    def test_a_healthy_log_is_zero_and_a_log_that_is_not_one_is_refused_without_quoting_it(self):
        self.assertTrue(self.count(["10:00:01 200", "10:00:02 200"]).stdout.startswith("0 seconds down in 0 outages"))
        done = self.count([f"10:00:01 200 {SECRET}", f"{CONTENT_MARKER} {HOSTNAME_FAKE}"])
        self.assertEqual(done.returncode, 2)
        self.assertEqual(self.count([]).returncode, 2)

    def test_a_log_of_any_wrong_shape_is_refused_without_its_path(self):
        log = self.root / "probe.log"
        refused = 0
        for shape in SHAPES:
            make_shape(log, shape, f'{{"10:00:01": 200, "note": "{CONTENT_MARKER}"}}\n'.encode())
            done = self.run_script("downtime", str(log))
            expected = ("not a probe log: lines of HH:MM:SS code expected\n"
                        if shape in ("undecodable bytes", "another shape") else
                        "usage: downtime <log of lines HH:MM:SS code>\n")
            self.assertEqual((done.returncode, done.stdout, done.stderr), (2, "", expected), shape)
            refused += 1
        make_shape(log, "missing")
        log.write_bytes(b"10:00:01 200\n10:00:02 2\xff0\n10:00:03 200\n")
        done = self.run_script("downtime", str(log))
        self.assertEqual((done.returncode, done.stderr), (2, "not a probe log: lines of HH:MM:SS code expected\n"))
        self.assertEqual(refused, len(SHAPES))


def story(events, best_at=3):
    """A story of `events` events, the best attempt's event the one at `best_at`."""
    lines = []
    for number in range(events):
        event = {"id": number, "time": None, "reached": [["blue key", 26.46]] if number == best_at else [],
                 "better": number == best_at or number % 7 == 0, "end": f"{CONTENT_MARKER} event text {number}"}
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
            (folder / "films" / "1" / "film.mp4").write_bytes(CONTENT_MARKER.encode() * 1000)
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

    def failed(self, old, new):
        """The lines of a run that must fail with exit 1 and say nothing on stderr."""
        done = self.run_check(old, new)
        self.assertEqual((done.returncode, done.stderr), (1, ""), done.stdout)
        return done.stdout.splitlines()

    def unreadable(self, path):
        if os.geteuid() == 0:
            self.fail("run as root: chmod 000 does not stop a read, so these cases would test nothing")
        mode = path.stat().st_mode
        path.chmod(0)
        self.addCleanup(path.chmod, mode)

    def test_the_same_answer_whatever_came_after_the_copy(self):
        for appended in (0, 500, 3000):
            old, new = self.folders(appended)
            done = self.run_check(old, new)
            self.assertEqual((done.returncode, done.stderr), (0, ""), done.stdout)
            self.assertTrue(done.stdout.startswith("ok:"), done.stdout)
            self.assertNotIn("moved on", done.stdout)

    def test_the_best_is_found_where_the_page_would_not_show_it(self):
        old, new = self.folders(appended=500)  # the best event is at 3 of 2178: far outside the last 400
        self.assertEqual(self.run_check(old, new).returncode, 0)

    def test_a_best_attempt_that_is_in_no_event_fails(self):
        old, new = self.folders()
        for folder in (old, new):
            (folder / "best.json").write_text(json.dumps(dict(self.best, id=99999)))
        self.assertEqual(self.failed(old, new), [
            "FAILED the best attempt of best.json is not an event of the whole story.jsonl of the new folder"])

    def test_a_best_that_moved_on_in_the_new_folder_after_the_start_is_judged_too(self):
        old, new = self.folders(appended=5)
        moved = {"id": 7, "time": None, "reached": [], "better": True}  # event 7 is a better one of the story
        (new / "best.json").write_text(json.dumps(moved))
        done = self.run_check(old, new)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertTrue(done.stdout.rstrip().endswith("the best attempt is in the story, the best moved on after the start"))
        (new / "best.json").write_text(json.dumps(dict(moved, id=99999)))
        self.assertEqual(self.failed(old, new), [
            "FAILED the best attempt of the new folder's best.json is not an event of its whole story.jsonl"])

    def test_the_best_at_the_start_must_stay_in_the_story_even_when_the_best_moved_on(self):
        old, new = self.folders()
        lines = (new / "story.jsonl").read_text().splitlines(True)
        kept = [line for line in lines if not line.startswith('{"id": 3,')]
        self.assertEqual(len(lines) - len(kept), 1)
        (new / "story.jsonl").write_text("".join(kept))
        (old / "story.jsonl").write_text("".join(kept))
        (new / "best.json").write_text(json.dumps({"id": 7, "time": None, "reached": [], "better": True}))
        self.assertEqual(self.failed(old, new), [
            "FAILED the best attempt of best.json is not an event of the whole story.jsonl of the new folder"])

    def test_a_new_folder_with_no_best_fails(self):
        old, new = self.folders()
        (new / "best.json").unlink()
        self.assertEqual(self.failed(old, new), ["FAILED best.json is not in the new folder"])

    def test_a_changed_old_file_fails_and_is_named(self):
        old, new = self.folders()
        (new / "films" / "1" / "film.mp4").write_bytes(CONTENT_MARKER.encode() * 999 + b"fil!")
        self.assertEqual(self.failed(old, new), ["FAILED changed: films/1/film.mp4"])

    def test_a_grown_file_that_is_not_jsonl_is_changed(self):
        old, new = self.folders()
        with open(new / "films" / "1" / "film.mp4", "ab") as file:
            file.write(b"more")
        self.assertEqual(self.failed(old, new), ["FAILED changed: films/1/film.mp4"])
        old, new = self.folders(appended=3)
        self.assertEqual(self.run_check(old, new).returncode, 0, "a .jsonl may grow")
        text = (new / "story.jsonl").read_bytes()
        (new / "story.jsonl").write_bytes(b"[" + text[1:])
        self.assertIn("FAILED not a continuation of the old one: story.jsonl", self.failed(old, new))

    def test_a_missing_old_file_fails(self):
        old, new = self.folders()
        (new / "films" / "1" / "complete").unlink()
        self.assertEqual(self.failed(old, new), ["FAILED missing in the new folder: films/1/complete"])

    def test_a_jsonl_that_is_not_a_continuation_fails_and_prints_no_event(self):
        old, new = self.folders(appended=5)
        text = (new / "story.jsonl").read_text()
        (new / "story.jsonl").write_text(text.replace('"id": 5,', '"id": 55,', 1))
        self.assertIn("FAILED not a continuation of the old one: story.jsonl", self.failed(old, new))

    def test_a_shorter_jsonl_fails(self):
        old, new = self.folders()
        lines = (new / "story.jsonl").read_text().splitlines(True)
        (new / "story.jsonl").write_text("".join(lines[:-1]))
        self.assertEqual(self.run_check(old, new).returncode, 1)

    def test_an_event_that_matches_but_is_not_a_better_attempt_does_not_count(self):
        for number, better in enumerate((False, None)):
            old, new = self.folders(appended=number)
            lines = []
            for line in (new / "story.jsonl").read_text().splitlines(True):
                event = json.loads(line)
                if event["id"] == 3:
                    event.pop("better") if better is None else event.update(better=False)
                lines.append(json.dumps(event) + "\n")
            (new / "story.jsonl").write_text("".join(lines))
            (old / "story.jsonl").write_text("".join(lines))
            self.assertEqual(self.failed(old, new), [
                "FAILED the best attempt of best.json is not an event of the whole story.jsonl of the new folder"], better)

    def test_an_unreadable_file_or_folder_is_a_plain_failure_and_prints_no_path(self):
        cases = [  # (what is made unreadable, the FAILED lines expected)
            (lambda old, new: old / "films" / "1" / "complete", ["FAILED unreadable: films/1/complete"]),
            (lambda old, new: new / "films" / "1" / "complete", ["FAILED unreadable: films/1/complete"]),
            (lambda old, new: old / "best.json", ["FAILED unreadable: best.json"]),
            (lambda old, new: new / "story.jsonl", ["FAILED unreadable: story.jsonl"]),
            (lambda old, new: old / "films", ["FAILED unreadable: films"]),
            (lambda old, new: old / "films" / "1", ["FAILED unreadable: films/1"]),
            (lambda old, new: new / "films", ["FAILED unreadable: films/1/complete", "FAILED unreadable: films/1/film.mp4"]),
        ]
        failures = 0
        for number, (which, expected) in enumerate(cases):
            old, new = self.folders(appended=number)
            self.unreadable(which(old, new))
            lines = self.failed(old, new)
            self.assertEqual(lines, expected, number)
            failures += len(lines)
        self.assertEqual(failures, 8, "one FAILED line for each entry fed")

    def test_a_file_named_like_a_rewritten_one_is_compared_when_it_is_not_at_the_top(self):
        old, new = self.folders()
        names = ("in", "watched", "beat.json", "level.json", "live.jpg", "live.new")
        for name in names:
            for folder, text in ((old, "old"), (new, "new")):
                (folder / "films" / "1" / name).write_text(text)
        self.assertEqual(self.failed(old, new), [f"FAILED changed: films/1/{n}" for n in sorted(names)])
        old, new = self.folders(appended=1)
        (old / "in").rmdir()
        (new / "in" / "keys").unlink()
        (new / "in").rmdir()
        (old / "in").write_text("old")
        (new / "in").write_text("new")
        self.assertEqual(self.failed(old, new), ["FAILED changed: in"])

    def test_what_a_running_show_rewrites_at_the_top_is_not_compared(self):
        old, new = self.folders()
        for name in ("beat.json", "watched", "live.jpg", "live.new", "level.json"):
            (old / name).write_text("old")
            (new / name).write_text("new")
        (old / "in" / "keys").write_text("old")
        (old / "films" / "x.log").write_text("old")
        self.assertEqual(self.run_check(old, new).returncode, 0)

    def test_an_entry_of_the_old_folder_that_is_not_a_regular_file_fails_and_is_never_opened(self):
        old, new = self.folders()
        outside = self.root / "outside"
        outside.write_text(CONTENT_MARKER)
        os.mkfifo(old / "pipe")
        os.mkfifo(new / "pipe")
        listening = socket.socket(socket.AF_UNIX)
        self.addCleanup(listening.close)
        listening.bind(str(old / "films" / "sock"))
        (old / "films" / "1" / "inside").symlink_to(old / "films" / "1" / "complete")
        (old / "films" / "1" / "outside").symlink_to(outside)
        (old / "films" / "1" / "nowhere").symlink_to(old / "nowhere-at-all")
        (old / "films" / "linked").symlink_to(old / "films" / "1", target_is_directory=True)
        for name in ("inside", "outside", "nowhere"):
            (new / "films" / "1" / name).write_text("")
        names = ("pipe", "films/sock", "films/1/inside", "films/1/outside", "films/1/nowhere", "films/linked")
        lines = self.failed(old, new)
        self.assertEqual(sorted(lines), sorted(f"FAILED not a regular file: {n}" for n in names))
        self.assertEqual(len(lines), len(names), "one FAILED line for each entry fed")

    def test_the_skipped_places_are_not_read_whatever_they_hold(self):
        old, new = self.folders()
        (old / "level.json").unlink()
        os.mkfifo(old / "level.json")
        (old / "watched").symlink_to(self.root / "nowhere-at-all")
        os.mkfifo(old / "in" / "pipe")
        (old / "films" / "x.pid").symlink_to(self.root / "nowhere-at-all")
        done = self.run_check(old, new)
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_a_twin_in_the_new_folder_that_is_not_a_regular_file_is_missing(self):
        old, new = self.folders()
        twin = new / "films" / "1" / "complete"
        for shape in ("missing", "link to nowhere", "folder", "pipe"):
            make_shape(twin, shape)
            self.assertEqual(self.failed(old, new), ["FAILED missing in the new folder: films/1/complete"], shape)
        make_shape(twin, "missing")
        twin.symlink_to(old / "films" / "1" / "complete")
        self.assertEqual(self.failed(old, new), ["FAILED missing in the new folder: films/1/complete"], "a link")
        make_shape(twin, "missing")
        twin.write_text("")
        (new / "films" / "1").rename(new / "films" / "real")
        (new / "films" / "1").symlink_to(new / "films" / "real", target_is_directory=True)
        self.assertEqual(self.failed(old, new), ["FAILED missing in the new folder: films/1/complete",
                                                 "FAILED missing in the new folder: films/1/film.mp4"])

    def test_an_old_best_of_undecodable_bytes_is_not_a_json_object(self):
        old, new = self.folders()
        for folder in (old, new):
            (folder / "best.json").write_bytes(b'{"id": 3, "x": "\xff"}')
        self.assertEqual(self.failed(old, new), ["FAILED best.json is not a JSON object"])

    def test_an_undecodable_line_of_the_story_is_no_event_and_no_failure(self):
        old, new = self.folders()
        for folder in (old, new):
            with open(folder / "story.jsonl", "ab") as file:
                file.write(b'{"id": "\xff", "better": true}\n')
        with open(new / "story.jsonl", "ab") as file:
            file.write(b"\xff\xfe not json\n")
        done = self.run_check(old, new)
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_a_new_best_in_a_wrong_shape(self):
        old, new = self.folders()
        for shape in SHAPES:
            make_shape(new / "best.json", shape, b"[1, 2]")
            expected = (["FAILED best.json of the new folder is not a JSON object"]
                        if shape in ("undecodable bytes", "another shape") else ["FAILED best.json is not in the new folder"])
            self.assertEqual(self.failed(old, new), expected, shape)

    def test_a_name_that_is_not_utf8_is_printed_escaped(self):
        old, new = self.folders()
        for folder in (old, new):
            Path(os.fsdecode(bytes(folder) + b"/\xffodd.bin")).write_bytes(b"same")
        done = self.run_check(old, new)
        self.assertEqual(done.returncode, 0, done.stdout)
        Path(os.fsdecode(bytes(new) + b"/\xffodd.bin")).write_bytes(b"other")
        (old / "films" / "a\nFAILED nothing").write_text("x")
        (new / "films" / "a\nFAILED nothing").write_text("y")
        self.assertEqual(self.failed(old, new), ["FAILED changed: films/a\\x0aFAILED nothing", "FAILED changed: \\xffodd.bin"])

    def test_a_usage_error_exits_2(self):
        self.assertEqual(self.run_script("results-check").returncode, 2)
        done = self.run_script("results-check", str(self.root / "missing"), str(self.root))
        self.assertEqual((done.returncode, done.stdout, done.stderr),
                         (2, "", "usage: results-check <old results folder> <new results folder>\n"))


if __name__ == "__main__":
    unittest.main()
