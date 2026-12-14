#!/usr/bin/env python3
"""PreToolUse hook: GitHub writes the merge commit with the account's own address unless told otherwise.

Denies a merge command that does not name a no-reply author address. Exit code 2 denies the call.
"""
import json
import re
import sys

MERGE = re.compile(r"\bgh\b[^\n;|&]*\bpr\s+merge\b|\bgh\s+api\b[^\n;|&]*(/merges?\b|mergePullRequest)")
SAFE = re.compile(r"(--author-email|-A)[ =]['\"]?[\w+-]+@users\.noreply\.github\.com\b")

command = json.load(sys.stdin).get("tool_input", {}).get("command", "").replace("\\\n", " ")
# Each merge needs its own address, so every command in a chain is looked at separately.
for part in re.split(r"\n|;|&&|\|\|?", command):
    if MERGE.search(part) and not re.search(r"--(help|disable-auto)\b", part) and not SAFE.search(part):
        print("Denied: a merge needs --author-email with the no-reply address from `git config user.email`. "
              "Use `gh pr merge`, not `gh api`.", file=sys.stderr)
        sys.exit(2)
