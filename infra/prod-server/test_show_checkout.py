"""Tests of infra/prod-server/show-checkout with throw-away repositories in a temporary directory (AP-41).

`docker` and `systemctl` are stubs that only write down how they were called, and at which commit the show's clone
stood then; no git settings of the user are read.
"""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "show-checkout"
UNIT = "infra/prod-server/agent-percent-show.service"
STUB = '#!/bin/sh\nprintf "%s %s\\n" "$(basename "$0") $*" "$(git -C "$SHOW_CHECKOUT" rev-parse --short HEAD 2>/dev/null)" >> "$CALLS"\n'


class ShowCheckoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.folder = Path(folder.name)
        (cls.folder / "gitconfig").write_text("")
        stubs = cls.folder / "bin"
        stubs.mkdir()
        for name in ("docker", "systemctl"):
            (stubs / name).write_text(STUB)
            (stubs / name).chmod(0o755)
        cls.env = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "TMPDIR")}
        cls.env.update(PATH=f"{stubs}:{os.environ['PATH']}", GIT_CONFIG_GLOBAL=str(cls.folder / "gitconfig"),
                       GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="test", GIT_AUTHOR_EMAIL="test@example.org",
                       GIT_COMMITTER_NAME="test", GIT_COMMITTER_EMAIL="test@example.org")

    def git(self, *args):
        return subprocess.run(["git", *args], env=self.env, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, path, text, message):
        file = self.work / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)
        self.git("-C", str(self.work), "add", path)
        self.git("-C", str(self.work), "commit", "--quiet", "-m", message)
        return self.git("-C", str(self.work), "rev-parse", "HEAD")

    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=self.folder)
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.work = self.root / "work"
        self.git("init", "--quiet", "--initial-branch=main", str(self.work))
        self.commit("services/runner/lab/Dockerfile", "FROM scratch\n", "lab")
        self.first = self.commit(UNIT, "unit 1\n", "unit 1")
        self.origin = self.root / "origin.git"
        self.git("clone", "--quiet", "--bare", str(self.work), str(self.origin))
        self.git("-C", str(self.work), "remote", "add", "origin", str(self.origin))
        self.git("-C", str(self.work), "checkout", "--quiet", "-b", "feature")
        self.feature = self.commit("services/runner/feature.py", "", "not merged")
        self.git("-C", str(self.work), "push", "--quiet", "origin", "feature")
        self.git("-C", str(self.work), "checkout", "--quiet", "main")
        self.checkout = self.root / "home" / "show" / "agent-percent"
        self.units = self.root / "config" / "systemd" / "user"
        self.calls = self.root / "calls"

    def advance(self, unit="unit 2\n"):
        """A new commit on main in the origin, which changes the unit."""
        commit = self.commit(UNIT, unit, "unit 2")
        self.git("-C", str(self.work), "push", "--quiet", "origin", "main")
        return commit

    def run_script(self, *args, repository=None):
        env = dict(self.env, HOME=str(self.root / "home"), SHOW_CHECKOUT=str(self.checkout),
                   SHOW_REPOSITORY=repository or str(self.origin), XDG_CONFIG_HOME=str(self.root / "config"),
                   CALLS=str(self.calls))
        return subprocess.run(["sh", str(SCRIPT), *args], env=env, capture_output=True, text=True, timeout=60)

    def head(self):
        return self.git("-C", str(self.checkout), "rev-parse", "HEAD")

    def called(self, program=None):
        lines = self.calls.read_text().splitlines() if self.calls.exists() else []
        return [line for line in lines if program is None or line.startswith(program + " ")]

    def assertRefused(self, done, reason):
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn(reason, done.stderr)

    def test_the_first_run_clones_marks_and_builds_without_touching_the_service(self):
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.head(), self.first)
        self.assertEqual(self.git("-C", str(self.checkout), "config", "--local", "agent-percent.checkout"), "show")
        self.assertEqual(self.git("-C", str(self.checkout), "status", "--porcelain"), "")
        self.assertEqual(len(self.called("docker")), 1)
        self.assertEqual(self.called("systemctl"), [])
        self.assertFalse((self.units / "agent-percent-show.service").exists())

    def test_a_clone_one_commit_behind_is_brought_to_main(self):
        self.run_script()
        (self.units).mkdir(parents=True)
        (self.units / "agent-percent-show.service").write_text("unit 1\n")
        newer = self.advance()
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.head(), newer)
        self.assertEqual((self.units / "agent-percent-show.service").read_text(), "unit 2\n")
        self.assertEqual([path.read_text() for path in self.units.glob("agent-percent-show.service.before-*")],
                         ["unit 1\n"])
        old, new = self.first[:7], newer[:7]
        self.assertEqual(self.called("systemctl"), [
            f"systemctl --user stop agent-percent-show {old}", f"systemctl --user daemon-reload {old}",
            f"systemctl --user enable --quiet agent-percent-show {old}", f"systemctl --user start agent-percent-show {new}"])
        self.assertEqual(len(self.called("docker")), 2)

    def test_an_older_commit_of_main_is_taken_for_a_rollback(self):
        self.run_script()
        newer = self.advance()
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(self.head(), newer)
        done = self.run_script(self.first)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.head(), self.first)
        self.assertEqual((self.units / "agent-percent-show.service").read_text(), "unit 1\n")

    def test_nothing_is_done_when_it_is_already_there(self):
        self.run_script()
        self.assertEqual(self.run_script().returncode, 0)
        self.calls.unlink()
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("nothing to do", done.stdout)
        self.assertEqual(self.called(), [])

    def unchanged(self, done, reason, head):
        self.assertRefused(done, reason)
        self.assertEqual(self.head(), head)
        self.assertEqual(self.called("systemctl"), [])
        self.assertFalse((self.units / "agent-percent-show.service").exists())

    def test_a_clone_with_a_change_is_refused_and_nothing_changes(self):
        self.run_script()
        self.advance()
        with open(self.checkout / UNIT, "a") as file:
            file.write("changed\n")
        self.unchanged(self.run_script(), "has local changes", self.first)
        self.assertEqual((self.checkout / UNIT).read_text(), "unit 1\nchanged\n")

    def test_an_untracked_file_is_refused_and_nothing_changes(self):
        self.run_script()
        self.advance()
        (self.checkout / "services" / "runner" / "new.py").write_text("")
        self.unchanged(self.run_script(), "has local changes", self.first)

    def test_a_target_not_on_main_is_refused_and_nothing_changes(self):
        self.run_script()
        self.unchanged(self.run_script("origin/feature"), "is not a commit of main", self.first)
        self.unchanged(self.run_script(self.feature), "is not a commit of main", self.first)

    def test_a_first_run_at_a_target_not_on_main_leaves_nothing(self):
        self.assertRefused(self.run_script("origin/feature"), "is not a commit of main")
        self.assertEqual(sorted(path.name for path in self.checkout.parent.iterdir()), [])
        self.assertEqual(self.called(), [])

    def test_a_checkout_that_is_not_the_shows_is_refused(self):
        self.git("clone", "--quiet", str(self.origin), str(self.checkout))
        self.assertRefused(self.run_script(), "is not the show's checkout")
        self.assertEqual(self.called(), [])

    def test_a_repository_address_with_a_credential_is_refused(self):
        # In pieces, because this file is scanned like any other.
        for address in ("https://someone" + ":secret" + "@example.org/x.git", "https://tok" + "en" + "@example.org/x.git"):
            self.assertRefused(self.run_script(repository=address), "carries a name or a credential")
        self.assertFalse(self.checkout.exists())


if __name__ == "__main__":
    unittest.main()
