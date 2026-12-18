"""Tests of cv_live.py (AP-54), each check of the live CV screen seen to fail once, on made-up data only.

The CV and the address are AP-33's made-up ones (GOOD_CV and FAKE_EMAIL of services/runner/test_show.py). Every folder,
settings file, unit folder, lock and git repository is temporary; the page is a server of this process on a free port,
as AP-33's class CvPath starts one. No test reads ~/show.env, the real unit folder, the live port or a real CV folder.
After each test, no output may hold a made-up value: the address, the folder's path or name, or a long CV string.

    python3 infra/prod-server/test_cv_live.py
"""
import contextlib
import fcntl
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE), str(ROOT / "services" / "runner")]
import cv_live  # noqa: E402
import test_show  # noqa: E402

GOOD_CV, FAKE_EMAIL, serve = test_show.GOOD_CV, test_show.FAKE_EMAIL, test_show.serve
OTHER_EMAIL = FAKE_EMAIL.replace("ada", "bob")
LONG_STRING = GOOD_CV["approach"]["paragraphs"][0]  # 57 characters, made up
assert len(LONG_STRING) >= cv_live.LONG


class Base(unittest.TestCase):
    def setUp(self):
        made = tempfile.TemporaryDirectory()
        self.addCleanup(made.cleanup)
        self.tmp = Path(made.name)
        self.folder = self.make_folder("pg-made7up9x")
        self.where = self.tmp / "cv-where"
        self.where.write_text(f"{self.folder}\n")
        self.said = []
        clean = {k: v for k, v in os.environ.items() if k not in (cv_live.SETTING, "AGENT_PERCENT_PORT")}
        environment = mock.patch.dict(os.environ, clean, clear=True)
        environment.start()
        self.addCleanup(environment.stop)

    def tearDown(self):
        text = "\n".join(self.said).casefold()
        for value in (FAKE_EMAIL, OTHER_EMAIL, str(self.folder), self.folder.name, LONG_STRING, GOOD_CV["headline"]):
            self.assertNotIn(value.casefold(), text)

    def make_folder(self, name, cv=GOOD_CV, email=FAKE_EMAIL):
        folder = self.tmp / name
        folder.mkdir(mode=0o700)
        if cv is not None:
            (folder / "cv.json").write_text(json.dumps(cv))
        if email is not None:
            (folder / "email.txt").write_text(email + "\n")
        return folder

    def run_tool(self, *argv):
        """(exit code, output) of cv_live.main in this process."""
        out, log = io.StringIO(), io.StringIO()  # the page server's log lines go to stderr, kept apart
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(log):
            code = cv_live.main([str(item) for item in argv])
        self.said += [out.getvalue(), log.getvalue()]
        return code, out.getvalue()

    def child(self, environment):
        """A process that sleeps, with an environment of its own; its pid."""
        process = subprocess.Popen(["sleep", "60"], env=environment)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        return process.pid


class Page(Base):
    """A page server of this process on a free port; the setting names a folder only while a test says so."""

    def setUp(self):
        super().setUp()
        results = Path(tempfile.mkdtemp(dir=self.tmp))
        presence = serve.Presence(results, every=0.05, story_for=0.3)
        threading.Thread(target=presence.run, daemon=True).start()
        page = type("Page", (serve.Page,), {"results": results, "timeout": 0.5, "presence": presence})
        self.server = serve.server(page, 0)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.port = self.server.server_address[1]

    def serving(self, folder):
        return mock.patch.dict(os.environ, {cv_live.SETTING: str(folder)})


class RowC_CvCheck(Base):
    def cv_check(self, folder):
        done = subprocess.run([sys.executable, str(ROOT / "services" / "web" / "live" / "cv.py"), "check", str(folder)],
                              capture_output=True, text=True)
        self.said.append(done.stdout + done.stderr)
        return done.returncode, done.stdout

    def test_good_folder(self):
        self.assertEqual(self.cv_check(self.folder), (0, "cv.json: good (3 sections, 2 entries)\nemail.txt: good\n"))

    def test_seen_to_fail_unknown_key_and_missing_email(self):
        bad = self.make_folder("bad", cv=dict(GOOD_CV, phone="x"))
        code, said = self.cv_check(bad)
        self.assertEqual((code, said.splitlines()[0]), (1, "cv.json: unknown field in the top level"))
        (self.folder / "email.txt").unlink()
        self.assertEqual(self.cv_check(self.folder), (1, "cv.json: good (3 sections, 2 entries)\nemail.txt: missing\n"))


class RowP_PageCounts(Page):
    def test_ready_with_counts(self):
        with self.serving(self.folder):
            self.assertEqual(self.run_tool("page", "--port", self.port), (0, "ready True 3 2\n"))

    def test_seen_to_fail_without_the_setting_and_with_a_bad_field(self):
        self.assertEqual(self.run_tool("page", "--port", self.port), (1, "none False 0 0\n"))
        bad = self.make_folder("bad", cv=test_show.with_change(lambda cv: cv.update(name="")))
        with self.serving(bad):
            self.assertEqual(self.run_tool("page", "--port", self.port), (1, "none False 0 0\n"))

    def test_an_answer_that_is_not_json_is_not_echoed(self):
        with mock.patch.object(cv_live, "fetch", return_value=(502, LONG_STRING.encode())):
            self.assertEqual(self.run_tool("page", "--port", self.port), (1, "unreadable 502\n"))


class RowE_I_PageFolder(Page):
    """check: cv.py check on the folder of a process's environment (row E) and the picture against it (row I)."""

    def test_the_folder_of_the_process_and_the_same_picture(self):
        pid = self.child({cv_live.SETTING: str(self.folder)})
        with self.serving(self.folder):
            code, said = self.run_tool("check", "--pid", pid, "--port", self.port)
        self.assertEqual((code, said), (0, "cv.json: good (3 sections, 2 entries)\nemail.txt: good\npicture: same (200)\n"))
        self.assertNotIn(cv_live.SETTING, os.environ)  # put back as it was

    def test_seen_to_fail_a_process_without_the_setting(self):
        pid = self.child({"PATH": os.environ.get("PATH", "")})
        self.assertEqual(self.run_tool("check", "--pid", pid, "--port", self.port), (1, "no setting\n"))

    def test_seen_to_fail_the_page_draws_another_address(self):
        other = self.make_folder("other", email=OTHER_EMAIL)
        pid = self.child({cv_live.SETTING: str(self.folder)})
        with self.serving(other):
            code, said = self.run_tool("check", "--pid", pid, "--port", self.port)
        self.assertEqual((code, said.splitlines()[-1]), (1, "picture: differs (200)"))


class RowS_DropIn(Base):
    def setUp(self):
        super().setUp()
        self.units = self.tmp / "units"
        os.environ["AGENT_PERCENT_UNITS"] = str(self.units)
        self.conf = self.units / cv_live.DROPIN / cv_live.CONF

    def lines(self):
        return [line for line in self.conf.read_text().splitlines() if line.startswith(f"Environment={cv_live.SETTING}=")]

    def test_written_then_unchanged_with_modes(self):
        self.assertEqual(self.run_tool("dropin", self.where), (0, "written\n"))
        self.assertEqual(self.conf.read_text(), f"[Service]\nEnvironment={cv_live.SETTING}={self.folder}\n")
        self.assertEqual((self.conf.parent.stat().st_mode & 0o777, self.conf.stat().st_mode & 0o777), (0o700, 0o600))
        self.assertEqual(self.run_tool("dropin", self.where), (0, "unchanged\n"))
        self.assertEqual(sorted(p.name for p in self.conf.parent.iterdir()), [cv_live.CONF])  # no temporary file left

    def test_an_old_line_is_replaced_not_added_to(self):
        self.conf.parent.mkdir(parents=True)
        self.conf.write_text(f"[Service]\nEnvironment={cv_live.SETTING}=/old/one\n")
        self.assertEqual(self.run_tool("dropin", self.where), (0, "written\n"))
        self.assertEqual(len(self.lines()), 1)

    def test_seen_to_fail_a_writer_that_appends(self):
        self.conf.parent.mkdir(parents=True)
        self.conf.write_text(f"[Service]\nEnvironment={cv_live.SETTING}=/old/one\n")

        def append(temporary, target):  # the broken writer: adds its file to the old one
            with open(target, "a") as out:
                out.write(Path(temporary).read_text())
            os.unlink(temporary)
        with mock.patch.object(cv_live.os, "replace", append):
            self.run_tool("dropin", self.where)
        self.assertEqual(len(self.lines()), 2)  # what the one-line check catches

    def test_refused_paths_print_no_value(self):
        for text in ("relative/path", f"{self.folder} two", f"{self.folder}%h", str(self.tmp / "missing"), ""):
            with self.subTest(text=text):
                self.where.write_text(text + "\n")
                self.assertEqual(self.run_tool("dropin", self.where)[0], 1)
        self.assertFalse(self.conf.exists())

    def test_undrop(self):
        self.run_tool("dropin", self.where)
        self.assertEqual(self.run_tool("undrop"), (0, "removed\n"))
        self.assertEqual(self.run_tool("undrop"), (0, "absent\n"))


class RowX_Elsewhere(Base):
    def setUp(self):
        super().setUp()
        self.settings = self.tmp / "show.env"
        self.settings.write_text("A=1\nB=2\n")
        os.environ["SHOW_ENV"] = str(self.settings)

    def test_nowhere(self):
        pid = self.child({"PATH": os.environ.get("PATH", "")})
        self.assertEqual(self.run_tool("elsewhere", "--show-pid", pid), (0, "show.env: 0; this shell: 0; show process: 0\n"))

    def test_seen_to_fail_a_planted_line_a_planted_shell_and_a_planted_show(self):
        self.settings.write_text(f"A=1\n{cv_live.SETTING}={self.folder}\nB=2\n")
        clean = self.child({"PATH": os.environ.get("PATH", "")})
        self.assertEqual(self.run_tool("elsewhere", "--show-pid", clean), (1, "show.env: 1; this shell: 0; show process: 0\n"))
        self.settings.write_text("A=1\n")
        planted = self.child({cv_live.SETTING: str(self.folder)})
        self.assertEqual(self.run_tool("elsewhere", "--show-pid", planted), (1, "show.env: 0; this shell: 0; show process: 1\n"))
        with mock.patch.dict(os.environ, {cv_live.SETTING: str(self.folder)}):
            self.assertEqual(self.run_tool("elsewhere", "--show-pid", clean)[1], "show.env: 0; this shell: 1; show process: 0\n")


class RowK_Restart(Base):
    def setUp(self):
        super().setUp()
        self.calls = self.tmp / "calls"
        stub = self.tmp / "systemctl"
        stub.write_text(f"#!/bin/sh\necho \"$*\" >> {self.calls}\n")
        stub.chmod(0o700)
        os.environ["AGENT_PERCENT_SYSTEMCTL"] = str(stub)
        self.lock, self.marker = self.tmp / "lock", self.tmp / "updating"

    def restart(self):
        return self.run_tool("restart", "--lock", self.lock, "--marker", self.marker)

    def called(self):
        return self.calls.read_text().splitlines() if self.calls.exists() else []

    def test_restarted_under_a_free_lock(self):
        self.lock.write_text("")
        self.assertEqual(self.restart(), (0, "restarted\n"))
        self.assertEqual(self.called(), ["--user daemon-reload", f"--user restart {cv_live.PAGE_UNIT}"])

    def test_seen_to_fail_a_held_lock_a_missing_lock_and_a_running_update(self):
        self.assertEqual(self.restart(), (1, "lock missing\n"))
        self.assertFalse(self.lock.exists())  # never created
        self.lock.write_text("")
        holder = os.open(self.lock, os.O_RDWR)
        fcntl.flock(holder, fcntl.LOCK_EX)
        try:
            self.assertEqual(self.restart()[0], 1)
        finally:
            os.close(holder)
        self.marker.write_text("")
        self.assertEqual(self.restart(), (1, "updating: wait and try again\n"))
        self.assertEqual(self.called(), [])
        self.assertTrue(self.marker.exists() and self.lock.exists())  # neither removed

    def test_refused_without_a_stub_systemctl(self):
        del os.environ["AGENT_PERCENT_SYSTEMCTL"]
        self.lock.write_text("")
        with mock.patch.object(cv_live, "systemctl", side_effect=AssertionError("reached systemctl")) as reached:
            code, said = self.restart()
        self.assertEqual((code, said), (2, "refused: a made-up lock needs a stub systemctl\n"))
        reached.assert_not_called()


class RowL_Scan(Base):
    """The leak scan in a made-up repository with a base commit and a branch on it."""

    def setUp(self):
        super().setUp()
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        (self.repo / "README.md").write_text("A made-up project.\n")
        self.commit("base")
        self.git("tag", "base")
        (self.repo / "notes.md").write_text("The CV screen shows counts only.\n")
        self.commit("docs: notes")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.repo), "-c", "user.name=Test", "-c", "user.email=test@example.org",
                        "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def scan(self, *more):
        return self.run_tool("scan", "--where", self.where, "--repo", self.repo, "--base", "base", *more)

    def test_a_missing_excluded_file_is_a_word_not_a_traceback(self):
        missing = self.tmp / "no-such-excluded"
        code, said = self.scan("--excluded", missing)
        self.assertEqual((code, said), (2, "failed: FileNotFoundError\n"))
        self.assertNotIn(str(missing), said)

    def test_a_folder_that_is_not_a_repository_is_a_word_not_a_traceback(self):
        elsewhere = self.tmp / "not-a-repo"
        elsewhere.mkdir()
        code, said = self.run_tool("scan", "--where", self.where, "--repo", elsewhere, "--base", "base")
        self.assertEqual(code, 2)
        self.assertEqual(said.splitlines()[-1], "failed: CalledProcessError")
        self.assertNotIn(str(elsewhere), said)

    def test_clean(self):
        code, said = self.scan()
        self.assertEqual((code, said.splitlines()[-1]), (0, "hits: 0"))
        self.assertIn("images added or changed on the branch: 0", said)

    def test_seen_to_fail_a_long_cv_string_in_a_file(self):
        (self.repo / "notes.md").write_text(f"Quote: {LONG_STRING}\n")
        code, said = self.scan()
        self.assertEqual(code, 1)
        self.assertIn("hit: notes.md: a CV string", said)

    def test_seen_to_fail_the_folder_name_in_a_commit_message(self):
        self.git("commit", "-q", "--allow-empty", "-m", f"chore: fill {self.folder.name}")
        code, said = self.scan()
        self.assertEqual(code, 1)
        self.assertIn(": folder name", said)

    def test_seen_to_fail_the_name_in_any_case_and_untracked(self):
        (self.repo / "loose.txt").write_text(GOOD_CV["name"].upper() + "\n")
        code, said = self.scan()
        self.assertIn("hit: loose.txt: the name", said)

    def test_seen_to_fail_the_address_in_a_command_text(self):
        transcript = self.tmp / "session.jsonl"
        calls = [{"message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": command}}]}}
                 for command in ("ls", "grep -c " + FAKE_EMAIL + " x")]
        transcript.write_text("\n".join(json.dumps(call) for call in calls) + "\n")
        code, said = self.scan("--commands", transcript)
        self.assertEqual(code, 1)
        self.assertIn("command texts: 2; with a needle: 1", said)

    def test_seen_to_fail_an_image_on_the_branch(self):
        (self.repo / "shot.png").write_bytes(b"\x89PNG made up")
        self.commit("docs: a picture")
        code, said = self.scan()
        self.assertEqual(code, 1)
        self.assertIn("images added or changed on the branch: 1", said)

    def test_seen_to_fail_a_pull_request_body_with_a_long_cv_string(self):
        body = self.tmp / "pr-body.md"
        body.write_text(f"Summary\n\n{LONG_STRING}\n")
        code, said = self.scan("--text", body)
        self.assertEqual(code, 1)
        self.assertIn("hit: text 1: a CV string", said)

    def test_seen_to_fail_email_and_phone_shapes(self):
        self.git("commit", "-q", "--allow-empty", "-m", "docs: write to " + FAKE_EMAIL.replace("ada", "eve"))
        (self.repo / "notes.md").write_text("call " + test_show.FAKE_PHONE + "\n")
        self.commit("docs: a number")
        code, said = self.scan()
        self.assertEqual(code, 1)
        self.assertIn("phone or email shapes on the branch and in the texts: 2", said)

    def test_seen_to_fail_a_stage_record_with_a_hash_and_token_counts(self):
        record = self.repo / "runs" / "AP-0" / "05-review.md"
        record.parent.mkdir(parents=True)
        record.write_text("---\ncommit: " + RowH_ShapesInRecords.MADE_UP_HASH + "\n---\n"
                          "Tokens 204518 (37 %). CI run 50419283746: success.\n")
        self.commit("docs(AP-0): review on 3a9e0412785b6c1d90f4e2a7381c5d6b0e9f1a24")
        code, said = self.scan()
        self.assertEqual((code, said.splitlines()[-1]), (0, "hits: 0"))

    def test_seen_to_fail_an_excluded_name_in_the_cv(self):
        excluded = self.tmp / "excluded"
        excluded.write_text("Example Works\n")
        code, said = self.scan("--excluded", excluded)
        self.assertEqual(code, 1)
        self.assertIn("excluded names in the CV: 1", said)


class RowH_ShapesInRecords(unittest.TestCase):
    """The shape rule against the text the scan reads: run records, commit messages, pull request bodies (round 2)."""

    MADE_UP_HASH = "3a9e0412785b6c1d90f4e2a7381c5d6b0e9f1a24"  # made up, with a 7-digit run
    ORDINARY = [  # every member of the kind tried; each is no phone
        "commit: " + MADE_UP_HASH,
        "merged at `8304127e` after `3a9e041`",
        "sha256 " + MADE_UP_HASH + "4417826c9b0d5e3f1a27",
        "the build 204518 (37 %), the checks 118034 (21 %)",
        "tokens_out: total 1043877",
        "about 2043000 recorded tokens",
        "CI run 50419283746: success",
        "was green (run 50419283746, success)",
        "https://github.com/o/r/actions/runs/50419283746/job/14290387561",
        "started 2026-12-18T10:23:45Z, ended 2026-12-18 10:23:45",
        "Python 3.12.10, git v2.41.0, cv.py 1.4.2",
        "127.0.0.1:8018 and port 8018",
        "took 1:23:45.678, 12m 34s, 4521873 ms",
        "12582912 bytes, 4096 KiB, 1 048 576 bytes",
        "pid 3141592",
    ]
    PHONES = [  # every real form, written with # for digits so this file holds none (the scan reads it too)
        "+## ## #### ####",
        "+## (##) #### ####",
        "+## # ## ## ## ##",
        "phone: +#-###-###-####",
        "(###) ###-####",
        "### ### ## ##",
        "###-###-####",
        "###.###.####",
        "##########",
        "###/#######",
        "### ## ##",
        "call ### ### ## ## today",
    ]

    @staticmethod
    def dial(form):
        """The form with its # filled by made-up digits."""
        digits = iter(str(n % 10) for n in range(3, 23))
        return "".join(next(digits) if sign == "#" else sign for sign in form)

    def test_seen_to_fail_ordinary_record_text_is_no_shape(self):
        for line in self.ORDINARY:
            with self.subTest(line=line):
                self.assertEqual(cv_live.shapes(line), 0)

    def test_real_phone_forms_and_an_address_still_count(self):
        for form in self.PHONES + ["call " + test_show.FAKE_PHONE]:
            with self.subTest(form=form):
                self.assertEqual(cv_live.shapes(self.dial(form)), 1)
        self.assertEqual(cv_live.shapes("write to " + FAKE_EMAIL.replace("ada", "eve")), 1)
        self.assertEqual(cv_live.shapes(self.ORDINARY[0] + ", then call " + self.dial("### ### ## ##")), 1)

    def test_seen_to_fail_a_short_hash_of_digits_only_when_the_commit_is_known(self):
        short, other = "12345" + "67", "76543" + "21"  # made up, split so this file holds no seven-digit run
        known = short + "ab" * 16 + "c"
        self.assertEqual(cv_live.shapes(f"at `{short}`"), 1)  # unknown: it could be a phone
        self.assertEqual(cv_live.shapes(f"at `{short}`", [known]), 0)
        self.assertEqual(cv_live.shapes(f"at `{other}`", [known]), 1)

    def test_seen_to_fail_the_committed_records_of_ap_54(self):
        records = sorted((ROOT / "runs" / "AP-54").glob("*.md"))
        self.assertGreaterEqual(len(records), 10)
        found = {record.name: cv_live.shapes(record.read_text()) for record in records}
        self.assertEqual({name: count for name, count in found.items() if count}, {})


class RowT_TestsIgnoreTheSetting(Base):
    """AP-33's CV classes pass with the setting naming a second made-up folder; a copy without the line that clears it
    fails."""

    CLASSES = ["CvReader", "CvPath", "CvPage"]
    CLEARING = "        env = {k: v for k, v in os.environ.items() if k != cv_page.SETTING}\n"

    def run_classes(self, module_dir, module):
        other = self.tmp / "second"
        if not other.exists():
            self.make_folder("second", cv=test_show.with_change(lambda cv: cv.update(name="Bo Other")), email=OTHER_EMAIL)
        environment = dict(os.environ, **{cv_live.SETTING: str(other)})
        done = subprocess.run([sys.executable, "-m", "unittest", *[f"{module}.{name}" for name in self.CLASSES]],
                              cwd=module_dir, env=environment, capture_output=True, text=True, timeout=300)
        self.said.append(done.stderr[-200:] if done.returncode == 0 else "")
        return done.returncode

    def test_pass_with_the_setting_and_a_broken_copy_fails(self):
        runner = ROOT / "services" / "runner"
        self.assertEqual(self.run_classes(runner, "test_show"), 0)
        source = (runner / "test_show.py").read_text()
        self.assertGreaterEqual(source.count(self.CLEARING), 1)
        anchor = "HERE = Path(__file__).resolve().parent\n"
        self.assertEqual(source.count(anchor), 1)
        broken = source.replace(self.CLEARING, "        env = dict(os.environ)\n").replace(anchor, f"HERE = Path({str(runner)!r})\n")
        copy = self.tmp / "copy"
        copy.mkdir()
        (copy / "test_show_broken.py").write_text(broken)
        self.assertNotEqual(self.run_classes(copy, "test_show_broken"), 0)


if __name__ == "__main__":
    unittest.main()
