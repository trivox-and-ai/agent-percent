"""Seen to fail (RULES.md section 3) for AP-72: an IPv6 address directly after the colon of a key, in tools/check_private.py.

Each broken version is put into a copy of the files its tests need, a Git repository of its own in a temporary folder,
after asserting that each text it replaces occurs exactly once. The tests named with it must then fail, and for the
reason named with it: a case that must be refused is "let through", a case that must pass is "a good one refused", so a
broken version that merely crashes does not count. The tests run with `python3 -B` and PYTHONDONTWRITEBYTECODE=1, so no
stale byte code can let one pass. The unchanged copy must first pass every test named. The rows are those of
runs/AP-72/01-plan.md. Every K row is run a second time with version 0: tools/check_private.py of the ref `base` (the
check before this change), read with `git show`, in place of the whole file. A clone that has no ref `base` names the
commit with --base. A result ends with the modes of the check in which the case failed, or "-".

Run: python3 -B tools/tests/seen_to_fail_private_after_colon.py [--base <commit>] [row ...]
(several minutes; it changes nothing here). Exit 1 when a broken version is not caught, 2 when the unchanged copy fails.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
NEEDED = ("tools", ".claude", "infra/worker")
CK, HOOK = "tools/check_private.py", ".claude/hooks/private_data.py"
TESTS = "tools/tests/test_check_private.py"
SECONDS = 300
LET, GOOD_REFUSED = "let through", "a good one refused"

KEY_ALT1 = "(?![0-9a-f]{1,4}:)[\\w.-]+|"
SECOND = "|(?<![\\w.:]))"
# BODY is made from IP6, so a broken BODY is a broken IP6 line; IP6 alone never finds a K row (version 0 shows it).
BODY_START = 'IP6 = re.compile(r"(?<![\\w:.])(?:[0-9a-f]{0,4}:){2,7}'
BODY_END = '[0-9a-f]{0,4}(?![\\w:])", re.I)\n# IP6 without'
FOUND = "map(address_at, pattern.finditer(text))"
SEEN = "whole_word(text, match) not in allowed"
NO_ALLOWANCE = (CK, '    if text.count(":") == 2 and address in NO_HOST:  # a slice with a step or a short name, never a '
                    'host\n        return False\n', "")
PARSE = (CK, "    except ValueError:\n        return False\n", "    except ValueError:\n        return True\n")
K1 = (CK, BODY_START, BODY_START.replace("{2,7}", "{3,7}"))
VERSION_0 = "version 0"
A = "AfterColonTest."
E = "ExceptionTest."
P = "PrivateTest."
REWRITE = '"2a01:4f8:1" + ":2::1", "fe80"'
UNDONE = '"2a01:4f8" + ":1' + ':2::1", "fe80"'  # the line before the step-1 rewrite, in pieces

# (row, what is broken, [(file, old text, new text), ...], the words the failure must hold, tests)
BROKEN = [
    ("K1", "BODY's repetition is {3,7}", [K1], LET, A + "test_k01_a_key_and_two_colons"),
    ("K2", "BODY's repetition is {2,2}", [(CK, BODY_START, BODY_START.replace("{2,7}", "{2,2}"))], LET,
     A + "test_k02_a_key_and_three_colons_or_more"),
    ("K3a", "a key must end in a letter after f", [(CK, KEY_ALT1, KEY_ALT1.replace("[\\w.-]+|", "[\\w.-]*[g-z_.-]|"))],
     LET, A + "test_k03a_a_key_that_ends_in_a_hex_digit"),
    ("K3b", "a key must end in a letter after f", [(CK, KEY_ALT1, KEY_ALT1.replace("[\\w.-]+|", "[\\w.-]*[g-z_.-]|"))],
     LET, A + "test_k03b_a_longer_key_that_ends_in_a_hex_digit"),
    ("K3c", "a key of one or two letters is no key",
     [(CK, KEY_ALT1, KEY_ALT1.replace("(?![0-9a-f]{1,4}:)", "(?![0-9a-z]{1,2}:|[0-9a-f]{1,4}:)"))], LET,
     A + "test_k03c_a_short_key_of_letters"),
    ("K4a", "a key of any number of hex digits is no key",
     [(CK, KEY_ALT1, KEY_ALT1.replace("{1,4}", "+"))], LET, A + "test_k04a_a_key_of_eight_hex_letters"),
    ("K4b", "a key of any number of hex digits is no key",
     [(CK, KEY_ALT1, KEY_ALT1.replace("{1,4}", "+"))], LET, A + "test_k04b_a_key_of_five_digits"),
    ("K5a", "the key's second alternative is removed", [(CK, SECOND, ")")], LET, A + "test_k05a_a_quoted_key"),
    ("K5b", "the key's second alternative is removed", [(CK, SECOND, ")")], LET, A + "test_k05b_a_closing_bracket"),
    ("K6a", "a key may not follow a colon", [(CK, "(?<![\\w.-])(?![0-9a-f]", "(?<![\\w.:-])(?![0-9a-f]")], LET,
     A + "test_k06a_a_chain_of_keys"),
    ("K6b", "a key may not follow a colon", [(CK, "(?<![\\w.-])(?![0-9a-f]", "(?<![\\w.:-])(?![0-9a-f]")], LET,
     A + "test_k06b_a_chain_of_keys_with_a_hex_key_between"),
    ("K7a", "a match after a key is not judged without its last colon",
     [(CK, FOUND, "(address_at(match) if pattern is not AFTER_KEY else match for match in pattern.finditer(text))")],
     LET, A + "test_k07a_followed_by_a_colon"),
    ("K7b", "a match after a key is not judged without its last colon",
     [(CK, FOUND, "(address_at(match) if pattern is not AFTER_KEY else match for match in pattern.finditer(text))")],
     LET, A + "test_k07b_followed_by_a_colon_and_a_space"),
    ("K8a", "BODY's look-ahead also refuses /", [(CK, BODY_END, BODY_END.replace(":])", ":/])"))], LET,
     A + "test_k08a_a_network_with_a_prefix"),
    ("K8b", "BODY's look-ahead also refuses /", [(CK, BODY_END, BODY_END.replace(":])", ":/])"))], LET,
     A + "test_k08b_an_address_with_a_prefix"),
    ("K8c", "BODY's look-ahead also refuses %", [(CK, BODY_END, BODY_END.replace(":])", ":%])"))], LET,
     A + "test_k08c_with_a_zone"),
    ("K9a", "the second alternative needs a character before", [(CK, SECOND, "|(?<=[^\\w.:]))")], LET,
     A + "test_k09a_a_colon_at_the_start_of_the_text"),
    ("K9b", "the second alternative also refuses white space", [(CK, SECOND, "|(?<![\\w.:\\s]))")], LET,
     A + "test_k09b_a_colon_after_white_space"),
    ("K10", "re.I is left off BODY", [(CK, BODY_END, BODY_END.replace(", re.I)", ")"))], LET, A + "test_k10_upper_case"),
    ("K11", "BODY's repetition is {2,6}", [(CK, BODY_START, BODY_START.replace("{2,7}", "{2,6}"))], LET,
     A + "test_k11_all_eight_groups"),
    ("K12a", "a key holds no dot", [(CK, KEY_ALT1, KEY_ALT1.replace("[\\w.-]+|", "[\\w-]+|"))], LET,
     A + "test_k12a_a_dotted_key"),
    ("K12b", "a key holds no dash", [(CK, KEY_ALT1, KEY_ALT1.replace("[\\w.-]+|", "[\\w.]+|"))], LET,
     A + "test_k12b_a_dashed_key"),
    ("K13", "a key's colon may not be followed by a colon", [(CK, '):(?!:(?!:))"', '):(?!:)"')], LET,
     A + "test_k13_an_address_that_starts_with_two_colons"),
    ("K14", "a name is not checked for addresses",
     [(CK, "kinds = [kind for _, kind in self.found(name)]",
       'kinds = [kind for _, kind in self.found(name) if kind != "an IP address"]')], LET, A + "test_k14_in_a_file_name"),
    ("K15", "the message branch and the commits' messages are not checked",
     [(CK, 'scan.text("the commit message", args.file.read_text(encoding="utf-8", errors="replace"))',
       'scan.text("the commit message", "")'),
      (CK, 'self.text(f"{commit}, message", message)', 'self.text(f"{commit}, message", "")')], LET,
     A + "test_k15_in_a_commit_message"),
    ("K16", "push checks only the remote ref", [(CK, '                self.name(local_ref, "a branch or tag name")\n', "")],
     LET, A + "test_k16_in_a_branch_name"),
    ("K17", "the tag branch of objects is skipped",
     [(CK, 'self.text(f"tag {sha[:7]}", content.decode("utf-8", errors="replace"))', "pass")], LET,
     A + "test_k17_in_a_tag_message"),
    ("K18a", "the hook does not scan the command",
     [(HOOK, '        scan.text("the command", text)\n', ""),
      (HOOK, '        scan.text("the command", "\\n".join(args))\n', "")], LET,
     A + "test_k18a_in_the_body_of_a_gh_command_that_sends_text"),
    ("K18b", "the hook does not scan the files it sends",
     [(HOOK, "            scan.content(path.name, path.read_bytes())", "            pass")], LET,
     A + "test_k18b_in_a_body_file_of_a_gh_command_that_sends_text"),
    ("K19", "after a key the exception compares the address alone",
     [(CK, SEEN, f"(match[0] if pattern is AFTER_KEY else whole_word(text, match)) not in allowed")], LET,
     A + "test_k19_a_listed_value_glued_to_a_key_in_the_worker_script"),
    ("P1", "a match that does not parse counts as an address", [PARSE], GOOD_REFUSED, A + "test_p01_times"),
    ("P2a", "a match that does not parse counts as an address", [PARSE], GOOD_REFUSED,
     A + "test_p02a_slices_that_do_not_parse"),
    ("P2b", "the allowance of the first eighth is dropped", [NO_ALLOWANCE], GOOD_REFUSED,
     A + "test_p02b_slices_in_the_first_eighth"),
    ("P3", "every run is a key", [(CK, KEY_ALT1, KEY_ALT1.replace("(?![0-9a-f]{1,4}:)", ""))], GOOD_REFUSED,
     A + "test_p03_rows_of_hex_groups"),
    ("P4a", "the unspecified test is dropped", [(CK, "address.is_unspecified or ", "")], GOOD_REFUSED,
     A + "test_p04a_unspecified"),
    ("P4b", "the loopback test is dropped", [(CK, "address.is_loopback or ", "")], GOOD_REFUSED,
     A + "test_p04b_loopback_after_a_key"),
    ("P5", "the IPv6 documentation range shrinks to one address", [(CK, '"2001:db8::/32"', '"2001:db8::/128"')],
     GOOD_REFUSED, A + "test_p05_a_documentation_address_after_a_key"),
    ("P6", "a key may end in two colons", [(CK, '):(?!:(?!:))"', ')::?(?!:(?!:))"')], GOOD_REFUSED,
     A + "test_p06_a_name_of_hex_letters_after_a_namespace"),
    ("P7", "a key may end in two colons", [(CK, '):(?!:(?!:))"', ')::?(?!:(?!:))"')], GOOD_REFUSED,
     A + "test_p07_a_name_after_a_trait"),
    ("P8", "a match that does not parse counts as an address", [PARSE], GOOD_REFUSED,
     A + "test_p08_other_text_with_colons"),
    ("P9", "a listed value is taken out of the list", [(CK, '"fe80: :/10", ', "")], GOOD_REFUSED,
     E + "test_the_script_passes_in_every_mode"),
    ("P10", "IP6's look-behind also refuses [, so BODY keeps it", [(CK, 'IP6 = re.compile(r"(?<![\\w:.])',
                                                                    'IP6 = re.compile(r"(?<![\\w:.\\[])')], "AssertionError", A + "test_p10_the_pattern_of_ip6_is_the_body_after_its_look_behind"),
    ("P11", "the step-1 rewrite is undone", [(TESTS, REWRITE, UNDONE)], "something private would be published",
     P + "test_this_repository_is_clean"),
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
    names = ["test_check_private." + test for test in tests.split()]
    done = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "unittest", *names], cwd=tree / "tools/tests",
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, capture_output=True, text=True,
                          timeout=SECONDS)
    return done.returncode != 0, done.stderr


def main(argv):
    base = "base"
    if argv[:1] == ["--base"]:
        base, argv = argv[1], argv[2:]
    old = subprocess.run(["git", "-C", str(REPO), "show", f"{base}:{CK}"], capture_output=True, text=True)
    if old.returncode:
        print(f"the ref {base} has no {CK}; name the commit with --base")
        return 2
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
    versions = [(row, what, replacements, reason, tests) for row, what, replacements, reason, tests in chosen]
    versions += [(row, f"{VERSION_0}: the check of {base}", VERSION_0, LET, tests)
                 for row, _, _, _, tests in chosen if row.startswith("K")]
    missed = 0
    for row, what, replacements, reason, tests in versions:
        for test in tests.split():  # one at a time, so that each is seen to fail
            with tempfile.TemporaryDirectory() as folder:
                tree = Path(folder)
                copy(tree)
                if replacements == VERSION_0:
                    (tree / CK).write_text(old.stdout)
                else:
                    for path, before, after in replacements:
                        text = (tree / path).read_text()
                        assert text.count(before) == 1, (row, path, text.count(before))
                        (tree / path).write_text(text.replace(before, after))
                failed, said = run(tree, test)
            caught = failed and reason in said and "the check failed (" not in said
            missed += not caught
            modes = [mode for mode in ("files", "staged", "commits", "message", "pre-push") if f"mode='{mode}'" in said]
            print(f"{'FAILS' if caught else 'NOT CAUGHT'} | {row} | {what} | {test} | {', '.join(modes) or '-'}", flush=True)
    print(f"{len(versions)} broken versions, {missed} not caught")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
