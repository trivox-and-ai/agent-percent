"""Tests of .claude/hooks/show_checkout.py: no session changes a file in the show's own checkout (AP-41)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
HOOK = ROOT / ".claude" / "hooks" / "show_checkout.py"


class ShowCheckoutHookTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(os.path.realpath(folder.name))
        self.place = self.folder / "show" / "agent-percent"
        (self.place / "services").mkdir(parents=True)
        (self.folder / "work").mkdir()

    def hook(self, path, tool="Edit", cwd=None, key="file_path"):
        env = dict(os.environ, AGENT_PERCENT_SHOW_CHECKOUT=str(self.place))
        event = {"tool_name": tool, "tool_input": {key: str(path)}, "cwd": str(cwd or self.folder / "work")}
        return subprocess.run([sys.executable, str(HOOK)], input=json.dumps(event), env=env, capture_output=True,
                              text=True, timeout=30).returncode

    def test_a_file_in_the_shows_checkout_is_denied(self):
        for tool in ("Edit", "Write", "MultiEdit"):
            self.assertEqual(self.hook(self.place / "services" / "show", tool), 2, tool)
        self.assertEqual(self.hook(self.place / "note.ipynb", "NotebookEdit", key="notebook_path"), 2)

    def test_a_file_elsewhere_is_allowed(self):
        self.assertEqual(self.hook(self.folder / "work" / "show"), 0)
        self.assertEqual(self.hook(self.folder / "show" / "agent-percent-other" / "x"), 0)
        self.assertEqual(self.hook(self.place / ".." / "elsewhere" / "x"), 0)

    def test_a_path_through_dot_dot_is_denied(self):
        self.assertEqual(self.hook(f"{self.folder}/work/../show/agent-percent/services/show"), 2)

    def test_other_spellings_of_the_same_path_are_denied(self):
        for path in (f"{self.place}//services/show", f"{self.place}/./services/show", f"{self.place}/",
                     f"{self.folder}//show/agent-percent", f"{self.place}/services/../services/show"):
            self.assertEqual(self.hook(path), 2, path)

    def test_a_path_through_a_symbolic_link_is_denied(self):
        (self.folder / "work" / "link").symlink_to(self.place)
        self.assertEqual(self.hook(self.folder / "work" / "link" / "services" / "show"), 2)
        (self.folder / "work" / "file-link").symlink_to(self.place / "services" / "show")
        self.assertEqual(self.hook(self.folder / "work" / "file-link"), 2)

    def test_a_relative_path_is_read_from_the_sessions_folder(self):
        self.assertEqual(self.hook("services/show", cwd=self.place), 2)
        self.assertEqual(self.hook("services/show", cwd=self.folder / "work"), 0)

    def test_a_marked_clone_anywhere_is_denied(self):
        clone = self.folder / "work" / "elsewhere"
        (clone / ".git").mkdir(parents=True)
        (clone / ".git" / "config").write_text('[core]\n\tbare = false\n[remote "origin"]\n\turl = x\n')
        self.assertEqual(self.hook(clone / "services" / "show"), 0)
        with open(clone / ".git" / "config", "a") as config:
            config.write("[agent-percent]\n\tcheckout = show\n")
        self.assertEqual(self.hook(clone / "services" / "show"), 2)

    def raw(self, text):
        env = dict(os.environ, AGENT_PERCENT_SHOW_CHECKOUT=str(self.place))
        return subprocess.run([sys.executable, str(HOOK)], input=text.encode("utf-8", "surrogateescape"), env=env,
                              capture_output=True, timeout=30)

    def test_a_path_that_cannot_be_read_is_denied_without_a_traceback(self):
        for path in (f"{self.place}/a\u0000b", f"{self.folder}/work/a\u0000b", 7, ["x"], {"a": 1}, True):
            done = self.raw(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": path}}))
            self.assertEqual(done.returncode, 2, repr(path))
            self.assertNotIn(b"Traceback", done.stderr, repr(path))

    def test_an_event_that_cannot_be_read_is_denied(self):
        for text in ("not json", "[1, 2]", '"text"', '{"tool_input": "x"}', '{"tool_input": {"file_path": ""}}',
                     "\udcff"):
            done = self.raw(text)
            self.assertEqual(done.returncode, 2, repr(text))
            self.assertNotIn(b"Traceback", done.stderr, repr(text))

    def test_an_event_without_a_path_is_allowed(self):
        done = subprocess.run([sys.executable, str(HOOK)], input='{"tool_name": "Edit", "tool_input": {}}',
                              capture_output=True, text=True, timeout=30)
        self.assertEqual(done.returncode, 0)


if __name__ == "__main__":
    unittest.main()
