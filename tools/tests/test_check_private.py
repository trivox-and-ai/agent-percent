"""Tests of tools/check_private.py and of the two hooks on shell commands, in throwaway repositories.

Private-looking examples are put together here from pieces, because this file is scanned like any other.
"""
import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parent.parent
TOOL = TOOLS / "check_private.py"
MERGE_HOOK = TOOLS.parent / ".claude" / "hooks" / "merge_email.py"
DATA_HOOK = MERGE_HOOK.with_name("private_data.py")
GOOD = "1+someone@users.noreply.github.com"
BAD = "real.person" + "@" + "mailbox.net"
LISTED = "Jane Q. Sample"
PRIVATE = {
    "an email address": [BAD, f"mailto:{BAD}."],
    "a credential": ["ghp_" + "a1" * 18, "github_pat_" + "a1" * 12, "sk-ant-" + "a1" * 12, "AKIA" + "ABCD" * 4,
                     "live_" + "12345_" + "aB3" * 9, "-----BEGIN RSA " + "PRIVATE KEY-----",
                     "https://me:" + "hunter22" + "@host.example", "Authorization: Bearer " + "a1b2" * 6,
                     "pass" + "word = 'correct-horse!'", "STREAM_" + "KEY=" + "abcd1234efgh",
                     '"api_' + 'key": "abcdefgh1"'],
    "a home directory path": ["/ho" + "me/jane/work", "/Us" + "ers/jane", "C:" + "\\Users\\jane",
                              "x/-ho" + "me-jane-work"],
    "an IP address": ["192.168" + ".1.20", "8.8" + ".8.8", "2a01:4f8:1" + ":2::1", "fe80" + "::1"],
    "a phone number": ["+49 151 " + "2345 6789", "+1 (415) " + "555-0132"],
    "a value from the private list": [LISTED, "jane q sample", "see JANE-Q-SAMPLE.md", "janeqsample", "0151 23 45 67 89",
                                      "Grüner Weg"],
}
HARMLESS = [GOOD, "noreply@anthropic.com", "someone@example.com", "git@github.com:a/b.git", "npm i left-pad@1.2.3",
            "/home/<name>/work", "/home/runner/work", "https://example.org/home/page", "127.0.0.1", "0.0.0.0:80",
            "192.0.2.7", "version 1.2.3", "::1", "std::vector", "12:30:45", "+2026-12-14 12:30:45", "@@ -1,20 +1,20 @@",
            "tokens_out: total 50524", "token: ${{ secrets.GITHUB_TOKEN }}", "password = os.environ['PASSWORD']",
            "the secret: never print it", "Jane Sample", "commit: " + "0a1b2c3d" * 5]


# The one exception (AP-66, three IPv6 ranges added by AP-67): its path and its eleven values, a second time, so that a
# change of the list shows twice.
SCRIPT = "infra/worker/install-worker.sh"
RANGES = tuple(value.replace(" ", "") for value in (
    "10. 0. 0. 0/8", "172. 16. 0. 0/12", "192. 168. 0. 0/16", "169. 254. 0. 0/16", "100. 64. 0. 0/10", "224. 0. 0. 0/4",
    "fc00: :/7", "fe80: :/10", "ff00: :/8"))
DNS4, DNS6 = "100. 100. 100. 100".replace(" ", ""), "fd7a: 115c: a1e0: :53".replace(" ", "")
SAMPLE = f"""#!/usr/bin/env bash
  elements = {{ {", ".join(RANGES[:4])},
      {RANGES[4]}, 127.0.0.0/8, {RANGES[5]} }} elements6 = {{ {", ".join(RANGES[6:])}, ::1/128 }}
    ip daddr {DNS4} accept
    ip6 daddr {DNS6} accept
"""  # the shape of the script; an address in it stands on lines 2 to 5, and what a test adds is line 6
OTHER = "192.168" + ".1.20"
LINK = "fe" + "80"  # the first group of a link-local address
F1 = LINK + "::1"
IP, MAIL = "an IP address", "an email address"
ALL = ("files", "staged", "commits")


class RepositoryTest(unittest.TestCase):
    """A throwaway repository for each test, with a private list of its own."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name) / "repo"
        self.remote = Path(folder.name) / "remote.git"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.list = Path(folder.name) / "list.txt"
        self.list.write_text(f"# not a value: zebra\n{LISTED}\n015123456789\ngrüner weg\n")
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
                        AGENT_PERCENT_PRIVATE_MORE=str(self.list))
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
        self.assert_silent(result.stdout + result.stderr)

    def assert_silent(self, output):
        for value in (value for values in PRIVATE.values() for value in values):
            self.assertNotIn(value, output, "a private value was printed")
        self.assertNotIn("Traceback", output)

    def write(self, name, content):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
        self.git("add", "-f", name)

    def data_hook(self, command, tool="Bash", **given):
        if command is not None:
            given["command"] = command
        result = subprocess.run([sys.executable, str(DATA_HOOK)], capture_output=True, text=True, env=self.env,
                                input=json.dumps({"tool_name": tool, "cwd": str(self.repo), "tool_input": given}))
        self.assert_silent(result.stderr)
        self.denial = result.stderr
        return result.returncode

    def module(self):
        spec = importlib.util.spec_from_file_location("check_private", TOOL)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module


class PrivateTest(RepositoryTest):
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

    # every kind, in every place

    def test_each_kind_is_found_in_a_file_and_never_printed(self):
        for kind, values in PRIVATE.items():
            for value in values:
                with self.subTest(kind=kind, value=value):
                    self.write("a.txt", f"first\n{value}\n")
                    result = self.check("files")
                    self.assert_refused(result)
                    self.assertIn(f"a.txt, line 2: {kind}", result.stderr)

    def test_harmless_text_passes(self):
        for text in HARMLESS:
            with self.subTest(text=text):
                self.write("a.txt", text)
                result = self.check("files")
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_this_repository_is_clean(self):
        result = subprocess.run([sys.executable, str(TOOL), "files"], cwd=TOOLS, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_value_that_a_later_commit_removes_is_still_found(self):
        self.commit()
        self.write("a.txt", BAD)
        self.commit()
        self.write("a.txt", "gone")
        self.commit()
        self.assertEqual(self.check("files").returncode, 0)
        self.assert_refused(self.check("commits", "HEAD~2..HEAD"))
        self.assertEqual(self.check("commits", "HEAD~1..HEAD").returncode, 0)

    def test_names_pictures_links_and_other_encodings(self):
        for name, content in ((f"{LISTED}.txt", "x"), ("a.png", b"\x89PNG\0\1" + BAD.encode() + b"\0\2"),
                              ("a.txt", BAD.encode("utf-16")), ("a.txt", BAD.encode("utf-16-le")),
                              ("a.txt", LISTED.replace("Sam", "Sam\u200b")), ("a.txt", LISTED.replace("Jane", "Ja\u00adne")),
                              ("a.txt", b"\xff\xfa " + BAD.encode())):
            with self.subTest(name=name, content=content):
                self.setUp()
                self.commit()
                self.write(name, content)
                for check in ("files", "staged"):
                    self.assert_refused(self.check(check))
                self.commit()
                self.assert_refused(self.check("commits", "HEAD~1..HEAD"))
        self.setUp()
        (self.repo / "link").symlink_to("/ho" + "me/jane/x")
        self.assert_refused(self.check("files"))

    def test_a_renamed_file_is_checked_by_its_new_name(self):
        self.write("a.txt", "x")
        self.commit()
        self.git("mv", "a.txt", f"{LISTED}.txt")
        self.commit()
        self.assert_refused(self.check("commits", "HEAD~1..HEAD"))

    def test_a_private_name_of_an_author_is_found(self):
        self.commit()
        self.commit(GIT_AUTHOR_NAME=LISTED)
        self.assert_refused(self.check("commits", "HEAD~1..HEAD"))

    def test_the_git_hooks_check_files_messages_and_names(self):
        self.commit()
        self.assertEqual(self.check("install").returncode, 0)
        self.write("a.txt", BAD)
        self.assert_refused(self.git("commit", "-m", "x"))
        self.write("a.txt", "fine")
        self.assert_refused(self.git("commit", "-m", f"for {LISTED}"))
        self.commit()
        name = "for-" + LISTED.replace(" ", "-")
        self.assertEqual(self.git("branch", name).returncode, 0)
        self.assertEqual(self.git("push", "origin", "main").returncode, 0)
        self.assert_refused_by_hook(self.git("push", "origin", name))
        self.git("tag", "-a", "v1", "-m", f"for {LISTED}")
        self.assert_refused(self.git("push", "origin", "v1"))

    def assert_refused_by_hook(self, result):
        """Like assert_refused, but git itself repeats the name of the branch."""
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("a branch or tag name holds a value from the private list", result.stderr)

    # the private list

    def test_install_creates_the_list_for_its_owner_only(self):
        module = self.module()
        module.LIST = self.repo.parent / "config" / "private" / "values.txt"
        with contextlib.redirect_stdout(io.StringIO()):
            module.create_list()
            self.assertEqual(module.LIST.stat().st_mode & 0o777, 0o600)
            self.assertEqual(module.LIST.parent.stat().st_mode & 0o777, 0o700)
            module.LIST.write_text("kept")
            module.create_list()
        self.assertEqual(module.LIST.read_text(), "kept")

    def test_a_missing_or_empty_list_warns(self):
        module = self.module()
        module.LIST = self.repo / "no-list"
        for content in (None, "# only a comment\n"):
            with self.subTest(content=content), mock.patch.dict(os.environ), \
                    contextlib.redirect_stderr(io.StringIO()) as said:
                os.environ.pop("CI", None)
                os.environ.pop(module.MORE, None)
                if content:
                    module.LIST.write_text(content)
                self.assertEqual(module.private_list(), [])
                self.assertIn("WARNING", said.getvalue())

    def test_a_list_that_cannot_be_used_is_refused_without_showing_it(self):
        self.write("a.txt", "x")
        for content in (b"fine value\nqzx\n", b"\xff\xfe\xfa", b"(*[\n"):
            with self.subTest(content=content):
                self.list.write_bytes(content)
                result = self.check("files")
                self.assert_refused(result)
                self.assertNotIn("qzx", result.stderr)
        self.list.write_text("a.*z(b[c\n")
        self.assertEqual(self.check("files").returncode, 0, "an entry is text, not a pattern")

    # the hook on shell commands

    def test_text_for_github_is_checked(self):
        self.write("good.md", "all fine")
        self.write("bad.md", f"write to {BAD}")
        for command in ("gh pr create --title x --body 'all `fine` for $5'", "gh pr create --title x --body-file good.md",
                        "gh pr create --fill", "gh pr comment 5 -F good.md", "gh issue create -t x -b=y", "gh pr view 5",
                        "gh api repos/a/b/pulls --jq '.[0]'", "gh pr checks 5 | tail -2", "gh api repos/a/b -f x=y",
                        "gh api repos/a/b -F x=@good.md", "cd x && gh run list", "gh pr edit 5 --title 'a b'",
                        f"gh pr merge 5 --merge -A {GOOD}", "gh release create v1 good.md --notes-file good.md",
                        "gh pr create --title x --body 'two\nlines; and && more'", "gh repo view a/b", "gh auth status",
                        "gh pr create --help", "grep -rn 'gh pr create' good.md", "ls *.md", "echo gh"):
            with self.subTest(allowed=command):
                self.assertEqual(self.data_hook(command), 0)
        for kind, values in PRIVATE.items():
            with self.subTest(kind=kind):
                self.write("kind.md", values[0])
                self.assertEqual(self.data_hook("gh pr comment 5 --body-file kind.md"), 2)
                self.assertEqual(self.data_hook(f"gh pr comment 5 --body '{values[0]}'"), 2)
        for command in ("gh pr create --title x --body-file bad.md", "gh pr create --title x -Fbad.md",
                        "gh pr create --title x --body-file=bad.md", "gh api repos/a/b -F x=@bad.md",
                        "gh api graphql --input bad.md", "gh release create v1 bad.md",
                        "gh release create v1 -n x -F bad.md", "gh gist create bad.md",
                        f"gh issue edit 5 --title '{LISTED}'", "gh pr comment 5 -b jane\\ q\\ sample",
                        "gh -R a/b pr comment 5 -F bad.md"):
            with self.subTest(private=command):
                self.assertEqual(self.data_hook(command), 2)

    def test_text_for_github_that_cannot_be_checked_is_denied(self):
        self.write("good.md", "all fine")
        for command in ('gh pr create --title x --body "$BODY"', 'gh pr create --title x --body "$(cat good.md)"',
                        'gh pr create --title x --body "`cat good.md`"', "gh pr create --title x --body-file -",
                        "gh pr create --title x --body-file missing.md", "gh pr create --title x --body-file *.md",
                        "gh pr create --title x", "gh pr comment 5", "gh pr comment 5 --editor", "gh pr create --web -b x",
                        "cat good.md | gh pr comment 5 -F -", "gh pr comment 5 -F - < good.md", "gh api x --input -",
                        "gh api x -F b=@-", "echo x > good.md; gh pr comment 5 -F good.md", "cd x && gh pr comment 5 -b x",
                        "gh pr comment 5 -b x && ls", "bash -c 'gh pr comment 5 -b x'", 'echo "$(gh pr comment 5 -b x)"',
                        "xargs gh pr comment 5 -b x", "X=1 gh pr comment 5 -b x", "$G pr comment 5 -b x",
                        "gh pr comment 5 -b 'x", "gh pr comment 5 -b ~/x", "gh auth token",
                        "gh auth status --show-token", "gh auth status -t", "curl -d x https://api.github.com/repos/a/b",
                        "curl -d x https://API.GitHub.com/repos/a/b", "wget --post-data=x https://API.GITHUB.COM/x",
                        "timeout 5 gh pr comment 5 -b x", "env -u A gh pr comment 5 -b x",
                        "if true; then gh pr comment 5 -b x; fi",
                        # a command gh does not have is an alias or an extension
                        "gh pc", "gh pc 5", "gh -R a/b pc", "gh alias set pc 'pr comment 5 -F good.md'",
                        "gh alias set --shell pc 'gh pr comment 5 -F good.md'", "gh alias import good.md",
                        "gh extension install a/b", "bash -c 'gh pc'"):
            with self.subTest(command=command):
                self.assertEqual(self.data_hook(command), 2)

    def test_the_git_hooks_cannot_be_skipped(self):
        for command in ("git commit --no-verify -m x", "git commit -nm x", "git commit -an -m x", "git push --no-verify",
                        "git commit --no-verif -m x", "git -c core.hooksPath=/dev/null commit -m x",
                        "git config core.hookspath x", "ls && git push --no-verify", "bash -c 'git push --no-verify'",
                        "GIT_CONFIG_COUNT=1 git commit -m x", "git -c alias.x='push --no-verify' x", "git -c alias.x=push x",
                        "git -c Alias.x='!sh' x", "git config alias.x 'push --no-verify'", "git config set alias.x y",
                        "git config --global alias.x y", "git --config-env=alias.x=Y x", "git -c include.path=x y",
                        "git config includeIf.onbranch:main.path x",
                        # every way to hand git other settings, in this command or for a later one
                        "export GIT_CONFIG_COUNT=1", "GIT_CONFIG_COUNT=1; git commit -m x", "declare -x GIT_CONFIG_COUNT=1",
                        "export GIT_CONFIG_PARAMETERS=x", "read GIT_CONFIG_COUNT < x", "export GIT_CONFIG'_COUNT'=1",
                        "env GIT_CONFIG_GLOBAL=x git commit -m x", "export GIT_DIR=x", "GIT_EXEC_PATH=x git push",
                        "HOME=x git commit -m x", "export HOME=x; git push", "git --exec-path=x push",
                        # a command git does not have is an alias, wherever it was set
                        "git ci -m x", "git -C x ci", "git -c a.b=c ci", "git --git-dir x ci", "git $X", "env git ci",
                        # commands that send without the hook for a push
                        "git send-pack origin main", "git http-push x", "git send-email x",
                        # git commands that run another command
                        "git rebase -x 'git push --no-verify' main", "git submodule foreach 'git commit -nm x'",
                        "git rebase --exec='git push --no-verify' main", "git rebase -x'git commit -nm x' main",
                        "git submodule foreach git ci", "git bisect run git ci",
                        # an option that the shell puts together
                        "git commit -m b $'-n'", "git push $'--no-verify'", "git commit -m b -$'n'",
                        "git push --no-$'verify'", "git commit -m b ${N:--n}", "git push --no-$V",
                        "OPTS=--no-verify; git push $OPTS", "export OPTS='-q --no-verify'; git push $OPTS"):
            with self.subTest(denied=command):
                self.assertEqual(self.data_hook(command), 2)
        for command in ("git commit -q -m 'no --no-verify here'", "git commit -m note", "git push -n origin main",
                        "git log -n 5", "git commit -F good.md", "git commit --amend --no-edit", "git config user.name",
                        "git add src/alias.py", "git commit -m 'deny alias.x in git'",
                        "git", "git --version", "git -C x status", "git -c user.name=x --no-pager log", "git --git-dir=x log",
                        "GIT_AUTHOR_NAME=x git commit -m x", "GIT_PAGER=cat git diff", "ls $HOME/x && git status",
                        "git rebase -x 'python3 tools/board.py validate' main", "git push -u origin agent/x",
                        "git rebase --exec='python3 tools/board.py validate' main", "git submodule foreach git status",
                        "git merge-base main HEAD", "git --exec-path", "git push origin $BRANCH", 'git -C "$D" status',
                        "git ls-files | grep '[.]py$'", "git log --format=$F", 'git commit -m "$(cat good.md)"',
                        "git tag v${N:-1}", "git commit -m \"it's fine\""):
            with self.subTest(allowed=command):
                self.assertEqual(self.data_hook(command), 0)

    def test_the_private_list_cannot_be_read(self):
        folder = "~/.config/agent-percent-private"
        for command in (f"cat {folder}/values.txt", f"grep -f {folder}/values.txt x", f"cd {folder} && cat *",
                        "cat ~/.config/agent-percent'-private'/values.txt", "cat ~/.config/agent*/*", "cd ~/.config; ls",
                        "grep -r x ~/.config", "XDG_CONFIG_HOME=/tmp git commit -m x",
                        "cat ~/.config/agent\\-percent-private/*",
                        "AGENT_PERCENT_PRIVATE_MORE=x python3 tools/check_private.py files",
                        "d=agent; e=percent; cat ~/.config/$d-$e-private/values.txt", "cat ~/.conf*/agent-p*/val*",
                        "cat ~/.c*/*/v*", "cat $HOME/.c*/*/v*", "cat ${HOME}/*/*/v*", "cd ~ && cat .conf*/*/v*",
                        "cat ~/$x/values.txt", "cat ~/.config/{a,agent-percent}-private/v*"):
            with self.subTest(command=command):
                self.assertEqual(self.data_hook(command), 2)
        for tool, given in (("Read", {"file_path": f"{folder}/values.txt"}), ("Grep", {"pattern": "x", "path": folder}),
                            ("Glob", {"pattern": f"{folder}/*"}), ("Write", {"file_path": f"{folder}/values.txt"}),
                            ("Grep", {"pattern": "x", "path": "~/.config"})):
            with self.subTest(tool=tool):
                self.assertEqual(self.data_hook(None, tool, **given), 2)
        self.assertEqual(self.data_hook(None, "Read", file_path="README.md"), 0)
        for command in ("cat ~/.config/other/file", "ls ~/work/*.md", "gh pr view 5 --jq '.commits[0].oid'", "ls .claude/*",
                        "cat $HOME/notes.txt"):
            with self.subTest(allowed=command):
                self.assertEqual(self.data_hook(command), 0)

    def test_the_token_of_the_github_login_cannot_be_read(self):
        folder = "~/.config/gh"
        for command in (f"cat {folder}/hosts.yml", f"cd {folder} && cat *", f"ls {folder}", f"ls {folder}/",
                        "grep -r oauth_token ~/.config/gh", "cat $HOME/.config/gh/hosts.yml", "cat ~/.config//gh/x",
                        "cat /ho" + "me/someone/.config/gh/hosts.yml", "cat ~/.config/'gh'/hosts.yml",
                        "GH_CONFIG_DIR=/tmp/x gh pr view 5", "export GH_CONFIG_DIR=x", "echo $GH_CONFIG_DIR",
                        "find ~ -name hosts.yml", "find / -name hosts.yaml -exec cat {} +", "cp ~/.config/gh/hosts.yml x"):
            with self.subTest(command=command):
                self.assertEqual(self.data_hook(command), 2)
                self.assertIn("GitHub login", self.denial)
                self.assertNotIn("private list", self.denial)
        for tool, given in (("Read", {"file_path": f"{folder}/hosts.yml"}),
                            ("Read", {"file_path": "/ho" + "me/someone/.config/gh/hosts.yml"}),
                            ("Edit", {"file_path": f"{folder}/config.yml"}), ("Write", {"file_path": f"{folder}/hosts.yml"}),
                            ("Grep", {"pattern": "token", "path": folder}), ("Grep", {"pattern": "x", "glob": "hosts.yml"}),
                            ("Glob", {"pattern": f"{folder}/*"}), ("Glob", {"pattern": "**/hosts.yml"})):
            with self.subTest(tool=tool, given=given):
                self.assertEqual(self.data_hook(None, tool, **given), 2)
                self.assertIn("GitHub login", self.denial)
        for command in ("gh auth status", "gh pr view 5", "cat ~/.config/ghostty/config", "ls ~/.config/other",
                        "grep -n gh_config tools/x.py", "cat myhosts.yml.txt"):
            with self.subTest(allowed=command):
                self.assertEqual(self.data_hook(command), 0)
        self.assertEqual(self.data_hook(None, "Write", file_path=str(self.repo / "notes.md"), content=f"{folder}/hosts.yml"),
                         0)

    def test_the_settings_deny_the_file_tools_the_github_login(self):
        deny = json.loads((TOOLS.parent / ".claude" / "settings.json").read_text())["permissions"]["deny"]
        for rule in ("Read(~/.config/gh/**)", "Edit(~/.config/gh/**)"):
            with self.subTest(rule=rule):
                self.assertIn(rule, deny)

    def test_the_data_hook_denies_when_its_helper_stops(self):
        copy = self.repo / ".claude" / "hooks"
        copy.mkdir(parents=True)
        shutil.copy(DATA_HOOK, copy)
        for helper in ("raise SystemExit(5)", "raise KeyboardInterrupt", "1 +"):
            with self.subTest(helper=helper):
                (copy / "merge_email.py").write_text(helper)
                result = subprocess.run([sys.executable, str(copy / DATA_HOOK.name)], capture_output=True, text=True,
                                        input=json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}}))
                self.assertEqual(result.returncode, 2)

    def test_a_large_file_full_of_findings_is_checked_quickly(self):
        self.write("a.txt", f"{BAD}\n" * 60000)
        start = time.monotonic()
        self.assertNotEqual(self.check("files").returncode, 0)
        self.assertLess(time.monotonic() - start, 5)

    def test_the_data_hook_denies_a_file_that_is_too_large(self):
        with open(self.repo / "large.bin", "wb") as file:
            file.truncate(250_000_000)
        start = time.monotonic()
        self.assertEqual(self.data_hook("gh gist create large.bin"), 2)
        self.assertLess(time.monotonic() - start, 5)

    @staticmethod
    def data_hook_timing():
        """The hook's timeout in .claude/settings.json and the hook's own TIME_LIMIT (None when it has none)."""
        hooks = json.loads((TOOLS.parent / ".claude" / "settings.json").read_text())["hooks"]["PreToolUse"]
        timeout = next(item["hooks"][0].get("timeout", 0) for item in hooks if "private_data" in item["hooks"][0]["command"])
        limit = re.search(r"^TIME_LIMIT = (\d+)", DATA_HOOK.read_text(), re.M)
        return timeout, int(limit[1]) if limit else None

    def test_the_data_hook_denies_when_it_takes_too_long(self):
        # The hook runs past its TIME_LIMIT before it denies, by many seconds on a loaded machine (16 s at a load of 8.6
        # on 2 processors, AP-34 retro). What matters is that the overrun stays inside the margin the settings give:
        # the hook's timeout minus TIME_LIMIT. So the hook gets a limit of one second, and one second plus that margin.
        timeout, limit = self.data_hook_timing()
        self.assertTrue(limit, "the hook has no time limit")
        (self.repo / "slow.txt").write_text("eyJ-" * 500_000)  # one pattern needs minutes for this
        code = ("import importlib.util, sys; spec = importlib.util.spec_from_file_location('hook', sys.argv[1]); "
                "hook = importlib.util.module_from_spec(spec); spec.loader.exec_module(hook); "
                "hook.TIME_LIMIT = 1; sys.exit(hook.main())")
        call = {"tool_name": "Bash", "cwd": str(self.repo), "tool_input": {"command": "gh gist create slow.txt"}}
        try:
            result = subprocess.run([sys.executable, "-c", code, str(DATA_HOOK)], capture_output=True, text=True,
                                    env=self.env, input=json.dumps(call), timeout=1 + timeout - limit)
        except subprocess.TimeoutExpired:
            self.fail(f"the hook did not deny within its limit plus the margin of {timeout - limit} seconds")
        self.assertEqual(result.returncode, 2)
        self.assertIn("TimeoutError", result.stderr, "the denial gives another reason")

    def test_the_time_limit_is_below_the_timeout_of_the_hook(self):
        timeout, limit = self.data_hook_timing()
        self.assertTrue(limit, "the hook has no time limit")
        self.assertLessEqual(limit + 10, timeout)

    def test_the_data_hook_is_installed(self):
        hooks = json.loads((TOOLS.parent / ".claude" / "settings.json").read_text())["hooks"]["PreToolUse"]
        matcher = next(item["matcher"] for item in hooks if "private_data" in item["hooks"][0]["command"])
        self.assertEqual(set(matcher.split("|")), {"Bash", "Read", "Grep", "Glob", "Edit", "Write", "NotebookEdit"})

    def test_the_data_hook_denies_input_it_cannot_read(self):
        for text in ("not json", "[]", '{"tool_name": "Bash"}'):
            result = subprocess.run([sys.executable, str(DATA_HOOK)], capture_output=True, text=True, input=text)
            self.assertEqual(result.returncode, 2)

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


class ModeTest(RepositoryTest):
    """Helpers to judge what is staged in each mode of the check."""

    def setUp(self):
        super().setUp()
        self.commit()

    def checked(self, mode, *revisions, cwd=".", timeout=None):
        args = [mode, *(revisions or ["HEAD~1..HEAD"])] if mode == "commits" else [mode]
        return subprocess.run([sys.executable, str(TOOL), *args], cwd=self.repo / cwd, capture_output=True, text=True,
                              env=self.env, timeout=timeout)

    def assert_finds(self, result, *findings):
        """Refused for exactly these findings: the whole output is compared, so no value can be in it."""
        self.assertNotEqual(result.returncode, 0, "let through")
        self.assertEqual(result.stderr, "\n".join(("refused: something private would be published", *findings, "")))
        self.assertEqual(result.stdout, "")

    def assert_passes(self, result):
        self.assertEqual(result.returncode, 0, f"a good one refused: {result.stderr}")

    def each_mode(self, judge, modes=ALL, cwd=".", revisions="HEAD~1..HEAD"):
        """Hands the result of each mode to `judge`, for what is staged now; `commits` commits it first."""
        for mode in modes:
            if mode == "commits":
                self.commit()
            with self.subTest(mode=mode):
                judge(self.checked(mode, *([revisions] if mode == "commits" else []), cwd=cwd))

    def refuses(self, content, *findings, name=SCRIPT, modes=ALL, cwd="."):
        self.write(name, content)
        expected = [f"{name}, line {line}: {kind}" for line, kind in findings]
        self.each_mode(lambda result: self.assert_finds(result, *expected), modes, cwd)



class ExceptionTest(ModeTest):
    """The one path and the eleven values that pass there (AP-66, AP-67). The numbers are the rows of
    runs/AP-66/01-plan.md; each row has a broken version in seen_to_fail_private_exception.py that lets its case through.
    Row r20 is AP-67's (runs/AP-67/01-plan.md), in seen_to_fail_private_short_ipv6.py."""

    def refuses_line(self, *lines, kind=IP):
        """Each line, added to the good script, is refused, and nothing else in the script is."""
        for line in lines:
            with self.subTest(line=line):
                self.refuses(SAMPLE + line + "\n", (6, kind))

    # what must pass

    def test_the_script_passes_in_every_mode(self):
        self.write(SCRIPT, SAMPLE)
        self.each_mode(self.assert_passes)

    def test_the_installed_hooks_pass_the_script_and_refuse_a_copy(self):
        self.assertEqual(self.check("install").returncode, 0)
        self.assertFalse((self.repo / "tools").exists(), "the installed copy has to stand alone")
        self.write(SCRIPT, SAMPLE)
        self.assert_passes(self.git("commit", "-q", "-m", "the script"))
        self.assert_passes(self.git("push", "-q", "origin", "main"))
        self.write("z/copy.sh", SAMPLE)
        refused = self.git("commit", "-q", "-m", "a copy")
        self.assert_finds(refused, *(f"z/copy.sh, line {line}: {IP}" for line in (2, 3, 4, 5)))
        self.git("commit", "-q", "--no-verify", "-m", "a copy past the hook")
        refused = self.git("push", "-q", "origin", "main")
        self.assertNotEqual(refused.returncode, 0, "let through")
        self.assertIn(f"z/copy.sh, line 2: {IP}", refused.stderr)

    def test_the_script_deleted_and_added_again_passes(self):
        self.write(SCRIPT, SAMPLE)
        self.commit()
        self.git("rm", "-q", SCRIPT)
        self.assert_passes(self.checked("staged"))
        self.commit()
        self.write(SCRIPT, SAMPLE)
        self.each_mode(self.assert_passes, revisions="HEAD~3..HEAD")

    def test_a_merge_that_brings_the_script_in_passes(self):
        self.assertEqual(self.check("install").returncode, 0)
        self.git("checkout", "-q", "-b", "side")
        self.write(SCRIPT, SAMPLE)
        self.assert_passes(self.git("commit", "-q", "-m", "the script"))
        self.git("checkout", "-q", "main")
        self.commit("something else")
        self.assert_passes(self.git("merge", "-q", "--no-ff", "-m", "merge", "side"))
        self.assert_passes(self.checked("commits", "HEAD~1..HEAD"))

    # the path

    def refuses_all_four(self, name, **more):
        self.refuses(SAMPLE, *((line, IP) for line in (2, 3, 4, 5)), name=name, **more)

    def test_01_the_content_in_another_file(self):
        self.refuses_all_four("infra/worker/other.sh")

    def test_02_the_path_below_another_folder(self):
        self.refuses_all_four("x/" + SCRIPT)

    def test_03_the_path_in_other_letter_case(self):
        self.refuses_all_four("infra/worker/Install-Worker.sh")

    def assert_finds_the_copy(self, result, name="z/copy.sh"):
        self.assert_finds(result, *(f"{name}, line {line}: {IP}" for line in (2, 3, 4, 5)))

    def test_04_a_copy_in_the_same_commit(self):
        for copy in ("a/copy.sh", "z/copy.sh"):  # git names one of the two for the version, by the order of the names
            with self.subTest(copy=copy):
                self.write(SCRIPT, SAMPLE)
                self.write(copy, SAMPLE)
                self.commit()
                self.assert_finds_the_copy(self.checked("commits"), copy)
                self.git("rm", "-rq", ".")
                self.commit()

    def test_05_a_copy_in_a_later_commit(self):
        self.write(SCRIPT, SAMPLE)
        self.commit()
        self.write("z/copy.sh", SAMPLE)
        self.commit()
        self.assert_finds_the_copy(self.checked("commits"))

    def test_06_a_rename_away(self):
        self.write(SCRIPT, SAMPLE)
        self.commit()
        (self.repo / "z").mkdir()
        self.git("mv", SCRIPT, "z/copy.sh")
        self.each_mode(self.assert_finds_the_copy, ("staged", "commits"))

    def test_07_a_copy_added_and_removed_in_the_range(self):
        for script_first in (False, True):
            with self.subTest(script_first=script_first):
                self.setUp()
                if script_first:
                    self.write(SCRIPT, SAMPLE)
                    self.commit()
                self.write("z/copy.sh", SAMPLE)
                self.commit()
                self.git("rm", "-q", "z/copy.sh")
                self.commit()
                if not script_first:
                    self.write(SCRIPT, SAMPLE)
                    self.commit()
                self.assert_finds_the_copy(self.checked("commits", "HEAD~3..HEAD"))

    def test_08_a_copy_added_by_a_merge_commit(self):
        self.git("config", "log.diffMerges", "off")
        self.write(SCRIPT, SAMPLE)
        self.commit()
        self.git("branch", "base")
        self.git("checkout", "-q", "-b", "side")
        self.commit("beside")
        self.git("checkout", "-q", "main")
        self.commit("something else")
        self.git("merge", "-q", "--no-ff", "--no-commit", "side")
        self.write("z/copy.sh", SAMPLE)
        self.commit("merge")
        self.assertEqual(len(self.git("rev-list", "--parents", "-1", "HEAD").stdout.split()), 3, "not a merge")
        self.assert_finds_the_copy(self.checked("commits", "base..HEAD"))

    def test_09_the_path_followed_by_a_line_break(self):
        for more in ("\nx", "\n"):
            with self.subTest(more=more):
                self.setUp()
                self.refuses_all_four(SCRIPT + more)

    def test_10_a_tag_straight_to_the_file_version(self):
        self.assertEqual(self.check("install").returncode, 0)
        self.assertEqual(self.git("push", "-q", "origin", "main").returncode, 0)
        (self.repo / "loose").write_text(SAMPLE)
        version = self.git("hash-object", "-w", "loose").stdout.strip()
        self.git("tag", "light", version)
        self.git("tag", "-a", "-m", "x", "noted", version)
        for tag in ("light", "noted"):
            with self.subTest(tag=tag):
                result = self.git("push", "-q", "origin", tag)
                self.assertNotEqual(result.returncode, 0, "let through")
                self.assertIn(f"a file, line 2: {IP}", result.stderr)

    def test_11_a_symlink_at_the_path(self):
        (self.repo / SCRIPT).parent.mkdir(parents=True)
        (self.repo / SCRIPT).symlink_to(RANGES[0])
        self.git("add", SCRIPT)
        self.each_mode(lambda result: self.assert_finds(result, f"{SCRIPT}, line 1: {IP}"), ("staged", "commits"))

    def test_12_a_symlink_at_the_path_on_the_disk(self):
        (self.repo / SCRIPT).parent.mkdir(parents=True)
        (self.repo / SCRIPT).symlink_to(RANGES[0])  # a link to nowhere: its target text is what is checked
        self.assert_finds(self.checked("files"), f"{SCRIPT}, line 1: {IP}")

    def test_13_a_check_run_from_a_folder_with_relative_names(self):
        self.git("config", "diff.relative", "true")
        self.refuses_all_four("x/" + SCRIPT, modes=("staged", "commits"), cwd="x")

    # the values

    def test_14_an_unlisted_address(self):
        self.refuses_line(f"ip daddr {OTHER} accept", "8.8" + ".8.8", "2a01:4f8:1" + ":2::1")

    def test_14b_an_unlisted_address_on_the_line_of_a_listed_value(self):
        self.refuses_line(f"{RANGES[0]}, {OTHER}", f"{OTHER}, {DNS4}", f"ip daddr {DNS4} from {OTHER}", f"{DNS6},{OTHER}")

    def test_15_a_host_inside_a_listed_range(self):
        self.refuses_line("10.1" + ".2.3", "100.64" + ".1.2")

    def test_16_a_listed_range_with_another_prefix_length(self):
        self.refuses_line(RANGES[0].replace("/8", "/9"), RANGES[2].replace("/16", "/24"))

    def test_17_a_listed_range_with_one_more_digit(self):
        self.refuses_line(RANGES[0] + "0", RANGES[5] + "1")

    def test_18_a_listed_range_without_its_prefix(self):
        self.refuses_line(*(value.split("/")[0] for value in RANGES))

    def test_19_the_dns_address_with_its_last_digit_changed(self):
        self.refuses_line(DNS4[:-1] + "1")

    def test_20_the_ipv6_dns_address_with_its_last_digit_changed(self):
        self.refuses_line(DNS6[:-1] + "4")

    def test_21_the_dns_address_with_a_prefix_length(self):
        self.refuses_line(DNS4 + "/10", DNS6 + "/48")

    def test_22_a_listed_value_glued_to_text_before_it(self):
        self.refuses_line(f"net={RANGES[0]}", f"[{DNS4}", f"my-office/{DNS6}")

    def test_23_a_listed_value_glued_to_text_after_it(self):
        self.refuses_line(f"{DNS4}:53", f"{DNS6}#office", f"{RANGES[0]};")

    def test_r20_a_fourth_ipv6_range_in_the_script(self):
        self.refuses_line("fec0" + "::/10")

    def test_24_the_script_in_utf_16(self):
        self.refuses(SAMPLE.encode("utf-16"), *((line, IP) for line in (2, 3, 4, 5)))

    # the other kinds, at the path

    def test_25a_an_email_address(self):
        self.refuses_line(f"# ask {BAD}", kind=MAIL)

    def test_25b_a_credential(self):
        self.refuses_line(f"# {PRIVATE['a credential'][0]}", kind="a credential")

    def test_25c_a_home_path(self):
        self.refuses_line(f"# {PRIVATE['a home directory path'][0]}", kind="a home directory path")

    def test_25d_a_phone_number(self):
        self.refuses_line(f"# {PRIVATE['a phone number'][0]}", kind="a phone number")

    def test_25e_a_value_of_the_private_list(self):
        self.refuses_line(f"# {LISTED}", kind="a value from the private list")

    def test_25f_a_listed_value_that_is_also_on_the_private_list(self):
        self.list.write_text(DNS4 + "\n")
        self.refuses(SAMPLE, (4, "a value from the private list"))

    def test_25g_an_email_address_on_the_line_of_a_listed_value(self):
        self.refuses_line(f"ip daddr {DNS4} accept  # {BAD}", f"{BAD} {RANGES[0]}", kind=MAIL)

    # texts and names without a path

    def test_26a_a_listed_value_in_a_commit_message(self):
        message = f"allow {RANGES[0]} in {SCRIPT}"
        (self.repo / "message").write_text(message)
        with self.subTest(mode="message"):
            self.assert_finds(self.check("message", "message"), f"the commit message, line 1: {IP}")
        self.commit(message)
        with self.subTest(mode="commits"):
            commit = self.git("log", "-1", "--format=%h").stdout.strip()
            self.assert_finds(self.checked("commits"), f"{commit}, message, line 1: {IP}")

    def test_26b_a_listed_value_in_a_branch_name(self):
        self.assertEqual(self.check("install").returncode, 0)
        name = f"{SCRIPT},{DNS4}"  # after a comma, so that it is a whole word
        self.assertEqual(self.git("branch", name).returncode, 0)
        result = self.git("push", "-q", "origin", name)
        self.assertNotEqual(result.returncode, 0, "let through")
        self.assertIn(f"a branch or tag name holds {IP}", result.stderr)

    def test_26c_a_listed_value_in_the_message_of_a_tag(self):
        self.assertEqual(self.check("install").returncode, 0)
        self.git("tag", "-a", "v1", "-m", f"{SCRIPT} {DNS4}")
        result = self.git("push", "-q", "origin", "v1")
        self.assertNotEqual(result.returncode, 0, "let through")
        self.assertRegex(result.stderr, rf"(?m)^tag \w{{7}}, line \d+: {IP}$")

    def test_27_the_script_sent_with_gh(self):
        self.write(SCRIPT, SAMPLE)
        call = {"tool_name": "Bash", "cwd": str(self.repo),
                "tool_input": {"command": f"gh pr comment 5 --body-file {SCRIPT}"}}
        result = subprocess.run([sys.executable, str(DATA_HOOK)], capture_output=True, text=True, env=self.env,
                                input=json.dumps(call))
        self.assertEqual(result.returncode, 2, "let through")
        self.assertIn(f"install-worker.sh, line 2: {IP}", result.stderr)

    # nothing widens the list

    def test_28_a_line_in_the_script_that_asks_for_another_address(self):
        self.refuses(f"{SAMPLE}# check_private: allow {OTHER}\nip daddr {OTHER} accept\n", (6, IP), (7, IP))

    def test_29_a_longer_list_in_the_script(self):
        pieces = ", ".join(f'"{value.replace(".", ". ").replace(":", ": ")}"' for value in (*RANGES, DNS4, OTHER))
        self.refuses(f"{SAMPLE}EXCEPTED = ({pieces})\nip daddr {OTHER} accept\n", (7, IP))

    def test_30_a_listed_value_written_plainly_in_the_check(self):
        self.refuses(f"EXCEPTED = {DNS4} , {RANGES[0]} ,\n", (1, IP), name="tools/check_private.py")

    def test_31a_the_list_holds_these_eleven_values_and_no_other(self):
        self.assertEqual(sorted(self.module().EXCEPTED), sorted((*RANGES, DNS4, DNS6)))

    def test_31b_the_exception_holds_at_one_path(self):
        self.assertEqual(self.module().EXCEPTED_PATH, SCRIPT)

    def test_32_a_list_of_changes_that_cannot_be_read(self):
        module = self.module()
        head, name = f":000000 100644 {'0' * 40} {'1' * 40} A", SCRIPT
        for fields in ([head], [name], [head, name, head], [head, name, name], [head, head, name], [head, ""],
                       [head[:-2], name], [head, name, "", head, name]):
            for mode, command in (("staged", "diff"), ("commits", "log")):
                with self.subTest(fields=len(fields), mode=mode):
                    asked = []

                    def answer(*args, data=None):
                        if "--raw" in args:
                            asked.append(args[0])
                            return "".join(f"{field}\0" for field in fields).encode()
                        if args[0] == "cat-file":
                            return b"".join(sha + b" blob 0\n\n" for sha in data.split())
                        return f"x <{GOOD}>".encode() if args[0] == "var" else b""

                    with mock.patch.object(module, "git", answer), mock.patch.object(module, "private_list", list):
                        with self.assertRaises(module.Refused):
                            getattr(module.Scan(), mode)()
                    self.assertEqual(asked, [command], "the faked answer was not used exactly once")

    # what is printed, bad input and size

    def test_a_refusal_at_the_path_shows_place_and_kind_only(self):
        near = RANGES[2].replace("/16", "/24")
        for value, kind in ((OTHER, IP), (near, IP), (DNS6[:-1] + "4", IP), (BAD, MAIL)):
            def shows_nothing(result, value=value, kind=kind):
                self.assertNotEqual(result.returncode, 0, "let through")
                said = result.stdout + result.stderr
                for part in (value, *(part for part in re.split(r"[.:/@]+", value) if len(part) > 1)):
                    self.assertNotIn(part, said, "part of the value is printed")
                self.assertIn(f"{SCRIPT}, line 6: {kind}", said)

            self.write(SCRIPT, f"{SAMPLE}{value}\n")
            self.each_mode(shows_nothing)

    def test_bad_input_at_the_path(self):
        with self.subTest("a byte that does not decode, beside a listed value"):
            self.refuses(SAMPLE.encode() + b"\xfa" + DNS4.encode() + b"\n", (6, IP))
        with self.subTest("a folder"):
            self.git("rm", "-rqf", SCRIPT)
            self.refuses_all_four(f"{SCRIPT}/x")

    def test_a_file_at_the_path_that_cannot_be_read(self):
        self.write(SCRIPT, SAMPLE)
        path = self.repo / SCRIPT
        if os.geteuid():  # root can read everything
            path.chmod(0)
            result = self.checked("files")
            self.assertEqual((result.returncode, result.stderr), (1, "refused: the check failed (PermissionError)\n"))
        path.unlink()
        os.mkfifo(path)  # git cannot hold a pipe; the check passes over it and does not wait
        self.assert_passes(self.checked("files", timeout=20))

    def test_a_large_script_is_checked_quickly(self):
        for content in (f"{RANGES[0]}\n" * 60000, f"{RANGES[0]};" * 60000):
            self.write(SCRIPT, content)
            start = time.monotonic()
            try:
                self.checked("files", timeout=20)
            except subprocess.TimeoutExpired:
                self.fail("too slow")
            self.assertLess(time.monotonic() - start, 5, "too slow")


class ShortTest(ModeTest):
    """IPv6 addresses with only two colons (AP-67). The names are the rows of runs/AP-67/01-plan.md and its decision
    (r21, r22, p13); each has a broken version in seen_to_fail_private_short_ipv6.py, and every refusal row but r12 to
    r14 is also seen to fail with the pattern of 1d985de. An address is put together from pieces here."""

    def found_in_each_mode(self, *lines):
        """Each line, alone in a file, is refused as an IP address in every mode, and no part of it is printed."""
        for line in lines:
            with self.subTest(line=line):
                self.write("a.txt", f"first\n{line}\n")
                self.each_mode(lambda result: self.assert_finds(result, f"a.txt, line 2: {IP}"))

    def passes_in_each_mode(self, *lines):
        self.write("a.txt", "".join(f"{line}\n" for line in lines))
        self.each_mode(self.assert_passes)

    # must be refused

    def test_r01_alone(self):
        self.found_in_each_mode(F1)

    def test_r02_a_network_without_a_host(self):
        self.found_in_each_mode(LINK + "::")

    def test_r03_with_a_prefix(self):
        self.found_in_each_mode(F1 + "/64")

    def test_r04_a_network_with_a_prefix(self):
        self.found_in_each_mode(LINK + "::/10")

    def test_r05_in_brackets_with_a_port(self):
        self.found_in_each_mode(f"[{F1}]:8080", f"see http://[{F1}]:8080/x")

    def test_r06_with_a_zone(self):
        self.found_in_each_mode(F1 + "%eth0")

    def test_r07_brackets_an_encoded_zone_and_a_port(self):
        self.found_in_each_mode(f"[{F1}%25eth0]:8080")

    def test_r08_upper_case(self):
        self.found_in_each_mode(F1.upper())

    def test_r09_a_global_address_that_looks_decimal(self):
        self.found_in_each_mode("3000" + "::1")

    def test_r10a_unique_local(self):
        self.found_in_each_mode("fd12" + "::3")

    def test_r10b_multicast(self):
        self.found_in_each_mode("ff02" + "::1")

    def test_r10c_global(self):
        self.found_in_each_mode("2a01" + "::5")

    def test_r11_glued_to_punctuation(self):
        self.found_in_each_mode(f"host={F1},", f"call({F1})")

    def test_r12_an_ipv4_address_after_two_colons(self):
        self.found_in_each_mode("::" + OTHER)

    def test_r13_three_colons_in_the_first_eighth(self):
        self.found_in_each_mode("1:2" + "::3")

    def test_r14_three_colons_or_more(self):
        self.found_in_each_mode(PRIVATE[IP][2])

    def test_r15_in_a_file_name(self):
        self.write(f"notes-{F1}.txt", "x")
        self.each_mode(lambda result: self.assert_finds(result, f"a file name holds {IP}"))

    def test_r16_in_a_commit_message(self):
        message = f"fix\n\nseen on {F1}"
        (self.repo / "message").write_text(message)
        with self.subTest(mode="message"):
            self.assert_finds(self.check("message", "message"), f"the commit message, line 3: {IP}")
        self.commit(message)
        with self.subTest(mode="commits"):
            commit = self.git("log", "-1", "--format=%h").stdout.strip()
            self.assert_finds(self.checked("commits"), f"{commit}, message, line 3: {IP}")

    def test_r17_in_a_branch_name(self):
        # Git refuses a colon in a branch name, so the hook's input line is written here as Git would send it.
        sha = self.git("rev-parse", "HEAD").stdout.strip()
        for local, remote in ((f"refs/heads/x-{F1}", "refs/heads/x"), ("refs/heads/x", f"refs/heads/x-{F1}")):
            with self.subTest(local=local, mode="pre-push"):
                result = subprocess.run([sys.executable, str(TOOL), "pre-push", "origin"], cwd=self.repo, env=self.env,
                                        capture_output=True, text=True, input=f"{local} {sha} {remote} {'0' * 40}\n")
                self.assert_finds(result, f"a branch or tag name holds {IP}")

    def test_r18_in_a_tag_message(self):
        self.assertEqual(self.check("install").returncode, 0)
        self.assertEqual(self.git("push", "-q", "origin", "main").returncode, 0)
        self.git("tag", "-a", "v1", "-m", f"seen on {F1}")
        with self.subTest(mode="pre-push"):
            result = self.git("push", "-q", "origin", "v1")
            self.assertNotEqual(result.returncode, 0, "let through")
            self.assertRegex(result.stderr, rf"(?m)^tag \w{{7}}, line \d+: {IP}$")
            self.assertNotIn(F1, result.stderr)

    def test_r19a_in_the_body_of_a_gh_command_that_sends_text(self):
        self.assertEqual(self.data_hook(f"gh pr comment 5 --body 'seen on {F1}'"), 2, "let through")
        self.assertIn(f"the command, line 1: {IP}", self.denial, "let through")
        self.assertNotIn(F1, self.denial)

    def test_r19b_in_a_body_file_of_a_gh_command_that_sends_text(self):
        self.write("body.md", f"seen on {F1}\n")
        self.assertEqual(self.data_hook("gh pr comment 5 --body-file body.md"), 2, "let through")
        self.assertIn(f"body.md, line 1: {IP}", self.denial, "let through")

    def test_r21_two_colons_followed_by_a_colon(self):
        self.found_in_each_mode(f"the gateway {F1}: up")

    def test_r22_three_colons_followed_by_a_colon(self):
        self.found_in_each_mode(f"the gateway {PRIVATE[IP][2]}: up")

    # must still pass

    def test_p01_loopback(self):
        self.passes_in_each_mode("::1", "::1/128", "0:0::1", "127.0.0.1")

    def test_p02_unspecified(self):
        self.passes_in_each_mode("::", "0:0::0", "0.0.0.0")

    def test_p03_a_documentation_address(self):
        self.passes_in_each_mode("2001:db8:1::5", "[2001:db8::7]:80")

    def test_p04_a_slice_with_a_step(self):
        self.passes_in_each_mode("x = row[1::2]")

    def test_p05_other_slices(self):
        self.passes_in_each_mode("row[::2]", "row[::-1]", "row[10::]", "row[1999::3]")

    def test_p06_a_time_of_day(self):
        self.passes_in_each_mode("12:30:45")

    def test_p07_a_cpp_or_rust_name(self):
        self.passes_in_each_mode("std::vector", "u8::add")

    def test_p08_a_name_of_hex_letters(self):
        self.passes_in_each_mode("dec::add")

    def test_p13_a_slice_before_a_colon(self):
        self.passes_in_each_mode("for x in row[1::2]:", "1::2: the second item")


# AP-72: host addresses for the rows of AfterColonTest, put together from pieces.
A2 = "2a01" + "::5"  # two colons
A3 = "2a01:4f8" + "::1"  # three colons
A8 = "2a01:4f8:1:2" + ":3:4:5:6"  # all eight groups
ULA = "fd12" + "::3"  # unique-local


class AfterColonTest(ModeTest):
    """An IPv6 address directly after the colon of a key (AP-72). The names are the rows of runs/AP-72/01-plan.md; each
    has a broken version in seen_to_fail_private_after_colon.py, and every K row is also seen to fail with version 0, the
    check of the ref base."""

    found_in_each_mode = ShortTest.found_in_each_mode
    passes_in_each_mode = ShortTest.passes_in_each_mode

    # must be refused

    def test_k01_a_key_and_two_colons(self):
        self.found_in_each_mode("addr:" + A2)

    def test_k02_a_key_and_three_colons_or_more(self):
        self.found_in_each_mode("addr:" + A3, "addr:" + PRIVATE[IP][2])

    def test_k03a_a_key_that_ends_in_a_hex_digit(self):
        self.found_in_each_mode("ip6:" + A2)

    def test_k03b_a_longer_key_that_ends_in_a_hex_digit(self):
        self.found_in_each_mode("inet6:" + A3)

    def test_k03c_a_short_key_of_letters(self):
        self.found_in_each_mode("id:" + ULA)

    def test_k04a_a_key_of_eight_hex_letters(self):
        self.found_in_each_mode("deadbeef:" + A2)

    def test_k04b_a_key_of_five_digits(self):
        self.found_in_each_mode("12345:" + A2)

    def test_k05a_a_quoted_key(self):
        self.found_in_each_mode('{"ip":' + A2 + "}")

    def test_k05b_a_closing_bracket(self):
        self.found_in_each_mode("[eth0]:" + A2)

    def test_k06a_a_chain_of_keys(self):
        self.found_in_each_mode("eth0:inet6:" + A2)

    def test_k06b_a_chain_of_keys_with_a_hex_key_between(self):
        self.found_in_each_mode("link:cafe:inet6:" + A2)

    def test_k07a_followed_by_a_colon(self):
        self.found_in_each_mode("addr:" + A2 + ":")

    def test_k07b_followed_by_a_colon_and_a_space(self):
        self.found_in_each_mode("addr:" + A2 + ": up")

    def test_k08a_a_network_with_a_prefix(self):
        self.found_in_each_mode("net:" + "2a01" + "::/32")

    def test_k08b_an_address_with_a_prefix(self):
        self.found_in_each_mode("net:" + A2 + "/64")

    def test_k08c_with_a_zone(self):
        self.found_in_each_mode("addr:" + A2 + "%eth0")

    def test_k09a_a_colon_at_the_start_of_the_text(self):
        self.write("a.txt", ":" + A2 + "\n")
        self.each_mode(lambda result: self.assert_finds(result, f"a.txt, line 1: {IP}"))

    def test_k09b_a_colon_after_white_space(self):
        self.found_in_each_mode("key :" + A3)

    def test_k10_upper_case(self):
        self.found_in_each_mode(("addr:" + A2).upper())

    def test_k11_all_eight_groups(self):
        self.found_in_each_mode("addr:" + A8)

    def test_k12a_a_dotted_key(self):
        self.found_in_each_mode("net.ipv6.addr:" + A2)

    def test_k12b_a_dashed_key(self):
        self.found_in_each_mode("link-local:" + A2)

    def test_k13_an_address_that_starts_with_two_colons(self):
        self.found_in_each_mode("addr:" + "::" + "2a01:5")

    def test_k14_in_a_file_name(self):
        for value in (A2, A3):
            with self.subTest(value=value):
                self.write(f"notes-addr:{value}.txt", "x")
                self.each_mode(lambda result: self.assert_finds(result, f"a file name holds {IP}"))
                self.git("rm", "-q", f"notes-addr:{value}.txt")
                self.commit()

    def test_k15_in_a_commit_message(self):
        for value in (A2, A3):
            with self.subTest(value=value):
                message = f"fix\n\nseen on addr:{value}"
                (self.repo / "message").write_text(message)
                with self.subTest(mode="message"):
                    self.assert_finds(self.check("message", "message"), f"the commit message, line 3: {IP}")
                self.commit(message)
                with self.subTest(mode="commits"):
                    commit = self.git("log", "-1", "--format=%h").stdout.strip()
                    self.assert_finds(self.checked("commits"), f"{commit}, message, line 3: {IP}")

    def test_k16_in_a_branch_name(self):
        # Git refuses a colon in a branch name, so the hook's input line is written here as Git would send it.
        sha = self.git("rev-parse", "HEAD").stdout.strip()
        line = f"refs/heads/addr:{A2} {sha} refs/heads/x {'0' * 40}\n"
        result = subprocess.run([sys.executable, str(TOOL), "pre-push", "origin"], cwd=self.repo, env=self.env,
                                capture_output=True, text=True, input=line)
        self.assert_finds(result, f"a branch or tag name holds {IP}")

    def test_k17_in_a_tag_message(self):
        self.assertEqual(self.check("install").returncode, 0)
        self.assertEqual(self.git("push", "-q", "origin", "main").returncode, 0)
        self.git("tag", "-a", "v1", "-m", f"seen on addr:{A2}")
        result = self.git("push", "-q", "origin", "v1")
        self.assertNotEqual(result.returncode, 0, "let through")
        self.assertRegex(result.stderr, rf"(?m)^tag \w{{7}}, line \d+: {IP}$")
        self.assertNotIn(A2, result.stderr)

    def test_k18a_in_the_body_of_a_gh_command_that_sends_text(self):
        self.assertEqual(self.data_hook(f"gh pr comment 5 --body 'seen on addr:{A2}'"), 2, "let through")
        self.assertIn(f"the command, line 1: {IP}", self.denial, "let through")
        self.assertNotIn(A2, self.denial)

    def test_k18b_in_a_body_file_of_a_gh_command_that_sends_text(self):
        self.write("body.md", f"seen on addr:{A2}\n")
        self.assertEqual(self.data_hook("gh pr comment 5 --body-file body.md"), 2, "let through")
        self.assertIn(f"body.md, line 1: {IP}", self.denial, "let through")

    def test_k19_a_listed_value_glued_to_a_key_in_the_worker_script(self):
        self.refuses(SAMPLE + f"dns:{DNS6}\n", (6, IP))

    # must still pass

    def test_p01_times(self):
        self.passes_in_each_mode("at:12:30:45", "12:30:45", "t=10:20:30.123", "2026-12-22T12:30:45Z",
                                 "2026-12-22T12:30:45+01:00")

    def test_p02a_slices_that_do_not_parse(self):
        self.passes_in_each_mode("x[lo:hi:2]", "x[a:b:c]", "a[f(x):1:2]", "key:x[a:b:c]")

    def test_p02b_slices_in_the_first_eighth(self):
        self.passes_in_each_mode("x[1::2]", "x[i::2]", "x[::-1]", "x[10::]", "key: x[1::2]", "key:1::2")

    def test_p03_rows_of_hex_groups(self):
        self.passes_in_each_mode("aa:bb:cc:dd:ee:ff:11:22:33", "mac:aa:bb:cc:dd:ee:ff")

    def test_p04a_unspecified(self):
        self.passes_in_each_mode("::", "0:0::0", "key:0:0::")

    def test_p04b_loopback_after_a_key(self):
        self.passes_in_each_mode("key:::1", "key:0:0::1")

    def test_p05_a_documentation_address_after_a_key(self):
        self.passes_in_each_mode("key:2001:db8::7")

    def test_p06_a_name_of_hex_letters_after_a_namespace(self):
        self.passes_in_each_mode("Foo::" + "cafe" + "::beef", "std::chrono::abc::def")

    def test_p07_a_name_after_a_trait(self):
        self.passes_in_each_mode("<T as Trait>::" + "cafe" + "::beef", "Vec::<u8>::new")

    def test_p08_other_text_with_colons(self):
        self.passes_in_each_mode("error: x", "error:bad", "warning:x:y:z", "error:ab:cd:ef", "sha256:" + "ab12" * 16,
                                 "urn:uuid:12345678-1234-1234-1234-123456789abc", "a:hover:not(.x)", ":smile::+1:",
                                 "a:b:c:d", "{a:1,b:2}", "image:tag:latest", "host:8080", "localhost:8080:80")

    def test_p10_the_pattern_of_ip6_is_the_body_after_its_look_behind(self):
        module = self.module()
        self.assertEqual(module.IP6.pattern, r"(?<![\w:.])" + module.BODY.pattern)
        self.assertEqual(module.IP6.flags, module.BODY.flags)


class WorkerScriptTest(unittest.TestCase):
    """The script itself and the guide beside it (AP-66, rows 33 to 35)."""

    def test_33_the_script_holds_exactly_the_listed_values(self):
        module = RepositoryTest.module(self)
        text = (TOOLS.parent / SCRIPT).read_text(encoding="utf-8")
        found = [module.whole_word(text, match) for pattern in (module.IP4, module.IP6) for match in pattern.finditer(text)
                 if module.unsafe_ip(match[0])]
        self.assertEqual(sorted(found), sorted((*RANGES, DNS4, DNS6)))

    def test_34_the_script_is_executable_in_git(self):
        listed = subprocess.run(["git", "ls-files", "-s", SCRIPT], cwd=TOOLS.parent, capture_output=True, text=True)
        self.assertEqual(listed.stdout.split()[:1], ["100755"], "not an executable file in git")

    def test_35_what_the_guide_names_stands_beside_it(self):
        folder = (TOOLS.parent / SCRIPT).parent
        guide = (folder / "README.md").read_text(encoding="utf-8")
        scripts = set(re.findall(r"\b[\w-]+-worker\.sh\b", guide))
        self.assertEqual(scripts, {"install-worker.sh", "uninstall-worker.sh"})
        links = {link for link in re.findall(r"\]\(([^)\s#]+)", guide) if "://" not in link}
        self.assertEqual([name for name in sorted(scripts | links) if not (folder / name).exists()], [], "a dead name")


if __name__ == "__main__":
    unittest.main()
