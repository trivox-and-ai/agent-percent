"""Tests of infra/prod-server/show-checkout with throw-away repositories in a temporary directory (AP-41).

`docker` and `systemctl` are stubs that only write down how they were called, and at which commit the show's clone
stood then; no git settings of the user are read.
"""
import os
import shutil
import socket
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = Path(os.environ.get("PROD_SERVER_DIR") or HERE)  # a broken copy of the scripts, to see a check fail
SCRIPT = SCRIPTS / "show-checkout"
UNIT = "infra/prod-server/agent-percent-show.service"
STUB = r"""#!/bin/sh
printf "%s %s\n" "$(basename "$0") $*" "$(git -C "$SHOW_CHECKOUT" rev-parse --short HEAD 2>/dev/null)" >> "$CALLS"
case "$(basename "$0") $*" in
"systemctl --user stop"*) [ ! -e "$CALLS.stop-fails" ] || exit 1 ;;
"systemctl --user start"*) [ ! -e "$CALLS.start-fails" ] || exit 1 ;;
"docker rm --force agent-percent-lab") rm -f "$CALLS.lab" ;;
"docker container inspect"*) [ -e "$CALLS.lab" ] || exit 1 ;;
esac
"""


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
                       GIT_CONFIG_NOSYSTEM="1", HOME=str(cls.folder), GIT_AUTHOR_NAME="test", GIT_AUTHOR_EMAIL="test@example.org",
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
        self.lab = self.commit("services/runner/lab/Dockerfile", "FROM scratch\n", "lab")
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
        with socket.socket() as free:  # never the public port: the live show may be on it
            free.bind(("127.0.0.1", 0))
            self.port = free.getsockname()[1]

    def advance(self, unit="unit 2\n"):
        """A new commit on main in the origin, which changes the unit."""
        commit = self.commit(UNIT, unit, "unit 2")
        self.git("-C", str(self.work), "push", "--quiet", "origin", "main")
        return commit

    def run_script(self, *args, repository=None, **settings):
        env = dict(self.env, HOME=str(self.root / "home"), SHOW_CHECKOUT=str(self.checkout),
                   SHOW_REPOSITORY=repository or str(self.origin), XDG_CONFIG_HOME=str(self.root / "config"),
                   CALLS=str(self.calls), SHOW_PAGE_PORT=str(self.port), **settings)
        done = subprocess.run(["sh", str(SCRIPT), *args], env=env, capture_output=True, text=True, timeout=60)
        # No output of the script names the home folder: a person sees `~`, and the screen may be on air (F6).
        self.assertNotIn(str(self.root / "home"), done.stdout + done.stderr)
        return done

    def first_run(self, *args):
        """The show's clone as a running show leaves it: made by the first run, with its results folder."""
        done = self.run_script(*args)
        self.assertEqual(done.returncode, 0, done.stderr)
        (self.checkout / "services" / "runner" / "results").mkdir(parents=True)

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
        self.first_run()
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
        self.first_run()
        newer = self.advance()
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(self.head(), newer)
        done = self.run_script(self.first)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.head(), self.first)
        self.assertEqual((self.units / "agent-percent-show.service").read_text(), "unit 1\n")

    def test_nothing_is_done_when_it_is_already_there(self):
        self.first_run()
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
        self.first_run()
        self.advance()
        with open(self.checkout / UNIT, "a") as file:
            file.write("changed\n")
        self.unchanged(self.run_script(), "has local changes", self.first)
        self.assertEqual((self.checkout / UNIT).read_text(), "unit 1\nchanged\n")

    def test_an_untracked_file_is_refused_and_nothing_changes(self):
        self.first_run()
        self.advance()
        (self.checkout / "services" / "runner" / "new.py").write_text("")
        self.unchanged(self.run_script(), "has local changes", self.first)

    def test_a_target_not_on_main_is_refused_and_nothing_changes(self):
        self.first_run()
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


    def test_a_failing_stop_is_reported_in_plain_words_and_nothing_else_changes(self):
        self.first_run()
        self.advance()
        Path(f"{self.calls}.stop-fails").write_text("")
        done = self.run_script()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("the service agent-percent-show did not stop", done.stderr)
        self.assertEqual(self.head(), self.first)
        self.assertFalse((self.units / "agent-percent-show.service").exists())
        self.assertEqual([call for call in self.called("systemctl") if " stop " not in call], [])

    def test_a_rollback_to_a_commit_without_the_unit_keeps_the_unit_of_the_checkout(self):
        self.first_run()
        self.advance()
        self.assertEqual(self.run_script().returncode, 0)  # installs unit 2
        done = self.run_script(self.lab)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.head(), self.lab)
        self.assertEqual((self.units / "agent-percent-show.service").read_text(), "unit 2\n")
        self.assertTrue(self.called("systemctl")[-1].startswith("systemctl --user start"))

    def test_a_commit_without_a_unit_is_refused_when_the_checkout_has_none_either(self):
        self.first_run(self.lab)
        self.assertRefused(self.run_script(self.lab), "has no infra/prod-server/agent-percent-show.service")
        self.assertEqual(self.called("systemctl"), [])

    def old_show(self, running=True):
        """A development checkout whose show ran: results, and a page and an agent still running if `running`."""
        old = self.root / "home" / "work" / "agent-percent"
        results = old / "services" / "runner" / "results"
        (results / "films" / "1").mkdir(parents=True)
        (results / "best.json").write_text('{"time": 51.2}')
        (results / "films" / "1" / "complete").write_text("")
        numbers = []
        if running:
            for part, program in (("page", "live/serve.py"), ("agent", "agent/agent.py")):
                started = subprocess.run(["sh", "-c", 'python3 -c "import time; time.sleep(120)" "$1" '
                                          '>/dev/null 2>&1 & echo $!', "sh", program],
                                         capture_output=True, text=True, check=True)
                number = int(started.stdout)
                self.addCleanup(lambda n=number: subprocess.run(["kill", str(n)], capture_output=True))
                (results / f"{part}.pid").write_text(f"{number}\n")
                numbers.append(number)
            Path(f"{self.calls}.lab").write_text("")
        return old, results, numbers

    def alive(self, number):
        try:
            return "time.sleep" in Path(f"/proc/{number}/cmdline").read_bytes().decode(errors="replace")
        except OSError:
            return False

    def test_the_move_ends_what_is_left_of_the_old_show_then_copies_its_results(self):
        self.run_script()
        old, results, numbers = self.old_show()
        done = self.run_script("--move-from", str(old))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual([self.alive(number) for number in numbers], [False, False])
        self.assertFalse(Path(f"{self.calls}.lab").exists(), "the old lab is still there")
        moved = self.checkout / "services" / "runner" / "results"
        self.assertEqual((moved / "best.json").read_text(), '{"time": 51.2}')
        self.assertTrue((moved / "films" / "1" / "complete").exists())
        self.assertTrue((results / "best.json").exists(), "the old results are kept")
        calls = self.called()
        stop = next(i for i, call in enumerate(calls) if call.startswith("systemctl --user stop"))
        remove = calls.index(f"docker rm --force agent-percent-lab {self.first[:7]}")
        self.assertLess(stop, remove)
        self.assertTrue(calls[-1].startswith("systemctl --user start agent-percent-show"))
        self.assertEqual((self.units / "agent-percent-show.service").read_text(), "unit 1\n")

    def test_the_move_works_when_the_old_show_is_already_down(self):
        self.run_script()
        old, _, _ = self.old_show(running=False)
        done = self.run_script("--move-from", str(old))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertTrue((self.checkout / "services" / "runner" / "results" / "best.json").exists())

    def test_the_move_copies_nothing_and_starts_nothing_while_the_old_page_still_answers(self):
        self.run_script()
        old, _, _ = self.old_show(running=False)
        with socket.socket() as page:
            page.bind(("127.0.0.1", self.port))
            page.listen()
            done = self.run_script("--move-from", str(old))
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn(f"something still answers on port {self.port}", done.stderr)
        self.assertFalse((self.checkout / "services" / "runner" / "results").exists())
        self.assertFalse(any(" start " in call for call in self.called("systemctl")))

    def test_the_move_is_refused_before_anything_when_its_results_are_missing_or_already_moved(self):
        self.run_script()
        self.assertRefused(self.run_script("--move-from", str(self.root / "nowhere")), "has no results to move")
        old, _, _ = self.old_show(running=False)
        (self.checkout / "services" / "runner" / "results").mkdir(parents=True)
        self.assertRefused(self.run_script("--move-from", str(old)), "already has results")
        self.assertEqual(self.called("systemctl"), [])

    def test_the_move_needs_the_shows_checkout_first(self):
        old, _, _ = self.old_show(running=False)
        self.assertRefused(self.run_script("--move-from", str(old)), "run it once without --move-from first")
        self.assertFalse(self.checkout.exists())

    def test_git_settings_in_the_environment_do_not_redirect_it(self):
        self.first_run()
        newer = self.advance()
        decoy = self.root / "decoy"
        self.git("clone", "--quiet", str(self.origin), str(decoy))
        self.git("-C", str(decoy), "config", "agent-percent.checkout", "show")
        settings = {"GIT_" + "DIR": str(decoy / ".git"), "GIT_" + "WORK_TREE": str(decoy)}
        done = self.run_script(**settings)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.head(), newer)

    def test_a_later_run_on_a_clone_with_no_results_is_refused_before_anything(self):
        self.run_script()  # the first run clones and builds; the clone has no results folder
        self.advance()
        self.calls.unlink()
        done = self.run_script()
        self.assertEqual(self.called(), [], "something was built, stopped or started")
        self.assertRefused(done, "has no results")
        self.assertIn("--move-from", done.stderr)
        self.assertEqual(self.head(), self.first)

    def test_a_clone_with_results_goes_on_without_the_flag(self):
        self.first_run()
        newer = self.advance()
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.head(), newer)

    def test_the_fresh_flag_starts_a_clone_with_no_results_from_nothing(self):
        self.run_script()
        newer = self.advance()
        done = self.run_script("--fresh")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.head(), newer)
        self.assertTrue(self.called("systemctl")[-1].startswith("systemctl --user start"))
        self.assertRefused(self.run_script("--fresh", "--move-from", str(self.root)), "contradict")

    def test_a_failed_start_names_the_commit_before(self):
        self.first_run()
        self.advance()
        Path(f"{self.calls}.start-fails").write_text("")
        done = self.run_script()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn(f"show-checkout {self.first[:7]}", done.stderr)

    def test_a_failed_start_after_the_move_does_not_name_the_commit_just_started(self):
        self.run_script()
        old, _, _ = self.old_show(running=False)
        Path(f"{self.calls}.start-fails").write_text("")
        done = self.run_script("--move-from", str(old))
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        started = self.first[:7]
        self.assertIn(f"The show did not start at {started}", done.stderr)
        hint = done.stderr.split(started, 1)[1]
        self.assertNotIn(started, hint, "the hint sends the show back to the commit it just started")
        self.assertIn("rollback commit", hint)
        self.assertIn("README", hint)


if __name__ == "__main__":
    unittest.main()
