"""Tests of tools/check_emails.py and of the merge hook, in throwaway repositories."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent
TOOL = TOOLS / "check_emails.py"
MERGE_HOOK = TOOLS.parent / ".claude" / "hooks" / "merge_email.py"
GOOD = "1+someone@users.noreply.github.com"
BAD = "real.person@example.com"


class EmailTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name) / "repo"
        self.remote = Path(folder.name) / "remote.git"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
        subprocess.run(["git", "init", "-q", "--bare", str(self.remote)], check=True, env=self.env)
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.repo)], check=True, env=self.env)
        self.git("remote", "add", "origin", str(self.remote))
        self.git("config", "user.name", "x")
        self.git("config", "user.email", GOOD)

    def run_in(self, *args, **more):
        return subprocess.run(args, cwd=self.repo, capture_output=True, text=True, env={**self.env, **more})

    def git(self, *args, **more):
        return self.run_in("git", *args, **more)

    def commit(self, message="x", **more):
        result = self.git("commit", "-q", "--allow-empty", "-m", message, **more)
        self.assertEqual(result.returncode, 0, result.stderr)

    def check(self, *args):
        return self.run_in(sys.executable, str(TOOL), *args)

    def assert_refused(self, result):
        self.assertNotEqual(result.returncode, 0, "not refused")
        self.assertIn("refused", result.stderr)
        self.assertNotIn(BAD, result.stdout + result.stderr, "the address was printed")

    def test_no_reply_addresses_pass(self):
        self.commit("x\n\nCo-Authored-By: Claude <noreply@anthropic.com>")
        self.commit(GIT_COMMITTER_EMAIL="noreply@github.com")
        self.commit(GIT_AUTHOR_EMAIL="49699333+dependabot[bot]@users.noreply.github.com")
        self.assertEqual(self.check("commits", "HEAD").returncode, 0)

    def test_a_personal_author_committer_or_message_is_refused(self):
        self.commit()
        for message, more in (("x", {"GIT_AUTHOR_EMAIL": BAD}), ("x", {"GIT_COMMITTER_EMAIL": BAD}),
                              (f"x\n\nCo-Authored-By: P <{BAD}>", {}),
                              ("x", {"GIT_AUTHOR_EMAIL": f"{GOOD}.example.com"})):
            with self.subTest(message=message, more=list(more)):
                self.commit(message, **more)
                self.assert_refused(self.check("commits", "HEAD~1..HEAD"))

    def test_an_unknown_range_is_refused(self):
        self.commit()
        self.assert_refused(self.check("commits", "nothing..HEAD"))

    def test_the_hooks_stop_a_commit_and_a_push(self):
        self.commit()
        self.assertEqual(self.check("install").returncode, 0)
        self.assertEqual(self.check("install").returncode, 0, "a second install must work")
        self.assert_refused(self.git("commit", "--allow-empty", "-m", "x", GIT_AUTHOR_EMAIL=BAD))
        self.assertEqual(self.git("push", "origin", "main").returncode, 0)
        self.git("commit", "--no-verify", "--allow-empty", "-m", "x", GIT_AUTHOR_EMAIL=BAD)
        self.commit("a good one on top")
        self.assert_refused(self.git("push", "origin", "main"))
        self.assert_refused(self.git("push", "origin", "main:other"))

    def test_install_keeps_a_foreign_hook(self):
        hook = self.repo / ".git" / "hooks" / "pre-push"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\n")
        self.assert_refused(self.check("install"))
        self.assertEqual(hook.read_text(), "#!/bin/sh\n")

    def merge_hook(self, command):
        return subprocess.run([sys.executable, str(MERGE_HOOK)], capture_output=True, text=True,
                              input=json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})).returncode

    def test_the_merge_hook(self):
        safe = f"gh pr merge 5 --merge --author-email {GOOD}"
        for command in (safe, f"gh pr merge 5 -A '{GOOD}'", "gh pr merge --help", "gh pr view 5", "git merge main",
                        "ls", f"gh pr merge 5 --author-email={GOOD}", f"bash -c 'gh pr merge 5 -A {GOOD}'",
                        "gh pr view 5 # then gh pr merge 5", "echo 'it is",
                        f"gh pr -R a/b merge 5 --merge -d --match-head-commit 1a2b -A {GOOD} --subject 'a b'",
                        "gh pr list --search merge", "gh pr create --title merge"):
            with self.subTest(allowed=command):
                self.assertEqual(self.merge_hook(command), 0)
        for command in ("gh pr merge 5 --merge", f"gh pr merge 5 --author-email {BAD}", f"{safe}; gh pr merge 6",
                        "gh -R a/b pr merge 5", "cd x && gh pr merge 5", "gh pr merge 5 \\\n --merge",
                        "gh api -X PUT repos/a/b/pulls/5/merge", f"gh pr merge 5 -A {GOOD}.example.com",
                        "gh pr merge 5 # --help", f"gh pr merge 5 # -A {GOOD}", f"gh pr merge 5 # x\n-A {GOOD}",
                        f"gh pr merge 5 -A {GOOD} -A {BAD}", "bash -c 'gh pr merge 5'", "echo $(gh pr merge 5)",
                        'echo "$(gh pr merge 5)"', "/usr/bin/gh pr merge 5", "gh pr merge 5 'unbalanced",
                        f"gh pr merge 5 & echo -A {GOOD}", f"gh api repos/a/b/merges -f x='-A {GOOD}'",
                        "gh pr -R a/b merge 5", "gh pr --repo a/b merge 5", "gh pr merge 5 --body --help",
                        f"gh pr merge 5 --body -A {GOOD}", f"gh pr merge 5 --body=x -t -A {GOOD}",
                        f"gh pr merge 5 -A {GOOD} --admin", f"gh pr merge 5 -A {GOOD} --unknown", "$X pr merge 5"):
            with self.subTest(denied=command):
                self.assertEqual(self.merge_hook(command), 2)

    def test_the_merge_hook_denies_input_it_cannot_read(self):
        result = subprocess.run([sys.executable, str(MERGE_HOOK)], capture_output=True, text=True, input="not json")
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
