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
    "an IP address": ["192.168" + ".1.20", "8.8" + ".8.8", "2a01:4f8" + ":1:2::1"],
    "a phone number": ["+49 151 " + "2345 6789", "+1 (415) " + "555-0132"],
    "a value from the private list": [LISTED, "jane q sample", "see JANE-Q-SAMPLE.md", "janeqsample", "0151 23 45 67 89",
                                      "Grüner Weg"],
}
HARMLESS = [GOOD, "noreply@anthropic.com", "someone@example.com", "git@github.com:a/b.git", "npm i left-pad@1.2.3",
            "/home/<name>/work", "/home/runner/work", "https://example.org/home/page", "127.0.0.1", "0.0.0.0:80",
            "192.0.2.7", "version 1.2.3", "::1", "std::vector", "12:30:45", "+2026-12-14 12:30:45", "@@ -1,20 +1,20 @@",
            "tokens_out: total 50524", "token: ${{ secrets.GITHUB_TOKEN }}", "password = os.environ['PASSWORD']",
            "the secret: never print it", "Jane Sample", "commit: " + "0a1b2c3d" * 5]


class PrivateTest(unittest.TestCase):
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

    def module(self):
        spec = importlib.util.spec_from_file_location("check_private", TOOL)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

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

    def data_hook(self, command, tool="Bash", **given):
        if command is not None:
            given["command"] = command
        result = subprocess.run([sys.executable, str(DATA_HOOK)], capture_output=True, text=True, env=self.env,
                                input=json.dumps({"tool_name": tool, "cwd": str(self.repo), "tool_input": given}))
        self.assert_silent(result.stderr)
        self.denial = result.stderr
        return result.returncode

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


if __name__ == "__main__":
    unittest.main()
