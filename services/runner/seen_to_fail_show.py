"""Seen to fail (RULES.md section 3) for AP-57's change to `show start`: it builds the lab image only when the image
does not already carry the lab tree of HEAD. Each mutation breaks `show` in one known way, in a copy in a temporary
folder, and the tests named with it must fail; the exact text to replace must occur once. Run:
python3 services/runner/seen_to_fail_show.py   (about a minute; it changes nothing in the checkout). Exit 1 when a
mutation is not caught."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SHOW = "services/runner/show"
START = "test_show.Start."
TEST_SKIP = START + "test_an_image_that_carries_the_lab_tree_of_head_is_not_built_again"
TEST_OTHER = START + "test_an_image_of_another_tree_or_without_a_label_is_built"
TEST_NONE = START + "test_a_checkout_without_a_lab_tree_builds_even_when_the_image_says_none"
TEST_NO_IMAGE = START + "test_without_an_image_the_show_builds"
CONDITION = 'if [ "$tree" != none ] && [ "$have" = "$tree" ]; then'
MUTATIONS = [
    ("AP-57 cond. 1: the start always builds", SHOW, [(CONDITION, "if false; then")], [TEST_SKIP]),
    ("AP-57 cond. 1: any label skips the build", SHOW, [(CONDITION, 'if [ "$tree" != none ] && [ -n "$have" ]; then')],
     [TEST_OTHER]),
    ("AP-57 cond. 1: the tree `none` skips the build", SHOW, [(CONDITION, 'if [ "$have" = "$tree" ]; then')],
     [TEST_NONE]),
    ("AP-57 cond. 1: a missing image skips the build", SHOW,
     [('            || have=\n', '            || have="$tree"\n')], [TEST_NO_IMAGE]),
]


def run(tree, tests):
    done = subprocess.run([sys.executable, "-W", "ignore", "-m", "unittest", *tests], cwd=tree / "services" / "runner",
                          capture_output=True, text=True)
    return done.returncode, (done.stderr.strip().splitlines() or ["(no output)"])[-1], done.stderr


def main():
    not_caught = 0
    for name, path, replacements, tests in MUTATIONS:
        with tempfile.TemporaryDirectory() as folder:
            tree = Path(folder)
            for part in ("services", "tools"):
                shutil.copytree(REPO / part, tree / part, ignore=shutil.ignore_patterns("results", "__pycache__"))
            code, tail, errors = run(tree, tests)  # the copy, unchanged, passes: a failure below is the mutation's
            assert code == 0, (name, errors[-2000:])
            file = tree / path
            text = file.read_text()
            for old, new in replacements:
                assert text.count(old) == 1, (name, old, text.count(old))
                text = text.replace(old, new)
            file.write_text(text)
            code, tail, _ = run(tree, tests)
            not_caught += code == 0
            print(f"{'FAILS' if code else 'PASSES (not caught)'} | {name} | {' '.join(tests)} | {tail}", flush=True)
    print(f"{len(MUTATIONS)} mutations, {not_caught} not caught")
    return 1 if not_caught else 0


if __name__ == "__main__":
    sys.exit(main())
