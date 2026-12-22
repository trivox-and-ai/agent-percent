"""Seen to fail (RULES.md section 3) for AP-67: IPv6 addresses with only two colons in tools/check_private.py.

Each broken version is put into a copy of the files its tests need, a Git repository of its own in a temporary folder,
after asserting that each text it replaces occurs exactly once. The tests named with it must then fail, and for the
reason named with it: a case that must be refused is "let through", a case that must pass is "a good one refused", so a
broken version that merely crashes does not count. The tests run with `python3 -B` and PYTHONDONTWRITEBYTECODE=1, so no
stale byte code can let one pass. The unchanged copy must first pass every test named. The rows are those of
runs/AP-67/01-plan.md and, for r19a, r19b, r21, r22 and p13, of runs/AP-67/03-plan-decision.md. Every refusal row but
r12 to r14 (refused by the old pattern too, which they keep so) is run a second time with version 0, the IP6 line of
1d985de, written here as text, so that no ref of Git is needed; for r21 and r22 version 0 also drops the second
judgement, which 1d985de did not have. A result ends with the modes of the check in which the
case failed, or "-" for a test that is not split by mode.

Run: python3 -B tools/tests/seen_to_fail_private_short_ipv6.py [row ...]   (a few minutes; it changes nothing here)
Exit 1 when a broken version is not caught, 2 when the unchanged copy fails.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
NEEDED = ("tools", ".claude", "infra/worker", "services/runner", "services/web/live")
CK, HOOK, SCRIPT = "tools/check_private.py", ".claude/hooks/private_data.py", "infra/worker/install-worker.sh"
SHOW = "services/runner/test_show.py"
SECONDS = 300
LET, GOOD_REFUSED = "let through", "a good one refused"


def joined(value):
    """An address from its pieces, because this file is checked like any other."""
    return value.replace(" ", "")


NEW_IP6 = 'IP6 = re.compile(r"(?<![\\w:.])(?:[0-9a-f]{0,4}:){2,7}[0-9a-f]{0,4}(?![\\w:])", re.I)'
VERSION_0 = [(CK, NEW_IP6, NEW_IP6.replace("{2,7}", "{3,7}"))]  # the IP6 line of 1d985de
NO_CUT = (CK, "map(address_at, pattern.finditer(text))", "pattern.finditer(text)")  # the second judgement removed
OLD = VERSION_0 + [NO_CUT]  # 1d985de had neither the wider pattern nor the second judgement
BEHIND = 'IP6 = re.compile(r"(?<![\\w:.])'
AHEAD = '(?![\\w:])", re.I)'
ALLOWANCE = '    if text.count(":") == 2 and address in NO_HOST:'
NO_ALLOWANCE = (CK, ALLOWANCE + "  # a slice with a step or a short name, never a host\n        return False\n", "")
SEEN = "whole_word(text, match) not in allowed"
S = "ShortTest."
E = "ExceptionTest."
W = "WorkerScriptTest."

# (row, what is broken, [(file, old text, new text), ...], the words the failure must hold, tests, version 0 or None)
BROKEN = [
    ("r01", "the repetition is {3,7} (version 0 itself)", VERSION_0, LET, S + "test_r01_alone", None),
    ("r02", "the last group is {1,4}", [(CK, "{2,7}[0-9a-f]{0,4}", "{2,7}[0-9a-f]{1,4}")], LET,
     S + "test_r02_a_network_without_a_host", VERSION_0),
    ("r03", "the look-ahead also refuses /", [(CK, AHEAD, AHEAD.replace(":]", ":/]"))], LET,
     S + "test_r03_with_a_prefix", VERSION_0),
    ("r04", "a match that ends in two colons passes",
     [(CK, ALLOWANCE, ALLOWANCE.replace("if text", 'if text.endswith("::") or text'))], LET,
     S + "test_r04_a_network_with_a_prefix", VERSION_0),
    ("r05", "the look-behind also refuses [", [(CK, BEHIND, BEHIND.replace(":.]", ":.\\[]"))], LET,
     S + "test_r05_in_brackets_with_a_port", VERSION_0),
    ("r06", "the look-ahead also refuses %", [(CK, AHEAD, AHEAD.replace(":]", ":%]"))], LET, S + "test_r06_with_a_zone",
     VERSION_0),
    ("r07", "the look-ahead also refuses % and ]", [(CK, AHEAD, AHEAD.replace(":]", ":%\\]]"))], LET,
     S + "test_r07_brackets_an_encoded_zone_and_a_port", VERSION_0),
    ("r08", "re.I is left off IP6", [(CK, AHEAD, AHEAD.replace(", re.I)", ")"))], LET, S + "test_r08_upper_case", VERSION_0),
    ("r09", "the allowance is: both sides are decimal digits",
     [(CK, "address in NO_HOST:", 're.fullmatch(r"\\d*::\\d*", text):')], LET,
     S + "test_r09_a_global_address_that_looks_decimal", VERSION_0),
    ("r10a", "an address for which is_private is true passes",
     [(CK, "return not (address.is_loopback", "return not (address.is_private or address.is_loopback")], LET,
     S + "test_r10a_unique_local", VERSION_0),
    ("r10b", "a multicast address passes",
     [(CK, "return not (address.is_loopback", "return not (address.is_multicast or address.is_loopback")], LET,
     S + "test_r10b_multicast", VERSION_0),
    ("r10c", "the allowance network is the first quarter", [(CK, 'ip_network("::/3")', 'ip_network("::/2")')], LET,
     S + "test_r10c_global", VERSION_0),
    ("r11", "the look-behind also refuses = and (", [(CK, BEHIND, BEHIND.replace(":.]", ":.=(]"))], LET,
     S + "test_r11_glued_to_punctuation", VERSION_0),
    ("r12", "the IPv4 look-behind also refuses a colon",
     [(CK, 'IP4 = re.compile(r"(?<![\\w.])', 'IP4 = re.compile(r"(?<![\\w.:])')], LET,
     S + "test_r12_an_ipv4_address_after_two_colons", None),
    ("r13", "the allowance ignores the number of colons", [(CK, 'text.count(":") == 2 and address', "address")], LET,
     S + "test_r13_three_colons_in_the_first_eighth", None),
    ("r14", "the repetition is {2,3}", [(CK, "{2,7}", "{2,3}")], LET, S + "test_r14_three_colons_or_more", None),
    ("r15", "a name is not checked for addresses",
     [(CK, "kinds = [kind for _, kind in self.found(name)]",
       'kinds = [kind for _, kind in self.found(name) if kind != "an IP address"]')], LET,
     S + "test_r15_in_a_file_name", VERSION_0),
    ("r16", "the message branch and the commits' messages are not checked",
     [(CK, 'scan.text("the commit message", args.file.read_text(encoding="utf-8", errors="replace"))',
       'scan.text("the commit message", "")'),
      (CK, 'self.text(f"{commit}, message", message)', 'self.text(f"{commit}, message", "")')], LET,
     S + "test_r16_in_a_commit_message", VERSION_0),
    ("r17", "push checks only the local ref", [(CK, '                self.name(remote_ref, "a branch or tag name")\n', "")],
     LET, S + "test_r17_in_a_branch_name", VERSION_0),
    ("r18", "the tag branch of objects is skipped",
     [(CK, 'self.text(f"tag {sha[:7]}", content.decode("utf-8", errors="replace"))', "pass")], LET,
     S + "test_r18_in_a_tag_message", VERSION_0),
    ("r19a", "the hook does not scan the command",
     [(HOOK, '        scan.text("the command", text)\n', ""),
      (HOOK, '        scan.text("the command", "\\n".join(args))\n', "")], LET,
     S + "test_r19a_in_the_body_of_a_gh_command_that_sends_text", VERSION_0),
    ("r19b", "the hook does not scan the files it sends",
     [(HOOK, "            scan.content(path.name, path.read_bytes())", "            pass")], LET,
     S + "test_r19b_in_a_body_file_of_a_gh_command_that_sends_text", VERSION_0),
    ("r20", "the exception passes every word that starts with f",
     [(CK, SEEN, SEEN + ' and not (allowed and whole_word(text, match).startswith("f"))')], LET,
     E + "test_r20_a_fourth_ipv6_range_in_the_script", VERSION_0),
    ("r21", "the second judgement is removed", [NO_CUT], LET, S + "test_r21_two_colons_followed_by_a_colon", OLD),
    ("r22", "the second judgement is removed", [NO_CUT], LET, S + "test_r22_three_colons_followed_by_a_colon", OLD),
    ("p01", "the loopback test is dropped", [(CK, "address.is_loopback or ", "")], GOOD_REFUSED, S + "test_p01_loopback",
     None),
    ("p02", "the unspecified test is dropped", [(CK, "address.is_unspecified or ", "")], GOOD_REFUSED,
     S + "test_p02_unspecified", None),
    ("p03", "the IPv6 documentation range shrinks to one address", [(CK, '"2001:db8::/32"', '"2001:db8::/128"')],
     GOOD_REFUSED, S + "test_p03_a_documentation_address", None),
    ("p04", "the allowance is dropped", [NO_ALLOWANCE], GOOD_REFUSED, S + "test_p04_a_slice_with_a_step", None),
    ("p05", "the allowance network is the first sixteenth, which ends below 1999",
     [(CK, 'ip_network("::/3")', 'ip_network("::/4")')], GOOD_REFUSED, S + "test_p05_other_slices", None),
    ("p06", "a match that does not parse counts as an address",
     [(CK, "    except ValueError:\n        return False\n", "    except ValueError:\n        return True\n")],
     GOOD_REFUSED, S + "test_p06_a_time_of_day", None),
    ("p07", "the look-behind drops \\w and the allowance is dropped",
     [(CK, BEHIND, BEHIND.replace("\\w:.]", ":.]")), NO_ALLOWANCE], GOOD_REFUSED, S + "test_p07_a_cpp_or_rust_name",
     None),
    ("p08", "the allowance is dropped", [NO_ALLOWANCE], GOOD_REFUSED, S + "test_p08_a_name_of_hex_letters", None),
    ("p09", "a new value is taken out of the list", [(CK, '"fe80: :/10", ', "")], GOOD_REFUSED,
     E + "test_the_script_passes_in_every_mode " + E + "test_the_installed_hooks_pass_the_script_and_refuse_a_copy",
     None),
    ("p10", "a listed value is not in the script", [(SCRIPT, joined("fe80: :/10, "), "")], "Lists differ",
     W + "test_33_the_script_holds_exactly_the_listed_values", None),
    ("p11", "the rewrite drops the second piece", [(SHOW, '"at fe80" + "::1"', '"at fe80"')], "at fe80",
     "runner:test_show.Prompt.test_the_page_shows_only_plain_sentences", None),
    ("p12", "the allowance is dropped", [NO_ALLOWANCE], "something private would be published",
     "PrivateTest.test_this_repository_is_clean", None),
    ("p13", "a cut match is refused whatever it is",
     [(CK, "if unsafe_ip(match[0]) and whole_word", "if (unsafe_ip(match[0]) or match.endpos < len(text)) and whole_word")],
     GOOD_REFUSED, S + "test_p13_a_slice_before_a_colon", None),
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
    failed, said = False, ""
    for folder, module in (("tools/tests", "test_check_private."), ("services/runner", "")):
        names = [test.partition(":")[2] if module == "" else module + test for test in tests.split()
                 if test.startswith("runner:") == (module == "")]
        if names:
            done = subprocess.run([sys.executable, "-B", "-W", "ignore", "-m", "unittest", *names], cwd=tree / folder,
                                  env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, capture_output=True, text=True,
                                  timeout=SECONDS)
            failed, said = failed or done.returncode != 0, said + done.stderr
    return failed, said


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
    versions = [(row, what, replacements, reason, tests) for row, what, replacements, reason, tests, _ in chosen]
    versions += [(row, "version 0: the IP6 line of 1d985de" + (" and no second judgement" if old == OLD else ""), old, LET,
                  tests) for row, _, _, _, tests, old in chosen if old]
    missed = 0
    for row, what, replacements, reason, tests in versions:
        for test in tests.split():  # one at a time, so that each is seen to fail
            with tempfile.TemporaryDirectory() as folder:
                tree = Path(folder)
                copy(tree)
                for path, old, new in replacements:
                    text = (tree / path).read_text()
                    assert text.count(old) == 1, (row, path, text.count(old))
                    (tree / path).write_text(text.replace(old, new))
                failed, said = run(tree, test)
            caught = failed and reason in said and "the check failed (" not in said
            missed += not caught
            modes = [mode for mode in ("files", "staged", "commits", "message", "pre-push") if f"mode='{mode}'" in said]
            print(f"{'FAILS' if caught else 'NOT CAUGHT'} | {row} | {what} | {test} | {', '.join(modes) or '-'}", flush=True)
    print(f"{len(versions)} broken versions, {missed} not caught")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
