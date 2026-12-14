#!/usr/bin/env python3
"""PreToolUse hook: GitHub writes the merge commit with the account's own address unless told otherwise.

Denies a merge command that does not name a no-reply author address. Exit code 2 denies the call. The command is
split the way a shell splits it, so that a comment or the next command cannot vouch for a merge.
"""
import json
import re
import shlex
import sys

NO_REPLY = re.compile(r"[\w+-]+@users\.noreply\.github\.com")
OPERATORS = "();<>|&`\n"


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
        names = [word.rsplit("/", 1)[-1] for word in words]
        if "gh" not in names:
            continue
        rest = words[names.index("gh") + 1:]
        if "api" in rest and any(re.search(r"/merges?$|mergePullRequest", word) for word in rest):
            return True
        if ("pr", "merge") in zip(rest, rest[1:]) and not {"--help", "--disable-auto"} & set(rest):
            addresses = [after for word, after in zip(rest, rest[1:] + [""]) if word in ("-A", "--author-email")]
            addresses += [word.split("=", 1)[1] for word in rest if word.startswith("--author-email=")]
            if not addresses or not all(NO_REPLY.fullmatch(address) for address in addresses):
                return True
    return False


try:
    denied = unsafe(json.load(sys.stdin).get("tool_input", {}).get("command", ""))
except Exception:  # any exit code other than 2 would let the call through
    denied = True
if denied:
    print("Denied: a merge needs --author-email with the no-reply address from `git config user.email`, written out. "
          "Use `gh pr merge`, not `gh api`. To write about merges in a file, use the file tools.", file=sys.stderr)
    sys.exit(2)
