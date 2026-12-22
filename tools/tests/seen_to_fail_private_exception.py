"""Seen to fail (RULES.md section 3) for AP-66: the one exception of tools/check_private.py.

Each broken version is put into a copy of the files its tests need, a Git repository of its own in a temporary folder,
after asserting that each text it replaces occurs exactly once. The tests named with it must then fail, and for the
reason named with it: a case that must be refused is "let through", so a broken version that merely crashes does not
count. The tests run with `python3 -B` and PYTHONDONTWRITEBYTECODE=1, so no stale byte code can let one pass. The
unchanged copy must first pass every test named. The numbers are the rows of runs/AP-66/01-plan.md, and 14b and 25g
those of runs/AP-66/03-plan-decision.md. A result ends with the modes of the check in which the case failed, or "-" for
a test that is not split by mode.

Run: python3 -B tools/tests/seen_to_fail_private_exception.py [row ...]   (a few minutes; it changes nothing here)
Exit 1 when a broken version is not caught, 2 when the unchanged copy fails.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
NEEDED = ("tools", ".claude", "infra/worker")
CK, SCRIPT = "tools/check_private.py", "infra/worker/install-worker.sh"
SECONDS = 300
ALL = ("files", "staged", "commits")
W = "WorkerScriptTest."
LET, GOOD_REFUSED = "let through", "a good one refused"


def joined(value):
    """An address from its pieces, because this file is checked like any other."""
    return value.replace(" ", "")


PATH = "name == EXCEPTED_PATH"
SEEN = "whole_word(text, match) not in allowed"
WORD = "whole_word(text, match)"
CONTENT = "    def content(self, name, data, allowed=()):\n        place = self.name(name)\n"
FOUND = '        text = unicodedata.normalize("NFC", INVISIBLE.sub("", text))\n'
RESULT = "        return sorted({(bisect.bisect_left(breaks, match.start()) + 1, kind) for match, kind in spots})"
AROUND = "text[text.rfind('\\n', 0, match.start()) + 1:].split('\\n')[0]"  # the line of a finding
ADDED = "        self.objects(added)\n"
STAGED = '''        self.objects((sha, name, mode) for status, mode, sha, name in changes("diff", "--cached")
                     if status != "D" and mode != "160000")'''
LISTED = "        listed = text_of("
SHAPE = "    if fields[-1] or len(heads) != len(names) or not all(heads) or not all(names):"
EARLY = "        rev = [line for line in text_of(git('rev-list', '--objects', *revisions, '--')).splitlines()]\n"

# (row, what is broken, [(file, old text, new text), ...], the words the failure must hold, tests)
BROKEN = [
    ("pass-1", "no exception at all", [(CK, "return EXCEPTED if regular and " + PATH + " else ()", "return ()")],
     GOOD_REFUSED, "test_the_script_passes_in_every_mode test_the_script_deleted_and_added_again_passes "
     "test_a_merge_that_brings_the_script_in_passes"),
    ("pass-2", "the list is read from a file in tools/, which the installed copy does not have",
     [(CK, "    return EXCEPTED if regular", "    here = Path(__file__).resolve().parent.name == 'tools'\n"
       "    return EXCEPTED if here and regular")],
     GOOD_REFUSED, "test_the_installed_hooks_pass_the_script_and_refuse_a_copy"),
    ("1", "the path test is always true", [(CK, PATH, "True")], LET, "test_01_the_content_in_another_file"),
    ("2", "the path test is 'ends with'", [(CK, PATH, "name.endswith(EXCEPTED_PATH)")], LET,
     "test_02_the_path_below_another_folder"),
    ("3", "the path test ignores case", [(CK, PATH, "name.lower() == EXCEPTED_PATH")], LET,
     "test_03_the_path_in_other_letter_case"),
    ("4", "names come from rev-list only",
     [(CK, ADDED, EARLY + "        added = [(line[:40], line[41:] or 'a file', '100644') for line in rev]\n" + ADDED)],
     LET, "test_04_a_copy_in_the_same_commit"),
    ("5", "the log's list is left out where rev-list lists no file version",
     [(CK, ADDED, EARLY + "        added = [one for one in added if one[0] in {line[:40] for line in rev}]\n" + ADDED)],
     LET, "test_05_a_copy_in_a_later_commit"),
    ("6", "names that add no object are checked as names only",
     [(CK, ADDED, EARLY + "        [self.name(name) for _, name, _ in added]\n"
       "        added = [one for one in added if one[0] in {line[:40] for line in rev}]\n" + ADDED),
      (CK, STAGED, "        old = text_of(git('rev-list', '--objects', 'HEAD'))\n"
       + STAGED.replace('mode != "160000"', 'mode != "160000" and (sha not in old or self.name(name) is None)'))],
     LET, "test_06_a_rename_away"),
    ("7", "the first name of each hash wins",
     [(CK, ADDED, "        added = list({one[0]: one for one in reversed(added)}.values())\n" + ADDED)],
     LET, "test_07_a_copy_added_and_removed_in_the_range"),
    ("8", "-m in place of --diff-merges=separate", [(CK, '"--diff-merges=separate"', '"-m"')], LET,
     "test_08_a_copy_added_by_a_merge_commit"),
    ("9", "the name is cut at the line break", [(CK, PATH, 'name.split("\\n")[0] == EXCEPTED_PATH')], LET,
     "test_09_the_path_followed_by_a_line_break"),
    ("10", "a hash without a name counts as the covered file",
     [(CK, 'line[41:] or "a file", "")', 'EXCEPTED_PATH, "100644")')], LET,
     "test_10_a_tag_straight_to_the_file_version"),
    ("11", "the mode is not looked at", [(CK, "exception(name, mode in REGULAR)", "exception(name, True)")], LET,
     "test_11_a_symlink_at_the_path"),
    ("12", "the symlink branch passes the exception",
     [(CK, "os.fsencode(os.readlink(path)))", "os.fsencode(os.readlink(path)), exception(name, True))")], LET,
     "test_12_a_symlink_at_the_path_on_the_disk"),
    ("13", "--no-relative is left out", [(CK, ' "--no-relative",', "")], LET,
     "test_13_a_check_run_from_a_folder_with_relative_names"),
    ("14", "any address passes at the path", [(CK, SEEN, "not allowed")], LET, "test_14_an_unlisted_address"),
    ("14b", "a line that holds a listed value is skipped for addresses",
     [(CK, SEEN, f"not any(value in {AROUND} for value in allowed)")], LET,
     "test_14b_an_unlisted_address_on_the_line_of_a_listed_value"),
    ("15", "compared as 'is in the network'",
     [(CK, SEEN, "not any(ipaddress.ip_address(match[0]) in ipaddress.ip_network(value) for value in allowed)")], LET,
     "test_15_a_host_inside_a_listed_range"),
    ("16", "the prefix length is cut before comparing",
     [(CK, SEEN, f"{WORD}.split('/')[0] not in [value.split('/')[0] for value in allowed]")], LET,
     "test_16_a_listed_range_with_another_prefix_length"),
    ("17", "the word only has to start with a listed value",
     [(CK, SEEN, f"not {WORD}.startswith(tuple(allowed))")], LET, "test_17_a_listed_range_with_one_more_digit"),
    ("18", "a listed value only has to start with the word",
     [(CK, SEEN, f"not any(value.startswith({WORD}) for value in allowed)")], LET,
     "test_18_a_listed_range_without_its_prefix"),
    ("19", "the last character is not compared",
     [(CK, SEEN, f"{WORD}[:-1] not in [value[:-1] for value in allowed]")], LET,
     "test_19_the_dns_address_with_its_last_digit_changed"),
    ("20", "IPv6 is not compared", [(CK, SEEN, f"not (allowed and ':' in match[0]) and {SEEN}")], LET,
     "test_20_the_ipv6_dns_address_with_its_last_digit_changed"),
    ("21", "the prefix is cut for values listed without one",
     [(CK, SEEN, f"{SEEN} and {WORD}.split('/')[0] not in allowed")], LET,
     "test_21_the_dns_address_with_a_prefix_length"),
    ("22", "the side before is not looked at", [(CK, "return before + match[0] + after", "return match[0] + after")], LET,
     "test_22_a_listed_value_glued_to_text_before_it"),
    ("23", "the word ends where the address pattern ends",
     [(CK, SEEN, f"{SEEN} and match[0] not in allowed")], LET, "test_23_a_listed_value_glued_to_text_after_it"),
    ("24", "the UTF-16 branch passes the exception",
     [(CK, 'data.decode("utf-16", errors="replace"))', 'data.decode("utf-16", errors="replace"), allowed)')], LET,
     "test_24_the_script_in_utf_16"),
    ("25a", "email addresses are skipped at the path",
     [(CK, "for match in ADDRESS.finditer(text)\n", "for match in ADDRESS.finditer(text) if not allowed\n"),
      (CK, "                 if not NO_REPLY.fullmatch(match[0]) and", "                 if not NO_REPLY.fullmatch(match[0]) if")],
     LET, "test_25a_an_email_address"),
    ("25b", "credentials are skipped at the path",
     [(CK, "for match in pattern.finditer(text)]\n        spots += [(match, \"a home",
       "for match in pattern.finditer(text) if not allowed]\n        spots += [(match, \"a home")], LET,
     "test_25b_a_credential"),
    ("25c", "home paths are skipped at the path",
     [(CK, "for match in HOME.finditer(text)]", "for match in HOME.finditer(text) if not allowed]")], LET,
     "test_25c_a_home_path"),
    ("25d", "phone numbers are skipped at the path",
     [(CK, "for match in PHONE.finditer(text)]", "for match in PHONE.finditer(text) if not allowed]")], LET,
     "test_25d_a_phone_number"),
    ("25e", "the private list is skipped at the path",
     [(CK, "for pattern in self.private for", "for pattern in self.private if not allowed for")], LET,
     "test_25e_a_value_of_the_private_list"),
    ("25f", "an excepted place is dropped for all kinds",
     [(CK, RESULT, f"        spots = [(match, kind) for match, kind in spots if {SEEN}]\n" + RESULT)], LET,
     "test_25f_a_listed_value_that_is_also_on_the_private_list"),
    ("25g", "a line that holds a listed value is skipped for every kind",
     [(CK, RESULT, "        spots = [(match, kind) for match, kind in spots\n"
       f"                 if not any(value in {AROUND} for value in allowed)]\n" + RESULT)], LET,
     "test_25g_an_email_address_on_the_line_of_a_listed_value"),
    ("26a", "a text has the list as its default",
     [(CK, "def text(self, place, text, allowed=()):", "def text(self, place, text, allowed=EXCEPTED):")], LET,
     "test_26a_a_listed_value_in_a_commit_message"),
    ("26b", "a name passes the list", [(CK, "in self.found(name)]\n        self.problems += [f\"{place} holds",
                                        "in self.found(name, allowed=EXCEPTED)]\n        self.problems += [f\"{place} holds")],
     LET, "test_26b_a_listed_value_in_a_branch_name"),
    ("26c", "the tag branch passes the list",
     [(CK, 'self.text(f"tag {sha[:7]}", content.decode("utf-8", errors="replace"))',
       'self.text(f"tag {sha[:7]}", content.decode("utf-8", errors="replace"), EXCEPTED)')], LET,
     "test_26c_a_listed_value_in_the_message_of_a_tag"),
    ("27", "a content has the exception by default and compares the last part of the name",
     [(CK, CONTENT, CONTENT.replace("allowed=()", "allowed=None") + "        if allowed is None:\n"
       "            allowed = EXCEPTED if name.split('/')[-1] == EXCEPTED_PATH.split('/')[-1] else ()\n")], LET,
     "test_27_the_script_sent_with_gh"),
    ("28", "the check reads lines that ask for another address from the file",
     [(CK, FOUND, FOUND + "        allowed = allowed and (*allowed, *re.findall(r'allow (\\S+)', text))\n")], LET,
     "test_28_a_line_in_the_script_that_asks_for_another_address"),
    ("29", "the list is read from the content",
     [(CK, FOUND, FOUND + "        allowed = allowed and (*allowed, *(value.replace(' ', '') for line in re.findall("
       "r'EXCEPTED = (.*)', text)\n                                           for value in re.findall(r'\"(.*?)\"', line)))\n")],
     LET, "test_29_a_longer_list_in_the_script"),
    ("30", "the check's own path is covered too", [(CK, PATH, "name in (EXCEPTED_PATH, 'tools/check_private.py')")], LET,
     "test_30_a_listed_value_written_plainly_in_the_check"),
    ("31a", "the list has one more value", [(CK, "    \"100. 100. 100. 100\",", "    \"10. 9. 8. 7\", \"100. 100. 100. 100\",")],
     "Lists differ", "test_31a_the_list_holds_these_eleven_values_and_no_other"),
    ("31b", "the path is a set of two",
     [(CK, f'EXCEPTED_PATH = "{SCRIPT}"', f'EXCEPTED_PATH = ("{SCRIPT}", "infra/worker/other.sh")'),
      (CK, PATH, "name in EXCEPTED_PATH")], "!= 'infra/worker/install-worker.sh'",
     "test_31b_the_exception_holds_at_one_path"),
    ("32", "the shape of a list of changes is not checked", [(CK, SHAPE, "    if False:")], "Refused not raised",
     "test_32_a_list_of_changes_that_cannot_be_read"),
    ("condition-5", "a finding shows the address", [(CK, '(match, "an IP address")', '(match, f"an IP address {match[0]}")')],
     "part of the value is printed", "test_a_refusal_at_the_path_shows_place_and_kind_only"),
    ("bad-input", "a byte that does not decode is dropped",
     [(CK, 'data.decode("utf-8", errors="replace"), allowed)', 'data.decode("utf-8", errors="ignore"), allowed)')], LET,
     "test_bad_input_at_the_path"),
    ("size", "the word around a finding is not cut",
     [(CK, "text[max(0, match.start() - 60):match.start()]", "text[:match.start()]"),
      (CK, "text[match.end():match.end() + 60]", "text[match.end():]")], "too slow", "test_a_large_script_is_checked_quickly"),
    ("33", "a listed value is taken out of the script", [(SCRIPT, joined(", 224. 0. 0. 0/4").replace(",", ", "), "")],
     "Lists differ", W + "test_33_the_script_holds_exactly_the_listed_values"),
    ("34", "the script is not executable", [(SCRIPT, lambda path: path.chmod(0o644), None)],
     "not an executable file in git", W + "test_34_the_script_is_executable_in_git"),
    ("35", "the script is absent", [(SCRIPT, Path.unlink, None)], "a dead name",
     W + "test_35_what_the_guide_names_stands_beside_it"),
]


def copy(tree):
    """The tracked files that the tests need, as they are in the working tree."""
    listed = subprocess.run(["git", "-C", str(REPO), "ls-files", "-z", *NEEDED], check=True, capture_output=True).stdout
    for name in os.fsdecode(listed).split("\0"):
        if name and (REPO / name).is_file():
            (tree / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO / name, tree / name)


def run(tree, tests):
    for command in (["init", "-q"], ["add", "-A"]):  # after the change, so that git holds the broken version
        subprocess.run(["git", "-C", str(tree), *command], check=True, capture_output=True)
    done = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "unittest",
                           *("test_check_private." + (test if "." in test else f"ExceptionTest.{test}")
                             for test in tests.split())],
                          cwd=tree / "tools" / "tests", env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
                          capture_output=True, text=True, timeout=SECONDS)
    return done.returncode != 0, done.stderr


def main(argv):
    chosen = [broken for broken in BROKEN if not argv or broken[0] in argv]
    if len({broken[0] for broken in chosen}) != len(set(argv) or BROKEN):
        print("there is no such row")
        return 2
    tests = " ".join(dict.fromkeys(test for broken in chosen for test in broken[4].split()))
    with tempfile.TemporaryDirectory() as folder:
        copy(Path(folder))
        failed, said = run(Path(folder), tests)
        print(f"unchanged copy: {len(tests.split())} tests, {said.strip().splitlines()[-1]}", flush=True)
        if failed:
            return 2
    missed = 0
    for row, what, replacements, reason, tests in chosen:
        for test in tests.split():  # one at a time, so that each is seen to fail
            with tempfile.TemporaryDirectory() as folder:
                tree = Path(folder)
                copy(tree)
                for path, old, new in replacements:
                    if callable(old):
                        old(tree / path)
                        continue
                    text = (tree / path).read_text()
                    assert text.count(old) == 1, (row, path, text.count(old))
                    (tree / path).write_text(text.replace(old, new))
                failed, said = run(tree, test)
            caught = failed and reason in said and "the check failed (" not in said
            missed += not caught
            modes = [mode for mode in (*ALL, "message") if f"mode='{mode}'" in said]
            print(f"{'FAILS' if caught else 'NOT CAUGHT'} | {row} | {what} | {test} | {', '.join(modes) or '-'}", flush=True)
    print(f"{len(chosen)} broken versions, {missed} not caught")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
