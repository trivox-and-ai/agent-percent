#!/usr/bin/env python3
"""Refuse commits that would publish a personal email address.

Looks at the author, the committer and the message of each commit. Only no-reply addresses pass. An address that
does not pass is never printed: this output can end up in a public log.
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ALLOWED = re.compile(r"([\w+-]+(\[bot\])?@users\.noreply\.github\.com|noreply@github\.com|noreply@anthropic\.com)", re.I)
ADDRESS = re.compile(r"[\w.+\[\]-]+@[\w-]+(?:\.[\w-]+)+")
MARK = "# installed by tools/check_emails.py"
HOOKS = {"pre-commit": "identity", "pre-push": "pre-push"}


def git(*args):
    result = subprocess.run(["git", *args], capture_output=True, text=True, errors="replace")
    if result.returncode:
        sys.exit(f"refused: git {args[0]} failed, so the addresses cannot be checked")
    return result.stdout


def check_commits(*revisions):
    """Problems in the commits that `git log <revisions>` selects."""
    problems = []
    for entry in git("log", "-z", "--format=%h%n%ae%n%ce%n%B", *revisions, "--").split("\0"):
        if not entry.strip():
            continue
        commit, author, committer, message = (entry.lstrip("\n").split("\n", 3) + [""])[:4]
        for place, address in (("author", author), ("committer", committer)):
            if not ALLOWED.fullmatch(address):
                problems.append(f"{commit}: the {place} address is not a no-reply address")
        if any(not ALLOWED.fullmatch(address) for address in ADDRESS.findall(message)):
            problems.append(f"{commit}: the message contains an email address")
    return problems


def check_identity():
    """Problems in the identity the next commit would get."""
    problems = []
    for name in ("author", "committer"):
        found = re.search(r"<(.*)>", git("var", f"GIT_{name.upper()}_IDENT"))
        if not found or not ALLOWED.fullmatch(found[1]):
            problems.append(f"the {name} address is not a no-reply address; set user.email for this repository")
    return problems


def check_push(lines, remote):
    """Problems in what a push would publish for the first time (pre-push hook input)."""
    problems = []
    for line in lines:
        _, local, _, _ = line.split()
        if set(local) != {"0"}:
            problems += check_commits(local, "--not", f"--remotes={remote}")
    return problems


def install():
    """Copy this file beside the git hooks, so that it works on every branch."""
    folder = Path(git("rev-parse", "--path-format=absolute", "--git-path", "hooks").strip())
    folder.mkdir(parents=True, exist_ok=True)
    for hook in HOOKS:
        path = folder / hook
        if path.exists() and MARK not in path.read_text(encoding="utf-8"):
            sys.exit(f"refused: there is already another {hook} hook")
    shutil.copy(__file__, folder / "check_emails.py")
    for hook, command in HOOKS.items():
        path = folder / hook
        path.write_text(f'#!/bin/sh\n{MARK}\nexec python3 "$(dirname "$0")/check_emails.py" {command} "$@"\n',
                        encoding="utf-8")
        path.chmod(0o755)
    print("installed: pre-commit and pre-push")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--self-test", action="store_true", help="run the tests of this tool")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("commits", help="check the commits of a range").add_argument("revisions", nargs="+")
    commands.add_parser("identity", help="check who the next commit would be from (pre-commit hook)")
    push = commands.add_parser("pre-push", help="check what a push would publish (pre-push hook)")
    push.add_argument("remote")
    push.add_argument("url", nargs="?")
    commands.add_parser("install", help="install the two git hooks in this clone")
    args = parser.parse_args()
    if args.self_test:
        return subprocess.call([sys.executable, "-m", "unittest", "discover", "-s",
                                str(Path(__file__).resolve().parent / "tests"), "-p", "test_check_emails.py"])
    if args.command == "install":
        return install()
    if args.command == "commits":
        problems = check_commits(*args.revisions)
    elif args.command == "identity":
        problems = check_identity()
    elif args.command == "pre-push":
        problems = check_push(sys.stdin, args.remote)
    else:
        parser.error("a command is needed")
    if problems:
        print("refused: a personal address would be published\n" + "\n".join(problems), file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
