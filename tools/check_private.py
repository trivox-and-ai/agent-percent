#!/usr/bin/env python3
"""Refuse files, commits and texts that would publish something private.

Finds email addresses, credentials, home directory paths, IP addresses, international phone numbers, and the values in
the maintainer's private list. A finding names the place and the kind, never the value: this output can end up in a
public log. Nothing can be marked as allowed inside a file; a test puts its examples together when it runs.

One exception exists: in the worker install script, infra/worker/install-worker.sh, eleven general network values may
stand, each as a whole word: six IPv4 and three IPv6 address ranges that every network uses and the two DNS addresses of
the VPN product. Path and values are constants in this file, so nothing in the script can widen them; every other
address and every other kind of finding is refused there as anywhere. Only the maintainer widens it, and
the compliance agent reads every later change of the script whole for personal details
(docs/decisions/2026-12-22-worker-script-ipv6-ranges.md, which supersedes in part
docs/decisions/2026-12-21-worker-script-address-exception.md).

An IPv6 address with only two colons is refused like any other, unless it lies in the first eighth of the IPv6 space
(the network of length 3 that starts at zero), which no network gives to a host: every Python slice with a step and every
short name of hex letters with two colons falls there. An address followed directly by a colon is judged without that
colon. An installed copy of this file from before AP-67 does not see the two-colon forms: it fails open, so run
`install` again in every clone; CI checks every pull request with the current copy.

An IPv6 address directly after the colon of a key (a word, a quote, a bracket or white space, then a colon, then the
address with no space) is judged as if a space stood before it (AP-72). A copy installed before AP-72 does not see this
form and fails open in the same way.

The private list is ~/.config/agent-percent-private/values.txt, outside every repository. Only the maintainer reads
and writes it. CI does not have it, so CI finds every kind but that one.

What it does not find: a private fact that has no such form and is not on the list, text inside a picture, an archive
or an encoding like base64, an IP address or a phone number in a file that holds a NUL byte, a value that is split over two
lines, and anything in what a script sends by itself. Of an IPv6 address directly after a colon, three forms: after a
key of one to four hex digits when key and address together do not parse, because such a key cannot be told from a
group of an address and starting after it would refuse the tails of hex dumps; after a key and two colons, because
refusing it would refuse a namespace path of hex-letter names in C++ or Rust; and an address followed directly by a
colon and a word (with or without a key), because a match may not end before a colon that a word follows. The
compliance agent looks for those.
"""
import argparse
import bisect
import ipaddress
import os
import pwd
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path
from types import SimpleNamespace

LIST = Path(pwd.getpwuid(os.getuid()).pw_dir) / ".config" / "agent-percent-private" / "values.txt"
MORE = "AGENT_PERCENT_PRIVATE_MORE"  # one more list, for the tests; it cannot replace the first one
LIST_HELP = """# Private values that must never be published by the Agent% repository. One value on each line.
#
# For example: full name, phone number, street, other email addresses, employer, names of family members, the names
# of private projects, the address of a server. Case, spaces and punctuation do not matter. A value is also found
# inside longer words, so leave out very short or common ones; fewer than 4 letters or digits are refused.
#
# Keep this file here. Never paste its content into a chat or a ticket.
"""

NO_REPLY = re.compile(r"([\w+-]+(\[bot\])?@users\.noreply\.github\.com|noreply@github\.com|noreply@anthropic\.com)", re.I)
HARMLESS = re.compile(r"(.+[@.](example\.(com|org|net)|example|invalid|test)|git@github\.com)", re.I)
ADDRESS = re.compile(r"(?<![\w.+\[\]-])[\w.+\[\]-]+@[\w-]+(?:\.[\w-]+)*\.[^\W\d_]{2,}")
HOME = re.compile(r"(?<![\w.])/(?:home|Users)/(?!(?:runner|user|someone)\b)[\w.-]+|[A-Z]:\\+Users\\+\w+|"
                  r"(?<!\w)-(?:home|Users)-[^\W\d_]\w*-")
IP4 = re.compile(r"(?<![\w.])\d{1,3}(?:\.\d{1,3}){3}(?!\w|\.\d)")
IP6 = re.compile(r"(?<![\w:.])(?:[0-9a-f]{0,4}:){2,7}[0-9a-f]{0,4}(?![\w:])", re.I)
# IP6 without its look-behind, tried directly after the colon of a key (AP-72). Made from IP6, so that the text of
# IP6 stands once in this file (the seen-to-fail scripts of AP-67 replace it); a test checks the cut.
BODY = re.compile(IP6.pattern.replace(r"(?<![\w:.])", "", 1), IP6.flags)
# The colon of a key: after a run of word characters, dots and dashes that is not one to four hex digits (such a run
# could be a group of an address), or after a character that is neither a word character, a dot nor a colon (a quote,
# a bracket, white space, the start of the text). A colon followed by a lone colon is skipped: no address starts there.
KEY = re.compile(r"(?:(?=[\w.-])(?<![\w.-])(?![0-9a-f]{1,4}:)[\w.-]+|(?<![\w.:])):(?!:(?!:))", re.I)
# The first eighth of the IPv6 space: reserved by the IETF, no network gives a host an address there (AP-67).
NO_HOST = ipaddress.ip_network("::/3")
INVISIBLE = re.compile("[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")
DOCUMENTATION = [ipaddress.ip_network(net) for net in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24",
                                                       "2001:db8::/32")]
PHONE = re.compile(r"(?<![\w+/.=-])\+(?!(?:19|20)\d\d-\d\d-\d\d)\d(?:[ ().-]{0,2}\d){8,14}(?!\w)")
CREDENTIALS = [re.compile(pattern) for pattern in (
    r"-----BEGIN [A-Z ]*PRIVATE KEY",
    r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|glpat-[\w-]{20,}|sk-[\w-]{20,}|[sr]k_live_\w{16,}|"
    r"xox[abeoprs]-[\w-]{10,}|A(?:KIA|SIA)[A-Z0-9]{16}|AIza[\w-]{30,}|ya29\.[\w-]{20,}|npm_\w{30,}|hf_\w{30,}|"
    r"live_\d+_\w{20,}|eyJ[\w-]{10,}\.eyJ[\w-]{10,})",
    r"://[^\s/:@\"'<>$]+:[^\s/@\"'<>${]{3,}@",
    r"(?i)\bbearer\s+(?=[\w.~+/-]*\d)[\w.~+/-]{20,}",
    # A name like password or token with a value: in quotes anything, without quotes letters and digits mixed.
    r"(?i)(?:passw(?:or)?d|passphrase|secret|token|api[_-]?key|access[_-]?key|stream[_-]?key)[\"']?\s*(?::|=)\s*"
    r"(?:\"[^\"\s$<{]{8,}\"|'[^'\s$<{]{8,}'|(?=[\w+/.~-]*\d)(?=[\w+/.~-]*[a-z])[\w+/.~-]{12,})",
)]

# The one exception, decided by the maintainer. Only the maintainer adds a value or a path, and every later change of
# the script is read whole by the compliance agent (docs/decisions/2026-12-21-worker-script-address-exception.md, with
# three IPv6 ranges added by docs/decisions/2026-12-22-worker-script-ipv6-ranges.md).
# The values are written in pieces because this file is checked like any other: written plainly they are refused here.
EXCEPTED_PATH = "infra/worker/install-worker.sh"
EXCEPTED = tuple(value.replace(" ", "") for value in (
    "10. 0. 0. 0/8", "172. 16. 0. 0/12", "192. 168. 0. 0/16",  # home and office networks
    "169. 254. 0. 0/16", "100. 64. 0. 0/10", "224. 0. 0. 0/4",  # link-local, the VPN's shared range, multicast
    "fc00: :/7", "fe80: :/10", "ff00: :/8",  # IPv6 unique-local, link-local, multicast
    "100. 100. 100. 100", "fd7a: 115c: a1e0: :53",  # the VPN's DNS
))
REGULAR = ("100644", "100755")  # the modes Git gives a regular file; a symlink has another one
CHANGE = re.compile(r":\d{6} (\d{6}) [0-9a-f]{40,64} ([0-9a-f]{40,64}) ([A-Z])")

MARK = "# installed by tools/check_"
HOOKS = {"pre-commit": "staged", "pre-merge-commit": "staged", "commit-msg": "message", "pre-push": "pre-push"}


class Refused(Exception):
    """The check cannot be done; the message says why and holds no private value."""


def entry_pattern(value):
    """Plain text as a pattern that skips case, spaces and punctuation; None when it is too short to be useful."""
    parts = re.findall(r"[^\W_]+", unicodedata.normalize("NFC", value))
    if sum(map(len, parts)) < 4:
        return None
    if all(part.isdigit() for part in parts):  # a phone number can be grouped in any way
        parts = list("".join(parts))
    return re.compile(r"[\W_]{0,3}".join(map(re.escape, parts)), re.I)


def private_list():
    """The patterns of the private list; warns when there are none."""
    patterns = []
    for path in filter(None, (LIST, os.environ.get(MORE) and Path(os.environ[MORE]))):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except FileNotFoundError:
            continue
        except (OSError, UnicodeDecodeError):
            raise Refused("the private list cannot be read") from None
        for number, line in enumerate(lines, 1):
            if line.strip() and not line.startswith("#"):
                pattern = entry_pattern(line)
                if not pattern:
                    raise Refused(f"line {number} of the private list has fewer than 4 letters or digits")
                patterns.append(pattern)
    if not patterns and not os.environ.get("CI"):
        print("WARNING: the private list is missing or empty, so names, streets and the like are NOT checked. "
              "The maintainer fills it: tools/check_private.py install creates it.", file=sys.stderr)
    return patterns


def unsafe_ip(text):
    try:
        address = ipaddress.ip_address(text)
    except ValueError:
        return False
    if text.count(":") == 2 and address in NO_HOST:  # a slice with a step or a short name, never a host
        return False
    return not (address.is_loopback or address.is_unspecified or text == "255.255.255.255"
                or any(address in net for net in DOCUMENTATION))


def address_at(match):
    """The match; when it ends in a colon and does not parse, the same match without that colon, which is then judged
    like any other: an address followed directly by a colon, as in prose."""
    if match[0].endswith(":"):
        try:
            ipaddress.ip_address(match[0])
        except ValueError:
            return match.re.fullmatch(match.string, match.start(), match.end() - 1) or match
    return match


def after_keys(text):
    """Each match of BODY that starts directly after the colon of a key (AP-72)."""
    for key in KEY.finditer(text):
        match = BODY.match(text, key.end())
        if match:
            yield match


AFTER_KEY = SimpleNamespace(finditer=after_keys)  # judged in Scan.found like the patterns of IP addresses


def exception(name, regular):
    """The values that pass in a file: the listed ones in the one regular file, none anywhere else."""
    return EXCEPTED if regular and name == EXCEPTED_PATH else ()


def whole_word(text, match):
    """The text around a finding up to white space or a comma; cut far beyond the longest listed value."""
    before = re.split(r"[\s,]", text[max(0, match.start() - 60):match.start()])[-1]
    after = re.split(r"[\s,]", text[match.end():match.end() + 60])[0]
    return before + match[0] + after


class Scan:
    def __init__(self):
        self.private = private_list()
        self.problems = []

    def found(self, text, binary=False, allowed=()):
        """(line, kind) of everything private in a text; an address passes when its whole word is one of `allowed`."""
        text = unicodedata.normalize("NFC", INVISIBLE.sub("", text))
        spots = [(match, "an email address") for match in ADDRESS.finditer(text)
                 if not NO_REPLY.fullmatch(match[0]) and not HARMLESS.fullmatch(match[0])]
        spots += [(match, "a credential") for pattern in CREDENTIALS for match in pattern.finditer(text)]
        spots += [(match, "a home directory path") for match in HOME.finditer(text)]
        spots += [(match, "a value from the private list") for pattern in self.private for match in pattern.finditer(text)]
        if not binary:
            spots += [(match, "an IP address") for pattern in (IP4, IP6, AFTER_KEY)
                      for match in map(address_at, pattern.finditer(text))
                      if unsafe_ip(match[0]) and whole_word(text, match) not in allowed]
            spots += [(match, "a phone number") for match in PHONE.finditer(text)]
        breaks = [match.start() for match in re.finditer("\n", text)]
        return sorted({(bisect.bisect_left(breaks, match.start()) + 1, kind) for match, kind in spots})

    def text(self, place, text, allowed=()):
        self.problems += [f"{place}, line {line}: {kind}" for line, kind in self.found(text, allowed=allowed)]

    def name(self, name, place="a file name"):
        """Check a name; returns it when it can be printed."""
        kinds = [kind for _, kind in self.found(name)]
        self.problems += [f"{place} holds {kind}" for kind in kinds]
        return f"a file ({place} is private)" if kinds else name

    def content(self, name, data, allowed=()):
        place = self.name(name)
        if data.startswith((b"\xff\xfe", b"\xfe\xff")):
            self.text(place, data.decode("utf-16", errors="replace"))
        elif b"\0" in data:  # a picture or the like: only the readable pieces, such as its author and its place
            pieces = "\n".join(piece.decode("ascii") for form in (data, data.replace(b"\0", b""))  # the second: UTF-16
                               for piece in re.findall(rb"[\x20-\x7e]{8,}", form))
            kinds = {kind for _, kind in self.found(pieces, binary=True)}
            self.problems += [f"{place}: {kind}" for kind in sorted(kinds)]
        else:
            self.text(place, data.decode("utf-8", errors="replace"), allowed)

    def identity(self, place, name, address):
        """Who a commit is from: only a no-reply address passes, not even an example."""
        if not NO_REPLY.fullmatch(address):
            self.problems.append(f"{place}: the address is not a no-reply address")
        self.problems += [f"{place}: the name holds {kind}" for _, kind in self.found(name)]

    # what git holds

    def objects(self, wanted):
        """Check objects of git, given as (hash, name, mode); without a mode there is no exception."""
        wanted = list(dict.fromkeys(wanted))
        data = git("cat-file", "--batch", data="".join(f"{sha}\n" for sha, *_ in wanted).encode())
        start = 0
        for sha, name, mode in wanted:
            end = data.index(b"\n", start)
            head = data[start:end].split()
            if len(head) != 3:
                raise Refused("git cannot read an object")
            size = int(head[2])
            content, start = data[end + 1:end + 1 + size], end + size + 2
            if head[1] == b"blob":
                self.content(name, content, exception(name, mode in REGULAR))
            elif head[1] == b"tag":
                self.text(f"tag {sha[:7]}", content.decode("utf-8", errors="replace"))

    def commits(self, *revisions):
        log = text_of(git("log", "-z", "--format=%h%n%an%n%ae%n%cn%n%ce%n%B", *revisions, "--"))
        for entry in log.split("\0"):
            if entry.strip():
                commit, *who, message = (entry.lstrip("\n").split("\n", 5) + [""])[:6]
                self.identity(f"{commit}, author", *who[:2])
                self.identity(f"{commit}, committer", *who[2:])
                self.text(f"{commit}, message", message)
        # Every file version under every name the range gives it: rev-list has one name for each, cut at a line break.
        added = []
        for status, mode, sha, name in changes("log", "--format=", "--root", "--diff-merges=separate", *revisions, "--"):
            if status == "D" or mode == "160000":
                self.name(name)
            else:
                added.append((sha, name, mode))
        self.objects(added)
        named = {sha for sha, _, _ in added}
        listed = text_of(git("rev-list", "--objects", *revisions, "--")).splitlines()
        self.objects((line[:40], line[41:] or "a file", "") for line in listed if line[:40] not in named)

    def staged(self):
        for who in ("author", "committer"):
            found = re.match(r"(.*)<(.*)>", text_of(git("var", f"GIT_{who.upper()}_IDENT")))
            self.identity(f"the {who} of this commit (git config user.email)", *(found.groups() if found else ("", "")))
        self.objects((sha, name, mode) for status, mode, sha, name in changes("diff", "--cached")
                     if status != "D" and mode != "160000")

    def push(self, lines, remote):
        """What a push publishes for the first time (input of the pre-push hook)."""
        for line in lines:
            local_ref, local, remote_ref, _ = line.split()
            if set(local) != {"0"}:
                self.name(local_ref, "a branch or tag name")
                self.name(remote_ref, "a branch or tag name")
                self.commits(local, "--not", f"--remotes={remote}")

    def files(self):
        top = Path(text_of(git("rev-parse", "--show-toplevel")).rstrip("\n"))
        names = git("-C", str(top), "ls-files", "-z", "--cached", "--others", "--exclude-standard").split(b"\0")
        for name in sorted({os.fsdecode(name) for name in names if name}):
            path = top / name
            if path.is_symlink():
                self.content(name, os.fsencode(os.readlink(path)))
            elif path.is_file():
                self.content(name, path.read_bytes(), exception(name, regular=True))


def git(*args, data=None):
    result = subprocess.run(["git", *args], capture_output=True, input=data)
    if result.returncode:
        raise Refused(f"git {'ls-files' if args[0] == '-C' else args[0]} failed, so nothing can be checked")
    return result.stdout


def changes(command, *args):
    """(status, mode, hash, full name) of each change that git log or git diff lists."""
    fields = text_of(git(command, "--raw", "-z", "--no-renames", "--no-abbrev", "--no-relative", *args)).split("\0")
    heads, names = [CHANGE.fullmatch(head) for head in fields[:-1:2]], fields[1:-1:2]
    if fields[-1] or len(heads) != len(names) or not all(heads) or not all(names):
        raise Refused(f"git {command} gave a list of changes that cannot be read")
    return [(head[3], head[1], head[2], name) for head, name in zip(heads, names)]


def text_of(data):
    return data.decode("utf-8", errors="replace")


def create_list():
    LIST.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        with open(os.open(LIST, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as file:
            file.write(LIST_HELP)
        print("created: the private list, ~/.config/agent-percent-private/values.txt, for the maintainer to fill")
    except FileExistsError:
        LIST.chmod(0o600)


def install():
    """Copy this file beside the git hooks, so that it works on every branch."""
    folder = Path(text_of(git("rev-parse", "--path-format=absolute", "--git-path", "hooks")).rstrip("\n"))
    folder.mkdir(parents=True, exist_ok=True)
    for hook in HOOKS:
        path = folder / hook
        if path.exists() and MARK not in path.read_text(encoding="utf-8"):
            raise Refused(f"there is already another {hook} hook")
    shutil.copy(__file__, folder / "check_private.py")
    for hook, command in HOOKS.items():
        path = folder / hook
        path.write_text(f'#!/bin/sh\n{MARK}private.py\nexec python3 "$(dirname "$0")/check_private.py" {command} "$@"\n',
                        encoding="utf-8")
        path.chmod(0o755)
    (folder / "check_emails.py").unlink(missing_ok=True)  # the name of this tool before AP-14
    print(f"installed: {', '.join(HOOKS)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--self-test", action="store_true", help="run the tests of this tool and of its hooks")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("commits", help="check the commits of a range and every file version they add"
                        ).add_argument("revisions", nargs="+")
    commands.add_parser("files", help="check every file of the checkout")
    commands.add_parser("staged", help="check what the next commit would hold (pre-commit hook)")
    commands.add_parser("message", help="check a commit message (commit-msg hook)").add_argument("file", type=Path)
    push = commands.add_parser("pre-push", help="check what a push would publish (pre-push hook)")
    push.add_argument("remote")
    push.add_argument("url", nargs="?")
    commands.add_parser("install", help="install the git hooks in this clone and create the private list")
    args = parser.parse_args()
    if args.self_test:
        return subprocess.call([sys.executable, "-m", "unittest", "discover", "-s",
                                str(Path(__file__).resolve().parent / "tests"), "-p", "test_check_private.py"])
    sys.stderr.reconfigure(errors="backslashreplace")
    try:
        if args.command == "install":
            install()
            create_list()
            return 0
        scan = Scan()
        if args.command == "commits":
            scan.commits(*args.revisions)
        elif args.command == "files":
            scan.files()
        elif args.command == "staged":
            scan.staged()
        elif args.command == "message":
            scan.text("the commit message", args.file.read_text(encoding="utf-8", errors="replace"))
        elif args.command == "pre-push":
            scan.push(sys.stdin, args.remote)
        else:
            parser.error("a command is needed")
    except Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        return 1
    except Exception as error:  # a traceback could show what was being checked
        print(f"refused: the check failed ({type(error).__name__})", file=sys.stderr)
        return 1
    if scan.problems:
        print("refused: something private would be published\n" + "\n".join(dict.fromkeys(scan.problems)),
              file=sys.stderr)
    return 1 if scan.problems else 0


if __name__ == "__main__":
    sys.exit(main())
