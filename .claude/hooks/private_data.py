#!/usr/bin/env python3
"""PreToolUse hook: nothing private leaves through a GitHub command, and the private list is not read.

- A `gh` command that is not known only to read must be alone and written out in full. Its text and every file it
  names go through tools/check_private.py. It is denied when a part of it comes from a variable, another command,
  standard input, an editor or a file that cannot be read.
- A `gh` command that is not in READS or SENDS is denied, so an alias or an extension is of no use.
- `gh` commands that print a token, and calls of GitHub's API without `gh`, are denied.
- `git` may not skip its hooks, which check each commit and each push. Only the commands in GIT_COMMANDS pass, so an
  alias is of no use wherever it was set, and no command may name a variable that gives git other settings.
- No tool may name the directory of the maintainer's private list.
- No tool may name the folder where gh keeps its login token as plain text, the variable GH_CONFIG_DIR that moves it,
  or the token file's name; `gh auth status` still shows the login, without the token (AP-34).

Exit code 2 denies the call. A denial never repeats the command or what was found in it.

Its job is to stop mistakes: a command that an agent could write in normal work. A command that makes sense only as a
way around this hook is outside its job, because a shell text can always be written in one more way. What stops that
is an agent without the access (AP-4, AP-8); see docs/decisions/2026-12-14-what-the-command-hook-is-for.md.

It also does not see changed or deleted git hooks, a clone that has none, what a script, a shell
alias or another program sends or reads, a command, a variable or a path whose name is put together from pieces, a
search through the whole home directory (for the private list or for a token's content), or text sent with a tool other
than the shell. A token that is printed anyway and then committed or sent with gh is found by tools/check_private.py.
Text written about these commands can be denied as well; use the file tools for it.
"""
import json
import re
import signal
import sys
from pathlib import Path

HOOKS = Path(__file__).resolve().parent
# A hook that runs into its timeout in settings.json denies nothing, so this one gives up earlier and denies.
TIME_LIMIT = 30
SIZE_LIMIT = 10_000_000  # bytes, of all files that a command names
READS = {
    "pr": {"view", "list", "status", "checks", "diff", "checkout"},
    "issue": {"view", "list", "status"},
    "run": {"view", "list", "watch", "download", "rerun", "cancel"},
    "workflow": {"view", "list"},
    "repo": {"view", "list", "clone"},
    "release": {"view", "list", "download"},
    "gist": {"view", "list", "clone"},
    "label": {"list"}, "ruleset": {"list", "view", "check"}, "cache": {"list"}, "secret": {"list"},
    "variable": {"list", "get"}, "auth": {"status"}, "search": None, "status": None, "browse": None, "help": None,
    "version": None, "--version": None,
}
SENDS = {"api", "org", "project", "discussion"}  # and those in READS, when they do more than read
# Words that run the command that follows them.
PREFIXES = {"env", "sudo", "command", "exec", "nohup", "time", "timeout", "xargs", "nice", "find", "watch", "then", "do",
            "else", "if", "elif", "while", "until", "!", "{", "builtin", "noglob", "stdbuf", "setsid"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "fish", "eval", "ssh", "su"} | PREFIXES
# Git commands that pass. One that is missing here is denied: add it when it neither sends anything nor skips the hooks.
GIT_COMMANDS = set("""
    add am apply archive bisect blame branch cat-file check-attr check-ignore check-ref-format checkout cherry
    cherry-pick clean clone commit commit-tree config count-objects describe diff diff-files diff-index diff-tree fetch
    for-each-ref format-patch fsck gc grep hash-object help init log ls-files ls-remote ls-tree maintenance merge
    merge-base merge-file merge-tree mv name-rev notes prune pull push range-diff read-tree rebase reflog remote repack
    reset restore rev-list rev-parse revert rm shortlog show show-branch show-ref sparse-checkout stash status
    stripspace submodule switch symbolic-ref tag update-index update-ref var verify-commit verify-pack verify-tag
    version worktree write-tree""".split())
GIT_RUNS_OTHERS = {"rebase", "bisect", "submodule"}  # these take a command to run as an argument
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env",
                          "--attr-source"}
# Variables that make git use other settings, other hooks or other programs.
GIT_SETTINGS = re.compile(r"GIT_(CONFIG|DIR|COMMON_DIR|EXEC_PATH|TEMPLATE_DIR)|(?<![\w$])HOME\+?=")
# An option that the shell puts together: $'-n', --no-$X, ${X:--n}.
BUILT_OPTION = re.compile(r"\$-|-[\w-]*\$[\w{]|\$\{\w+:?[-+=]-")
ASSIGNMENT = re.compile(r"\w+\+?=")
FILE_OPTIONS = {"--body-file", "--notes-file", "--input", "--template"}
BODY = {"-b", "--body", "-F", "--body-file", "-f", "--fill", "--fill-first", "--fill-verbose"}
# Its name, the folder it is in, and a pattern or a variable in the part of a path that leads to it.
PRIVATE_LIST = re.compile(r"agent-percent-private|\.config/*(?=$|[\s;|&)<>])|\.config/+[^\s/]*[*?\[{$]|"
                          r"(?:~|\$HOME|\$\{HOME\})/+[^\s/]*[*?\[{$]|(?:^|[\s/=:])\.c[^\s/]*[*?\[{$][^\s/]*/|"
                          r"XDG_CONFIG_HOME|AGENT_PERCENT_PRIVATE")
# The folder where gh keeps its login token as plain text, the variable that moves it, and the file's name (AP-34).
GH_LOGIN = re.compile(r"\.config/+gh(?![\w.-])|GH_CONFIG_DIR|(?<![\w.-])hosts\.ya?ml(?![\w.-])")


def expands(text):
    """True when the shell would replace a part of the text: a variable, a command, a file pattern."""
    quote, i = "", 0
    while i < len(text):
        char, after = text[i], text[i + 1:i + 2]
        if quote == "'":
            quote = "" if char == "'" else quote
        elif char == "\\":
            i += 1
        elif char == '"' or (char == "'" and not quote):
            quote = "" if quote else char
        elif char == "`" or (char == "$" and re.match(r"[\w({@*#?!$'\"-]", after) and not (quote and after in "'\"")):
            return True
        elif not quote and (char in "*?[{" or (char == "~" and (i == 0 or text[i - 1] in " \t=:"))):
            return True
        i += 1
    return False


def program(words):
    """(name, arguments) of a simple command, past assignments and words like `env` or `timeout 5`."""
    position = 0
    while position < len(words) and ASSIGNMENT.match(words[position]):
        position += 1
    if position == len(words):
        return "", []
    if words[position].rsplit("/", 1)[-1] in PREFIXES:
        for later in range(position + 1, len(words)):
            if words[later].rsplit("/", 1)[-1] in ("gh", "git", "curl", "wget") or words[later][:1] == "$":
                position = later
                break
    return words[position].rsplit("/", 1)[-1], words[position + 1:]


def git_command(args):
    """The git command among the arguments of `git`, past the options before it."""
    rest = iter(args)
    for word in rest:
        if word in GIT_OPTIONS_WITH_VALUE:
            next(rest, None)
        elif not word.startswith("-"):
            return word
    return None


def git_problem(args):
    """A git command that is not known, or that switches the git hooks off."""
    command = git_command(args)
    if command is not None and command not in GIT_COMMANDS:
        return "this is not a git command that the hook knows (GIT_COMMANDS); a git alias is not used"
    if any(BUILT_OPTION.match(word) for word in args):
        return "write the options of git out, without $"
    if any(word.startswith("--exec-path=") for word in args):
        return "git uses its own programs"
    if command in GIT_RUNS_OTHERS and "git" in args:
        problem = git_problem(args[args.index("git") + 1:])
        if problem:
            return problem
    for before, word in zip([""] + args, args):
        sets = before in ("-c", "--config-env") or word.startswith("--config-env=") or "config" in args
        if sets and re.match(r"(--config-env=)?(alias|include(if)?)\.", word, re.I):
            return "git aliases and included settings can hide what a command does; write the command out"
        if word.startswith("--no-veri") or (not re.search(r"\s", word) and "hookspath" in word.lower()):
            return "the git hooks check every commit and push and are not switched off"
    if "commit" in args and any(re.match(r"-[aepqsvzio]*n", word) for word in args[args.index("commit"):]):
        return "the git hooks check every commit and push and are not switched off"
    return None


def gh_words(args):
    """The arguments of `gh` that are not options."""
    words, rest = [], iter(args)
    for word in rest:
        if word in ("-R", "--repo", "--hostname"):
            next(rest, None)
        elif not word.startswith("-") or word == "--version":
            words.append(word)
    return words


def reads_only(args):
    """True when a `gh` command is known to send no text."""
    words = gh_words(args)
    if not words or (args[-1] in ("--help", "-h") and len(args) <= 3):
        return True
    if words[0] == "api":
        return not any(re.match(r"-[fF]|--(raw-)?field|--input", word) for word in args)
    known = READS.get(words[0], set())
    return known is None or words[1:2] == [] or words[1] in known


def files_named(args, folder):
    """Every file the arguments name; raises when one that must be there is not."""
    files = []
    for position, word in enumerate(args):
        option, _, value = word.partition("=")
        must = None
        if option in FILE_OPTIONS or (word[:2] in ("-F", "-T") and args[0] != "api"):
            if word in FILE_OPTIONS or len(word) == 2:
                must = (args[position + 1:position + 2] or [""])[0]
            else:
                must = value if option in FILE_OPTIONS else word[2:].removeprefix("=")
        elif re.search(r"(^|=)@", word):  # gh api -F body=@file
            must = re.split(r"(?:^|=)@", word, maxsplit=1)[1]
        if must is not None:
            path = folder / must
            if must == "-" or not path.is_file():
                raise FileNotFoundError
            files.append(path)
        for text in {word, value, word[2:] if word[:1] == "-" else ""}:
            if text and len(text) < 4096 and "\n" not in text and (folder / text).is_file():
                files.append(folder / text)
    return list(dict.fromkeys(files))


def gh_problem(args, text, alone, folder):
    if args[:2] == ["auth", "token"] or ("auth" in args and any(re.match(r"-\w*t|--show-t", word) for word in args)):
        return "this would print a token"
    if any(word not in READS and word not in SENDS for word in gh_words(args)[:1]):
        return "this is not a gh command that the hook knows (READS, SENDS); aliases and extensions are not used"
    if reads_only(args):
        return None
    if not alone or expands(text):
        return ("a command that sends text to GitHub runs alone and is written out: no other command, pipe, variable, "
                "file pattern or $(...). Put a long text in a file and name it with --body-file")
    if "-" in args or any(word in ("-e", "--editor", "-w", "--web") for word in args):
        return "the text to send cannot be read from standard input, an editor or the browser"
    words = [word for word in args if not word.startswith("-")]
    if ({"pr", "issue"} & set(words)) and ({"create", "comment"} & set(words)) and "delete" not in words:
        if not any(word.partition("=")[0] in BODY or re.match(r"-[bF].", word) for word in args):
            return "there is no text to check; give it with --body or --body-file"
    try:
        files = files_named(args, folder)
        sys.path.insert(0, str(HOOKS.parent.parent / "tools"))
        from check_private import Refused, Scan
        try:
            scan = Scan()
        except Refused as error:
            return str(error)
        scan.text("the command", text)
        scan.text("the command", "\n".join(args))
        if sum(path.stat().st_size for path in files) > SIZE_LIMIT:
            return f"the files are larger than {SIZE_LIMIT // 1_000_000} MB together, too large to be checked here"
        for path in files:
            scan.content(path.name, path.read_bytes())
    except TimeoutError:  # it is an OSError too, but not about a file
        raise
    except OSError:
        return "a file that the command names cannot be read"
    if scan.problems:
        return "something private would be published: " + "; ".join(dict.fromkeys(scan.problems))
    return None


def command_problem(text, folder, outermost=True):
    """Why a shell text is denied, or None."""
    from merge_email import commands
    try:
        found = [words for words in commands(text) if words]
    except ValueError:  # unbalanced quotes, often a text for a file: only what is plainly there
        if re.search(r"\bgh\s+(-\S+\s+)*(pr|issue|api|release|gist|auth)\b|--no-veri|hookspath", text, re.I):
            return "the command cannot be read because its quotes do not match"
        return None
    for words in found:
        name, args = program(words)
        if any(ASSIGNMENT.match(word) and re.search(r"=(.*\s)?--no-veri", word, re.S) for word in words):
            return "the git hooks check every commit and push and are not switched off"
        shell = any(word.rsplit("/", 1)[-1] in SHELLS for word in words) or (
            name == "git" and git_command(args) in GIT_RUNS_OTHERS)
        for word in words:
            # A quoted argument can hold a command: bash -c '...', "$(...)".
            if word != text and (re.search(r"\$\(|`", word) or (shell and re.search(r"\s", word))):
                inside = re.search(r"\$\((.*)\)|`(.*)`", word, re.S)
                inner = re.sub(r"^(--exec=|-x)", "", word) if shell else inside and (inside[1] or inside[2])
                problem = command_problem(inner, folder, False) if inner else None
                if problem and name != "gh":
                    return problem
        problem = None
        if name == "gh":
            problem = gh_problem(args, text, outermost and len(found) == 1 and words[0] == "gh", folder)
        elif name == "git":
            problem = git_problem(args)
        elif name in ("curl", "wget", "http", "https", "xh") and re.search(
                r"(api|uploads)\.github\.com", " ".join(args), re.I):
            problem = "GitHub's API is used with gh, so that what is sent can be checked"
        elif name.startswith("$") and {"pr", "issue", "api", "release", "gist"} & set(args[:4]):
            problem = "write the name of the command out"
        if problem:
            return problem
    return None


def problem_of(call):
    tool, given = call.get("tool_name"), call.get("tool_input", {})
    named = [given.get(name) for name in ("file_path", "path", "notebook_path", "glob")]
    if tool == "Glob":
        named.append(given.get("pattern"))
    if tool == "Bash":
        named = [re.sub(r"[\"'\\]", "", given["command"])]
    if any(GH_LOGIN.search(str(text)) for text in named if text):
        return "the GitHub login's token is not read by an agent; gh auth status shows the login without it"
    if any(PRIVATE_LIST.search(str(text)) for text in named if text):
        return "the private list is the maintainer's alone"
    if tool == "Bash" and GIT_SETTINGS.search(named[0]):
        return "no command names a variable that gives git other settings (GIT_CONFIG, GIT_DIR, HOME and the like)"
    if tool == "Bash":
        return command_problem(given["command"], Path(call.get("cwd") or "."))
    return None


def give_up(*_):
    raise TimeoutError


def main():
    try:
        signal.signal(signal.SIGALRM, give_up)
        signal.alarm(TIME_LIMIT)
        sys.path.insert(0, str(HOOKS))
        problem = problem_of(json.load(sys.stdin))
    except BaseException as error:  # any exit code other than 2 would let the call through
        problem = f"the command cannot be checked ({type(error).__name__})"
    signal.alarm(0)
    if problem:
        print(f"Denied: {problem}. To write about such commands in a file, use the file tools.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
