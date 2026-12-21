"""Tests of tools/board.py. Each one runs the real command against a throwaway board."""
import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import board  # noqa: E402

TOOL = Path(__file__).resolve().parent.parent / "board.py"
BODY = "## Problem\n\nIt hurts.\n\n## Definition of Done\n\n- [ ] it stops\n\n## Related\n\n## Comments\n"


class BoardTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for name in ("backlog", "todo", "in-progress", "in-review", "done", "epics"):
            (self.root / "board" / name).mkdir(parents=True)
        (self.root / "admin" / "requests").mkdir(parents=True)
        (self.root / "board" / "README.md").write_text("**Next free key: AP-1.**\n")
        (self.root / "board" / "epics" / "01-x.md").write_text(
            "---\nkey: EPIC-01\ntitle: X\ntype: Epic\nstatus: active\nside: support\n---\n\nAbout X.\n")

    def run_tool(self, *args, body=None):
        return subprocess.run([sys.executable, str(TOOL), "--root", str(self.root), *args],
                              input=body, capture_output=True, text=True)

    def ok(self, *args, body=None):
        result = self.run_tool(*args, body=body)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def refused(self, reason, *args, body=None):
        before = self.files()
        result = self.run_tool(*args, body=body)
        self.assertEqual(result.returncode, 1, "the command was not refused")
        self.assertIn(reason, result.stderr)
        self.assertEqual(self.files(), before, "a refused command changed the board")

    def files(self):
        return {str(p.relative_to(self.root)): p.read_text() for p in self.root.rglob("*.md") if p.is_file()}

    def new(self, title="A ticket", *extra, body=BODY):
        return self.ok("new", "--title", title, "--type", "Task", "--source", "maintainer", *extra, body=body)

    def edit(self, name, old, new):
        path = self.root / "board" / name
        self.assertIn(old, path.read_text())
        path.write_text(path.read_text().replace(old, new))

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                              cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self):
        """Commit everything in the throwaway repository and return the hash."""
        if not (self.root / ".git").exists():
            self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", "x")
        return self.git("rev-parse", "HEAD")

    def record(self, key, name, result, commit=None, model="sonnet", tokens="total 100"):
        folder = self.root / "runs" / key
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(f"---\nticket: {key}\nresult: {result}\ncommit: {commit or self.commit()}\nmodel: {model}\ntokens_out: {tokens}\n---\n\n## Summary\n")

    def planned(self, key):
        """The compliance agent has cleared the plan."""
        self.record(key, "01-compliance-plan.md", "clear")

    def reviewed(self, key):
        self.planned(key)
        self.record(key, "02-compliance.md", "clear")
        self.record(key, "02-review.md", "merge")
        self.record(key, "03-test.md", "pass")
        self.record(key, "retro.md", "done")

    # new

    def test_new_takes_the_next_key_and_rank(self):
        self.new("First")
        self.new("Second", "--epic", "EPIC-01")
        self.assertIn("key: AP-2\ntitle: Second\n", self.files()["board/backlog/002-AP-2.md"])
        self.assertIn("AP-3.", self.files()["board/README.md"])
        self.ok("validate")

    def test_new_skips_a_key_in_use_when_the_counter_is_behind(self):
        self.new()
        self.edit("README.md", "AP-2", "AP-1")
        self.new()
        self.assertIn("board/backlog/002-AP-2.md", self.files())

    def test_new_skips_the_keys_of_other_branches(self):
        """A key on any local or remote-tracking branch is in use, in board/ or in runs/, even when this branch's board
        and counter do not know it."""
        self.new()
        main = self.commit()
        self.git("switch", "-q", "-c", "side")
        (self.root / "board" / "backlog" / "002-AP-7.md").write_text("x\n")
        self.commit()
        self.git("switch", "-q", "--detach", main)
        (self.root / "runs" / "AP-12").mkdir(parents=True)
        (self.root / "runs" / "AP-12" / "01-plan.md").write_text("x\n")
        self.git("update-ref", "refs/remotes/origin/other", self.commit())
        self.git("switch", "-q", "--detach", main)
        self.assertFalse((self.root / "runs").exists())
        self.assertNotIn("AP-7", str(self.files()))
        self.assertIn("AP-13 created", self.new())
        self.assertIn("AP-14.", self.files()["board/README.md"])
        self.ok("validate")

    def test_new_refuses_without_a_definition_of_done(self):
        args = ("new", "--title", "T", "--type", "Task", "--source", "maintainer")
        for body in ("## Problem\n\nIt hurts.\n",
                     "## Definition of Done\n\nIt works.\n",
                     "## Definition of Done\n\n- [ ] (checkable items, one claim each)\n",
                     "## Problem\n\n- [ ] an item in the wrong section\n\n## Definition of Done\n"):
            with self.subTest(body=body):
                self.refused("Definition of Done", *args, body=body)

    def test_new_refuses_an_unknown_epic_and_a_broken_title(self):
        args = ("new", "--type", "Task", "--source", "maintainer")
        self.refused("no such epic", *args, "--title", "T", "--epic", "EPIC-99", body=BODY)
        self.refused("title", *args, "--title", "T\nstatus: done", body=BODY)

    def test_a_title_with_a_colon_survives(self):
        self.new('Tool: "quoted" # 1')
        self.ok("validate")
        self.ok("export", "--out", str(self.root / "b.json"))
        self.assertEqual(json.loads((self.root / "b.json").read_text())["tickets"][0]["title"],
                         'Tool: "quoted" # 1')

    # move

    def test_move_changes_the_folder_and_the_status(self):
        self.new()
        self.ok("move", "AP-1", "todo")
        self.assertNotIn("board/backlog/001-AP-1.md", self.files())
        self.assertIn("status: todo\n", self.files()["board/todo/001-AP-1.md"])

    def test_a_ticket_is_cancelled_only_with_a_reason_and_when_nothing_waits_for_it(self):
        self.new()
        self.new("Second", "--blocked-by", "AP-1")
        self.refused("reason", "move", "AP-1", "cancelled")
        for name in ("backlog/001-AP-1.md", "backlog/002-AP-2.md"):
            path = self.root / "board" / name
            path.write_text(path.read_text() + "\n## Comments\n\n- 2026-12-14, pm: Cancelled: the aim changed.\n")
        self.refused("AP-2", "move", "AP-1", "cancelled")
        self.ok("move", "AP-2", "cancelled")  # blocked itself, which does not matter any more
        self.ok("move", "AP-1", "cancelled")
        self.assertIn("status: cancelled\n", self.files()["board/cancelled/002-AP-1.md"])
        self.ok("validate")

    def test_move_refuses_while_a_blocking_ticket_is_open(self):
        self.new()
        self.new("Second", "--blocked-by", "AP-1")
        self.refused("blocked by AP-1", "move", "AP-2", "todo")
        self.edit("backlog/001-AP-1.md", "- [ ]", "- [x]")
        self.reviewed("AP-1")
        self.ok("move", "AP-1", "done")
        self.ok("move", "AP-2", "todo")

    def test_move_refuses_while_a_request_is_open_or_unknown(self):
        request = self.root / "admin" / "requests" / "2026-01-01-server.md"
        request.write_text("---\ntitle: A server\nstatus: open          # open | answered\n---\n")
        self.new("T", "--blocked-by", "request/2026-01-01-server.md")
        self.refused("blocked by request/", "move", "AP-1", "todo")
        request.write_text("---\ntitle: A server\nstatus: answered\n---\n")
        self.ok("move", "AP-1", "todo")
        self.new("U", "--blocked-by", "request/missing.md")
        self.refused("blocked by request/missing.md", "move", "AP-2", "todo")

    def test_move_to_done_refuses_an_unticked_item(self):
        self.new(body=BODY.replace("- [ ] it stops", "- [x] it stops\n- [ ] it stays stopped"))
        self.refused("it stays stopped", "move", "AP-1", "done")
        self.edit("backlog/001-AP-1.md", "- [ ]", "- [x]")
        self.reviewed("AP-1")
        self.ok("move", "AP-1", "done")

    def test_move_to_done_refuses_without_a_passed_review_and_a_retro(self):
        self.new(body=BODY.replace("- [ ]", "- [x]"))
        self.planned("AP-1")
        self.refused("no compliance record", "move", "AP-1", "done")
        self.record("AP-1", "01-compliance.md", "block")
        self.refused("the result in 01-compliance.md is block", "move", "AP-1", "done")
        self.record("AP-1", "02-compliance.md", "clear")
        self.refused("review", "move", "AP-1", "done")
        self.record("AP-1", "02-review.md", "merge")
        self.refused("no test record", "move", "AP-1", "done")
        self.record("AP-1", "03-test.md", "fail")
        self.refused("03-test.md", "move", "AP-1", "done")
        self.record("AP-1", "04-test.md", "pass")
        self.refused("retro", "move", "AP-1", "done")
        self.record("AP-1", "retro.md", "done")
        self.record("AP-1", "10-review.md", "change")
        self.refused("10-review.md", "move", "AP-1", "done")
        self.record("AP-1", "11-review.md", "merge")
        self.ok("move", "AP-1", "done")

    def test_no_work_starts_before_compliance_cleared_the_latest_plan(self):
        self.new()
        for column in ("in-progress", "in-review", "done"):
            self.edit("backlog/001-AP-1.md", "- [ ]", "- [x]") if column == "done" else None
            self.refused("no compliance-plan record", "move", "AP-1", column)
        self.record("AP-1", "01-plan.md", "done")
        self.record("AP-1", "02-compliance-plan.md", "block")
        self.refused("the result in 02-compliance-plan.md is block", "move", "AP-1", "in-progress")
        self.record("AP-1", "03-plan.md", "done")
        self.record("AP-1", "02-compliance-plan.md", "clear")
        self.refused("03-plan.md is newer than 02-compliance-plan.md", "move", "AP-1", "in-progress")
        self.record("AP-1", "04-compliance-plan.md", "clear")
        self.ok("move", "AP-1", "todo")
        self.ok("move", "AP-1", "in-progress")

    def test_move_to_done_refuses_an_unsettled_proposal(self):
        self.new(body=BODY.replace("- [ ]", "- [x]"))
        self.reviewed("AP-1")
        retro = self.root / "runs" / "AP-1" / "retro.md"
        head = retro.read_text() + "| # | Proposal | Evidence | Kind | Outcome |\n|---|---|---|---|---|\n"
        settled = "| 1 | a | b | fix | applied |\n"
        for row in ("| 2 | a | b | fix | |\n", "| 2 | a | b | fix |\n", "| 2 | a | b | ticket |  \n"):
            with self.subTest(row=row):
                retro.write_text(head + settled + row)
                self.refused("proposal 2", "move", "AP-1", "done")
        retro.write_text(head + settled)
        self.ok("move", "AP-1", "done")

    def test_move_to_done_refuses_code_that_changed_after_a_check(self):
        results = {"02-review.md": "merge", "03-test.md": "pass", "02-compliance.md": "clear"}
        for stale, result in results.items():
            with self.subTest(stale=stale):
                self.setUp()
                self.new(body=BODY.replace("- [ ]", "- [x]"))
                (self.root / "tool.py").write_text("old")
                before = self.commit()
                (self.root / "tool.py").write_text("new")
                self.reviewed("AP-1")
                self.record("AP-1", stale, result, before)
                self.refused(f"tool.py changed after {stale}", "move", "AP-1", "done")
                self.record("AP-1", stale, result)
                (self.root / "STATUS.md").write_text("a record may change")
                self.ok("move", "AP-1", "done")

    def test_move_to_done_refuses_a_definition_of_done_that_changed_after_a_check(self):
        two = BODY.replace("- [ ] it stops", "- [ ] it stops\n- [ ] it stays stopped")
        for old, new in (("- [x] it stays stopped\n", ""), ("it stays stopped", "it slows down"),
                         ("- [x] it stops\n", "- [x] it stops\n- [x] and more\n")):
            with self.subTest(new=new):
                self.setUp()
                self.new(body=two)
                self.reviewed("AP-1")
                path = self.root / "board/backlog/001-AP-1.md"
                path.write_text(path.read_text().replace("- [ ]", "- [x]"))
                ticked = path.read_text()
                self.edit("backlog/001-AP-1.md", old, new)
                self.refused("Definition of Done changed after", "move", "AP-1", "done")
                path.write_text(ticked)
                self.ok("move", "AP-1", "done")

    def test_only_documents_and_evidence_count_as_records(self):
        self.new(body=BODY.replace("- [ ]", "- [x]"))
        self.reviewed("AP-1")
        for name in ("STATUS.md.py", "CHANGELOG.md/x.md", "runs/AP-1/run.py", "board/hook.sh", "tools/board.py",
                     "docs/workflow.md", ".claude/rules/RULES.md", "runs.md"):
            with self.subTest(name=name):
                path = self.root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("x")
                self.refused(f"{name} changed after", "move", "AP-1", "done")
                path.unlink()
        for name in ("STATUS.md", "docs/decisions/a.md", "runs/AP-1/evidence/log.txt", "admin/requests/a.md"):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text("---\nstatus: open\n---\n")
        self.ok("move", "AP-1", "done")

    def test_move_to_done_refuses_a_check_without_a_real_commit(self):
        self.new(body=BODY.replace("- [ ]", "- [x]"))
        self.reviewed("AP-1")
        for commit in ("--output=x", "0" * 40, "HEAD"):
            with self.subTest(commit=commit):
                self.record("AP-1", "03-test.md", "pass", commit)
                self.refused("03-test.md names no known commit", "move", "AP-1", "done")

    def test_a_damaged_record_is_refused_in_one_line(self):
        self.new(body=BODY.replace("- [ ]", "- [x]"))
        self.reviewed("AP-1")
        (self.root / "runs/AP-1/02-review.md").write_bytes(b"---\nresult: \xff\n---\n")
        result = self.run_tool("move", "AP-1", "done")
        self.assertEqual((result.returncode, result.stderr), (1, "refused: 02-review.md: not UTF-8 text\n"))

    def test_a_record_that_names_another_ticket_is_refused(self):
        self.new(body=BODY.replace("- [ ]", "- [x]"))
        self.reviewed("AP-1")
        path = self.root / "runs/AP-1/01-pm.md"
        path.write_text("---\nticket: AP-2\nresult: done\n---\n")
        self.refused("runs/AP-1/01-pm.md says ticket: AP-2", "move", "AP-1", "done")
        path.write_text("no frontmatter\n")
        self.refused("01-pm.md: no frontmatter", "move", "AP-1", "done")
        path.write_text("---\nresult: done\n---\n")  # no ticket: line, nothing to compare
        self.ok("move", "AP-1", "done")

    def test_ready_needs_a_closed_ticket_and_a_clean_tree(self):
        self.new(body=BODY.replace("- [ ]", "- [x]"))
        self.reviewed("AP-1")
        self.refused("not in done", "ready", "AP-1")
        self.ok("move", "AP-1", "done")
        self.refused("uncommitted", "ready", "AP-1")
        self.commit()
        self.ok("ready", "AP-1")
        (self.root / "tool.py").write_text("slipped in")
        self.commit()
        self.refused("tool.py changed after", "ready", "AP-1")

    def test_ready_refuses_a_record_without_model_or_tokens(self):
        self.new(body=BODY.replace("- [ ]", "- [x]"))
        self.reviewed("AP-1")
        for stage, result in (("compliance", "clear"), ("review", "merge"), ("test", "pass")):
            name = f"{'03' if stage == 'test' else '02'}-{stage}.md"
            for field, empty in (("model", dict(model="")), ("tokens_out", dict(tokens=""))):
                with self.subTest(record=name, field=field):
                    self.record("AP-1", name, result, **empty)
                    self.refused(f"{name} has an empty {field}:", "move", "AP-1", "done")
            self.record("AP-1", name, result)
        self.ok("move", "AP-1", "done")
        self.record("AP-1", "03-test.md", "pass", tokens="")
        self.commit()
        self.refused("03-test.md has an empty tokens_out:", "ready", "AP-1")

    def test_ready_looks_only_at_the_latest_record_of_a_stage(self):
        self.new(body=BODY.replace("- [ ]", "- [x]"))
        self.reviewed("AP-1")
        self.record("AP-1", "01-review.md", "merge", model="", tokens="")
        self.ok("move", "AP-1", "done")
        self.commit()
        self.ok("ready", "AP-1")

    def merged_main(self, publish=True, change=None, close=True):
        """A ticket whose checks passed at a commit, then an update from main: main gets a commit that changes tool.py
        (and anything else `change` writes) and the ticket branch merges it. With `publish` the main commit is also the
        ref origin/main, as after a fetch of a checked pull request."""
        self.new(body=BODY.replace("- [ ]", "- [x]"))
        self.git("init", "-q", "-b", "main")
        (self.root / "tool.py").write_text("old")
        (self.root / "twin.txt").write_text("new")
        (self.root / ".gitignore").write_text("kept.txt\n")
        (self.root / "kept.txt").write_text("new")
        self.commit()
        self.git("add", "-f", "kept.txt")
        self.git("commit", "-q", "-m", "kept")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("checkout", "-q", "-b", "ticket")
        (self.root / "fresh.py").write_text("the ticket's own file")
        self.reviewed("AP-1")
        if close:
            self.ok("move", "AP-1", "done")
            self.commit()
        self.git("checkout", "-q", "main")
        (self.root / "tool.py").write_text("new")
        for name, text in (change or {}).items():
            (self.root / name).write_text(text)
        self.commit()
        if publish:
            self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("checkout", "-q", "ticket")
        self.git("merge", "-q", "--no-edit", "main")

    def test_ready_ignores_a_file_that_came_unchanged_from_main(self):
        self.merged_main()
        self.ok("ready", "AP-1")

    def test_ready_still_refuses_what_main_does_not_hold(self):
        def edited(name="tool.py", text="mine"):
            (self.root / name).write_text(text)

        def deleted():
            self.git("rm", "-q", "tool.py")

        def vanished():
            (self.root / "fresh.py").unlink()

        def dod():
            self.edit("done/001-AP-1.md", "it stops", "it slows down")

        def executable():
            (self.root / "tool.py").chmod(0o755)

        def symlink():
            (self.root / "tool.py").unlink()
            (self.root / "tool.py").symlink_to("twin.txt")

        def unindexed():
            self.git("rm", "-q", "--cached", "kept.txt")

        cases = [("a", edited, "AP-1: tool.py changed after"), ("b", lambda: edited("other.py", "again"), "AP-1: other.py changed after"),
                 ("c", deleted, "AP-1: tool.py changed after"), ("d", vanished, "AP-1: fresh.py changed after"),
                 ("e", dod, "AP-1: the Definition of Done changed after"), ("f", executable, "AP-1: tool.py changed after"),
                 ("g", symlink, "AP-1: tool.py changed after"), ("h", unindexed, "AP-1: kept.txt changed after")]
        for case, change, reason in cases:
            with self.subTest(case=case):
                self.setUp()
                self.merged_main(change={"other.py": "from main"} if case == "b" else None)
                change()
                self.commit()
                self.refused(reason, "ready", "AP-1")

    def test_ready_counts_every_change_without_a_checked_main(self):
        for case in ("no ref", "no common commit", "a local main that no pull request checked"):
            with self.subTest(case=case):
                self.setUp()
                self.merged_main(publish=case != "a local main that no pull request checked")
                if case == "no ref":
                    self.git("update-ref", "-d", "refs/remotes/origin/main")
                if case == "no common commit":
                    empty = self.git("hash-object", "-t", "tree", "-w", "/dev/null")
                    self.git("update-ref", "refs/remotes/origin/main", self.git("commit-tree", empty, "-m", "x"))
                if case.startswith("a local main"):
                    self.git("update-ref", "refs/remotes/origin/main", "HEAD~1")
                self.refused("AP-1: tool.py changed after", "ready", "AP-1")

    def test_an_uncommitted_edit_is_not_ignored(self):
        self.merged_main(close=False)
        (self.root / "tool.py").write_text("mine")
        self.refused("AP-1: tool.py changed after", "move", "AP-1", "done")

    def test_move_refuses_an_unknown_ticket(self):
        self.refused("no such ticket", "move", "AP-9", "todo")

    # rank

    def test_rank_reorders_the_column(self):
        for title in "abc":
            self.new(title)
        self.ok("rank", "AP-3", "1")
        names = sorted(name for name in self.files() if "backlog" in name)
        self.assertEqual([name[-11:-3] for name in names], ["001-AP-3", "002-AP-1", "003-AP-2"])
        self.refused("positions 1 to 3", "rank", "AP-3", "4")

    # validate and export

    def test_validate_reports_every_column_and_status_mismatch(self):
        self.new()
        self.new()
        self.edit("backlog/001-AP-1.md", "status: backlog", "status: todo")
        self.edit("backlog/002-AP-2.md", "status: backlog", "status: done")
        self.refused("001-AP-1.md: status is todo", "validate")
        self.refused("002-AP-2.md: status is done", "validate")

    def test_validate_reports_other_damage(self):
        for old, new, reason in (("key: AP-1", "key: AP-7", "key is AP-7"),
                                 ("- [ ] it stops", "it stops", "no checkable"),
                                 ("title: A ticket", "title: A: ticket", "double quotes"),
                                 ("priority: P3", "priority: P9", "priority is P9"),
                                 ("---\nkey", "key", "no frontmatter")):
            with self.subTest(reason=reason):
                self.setUp()
                self.new()
                self.edit("backlog/001-AP-1.md", old, new)
                self.refused(reason, "validate")

    def test_validate_reports_a_duplicate_key(self):
        self.new()
        text = self.files()["board/backlog/001-AP-1.md"]
        (self.root / "board/todo/001-AP-1.md").write_text(text.replace("status: backlog", "status: todo"))
        self.refused("same key as", "validate")

    def test_export_holds_what_the_website_needs(self):
        self.new("Shown", "--epic", "EPIC-01")
        self.ok("export")
        data = json.loads((self.root / "dist/board.json").read_text())
        ticket = data["tickets"][0]
        self.assertEqual((ticket["key"], ticket["status"], ticket["rank"]), ("AP-1", "backlog", 1))
        self.assertEqual(ticket["problem"], "It hurts.")
        self.assertEqual(ticket["definition_of_done"], [{"done": False, "text": "it stops"}])
        self.assertEqual(data["epics"][0]["description"], "About X.")

    def test_export_refuses_an_invalid_board(self):
        self.new()
        self.edit("backlog/001-AP-1.md", "priority: P3", "priority: P9")
        self.refused("not valid", "export")

    # the queue, the export's added fields and the epics' side

    def put(self, column, rank, number, priority="P3", epic="", blocked_by="", title=None):
        """Write a ticket straight into a column, so that names, keys and priorities need not follow the rank."""
        key = f"AP-{number}"
        done = "- [x] it stopped" if column == "done" else "- [ ] it stops"
        (self.root / "board" / column / f"{rank:03d}-{key}.md").write_text(
            f"---\nkey: {key}\ntitle: {title or 'T' + str(number)}\ntype: Task\nstatus: {column}\n"
            f"priority: {priority}\nepic: {epic}\nui: no\nestimate:\nblocked_by: {blocked_by}\nsource: maintainer\n"
            f"created: 2026-12-16\nupdated: 2026-12-16\n---\n\n## Problem\n\nIt hurts.\n\n"
            f"## Definition of Done\n\n{done}\n\n## Related\n\n## Comments\n")
        (self.root / "board" / "README.md").write_text("**Next free key: AP-99.**\n")

    def shuffled(self):
        """Name order, key order and priority order all differ from the rank."""
        self.put("todo", 1, 12, "P4")
        self.put("todo", 2, 3, "P1")
        self.put("todo", 3, 20, "P2")
        self.put("backlog", 1, 30, "P1")
        self.put("backlog", 2, 2, "P3")
        self.put("in-progress", 1, 8, "P4")
        self.put("in-review", 1, 15, "P4")
        self.put("done", 1, 1, "P1")
        (self.root / "board" / "cancelled").mkdir(exist_ok=True)
        self.put("cancelled", 1, 4, "P1")

    def exported(self):
        return json.loads(self.ok("export", "--out", "-"))

    def test_queue_is_in_review_in_progress_todo_backlog_each_by_rank(self):
        self.shuffled()
        expected = ["AP-15", "AP-8", "AP-12", "AP-3", "AP-20", "AP-30", "AP-2"]
        self.assertEqual(board.Board(self.root).queue(), expected)
        self.assertEqual(self.exported()["queue"], expected)

    def test_the_queue_follows_the_sentence_in_the_workflow(self):
        text = (Path(__file__).resolve().parents[2] / "docs" / "workflow.md").read_text()
        found = re.search(r"in-review before\s+in-progress before\s+todo before\s+backlog", text)
        self.assertTrue(found, "the sentence on the order of the columns is gone from docs/workflow.md")
        written = re.split(r"\s+before\s+", found[0])
        self.assertEqual(board.QUEUE_COLUMNS, written)

    def test_export_adds_side_blockers_file_and_kitchen(self):
        self.put("done", 1, 1)
        self.put("todo", 1, 2, epic="EPIC-01", blocked_by="AP-1")
        self.put("todo", 2, 3, blocked_by="AP-4, request/nothing")
        self.put("backlog", 1, 4)
        (self.root / "runs" / "AP-2").mkdir(parents=True)
        tickets = {ticket["key"]: ticket for ticket in self.exported()["tickets"]}
        self.assertEqual((tickets["AP-2"]["side"], tickets["AP-3"]["side"]), ("support", ""))
        self.assertEqual(tickets["AP-2"]["open_blockers"], [], "a done ticket clears a blocker")
        self.assertEqual(tickets["AP-3"]["open_blockers"], ["AP-4", "request/nothing"])
        self.assertEqual(tickets["AP-2"]["file"], "board/todo/001-AP-2.md")
        self.assertEqual((tickets["AP-2"]["kitchen"], tickets["AP-3"]["kitchen"]), ("runs/AP-2", ""))

    def test_an_epic_needs_a_known_side(self):
        epic = "epics/01-x.md"
        self.edit(epic, "side: support\n", "")
        self.refused("side is empty", "validate")
        self.edit(epic, "status: active\n", "status: active\nside: both\n")
        self.refused("side is both", "validate")
        self.edit(epic, "side: both", "side: product")
        self.ok("validate")

    def test_export_to_stdout_reads_only_and_runs_no_git(self):
        self.shuffled()
        before = sorted(str(path.relative_to(self.root)) for path in self.root.rglob("*"))
        out = io.StringIO()
        with mock.patch.object(board.Board, "git", side_effect=AssertionError("git was run")), \
                contextlib.redirect_stdout(out):
            self.assertEqual(board.main(["--root", str(self.root), "export", "--out", "-"]), 0)
        self.assertEqual(json.loads(out.getvalue())["queue"][0], "AP-15")
        self.assertEqual(sorted(str(path.relative_to(self.root)) for path in self.root.rglob("*")), before)
        self.assertFalse((self.root / "dist").exists())

    # the columns of pushed branches (AP-61)

    def statuses(self, columns, **fields):
        data = {"version": 1, "at": board.datetime.datetime.now(board.datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "ok": True, "columns": columns, **fields}
        path = self.root / "columns.json"
        path.write_text(json.dumps(data))
        return path

    def test_export_lays_the_branches_columns_over_mains_and_nothing_else(self):
        self.shuffled()
        path = self.statuses({"AP-30": "in-progress", "AP-2": "in-review", "AP-1": "in-progress", "AP-15": "in-progress"})
        data = json.loads(self.ok("export", "--out", "-", "--statuses", str(path)))
        tickets = {ticket["key"]: ticket for ticket in data["tickets"]}
        self.assertEqual({key: tickets[key]["status"] for key in ("AP-30", "AP-2", "AP-1", "AP-15")},
                         {"AP-30": "in-progress", "AP-2": "in-review", "AP-1": "done", "AP-15": "in-review"})
        self.assertEqual(data["queue"], ["AP-15", "AP-2", "AP-8", "AP-30", "AP-12", "AP-3", "AP-20"])
        self.assertEqual(tickets["AP-30"]["file"], "board/backlog/001-AP-30.md")  # main's file, the link that exists
        self.assertEqual(data["statuses"]["source"], "branches")
        plain = json.loads(self.ok("export", "--out", "-"))
        self.assertEqual(plain["statuses"], {"source": "main", "age": None})
        self.assertEqual((data["epics"], data["columns"]), (plain["epics"], plain["columns"]))
        changed = [ticket for ticket in data["tickets"] if ticket not in plain["tickets"]]
        self.assertEqual(sorted(ticket["key"] for ticket in changed), ["AP-2", "AP-30"])
        for ticket in changed:
            other = next(t for t in plain["tickets"] if t["key"] == ticket["key"])
            self.assertEqual(set(ticket), set(other))
            self.assertEqual({name for name in ticket if ticket[name] != other[name]}, {"status"})

    def test_an_unusable_statuses_file_gives_mains_columns(self):
        self.shuffled()
        now = board.time.time()
        cases = {"ok false": self.statuses({"AP-30": "in-review"}, ok=False),
                 "stale": self.statuses({"AP-30": "in-review"}, at="2026-01-01T00:00:00Z")}
        for why, path in cases.items():
            self.assertEqual(board.read_statuses(path, now), (None, None), why)
        self.assertEqual(board.read_statuses(self.root / "absent.json", now), (None, None))
        self.assertEqual(board.read_statuses(self.statuses({"AP-30": "todo"}), now), (None, None))
        self.assertEqual(board.read_statuses(self.statuses({"AP-30": "in-review"}), now)[0], {"AP-30": "in-review"})
        self.assertEqual(board.shown_column("done", "in-review"), "done")
        self.assertEqual(board.shown_column("in-review", "in-progress"), "in-review")

    def test_export_with_statuses_still_runs_no_git_and_validate_never_reads_them(self):
        self.shuffled()
        path = self.statuses({"AP-30": "in-review"})
        out = io.StringIO()
        with mock.patch.object(board.Board, "git", side_effect=AssertionError("git was run")), \
                contextlib.redirect_stdout(out):
            self.assertEqual(board.main(["--root", str(self.root), "export", "--out", "-", "--statuses", str(path)]), 0)
        self.assertEqual(json.loads(out.getvalue())["queue"][:2], ["AP-15", "AP-30"])
        with mock.patch.object(board, "read_statuses", side_effect=AssertionError("read")):
            self.ok("validate")


if __name__ == "__main__":
    unittest.main()
