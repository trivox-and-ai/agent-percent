#!/usr/bin/env python3
"""PreToolUse hook: GitHub writes the merge commit with the account's own address unless told otherwise.

Denies a merge command that does not name a no-reply author address. Exit code 2 denies the call. The command is
split the way a shell splits it, so that a comment or the next command cannot vouch for a merge, and a merge passes
only when every option in it is known here.

This stops mistakes. It cannot see a merge inside a script, an alias or a file that the command names.
"""
import json
import re
import shlex
import sys

NO_REPLY = re.compile(r"[\w+-]+@users\.noreply\.github\.com")
OPERATORS = "();<>|&`\n"
PR_COMMANDS = {"checkout", "checks", "close", "comment", "create", "diff", "edit", "list", "lock", "merge", "ready",
               "reopen", "review", "revert", "status", "unlock", "update-branch", "view"}
ADDRESS = {"-A", "--author-email"}
WITH_VALUE = ADDRESS | {"-R", "--repo", "-b", "--body", "-F", "--body-file", "-t", "--subject", "--match-head-commit"}
ALONE = {"-m", "--merge", "-s", "--squash", "-r", "--rebase", "-d", "--delete-branch", "--auto"}


def commands(text):
    """The simple commands of a shell text, each a list of words, without comments."""
    lexer = shlex.shlex(text.replace("\\\n", " "), posix=True, punctuation_chars=OPERATORS)
    lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t\r", True, ""
    words, comment = [], False
    for word in lexer:
        if word and set(word) <= set(OPERATORS):
            if not comment or "\n" in word:
                yield words
                words, comment = [], False
        elif comment or word.startswith("#"):
            comment = True
        else:
            words.append(word)
    yield words


def names_no_reply(words):
    """True when all options of a merge are known and its author address is a no-reply address."""
    addresses, words = [], iter(words)
    for word in words:
        name, equals, value = word.partition("=")
        if name in WITH_VALUE:
            value = value if equals else next(words, "")
            if name in ADDRESS:
                addresses.append(value)
        elif word.startswith("-") and word not in ALONE:
            return False
    return bool(addresses) and all(NO_REPLY.fullmatch(address) for address in addresses)


def unsafe(text):
    """True when the text holds a merge that does not name a no-reply address."""
    try:
        found = list(commands(text))
    except ValueError:  # unbalanced quotes: nothing here can vouch for a merge
        return bool(re.search(r"\bgh\b.*\bmerge", text, re.S))
    for words in found:
        # A quoted argument can be a command itself: bash -c '...', "$(...)".
        if any(re.search(r"\s", word) and word != text and unsafe(word) for word in words):
            return True
        # A variable in place of the command word may be gh.
        start = next((i for i, word in enumerate(words) if word.rsplit("/", 1)[-1] == "gh" or word[:1] == "$"), None)
        if start is None:
            continue
        rest = words[start + 1:]
        if "api" in rest and any(re.search(r"/merges?$|mergePullRequest", word) for word in rest):
            return True
        if "pr" not in rest:
            continue
        options = rest[:rest.index("pr")] + rest[rest.index("pr") + 1:]
        command = next((word for word in options if word in PR_COMMANDS), None)
        if command == "merge" and options != ["merge", "--help"]:
            options.remove("merge")
            if not names_no_reply(options):
                return True
    return False


def main():
    try:
        denied = unsafe(json.load(sys.stdin).get("tool_input", {}).get("command", ""))
    except Exception:  # any exit code other than 2 would let the call through
        denied = True
    if denied:
        print("Denied: a merge needs --author-email with the no-reply address from `git config user.email`, written "
              "out. Use `gh pr merge`, not `gh api`. To write about merges in a file, use the file tools.",
              file=sys.stderr)
    return 2 if denied else 0


if __name__ == "__main__":
    sys.exit(main())
