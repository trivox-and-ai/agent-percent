"""Seen to fail (RULES.md section 3) for the judge's measure and its checks (AP-55): each broken version is one text replaced
in a temporary copy, after asserting that it occurs exactly once, and the test named with it must fail with the words named
with it: a failed assertion of its own, not an error. The unchanged copy runs first and must pass.

Run: python3 services/runner/seen_to_fail_judge.py               the light ones (about a minute)
     python3 services/runner/seen_to_fail_judge.py --container   W1 and W2, through `ways.py check` on the real level (minutes,
                                                                  needs the lab image; the unchanged lab is `ways.py check`)
It changes nothing in the checkout. Exit 1 when a broken version is not caught for its own reason, or the unchanged copy
fails."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True  # it changes nothing in the checkout
import ways  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
LAB, AGENT = "services/runner/lab/lab.py", "services/runner/agent/agent.py"
WAYS, README = "services/runner/ways.py", "services/runner/README.md"
PASSES = "((frozenset(USED), 0, CLOSED - 1), (every, CLOSED, NO_WAY - 1))"
STORED = '(self.results / "best.json").read_text())'

# (name, file, old text, new text, test, what its failed assertion says)
BROKEN = [
    ("L1 fall-back removed", LAB, PASSES, "((frozenset(USED), 0, CLOSED - 1),)",
     "Lab.test_without_a_way_the_judge_measures_with_every_group_opened", "99999 != 53341"),
    ("L2 offset removed", LAB, "(every, CLOSED, NO_WAY - 1)", "(every, 0, NO_WAY - 1)",
     "Lab.test_a_way_through_closed_doors_ranks_below_a_real_one", "3341 not greater than 6024"),
    ("L3 comparison reversed", LAB, 'score > order["against"]', 'score < order["against"]',
     "Lab.test_the_attempt_with_the_shorter_way_is_better", r"\(False, True\) != \(True, False\)"),
    ("L4 no way returns CLOSED", LAB, "        return NO_WAY\n", "        return CLOSED\n",
     "Lab.test_no_way_at_all_is_99999", "50000 != 99999"),
    ("L5 cap of a real way removed", LAB, "0, CLOSED - 1)", "0, 10 ** 9)",
     "Lab.test_the_longest_real_way_still_ranks_above_a_way_through_closed_doors", "60000 not less than 53341"),
    ("L6 cap of the fall-back removed", LAB, "CLOSED, NO_WAY - 1)", "CLOSED, 10 ** 9)",
     "Lab.test_the_longest_way_through_closed_doors_still_ranks_above_no_way", "110000 not less than 99999"),
    ("L7 fall-back measured first", LAB, PASSES, "((every, CLOSED, NO_WAY - 1), (frozenset(USED), 0, CLOSED - 1))",
     "Lab.test_a_real_way_costs_one_walker", r"Lists differ: \[frozenset\(\{[^}]*40[^}]*\}\)\] != "),
    ("L8 walkers kept by keys only", LAB, """            if (keys, opened) not in self.ways:
                self.ways[keys, opened] = self.level.walker(keys, opened)
            left, _ = self.ways[keys, opened].way(place, goal)
""", """            if keys not in self.ways:
                self.ways[keys] = self.level.walker(keys, opened)
            left, _ = self.ways[keys].way(place, goal)
""", "Lab.test_the_second_measure_uses_a_walker_with_every_group", "Second list contains 1 additional elements"),
    ("A1 the stored best taken before the first flight", AGENT, 'start = json.loads(kept.read_text())["route"]',
     'self.best = json.loads(kept.read_text()); start = self.best["route"]',
     "Ideas.test_the_first_flight_of_a_start_is_compared_with_nothing", "'against' unexpectedly found"),
    ("A2 the stored score sent", AGENT, 'order["against"] = self.best["score"]',
     f'order["against"] = json.loads({STORED}["score"]',
     "Ideas.test_the_second_flight_is_compared_with_the_new_measure_of_the_best", r"\[2, -99999\] != \[2, -6024\]"),
    ("R1 the README names the old USED", README, "`USED = [3, 17, 32, 34]`", "`USED = [3, 17, 34]`",
     "Lab.test_the_readme_states_the_measure", ": USED$"),
    ("R2 the README names another offset", README, "`CLOSED = 50000`", "`CLOSED = 40000`",
     "Lab.test_the_readme_states_the_measure", ": CLOSED$"),
    ("R3 the README names another number for no way", README, "`NO_WAY = 99999`", "`NO_WAY = 90000`",
     "Lab.test_the_readme_states_the_measure", ": NO_WAY$"),
    ("C1 the container has a network", WAYS, '"--network", "none", ', "",
     "Ways.test_the_container_has_no_network", r"\[\] != \['none'\]"),
    ("C2 the lab mounted writable", WAYS, ":/lab:ro", ":/lab",
     "Ways.test_the_lab_is_the_only_mount_and_read_only", r"\['/lab-folder:/lab'\] != "),
    ("C3 the public lab's name", WAYS, 'f"agent-percent-ways-{os.getpid()}"', "IMAGE",
     "Ways.test_the_container_has_a_name_of_its_own", "not found in 'agent-percent-lab'"),
    ("C4 --rm dropped", WAYS, '"--rm", ', "", "Ways.test_the_container_removes_itself", "'--rm' not found in"),
    ("C5 one limit for both parts", WAYS, '"groups": 3600', '"groups": 1200',
     "Ways.test_the_time_is_limited", "'1200'.*!=.*'3600'"),
    ("C6 a limit or a crash passed on", WAYS, "    return 2\n\n\ndef measure", "    return code\n\n\ndef measure",
     "Ways.test_a_limit_or_a_crash_is_no_result", r"\[0, 1, 3, 124, 125, 137\] != "),
    ("C7 the words of Docker printed", WAYS, 'say("not run: the lab image is not there, or Docker does not answer")',
     'say(subprocess.run(["docker"], capture_output=True, text=True).stderr)',
     "Ways.test_a_missing_image_is_told_without_the_words_of_docker", "no such image in"),
]


def tests(root, names):
    done = subprocess.run([sys.executable, "-B", str(root / "services/runner/test_show.py"), *names], cwd=root,
                          capture_output=True, text=True, timeout=300, env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"})
    return done.returncode, done.stderr


def light():
    caught = 0
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch) / "copy"
        shutil.copytree(REPO, root, symlinks=True,
                        ignore=shutil.ignore_patterns(".git", "results*", "__pycache__", "node_modules", "credentials"))
        code, output = tests(root, sorted({row[4] for row in BROKEN}))
        sound = code == 0
        print(f"unchanged copy: {'pass' if sound else 'FAIL'} ({output.strip().splitlines()[-1]})")
        for name, path, old, new, test, words in BROKEN:
            target = root / path
            text = target.read_text(encoding="utf-8")
            if text.count(old) != 1:
                sys.exit(f"{name}: the text to replace occurs {text.count(old)} times")
            target.write_text(text.replace(old, new), encoding="utf-8")
            code, output = tests(root, [test])
            target.write_text(text, encoding="utf-8")
            said = next((line for line in output.splitlines() if line.startswith("AssertionError")), "")
            # A failed assertion of one test and no error; the words may stand in a later line of the message.
            own = code == 1 and output.rstrip().endswith("FAILED (failures=1)") and said \
                and re.search(words, output[output.index(said):], re.MULTILINE)
            caught += bool(own)
            print(f"{'fails' if own else 'NOT CAUGHT'}  {name}  [{test}]  {said[:110]}")
    print(f"{caught} of {len(BROKEN)} broken versions fail for their own reason")
    return 0 if sound and caught == len(BROKEN) else 1


def container():
    caught = 0
    with tempfile.TemporaryDirectory() as scratch:
        without = Path(scratch) / "without"
        shutil.copytree(REPO / "services/runner/lab", without, ignore=shutil.ignore_patterns("__pycache__"))
        text = (without / "lab.py").read_text(encoding="utf-8")
        if text.count("USED = [3, 17, 32, 34]") != 1:
            sys.exit("W2: the text to replace does not occur once")
        (without / "lab.py").write_text(text.replace("USED = [3, 17, 32, 34]", "USED = [3, 17, 34]"), encoding="utf-8")
        for name, folder, words in (
                ("W1 the lab of before AP-55", ways.old_lab(Path(scratch) / "old"), r"^FAIL lab: 99999, 99999, 99999 "),
                ("W2 group 32 taken out of USED", without, r"^FAIL lab: (?!99999)[5-9]\d{4}, (?!99999)[5-9]\d{4}, (?!99999)[5-9]\d{4} ")):
            done = subprocess.run([sys.executable, "-B", str(REPO / WAYS), "check", "--lab", str(folder)],
                                  capture_output=True, text=True)
            own = done.returncode == 1 and re.search(words, done.stdout, re.MULTILINE)
            caught += bool(own)
            state = "fails" if own else "NOT RUN" if done.returncode == 2 else "NOT CAUGHT"
            print(f"{state}  {name}  exit {done.returncode}\n" + "".join(f"  {line}\n" for line in done.stdout.splitlines()),
                  flush=True)
    print(f"{caught} of 2 broken versions fail for their own reason")
    return 0 if caught == 2 else 1


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--container"]):
        sys.exit("one option only: --container")
    sys.exit(container() if sys.argv[1:] else light())
