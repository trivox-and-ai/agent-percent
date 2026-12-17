#!/usr/bin/env python3
"""Create, move, rank, validate and export the tickets in board/.

One ticket is one file, board/<column>/NNN-AP-n.md. Standard library only. Every command prints one line on
success; a refusal prints the reason on stderr, changes nothing and exits with 1.
"""
import argparse
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

COLUMNS = ["backlog", "todo", "in-progress", "in-review", "done", "cancelled"]
TYPES = ["Story", "Task", "Bug"]
PRIORITIES = ["P1", "P2", "P3", "P4"]
FIELDS = ["key", "title", "type", "status", "priority", "epic", "ui", "estimate", "blocked_by", "source",
          "created", "updated"]
# The order in which the next ticket is taken (docs/workflow.md, "Choosing the next ticket"), then rank.
QUEUE_COLUMNS = ["in-review", "in-progress", "todo", "backlog"]
SIDES = ["product", "support"]
FILE_NAME = re.compile(r"(\d{3})-(AP-\d+)\.md")
# Files that may change after a review and a test: they record the work, they are not the work.
RECORDS = re.compile(r"STATUS\.md|CHANGELOG\.md|(board|runs|admin|docs/decisions)/.+\.(md|txt|log|png|jpg)")
CANCELLED = re.compile(r"^.*\bCancelled: *\S", re.M)
COUNTER = re.compile(r"(\*\*Next free key: AP-)(\d+)(\.\*\*)")
BRANCH_KEY = re.compile(r"(?<![A-Za-z0-9])AP-(\d+)(?![0-9])")
DOD_ITEM = re.compile(r"^\s*- \[([ xX])\]\s+(\S.*)$", re.M)


class Refused(Exception):
    """The command must not run; the message says why."""


def parse_value(name, raw):
    raw = raw.strip()
    if raw.startswith('"'):
        try:
            return json.loads(raw)
        except ValueError:
            raise Refused(f"{name}: broken quoting: {raw}") from None
    # Tickets copied from the template may carry trailing comments; a title may legitimately contain '#'.
    return raw if name == "title" else re.sub(r"(^|\s+)#.*$", "", raw)


def needs_quotes(value):
    """True when plain YAML would misread the value, which breaks how GitHub renders the ticket."""
    return bool(re.search(r":(\s|$)|\s#", value) or re.match(r"[\s\"'\[\]{}>|*&!%#`@,?-]", value))


def format_value(value):
    return json.dumps(value, ensure_ascii=False) if needs_quotes(value) else value


class Document:
    """A markdown file with flat `name: value` frontmatter."""

    def __init__(self, path):
        self.path = path
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            raise Refused(f"{path.name}: not UTF-8 text") from None
        match = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
        if not match:
            raise Refused(f"{path.name}: no frontmatter")
        self.lines = match[1].split("\n")
        self.body = match[2]
        self.raw = {}
        for line in self.lines:
            name, colon, value = line.partition(":")
            if not colon:
                raise Refused(f"{path.name}: not a `name: value` line: {line}")
            self.raw[name.strip()] = value.strip()
        self.fields = {name: parse_value(name, value) for name, value in self.raw.items()}

    def get(self, name):
        return self.fields.get(name, "")

    def set(self, name, value):
        self.fields[name] = value
        self.lines = [f"{name}: {format_value(value)}" if line.partition(":")[0].strip() == name else line
                      for line in self.lines]

    def text(self):
        return "---\n" + "\n".join(self.lines) + "\n---\n" + self.body


class Ticket(Document):
    def __init__(self, path):
        super().__init__(path)
        match = FILE_NAME.fullmatch(path.name)
        if not match:
            raise Refused(f"{path.name}: the file name is not NNN-AP-n.md")
        self.rank, self.file_key = int(match[1]), match[2]
        self.column = path.parent.name


def sections(body):
    """Map each `## Heading` to its text."""
    parts = re.split(r"^## +(.+?)\s*$", body, flags=re.M)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def dod_items(body):
    """[(ticked, text)] from the Definition of Done; the template's bracketed placeholder is not an item."""
    found = DOD_ITEM.findall(sections(body).get("Definition of Done", ""))
    return [(mark != " ", text.strip()) for mark, text in found if not re.fullmatch(r"\(.*\)", text.strip())]


class Board:
    def __init__(self, root):
        self.root = Path(root)
        self.dir = self.root / "board"

    def paths(self, column):
        return sorted((self.dir / column).glob("*.md"))

    def tickets(self, column=None):
        return [Ticket(path) for name in ([column] if column else COLUMNS) for path in self.paths(name)]

    def epics(self):
        return [Document(path) for path in sorted((self.dir / "epics").glob("*.md"))]

    def find(self, key):
        found = [ticket for ticket in self.tickets() if ticket.file_key == key]
        if len(found) != 1:
            raise Refused(f"{key}: {'no such ticket' if not found else 'more than one file has this key'}")
        return found[0]

    def next_rank(self, column):
        return max((ticket.rank for ticket in self.tickets(column)), default=0) + 1

    def counter(self):
        match = COUNTER.search((self.dir / "README.md").read_text(encoding="utf-8"))
        if not match:
            raise Refused("board/README.md: the line with the next free key is missing")
        return int(match[2])

    def open_blockers(self, ticket):
        """Every reference in blocked_by that still blocks. An unknown reference blocks too."""
        blockers = []
        for ref in filter(None, (part.strip() for part in ticket.get("blocked_by").split(","))):
            if ref.startswith("request/"):
                name = ref.removeprefix("request/").removesuffix(".md")
                path = self.root / "admin" / "requests" / f"{name}.md"
                known = re.fullmatch(r"[\w-]+", name) and path.is_file()
                if not known or Document(path).get("status") not in ("answered", "done"):
                    blockers.append(ref)
            elif not any(other.file_key == ref for other in self.tickets("done")):
                blockers.append(ref)
        return blockers

    def queue(self):
        """The keys of the open tickets in the order the next one is taken: by column, then by rank."""
        return [ticket.file_key for column in QUEUE_COLUMNS for ticket in sorted(self.tickets(column),
                                                                                   key=lambda ticket: ticket.rank)]

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True)

    def keys_on_branches(self):
        """The numbers of every AP-n in the file names under board/ and runs/ on all local and remote-tracking branches.
        A branch made from main does not see the tickets of unmerged branches; without git there are none to see. Only the
        root's own repository counts, not one that happens to contain the folder."""
        if not (self.root / ".git").exists():
            return []
        try:
            refs = self.git("for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes")
            if refs.returncode:
                return []
            numbers = []
            for ref in refs.stdout.split():
                names = self.git("ls-tree", "-r", "--name-only", ref, "--", "board", "runs").stdout
                numbers += [int(number) for number in BRANCH_KEY.findall(names)]
            return numbers
        except OSError:
            return []

    def changed_since(self, commit, record):
        """Files other than records that differ between the checked commit and the working tree."""
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            raise Refused(f"{record} names no known commit (commit: needs the full hash)")
        tracked = self.git("diff", "--name-only", "--no-renames", "-z", commit, "--")
        new = self.git("ls-files", "--others", "--exclude-standard", "--full-name", "-z")
        if tracked.returncode or new.returncode:
            raise Refused(f"{record} names no known commit: {commit}")
        names = {name for name in (tracked.stdout + new.stdout).split("\0") if name}
        names = {name for name in names if not RECORDS.fullmatch(name)}
        return sorted(names - self.from_main(names, set(new.stdout.split("\0"))))

    def main_commit(self):
        """The commit of the checked main that this branch last merged, or None. Only refs/remotes/origin/main counts: it
        moves on a fetch, and main takes work only through a checked pull request. A local main proves nothing. No fetch."""
        base = self.git("merge-base", "HEAD", "refs/remotes/origin/main")
        found = base.stdout.strip()
        return found if not base.returncode and re.fullmatch(r"[0-9a-f]{40}", found) else None

    def from_main(self, names, untracked):
        """The names that came unchanged from main: present at the main commit and, per git, equal to it in the working
        tree (content, mode, symlink, presence in the index), and not untracked. A git error ignores nothing."""
        found = self.main_commit()
        if not found or not names:
            return set()
        diff = self.git("diff", "--name-only", "--no-renames", "-z", found, "--")
        held = self.git("ls-tree", "-r", "--name-only", "-z", found, "--")
        if diff.returncode or held.returncode:
            return set()
        return names & set(held.stdout.split("\0")) - set(diff.stdout.split("\0")) - untracked

    def promised(self, key, commit):
        """The texts of the Definition-of-Done items as they were at a commit; ticks do not matter."""
        names = self.git("ls-tree", "-r", "--name-only", commit, "--", "board").stdout.splitlines()
        found = [name for name in names if name.endswith(f"-{key}.md")]
        if len(found) != 1:
            return None
        return [text for _, text in dod_items(self.git("show", f"{commit}:{found[0]}").stdout)]

    def ready(self, key):
        """The last check before a merge: closed, committed, and nothing changed since it was checked."""
        if self.find(key).column != "done":
            raise Refused(f"{key} is not in done")
        if self.git("status", "--porcelain").stdout.strip():
            raise Refused("there are uncommitted changes")
        self.check_records(key)
        return f"{key} is ready to merge at {self.git('rev-parse', 'HEAD').stdout.strip()}"

    def latest(self, key, stage, wanted):
        """The latest record of a stage, which must have the wanted result."""
        records = sorted((self.root / "runs" / key).glob(f"[0-9][0-9]-{stage}.md"))
        if not records:
            raise Refused(f"{key} has no {stage} record (runs/{key}/NN-{stage}.md)")
        record = Document(records[-1])
        if record.get("result") != wanted:
            raise Refused(f"{key}: the result in {record.path.name} is {record.get('result') or 'empty'}, not {wanted}")
        return record

    def check_plan(self, key):
        """Work starts only on a plan that the compliance agent has cleared."""
        cleared = self.latest(key, "compliance-plan", "clear").path.name
        plans = sorted(path.name for path in (self.root / "runs" / key).glob("[0-9][0-9]-plan.md"))
        if plans and plans[-1] > cleared:
            raise Refused(f"{key}: {plans[-1]} is newer than {cleared}")

    def check_records(self, key):
        """A ticket closes only when the latest compliance look, review and test agree on the present code and its retro
        is settled."""
        folder = self.root / "runs" / key
        self.check_plan(key)
        for path in sorted(folder.glob("*.md")):
            # A record that cannot be read is refused by Document; one with no `ticket:` line says nothing to compare.
            claimed = Document(path).get("ticket")
            if claimed and claimed != key:
                raise Refused(f"{key}: runs/{key}/{path.name} says ticket: {claimed}")
        for stage, wanted in (("compliance", "clear"), ("review", "merge"), ("test", "pass")):
            latest = self.latest(key, stage, wanted)
            name = latest.path.name
            for field in ("model", "tokens_out"):
                if not latest.get(field):
                    raise Refused(f"{key}: {name} has an empty {field}: (put in the model and the token count of the agent)")
            changed = self.changed_since(latest.get("commit"), name)
            if changed:
                raise Refused(f"{key}: {', '.join(changed)} changed after {name}")
            if self.promised(key, latest.get("commit")) != [text for _, text in dod_items(self.find(key).body)]:
                raise Refused(f"{key}: the Definition of Done changed after {name}")
        retro = folder / "retro.md"
        if not retro.is_file() or Document(retro).get("result") != "done":
            raise Refused(f"{key} has no finished retro (runs/{key}/retro.md with result: done)")
        for number, rest in re.findall(r"^\|\s*(\d+)\s*\|(.*)$", Document(retro).body, re.M):
            # Without an Outcome cell the last cell is the proposal's kind.
            if rest.strip().removesuffix("|").split("|")[-1].strip() in ("", "fix", "ticket", "maintainer"):
                raise Refused(f"{key}: proposal {number} in retro.md has no outcome")

    def new(self, title, kind, priority, epic, ui, source, blocked_by, body):
        if not title.strip() or "\n" in title:
            raise Refused("the title must be one non-empty line")
        if not dod_items(body):
            raise Refused("the body needs a `## Definition of Done` with at least one `- [ ] item`")
        for name, value in (("epic", epic), ("source", source), ("blocked_by", blocked_by)):
            if "\n" in value or needs_quotes(value):
                raise Refused(f"{name}: not a plain value: {value!r}")
        if epic and epic not in [item.get("key") for item in self.epics()]:
            raise Refused(f"no such epic: {epic}")
        used = [int(ticket.file_key[3:]) for ticket in self.tickets()] + self.keys_on_branches()
        number = max([self.counter()] + [used_number + 1 for used_number in used])
        key, today = f"AP-{number}", datetime.date.today().isoformat()
        values = dict(key=key, title=title.strip(), type=kind, status="backlog", priority=priority, epic=epic,
                      ui=ui, estimate="", blocked_by=blocked_by, source=source, created=today, updated=today)
        head = "\n".join(f"{name}: {format_value(values[name])}".rstrip() for name in FIELDS)
        path = self.dir / "backlog" / f"{self.next_rank('backlog'):03d}-{key}.md"
        path.write_text(f"---\n{head}\n---\n\n{body.strip()}\n", encoding="utf-8")
        readme = self.dir / "README.md"
        readme.write_text(COUNTER.sub(rf"\g<1>{number + 1}\g<3>", readme.read_text(encoding="utf-8")),
                          encoding="utf-8")
        return f"{key} created: {path.relative_to(self.root)}"

    def move(self, key, column):
        ticket = self.find(key)
        if ticket.column == column:
            raise Refused(f"{key} is already in {column}")
        if column == "cancelled":
            if not CANCELLED.search(sections(ticket.body).get("Comments", "")):
                raise Refused(f"{key} needs a comment that starts with 'Cancelled:' and gives the reason")
            waiting = [other.file_key for other in self.tickets() if other.column not in ("done", "cancelled")
                       and key in re.split(r"[,\s]+", other.get("blocked_by"))]
            if waiting:
                raise Refused(f"{', '.join(waiting)} waits for {key}; change its blocked_by first")
        blockers = [] if column == "cancelled" else self.open_blockers(ticket)
        if blockers:
            raise Refused(f"{key} is blocked by {', '.join(blockers)}")
        if column in ("in-progress", "in-review"):
            self.check_plan(key)
        if column == "done":
            items = dod_items(ticket.body)
            unticked = [text for done, text in items if not done]
            if unticked or not items:
                raise Refused(f"{key} has open Definition-of-Done items: {'; '.join(unticked) or 'none written'}")
            self.check_records(key)
        ticket.set("status", column)
        ticket.set("updated", datetime.date.today().isoformat())
        (self.dir / column).mkdir(exist_ok=True)
        target = self.dir / column / f"{self.next_rank(column):03d}-{key}.md"
        target.write_text(ticket.text(), encoding="utf-8")
        ticket.path.unlink()
        return f"{key} moved: {ticket.column} -> {column}"

    def rank(self, key, position):
        """Put the ticket at a position (1 is first) and renumber its column without gaps."""
        ticket = self.find(key)
        order = [other for other in self.tickets(ticket.column) if other.file_key != key]
        if not 1 <= position <= len(order) + 1:
            raise Refused(f"{ticket.column} has positions 1 to {len(order) + 1}")
        order.insert(position - 1, ticket)
        # File names carry the key, so a new name can never overwrite another ticket.
        for number, other in enumerate(order, 1):
            other.path.rename(other.path.with_name(f"{number:03d}-{other.file_key}.md"))
        return f"{key} is number {position} in {ticket.column}"

    def problems(self):
        found, tickets = [], []
        for column in COLUMNS:
            for path in self.paths(column):
                try:
                    tickets.append(Ticket(path))
                except Refused as error:
                    found.append(f"{column}/{error}")
        epics = [item.get("key") for item in self.epics()]
        for epic in self.epics():
            if epic.get("side") not in SIDES:
                found.append(f"epics/{epic.path.name}: side is {epic.get('side') or 'empty'}, "
                             f"not one of {', '.join(SIDES)}")
        keys, ranks = {}, {}
        for ticket in tickets:
            where = f"{ticket.column}/{ticket.path.name}"
            say = lambda text, where=where: found.append(f"{where}: {text}")
            if ticket.get("key") != ticket.file_key:
                say(f"key is {ticket.get('key') or 'empty'}")
            for name in FIELDS:
                if name not in ticket.fields:
                    say(f"field {name} is missing")
            if ticket.get("status") != ticket.column:
                say(f"status is {ticket.get('status') or 'empty'}")
            for name, allowed in (("type", TYPES), ("priority", PRIORITIES), ("ui", ["yes", "no"])):
                if ticket.get(name) not in allowed:
                    say(f"{name} is {ticket.get(name) or 'empty'}, not one of {', '.join(allowed)}")
            title = ticket.raw.get("title", "")
            if not title or (not title.startswith('"') and needs_quotes(title)):
                say("the title is empty or needs double quotes")
            if ticket.get("epic") and ticket.get("epic") not in epics:
                say(f"no such epic: {ticket.get('epic')}")
            if not dod_items(ticket.body):
                say("no checkable Definition of Done")
            if ticket.column == "done" and not all(done for done, _ in dod_items(ticket.body)):
                say("done with an unticked Definition-of-Done item")
            for seen, value, label in ((keys, ticket.file_key, "key"),
                                       (ranks, (ticket.column, ticket.rank), "rank")):
                if value in seen:
                    say(f"same {label} as {seen[value]}")
                seen[value] = where
        highest = max((int(ticket.file_key[3:]) for ticket in tickets), default=0)
        if self.counter() <= highest:
            found.append(f"README.md: the next free key must be above AP-{highest}")
        return found

    def export_data(self):
        """The board as one JSON-ready dictionary. Reads files only: no git, no write."""
        problems = self.problems()
        if problems:
            raise Refused(f"the board is not valid ({len(problems)} problems); run validate")
        epics = [{**epic.fields, "description": epic.body.strip()} for epic in self.epics()]
        sides = {epic["key"]: epic.get("side", "") for epic in epics}
        tickets = []
        for ticket in self.tickets():
            parts = sections(ticket.body)
            items = [{"done": done, "text": text} for done, text in dod_items(ticket.body)]
            key = ticket.file_key
            tickets.append({**{name: ticket.get(name) for name in FIELDS}, "rank": ticket.rank,
                            "side": sides.get(ticket.get("epic"), ""),
                            "open_blockers": self.open_blockers(ticket),
                            "file": f"board/{ticket.column}/{ticket.path.name}",
                            "kitchen": f"runs/{key}" if (self.root / "runs" / key).is_dir() else "",
                            "definition_of_done": items, "problem": parts.get("Problem", ""),
                            "related": parts.get("Related", ""), "comments": parts.get("Comments", "")})
        return {"columns": COLUMNS, "queue": self.queue(), "epics": epics, "tickets": tickets}

    def export(self, out):
        data = self.export_data()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return f"exported {len(data['tickets'])} tickets and {len(data['epics'])} epics to {out}"


def main(argv=None):
    home = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=home.parent, help="repository root (default: this one)")
    parser.add_argument("--self-test", action="store_true", help="run the tests of this tool")
    commands = parser.add_subparsers(dest="command")
    new = commands.add_parser("new", help="create a ticket in backlog; the body is read from stdin or --body-file")
    new.add_argument("--title", required=True)
    new.add_argument("--type", required=True, choices=TYPES)
    new.add_argument("--priority", default="P3", choices=PRIORITIES)
    new.add_argument("--epic", default="")
    new.add_argument("--ui", default="no", choices=["yes", "no"])
    new.add_argument("--source", required=True, help="maintainer, agent:<role>, retro:<KEY> or chat")
    new.add_argument("--blocked-by", default="", help="ticket keys or request/<file>, separated by commas")
    new.add_argument("--body-file", type=Path)
    move = commands.add_parser("move", help="move a ticket to the end of a column")
    move.add_argument("key")
    move.add_argument("column", choices=COLUMNS)
    rank = commands.add_parser("rank", help="set the position of a ticket in its column; 1 is first")
    rank.add_argument("key")
    rank.add_argument("position", type=int)
    ready = commands.add_parser("ready", help="check that a closed ticket's branch may be merged")
    ready.add_argument("key")
    commands.add_parser("validate", help="report every inconsistency on the board")
    export = commands.add_parser("export", help="write the board as one JSON file")
    export.add_argument("--out", type=Path, help="default: dist/board.json; - prints it and writes nothing")
    args = parser.parse_args(argv)

    if args.self_test:
        return subprocess.call([sys.executable, "-m", "unittest", "discover", "-s", str(home / "tests"),
                                "-p", "test_board.py"])
    board = Board(args.root)
    try:
        if args.command == "new":
            body = args.body_file.read_text(encoding="utf-8") if args.body_file else sys.stdin.read()
            print(board.new(args.title, args.type, args.priority, args.epic, args.ui, args.source,
                            args.blocked_by, body))
        elif args.command == "move":
            print(board.move(args.key, args.column))
        elif args.command == "rank":
            print(board.rank(args.key, args.position))
        elif args.command == "ready":
            print(board.ready(args.key))
        elif args.command == "validate":
            problems = board.problems()
            if problems:
                print("\n".join(problems), file=sys.stderr)
                return 1
            print(f"board is valid: {len(board.tickets())} tickets")
        elif args.command == "export":
            if str(args.out) == "-":
                print(json.dumps(board.export_data(), ensure_ascii=False, indent=2))
            else:
                print(board.export(args.out or args.root / "dist" / "board.json"))
        else:
            parser.error("a command is needed")
    except (Refused, OSError) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
