"""The live CV screen's settings and checks (AP-54): every check prints counts, verdicts and repository paths only.

The CV folder is named to the page by a drop-in of its own unit, never by `~/show.env`, which every shell of this user
and the show's unit load (runs/AP-54/03-plan-decision.md, ruling 1). No value of the CV, of the address or of the
folder's path is ever an argument of this script, a line of its output or a line of this file: each is read in-process
from a file named by the caller (a one-line file that holds the folder's path), from the page process's environment or
from the page itself.

    python3 infra/prod-server/cv_live.py dropin WHERE     write the page's drop-in from the path in the file WHERE
    python3 infra/prod-server/cv_live.py undrop           remove it (the way back)
    python3 infra/prod-server/cv_live.py restart          daemon-reload and restart the page, under the deploy's lock
    python3 infra/prod-server/cv_live.py page             /cv/text: state, email flag, sections, entries
    python3 infra/prod-server/cv_live.py check            cv.py check on the page process's folder, and the picture
    python3 infra/prod-server/cv_live.py elsewhere        the setting in ~/show.env, this shell, the show: 0 or 1 each
    python3 infra/prod-server/cv_live.py scan [options]   the leak scan (see `scan --help`)

The page's port is --port, else AGENT_PERCENT_PORT, else 8018. Test hooks, all optional: AGENT_PERCENT_UNITS (the user
unit folder), SHOW_ENV (the settings file), AGENT_PERCENT_SYSTEMCTL (the program called for systemctl).
"""
import argparse
import fcntl
import http.client
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SETTING = "AGENT_PERCENT_CV"
PAGE_UNIT = "agent-percent-page.service"
SHOW_UNIT = "agent-percent-show.service"
DEPLOY_UNIT = "agent-percent-deploy.service"
DROPIN = PAGE_UNIT + ".d"
CONF = "cv.conf"
SAFE_PATH = re.compile(r"/[A-Za-z0-9._/-]+")  # nothing systemd would read as a specifier, a quote or a separator
LONG = 40  # a CV string this long or longer is a needle; a shorter one would match ordinary text
IMAGES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".pdf")


def load(name, path):
    made = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(made)
    made.loader.exec_module(module)
    return module


cv = load("cv_for_live", ROOT / "services" / "web" / "live" / "cv.py")
private = load("check_private_for_live", ROOT / "tools" / "check_private.py")


def home():
    return Path(os.environ.get("HOME") or os.path.expanduser("~"))


def systemctl(*args, capture=False):
    program = os.environ.get("AGENT_PERCENT_SYSTEMCTL", "systemctl")
    done = subprocess.run([program, "--user", *args], capture_output=True, text=True)
    return done.stdout if capture else done.returncode


def main_pid(unit):
    try:
        return int(systemctl("show", "-p", "MainPID", "--value", unit, capture=True).strip() or 0)
    except (OSError, ValueError):
        return 0


def environ_of(pid):
    """The process's environment as a dict, or None when it cannot be read."""
    if not pid:
        return None
    try:
        data = Path(f"/proc/{pid}/environ").read_bytes()
    except OSError:
        return None
    pairs = (entry.split(b"=", 1) for entry in data.split(b"\0") if b"=" in entry)
    return {key.decode(errors="replace"): value.decode(errors="replace") for key, value in pairs}


def where_from(path):
    """The folder's path from a one-line file, or None when it is not a safe absolute path of a folder."""
    try:
        text = Path(path).read_text().strip()
    except (OSError, UnicodeDecodeError):
        return None
    return text if SAFE_PATH.fullmatch(text) and ".." not in text.split("/") and os.path.isdir(text) else None


# --- the setting -------------------------------------------------------------------------------------------------

def units():
    return Path(os.environ.get("AGENT_PERCENT_UNITS") or home() / ".config" / "systemd" / "user")


def dropin(arguments):
    where = where_from(arguments.where)
    if where is None:
        print("refused: the file does not name a safe absolute path of a folder")
        return 1
    folder = units() / DROPIN
    target = folder / CONF
    text = f"[Service]\nEnvironment={SETTING}={where}\n"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(folder, 0o700)
    try:
        if target.read_text() == text and (target.stat().st_mode & 0o777) == 0o600:
            print("unchanged")
            return 0
    except OSError:
        pass
    handle, temporary = tempfile.mkstemp(dir=folder, prefix=".cv-")
    try:
        with os.fdopen(handle, "w") as out:
            out.write(text)
        os.chmod(temporary, 0o600)
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    print("written")
    return 0


def undrop(arguments):
    target = units() / DROPIN / CONF
    try:
        target.unlink()
    except FileNotFoundError:
        print("absent")
        return 0
    print("removed")
    return 0


def deploy_lock():
    """The lock file the deploy itself uses: its unit's AGENT_PERCENT_DEPLOY_STATE, else the default state folder."""
    shown = systemctl("show", "-p", "Environment", "--value", DEPLOY_UNIT, capture=True)
    for word in shown.split():
        if word.startswith("AGENT_PERCENT_DEPLOY_STATE="):
            return Path(word.split("=", 1)[1]) / "lock"
    state = Path(os.environ.get("XDG_STATE_HOME") or home() / ".local" / "state")
    return state / "agent-percent-deploy" / "lock"


def restart(arguments):
    """daemon-reload and restart the page while holding the deploy's lock; never creates or removes the lock or the
    marker of a running update."""
    if (arguments.lock or arguments.marker) and "AGENT_PERCENT_SYSTEMCTL" not in os.environ:
        print("refused: a made-up lock needs a stub systemctl")
        return 2
    marker = Path(arguments.marker or home() / "show" / "agent-percent" / "services" / "runner" / "results" / "updating")
    lock = Path(arguments.lock) if arguments.lock else deploy_lock()
    if os.path.lexists(marker):
        print("updating: wait and try again")
        return 1
    try:
        handle = os.open(lock, os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)  # no O_CREAT: a wrong path must not lock nothing
    except OSError:
        print("lock missing")
        return 1
    try:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("busy: a deploy holds the lock; wait and try again")
            return 1
        if systemctl("daemon-reload") != 0:
            print("daemon-reload failed")
            return 1
        if systemctl("restart", PAGE_UNIT) != 0:
            print("restart failed")
            return 1
        print("restarted")
        return 0
    finally:
        os.close(handle)


# --- the page and the folder it uses -----------------------------------------------------------------------------

def port(arguments):
    return int(arguments.port or os.environ.get("AGENT_PERCENT_PORT") or 8018)


def fetch(port_number, path):
    """(status, body) from the page under 127.0.0.1, or (0, b"") when it does not answer."""
    line = http.client.HTTPConnection("127.0.0.1", port_number, timeout=5)
    try:
        line.request("GET", path, headers={"Host": "127.0.0.1"})
        answer = line.getresponse()
        return answer.status, answer.read()
    except (OSError, http.client.HTTPException):
        return 0, b""
    finally:
        line.close()


def counts(answer):
    sections = answer.get("cv", {}).get("sections", []) if isinstance(answer.get("cv"), dict) else []
    sections = [item for item in sections if isinstance(item, dict)] if isinstance(sections, list) else []
    return len(sections), sum(len(item.get("entries", []) or []) for item in sections)


def page(arguments):
    status, body = fetch(port(arguments), "/cv/text")
    try:
        answer = json.loads(body.decode("utf-8"))
        if not isinstance(answer, dict):
            raise ValueError
    except (ValueError, UnicodeDecodeError):
        print(f"unreadable {status}")  # the body is never echoed
        return 1
    state = answer.get("state") if answer.get("state") in ("ready", "none") else "other"
    sections, entries = counts(answer)
    print(state, answer.get("email") is True, sections, entries)
    return 0 if state == "ready" else 1


def check(arguments):
    """cv.py check on the folder the page process's environment names, then the picture against that folder."""
    pid = arguments.pid or main_pid(PAGE_UNIT)
    environment = environ_of(pid)
    if environment is None:
        print("no page process")
        return 1
    if not environment.get(SETTING):
        print("no setting")
        return 1
    saved = os.environ.get(SETTING)
    os.environ[SETTING] = environment[SETTING]
    try:
        code = cv.main(["check"])
        address, _ = cv.email(cv.folder())
    finally:
        if saved is None:
            os.environ.pop(SETTING, None)
        else:
            os.environ[SETTING] = saved
    status, body = fetch(port(arguments), "/cv/email.png")
    if address is None:
        print(f"picture: no address in the folder ({status})")
        return 1
    same = status == 200 and body == cv.png(address)
    print(f"picture: {'same' if same else 'differs'} ({status})")
    return code if same else 1


def elsewhere(arguments):
    settings = Path(os.environ.get("SHOW_ENV") or home() / "show.env")
    try:
        lines = settings.read_text(errors="replace").splitlines()
    except OSError:
        lines = []
    in_file = int(any(re.match(rf"\s*(export\s+)?{SETTING}=", line) for line in lines))
    in_shell = int(SETTING in os.environ)
    environment = environ_of(arguments.show_pid or main_pid(SHOW_UNIT)) or {}
    in_show = int(SETTING in environment)
    print(f"show.env: {in_file}; this shell: {in_shell}; show process: {in_show}"
          + ("" if environment else " (no show process read)"))
    return 1 if in_file or in_shell or in_show else 0


# --- the leak scan -----------------------------------------------------------------------------------------------

def strings_of(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings_of(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings_of(item)


def cv_needles(built):
    """(kind, value) for the name, its long words, the headline and every long string of a CV."""
    found = [("the name", built["name"]), ("the headline", built["headline"])]
    found += [("the name", word) for word in re.findall(r"[^\W\d_]{5,}", built["name"])]
    found += [("a CV string", text) for text in strings_of(built) if len(text) >= LONG]
    return found


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True).stdout


def bash_commands(transcript):
    """The command texts of every shell call in a session transcript (JSON lines)."""
    found = []
    try:
        lines = Path(transcript).read_text(errors="replace").splitlines()
    except OSError:
        return None
    for line in lines:
        try:
            record = json.loads(line)
        except ValueError:
            continue
        message = record.get("message") if isinstance(record, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        for part in content if isinstance(content, list) else []:
            if isinstance(part, dict) and part.get("type") == "tool_use" and part.get("name") == "Bash":
                found.append(str((part.get("input") or {}).get("command", "")))
    return found


# Numbers the records, messages and pull request bodies carry that are no phone (AP-54 round 2). cv.py's rule is made
# for CV text, where any long digit run is suspect; here these are blanked before it looks. Each pattern is narrow:
# a phone written plainly (with +, spaces, dashes, dots or brackets) matches none of them.
ORDINARY = re.compile(
    r"\b(?=\w*[A-Za-z_])\w*\d\w*"  # a word of letters and digits: a hash, 18T10, 45Z, 12m, v2, sha256
    r"|(?<![\d.])\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?(?!\d)"  # a time or a duration: 10:23, 10:23:45, 1:23:45.678
    r"|\d+(?:[.,]\d+)?\s?(?:%|(?:\w+\s)?(?:tokens?|bytes?|[KMG]i?B|ms|sec)\b)"  # 37 %, 2043000 recorded tokens
    r"|\b(?:tokens?\w*|total|runs?|jobs?|pid|port)\b\W{0,3}\d+"  # labelled counts: CI run 50419283746, pid 3141592
    r"|(?<=[A-Za-z_]/)\d+\b",  # a number after a named URL segment: .../runs/50419283746/job/14290387561, not 030/1234567
    re.I)
DIGIT_WORD = re.compile(r"\b\d{7,40}\b")


def ordinary_blanked(line, commits=()):
    """The line with the numbers that are no phone blanked: the ORDINARY forms and a short hash of digits only that is
    the start of a known commit."""
    line = DIGIT_WORD.sub(lambda m: " " if any(c.startswith(m[0]) for c in commits) else m[0], line)
    return ORDINARY.sub(" ", line)


def shapes(text, commits=()):
    """The number of phone forms (cv.py's rule and the scan's) and of email forms that are not no-reply or example.
    cv.py's phone rule looks at the line with ordinary record numbers blanked (`ordinary_blanked`); the plus-form rule
    and the email rule look at the whole line."""
    total = 0
    for line in text.splitlines():
        emails = [m for m in private.ADDRESS.finditer(line)
                  if not private.NO_REPLY.fullmatch(m[0]) and not private.HARMLESS.fullmatch(m[0])]
        total += len(emails) + int(bool(private.PHONE.search(line)) or cv.phone_form(ordinary_blanked(line, commits)))
    return total


def scan(arguments):
    needles, built = [], None
    if arguments.where:
        where = where_from(arguments.where)
        if where is None:
            print("refused: the file does not name a safe absolute path of a folder")
            return 1
        needles += [("folder path", where), ("folder name", os.path.basename(where))]
        built, fault = cv.content(where)
        if fault:
            print(f"the folder's {fault}")
            return 1
        address, _ = cv.email(where)
        needles += [("address", address)] if address else []
    if arguments.pid:
        folder = (environ_of(arguments.pid) or {}).get(SETTING)
        if folder:
            needles += [("folder path", folder), ("folder name", os.path.basename(folder.rstrip("/")))]
        else:
            print("no setting in the page process")
            return 1
    if arguments.page:
        status, body = fetch(arguments.page, "/cv/text")
        try:
            answer = json.loads(body.decode("utf-8"))
            built = answer["cv"] if answer.get("state") == "ready" else None
        except (ValueError, UnicodeDecodeError, KeyError, AttributeError):
            built = None
        if built is None:
            print(f"the page gives no CV ({status})")
            return 1
    if built is not None:
        needles += cv_needles(built)
    excluded = []
    if arguments.excluded:
        excluded = [line.strip() for line in Path(arguments.excluded).read_text().splitlines() if line.strip()]
        needles += [("an excluded name", name) for name in excluded]
    unique = {}
    for kind, value in needles:
        if value:
            unique.setdefault(value.casefold(), kind)  # one entry per value, matched in any letter case
    needles = [(kind, value) for value, kind in unique.items()]
    problems = 0

    def hits(place, text):
        nonlocal problems
        text = text.casefold()
        kinds = sorted({kind for kind, value in needles if value and value in text})
        for kind in kinds:
            print(f"hit: {place}: {kind}")
        problems += len(kinds)
        return len(kinds)

    print(f"needles: {len(needles)}")
    if built is not None and excluded:
        inside = sum(name.casefold() in text.casefold() for name in excluded for text in strings_of(built))
        print(f"excluded names in the CV: {inside}")
        problems += inside
    repo, base = Path(arguments.repo), arguments.base
    tracked = git(repo, "ls-files", "-z").decode().split("\0")
    untracked = git(repo, "ls-files", "-z", "--others", "--exclude-standard").decode().split("\0")
    for group, names in (("tracked", tracked), ("untracked", untracked)):
        seen = 0
        for name in filter(None, names):
            path = repo / name
            if path.is_file() and not path.is_symlink():
                hits(name, path.read_bytes().decode("utf-8", errors="replace"))
                seen += 1
        print(f"{group} files read: {seen}")
    commits = git(repo, "rev-list", f"{base}..HEAD").decode().split()
    known = git(repo, "rev-list", "--all").decode().split()  # a record's short hash of digits only is no phone
    shape_count = 0
    for commit in commits:
        message = git(repo, "log", "-1", "--format=%B", commit).decode(errors="replace")
        diff = git(repo, "show", "--format=", "-p", commit).decode(errors="replace")
        hits(f"commit {commit[:7]}", message + diff)
        shape_count += shapes(message, known)
    added = git(repo, "diff", f"{base}...HEAD").decode(errors="replace")
    shape_count += shapes("\n".join(line[1:] for line in added.splitlines()
                                    if line.startswith("+") and not line.startswith("+++")), known)
    for number, extra in enumerate(arguments.text or [], 1):
        content = Path(extra).read_text(errors="replace")
        hits(f"text {number}", content)
        shape_count += shapes(content, known)
    print(f"commits read: {len(commits)}; extra texts read: {len(arguments.text or [])}")
    changed = git(repo, "diff", "--name-only", "--diff-filter=AM", f"{base}...HEAD").decode().split("\n")
    images = sum(name.lower().endswith(IMAGES) for name in changed if name)
    print(f"images added or changed on the branch: {images}")
    print(f"phone or email shapes on the branch and in the texts: {shape_count}")
    problems += images + shape_count
    if arguments.commands:
        commands = bash_commands(arguments.commands)
        if commands is None:
            print("command texts: unreadable")
            return 1
        with_needle = sum(any(value and value in command.casefold() for _, value in needles) for command in commands)
        print(f"command texts: {len(commands)}; with a needle: {with_needle}")
        problems += with_needle
    print(f"hits: {problems}")
    return 1 if problems else 0


def parser():
    top = argparse.ArgumentParser(prog="cv_live.py", description=__doc__.split("\n\n")[0])
    sub = top.add_subparsers(dest="do", required=True)
    one = sub.add_parser("dropin")
    one.add_argument("where", help="a one-line file that holds the CV folder's absolute path")
    sub.add_parser("undrop")
    one = sub.add_parser("restart")
    one.add_argument("--lock", help="the deploy's lock file (default: the deploy's own)")
    one.add_argument("--marker", help="the marker of a running update (default: the show's)")
    one = sub.add_parser("page")
    one.add_argument("--port", type=int)
    one = sub.add_parser("check")
    one.add_argument("--pid", type=int, help="the page process (default: the page unit's main process)")
    one.add_argument("--port", type=int)
    one = sub.add_parser("elsewhere")
    one.add_argument("--show-pid", type=int, help="the show process (default: the show unit's main process)")
    one = sub.add_parser("scan", help="the leak scan; needles come from --where, --pid, --page and --excluded")
    one.add_argument("--where", help="the builder's one-line file: needles from the folder, the address among them")
    one.add_argument("--pid", type=int, help="a page process: the folder's path and name as needles")
    one.add_argument("--page", type=int, help="a page port: the CV strings of /cv/text as needles")
    one.add_argument("--excluded", help="a file of names that must not appear, one on each line")
    one.add_argument("--text", action="append", help="one more text to scan (a pull request body, a merge message)")
    one.add_argument("--commands", help="a session transcript (JSON lines): its shell command texts are counted")
    one.add_argument("--repo", default=str(ROOT))
    one.add_argument("--base", default="origin/main")
    return top


def main(argv):
    arguments = parser().parse_args(argv)
    try:
        return {"dropin": dropin, "undrop": undrop, "restart": restart, "page": page, "check": check,
                "elsewhere": elsewhere, "scan": scan}[arguments.do](arguments)
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"failed: {type(error).__name__}")  # the class only: a message holds paths
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
