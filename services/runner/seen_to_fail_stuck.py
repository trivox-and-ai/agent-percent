"""Seen to fail (RULES.md section 3) for the stuck agent's checks (AP-52): each broken version is one text replaced in a
temporary copy, after asserting that it occurs exactly once, and the test named with it must fail with the words named
with it: a failed assertion of its own, not an error. The unchanged copy runs first and must pass.

Run: python3 -B services/runner/seen_to_fail_stuck.py        (light: no container, no model; a few minutes)

It changes nothing in the checkout: every test runs with `python3 -B` and PYTHONDONTWRITEBYTECODE=1 in the copy, so that
no stale .pyc lets a broken version pass. Exit 1 when a broken version is not caught for its own reason, or the unchanged
copy fails."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

REPO = Path(__file__).resolve().parents[2]
AGENT, PAGE = "services/runner/agent/agent.py", "services/web/live/index.html"
README, FIXTURE = "services/runner/README.md", "services/runner/replay_fixture.py"
STAND_IN = "services/runner/stand_in/claude"
S, SHAPES = "Stuck.", "ReplayShapes."
REFUSE = '        count("refused_guard" if GUARD is not None and arguments == GUARD else "refused_other")\n'
GUARD_TEST = "StandInModelProgram.test_the_guards_question_is_counted_apart_from_any_other_refused_call"
ODD_FILES = "StandInModelProgram.test_answers_and_counts_that_cannot_be_read_count_as_missing_and_never_wait"

# (name, file, old text, new text, test, what its failed assertion says)
BROKEN = [
    # DoD 1: the rule (plan 1a to 1d, condition 17)
    ("1a STUCK_IDEAS = 11", AGENT, "STUCK_IDEAS = 10  #", "STUCK_IDEAS = 11  #",
     S + "test_ten_ideas_at_one_place_are_stuck", "unexpectedly None"),
    ("1a the rule counts given-up ideas", AGENT, '        if idea.get("end") != "done":\n            continue\n        stop = stop_of',
     '        if idea.get("end") == "open":\n            continue\n        stop = stop_of',
     S + "test_given_up_ideas_count_neither_way", "is not None"),
    ("1b the place test dropped, the count alone", AGENT, "    if len(near) < WALL_IDEAS:\n", "    if not near:\n",
     S + "test_nine_ideas_or_ten_far_apart_are_not_stuck", "is not None"),
    ("1c only a better attempt ends the spell", AGENT,
     '        if wall and stop and (stop["keys"] > wall["keys"] or further(stop, wall)):', "        if False:",
     S + "test_a_better_attempt_more_keys_or_a_new_place_further_along_end_the_spell", "is not None"),
    ("17 further along by distance alone", AGENT,
     '    return math.dist(stop["at"], wall["at"]) > WALL_RADIUS and mine is not None and (wall["top"] is None or mine > wall["top"])',
     '    return math.dist(stop["at"], wall["at"]) > WALL_RADIUS',
     S + "test_a_place_far_away_in_a_higher_band_is_not_further_along", "unexpectedly None"),
    ("1d the README says 8", README, "`STUCK_IDEAS = 10`", "`STUCK_IDEAS = 8`",
     S + "test_the_readme_states_every_number_of_the_rule_and_the_search", ": STUCK_IDEAS$"),
    ("1d the README names another number of re-flies", README, "`REFLIES = 3`", "`REFLIES = 2`",
     S + "test_the_readme_states_every_number_of_the_rule_and_the_search", ": REFLIES$"),
    # DoD 2: the change of search, and the page (plan 2a to 2c, conditions 4, 16, 22)
    ("2a the rotation never moves on", AGENT, '        return last["step"] + 1\n', '        return last["step"]\n',
     S + "test_the_modes_go_again_back_around_and_again_flies_the_furthest_first", "Lists differ"),
    ("2a again flies nothing before its thought", AGENT, "            self.refly(plan, kept)\n", "            pass\n",
     S + "test_the_modes_go_again_back_around_and_again_flies_the_furthest_first", "Lists differ"),
    ("2a back takes the model's replace_from", AGENT, '            if plan and plan["mode"] == "back":  # the code sets',
     "            if False:  # the code sets", S + "test_back_replaces_the_best_from_ten_orders_before_the_wall", "115 != 98"),
    ("2b (condition 4) best.json not written", AGENT,
     "                write(kept, json.dumps(result))  # the attempt flown again is the best now", "                pass",
     S + "test_an_attempt_flown_again_that_is_better_becomes_the_best_and_ends_the_spell", "!= 'leve"),
    ("2c the story's stuck event without its place", AGENT, 'place=wall["at"], ideas=len', "place=None, ideas=len",
     S + "test_the_story_says_where_it_is_stuck_and_what_it_tries", "Tuples differ: \\(None, 10\\)"),
    ("2c the line written with innerHTML", PAGE, 'at("stuck").textContent = e.text; at("stuck").hidden = false;',
     'at("stuck").innerHTML = e.text; at("stuck").hidden = false;',
     "StuckPage.test_the_line_says_where_it_is_stuck_and_goes_when_it_is_out", "'text': ''"),
    ("2c the line not hidden when out", PAGE, 'at("stuck").hidden = true; at("stuck").textContent = ""; wall = null;',
     'at("stuck").textContent = ""; wall = null;',
     "StuckPage.test_the_line_says_where_it_is_stuck_and_goes_when_it_is_out", "'hidden': False"),
    ("2c a stuck event without text shown", PAGE, 'if (e.kind === "stuck" && typeof e.text === "string" && e.text) {',
     'if (e.kind === "stuck") {', "StuckPage.test_a_stuck_event_without_text_or_with_markup_shows_no_markup", "'hidden': False"),
    ("2c the line shown at first", PAGE, '<p class="stuck" id="stuck" role="status" hidden></p>',
     '<p class="stuck" id="stuck" role="status"></p>', "StuckPage.test_the_line_is_under_the_goals_and_hidden_at_first",
     "Regex didn't match"),
    ("16 every group asked first", AGENT, "        for opened in (list(USED), every):", "        for opened in (every, list(USED)):",
     S + "test_around_asks_with_the_labs_groups_first", "Lists differ"),
    ("16 a copy of USED that differs", AGENT, "from lab import USED  # noqa: E402", "USED = [3, 17, 34]  # noqa: E402",
     S + "test_around_asks_with_the_labs_groups_first", "is not"),
    # DoD 3: no repeats (plan 3a to 3d, conditions 5 and 6)
    ("3a whole routes compared", AGENT, "new[:upto] == old[:upto]", "new == old",
     S + "test_a_route_with_the_same_orders_up_to_a_death_is_refused", "None != \\(1, 'died'\\)"),
    ("3a the prefix one order too long", AGENT, '(stop["order"] or 0) + 2  #', '(stop["order"] or 0) + 3  #',
     S + "test_a_route_with_the_same_orders_up_to_a_death_is_refused", "None != \\(1, 'died'\\)"),
    ("3c the prefix one order too short", AGENT, '(stop["order"] or 0) + 2  #', '(stop["order"] or 0) + 1  #',
     S + "test_a_route_that_differs_at_or_before_the_stop_is_flown", "\\(1, 'died'\\) is not None"),
    ("3a a refused route flown", AGENT, "            if same is None:\n                return answer, route, first - 1",
     "            if True:\n                return answer, route, first - 1",
     S + "test_a_repeat_is_not_flown_and_the_model_is_asked_again", "2 != 3"),
    ("3b the third repeat flown", AGENT, '            same = self.repeat(route, max(0, min(60, answer["search_seconds"])))',
     '            same = self.repeat(route, max(0, min(60, answer["search_seconds"]))) if _ < 2 else None',
     S + "test_three_repeats_give_the_idea_up_without_an_attempt_and_the_next_follows", "\\('done', 70\\) != \\('abandoned', 70\\)"),
    ("3d the check after the flight removed", AGENT, ">= MODE_IDEAS or (mine and mine in earlier):", ">= MODE_IDEAS:",
     S + "test_an_end_already_seen_in_the_spell_ends_the_mode_at_once", "0 != 1"),
    ("5 a route that ran out of orders refused", AGENT, 'REFUSED = ("died", "stood")', 'REFUSED = ("died", "stood", "ended")',
     S + "test_a_route_that_ran_out_of_orders_or_finished_is_never_refused", "is not None : ended"),
    ("5 a route that finished refused", AGENT, 'REFUSED = ("died", "stood")', 'REFUSED = ("died", "stood", "finished")',
     S + "test_a_route_that_ran_out_of_orders_or_finished_is_never_refused", "is not None : finished"),
    ("5 a route that stood not refused", AGENT, 'REFUSED = ("died", "stood")', 'REFUSED = ("died",)',
     S + "test_a_route_that_stood_at_an_order_is_refused", "None != \\(1, 'stood'\\)"),
    ("6 the search ignored", AGENT, ' and (seconds == 0 or (numeric(idea.get("search")) or 0) >= seconds)', "",
     S + "test_a_longer_search_than_the_one_that_died_is_flown", "\\(1, 'died'\\) is not None"),
    # DoD 4: the cost of a run (plan 4a to 4c, conditions 7 and 20)
    ("4a the sum over the whole history", AGENT,
     '        mine = [idea for idea in self.ideas if idea.get("run") == self.run_number]', "        mine = list(self.ideas)",
     S + "test_each_run_has_a_number_and_its_rest_carries_its_own_tokens", "'tokens': 90"),
    ("20 a run is its start time", AGENT,
     '        self.run_number = max((idea["run"] for idea in self.ideas if numeric(idea.get("run")) is not None), default=0) + 1',
     "        self.run_number = round(time.time())",
     S + "test_each_run_has_a_number_and_its_rest_carries_its_own_tokens", "Lists differ: \\[1000, 1000, 1000\\]"),
    ("4b the rotation reset at every run", AGENT, "plan = self.plan_of(wall, next_step(self.ideas, wall))",
     'plan = self.plan_of(wall, next_step([i for i in self.ideas if i.get("run") == self.run_number], wall))',
     S + "test_a_new_run_goes_on_where_the_last_one_stopped", "\\('again', 0, 2\\) != \\('around', 2, 2\\)"),
    ("4c the STUCK block made of the wall ideas' texts", AGENT, "        return capped(text, STUCK_CAP)\n",
     '        return text + " ".join(str(i.get("idea")) for i in self.ideas if i.get("number") in wall["there"])\n',
     S + "test_a_stuck_ideas_prompts_grow_by_at_most_1500_characters", "not less than or equal to 1500"),
    ("7 the cap of the STUCK block removed", AGENT, "        return capped(text, STUCK_CAP)\n", "        return text\n",
     S + "test_the_stuck_block_keeps_its_cap_with_many_ideas_at_the_wall", "not less than or equal to 600"),
    # The files the agent reads (plan's table)
    ("files: lines() without the regular-file test", AGENT, 'if path.is_file() else ""', 'if path.exists() else ""',
     "StuckFiles.test_a_history_that_is_not_a_regular_file_is_no_history", "pipe: the reading waited"),
    ("files: an end without a place is a stop", AGENT, "    if end in ENDED and at:\n", "    if end in ENDED:\n",
     "StuckFiles.test_an_end_that_cannot_be_read_is_no_stop", "is not None"),
    # Condition 13 and 15: the fixture script
    ("13 a link followed", FIXTURE, "os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK", "os.O_RDONLY | os.O_NONBLOCK",
     "ReplayFixture.test_live_counts_a_file_that_cannot_be_read_as_missing", "False is not true : link to a file"),
    ("13 not only a regular file", FIXTURE, "        if not stat.S_ISREG(os.fstat(handle).st_mode):\n            return None",
     "        if False:\n            return None",
     "ReplayFixture.test_live_counts_a_file_that_cannot_be_read_as_missing", "False is not true : pipe"),
    ("13 a pipe waited for", FIXTURE, "os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK", "os.O_RDONLY | os.O_NOFOLLOW",
     "ReplayFixture.test_live_counts_a_file_that_cannot_be_read_as_missing", "pipe: the reading waited"),
    ("15 attempts before the deploy counted", FIXTURE, "at is None or at < SINCE or", "at is None or at < 0 or",
     "ReplayFixture.test_live_counts_only_attempts_since_the_deploy", "Lists differ"),
    ("15 withdrawn attempts counted", FIXTURE, ' or event.get("withdrawn") is True:', ":",
     "ReplayFixture.test_live_counts_only_attempts_since_the_deploy", "Lists differ"),
    ("13 every field of an idea copied", FIXTURE, "{name: idea[name] for name in FIELDS if name in idea}", "dict(idea)",
     "ReplayFixture.test_the_fixture_keeps_only_its_fields_and_the_best_before_it", "Items in the first set but not the second"),
    ("9 a seed over earlier results", FIXTURE, "    if os.path.lexists(results):\n", "    if False:\n",
     "ReplayFixture.test_seed_makes_fresh_results_from_the_fixture_only", "0 != 1"),
    ("13 a fixture of another shape repaired", FIXTURE,
     '    return ideas, best, "unreadable lines" if bad else shape(ideas, best)', "    return ideas, best, None", "ReplayFixture.test_seed_refuses_a_fixture_of_another_shape", "0 != 1"),
    # Condition 10: the stand-in model
    ("10 the stand-in answers the guard", STAND_IN, REFUSE + "        return 1\n",
     REFUSE + '        print(json.dumps({"usage": {}}))\n        return 0\n',
     "StandInModelProgram.test_it_answers_thoughts_in_turn_and_refuses_every_other_call", "\\(0, "),
    ("10 the stand-in does not count", STAND_IN, '    count("thoughts")\n', "",
     "StandInModelProgram.test_it_answers_thoughts_in_turn_and_refuses_every_other_call", "'thoughts': 4"),
    # Condition 24: the guard's question counted apart
    ("24 every refusal counted as the guard's", STAND_IN, REFUSE, '        count("refused_guard")\n',
     GUARD_TEST, "'refused_guard': 4"),
    ("24 the probe compared to a copy that differs", STAND_IN, "    GUARD = PROBE[1:]  #",
     '    GUARD = ["-p", "Reply with: ok", "--model", "sonnet"]  #', GUARD_TEST, "'refused_other': 1"),
    # Condition 23: every file of the replay script and the stand-in fed the bad shapes
    ("23 live: bytes decoded strictly", FIXTURE, '.decode("utf-8", errors="replace")', '.decode("utf-8")',
     SHAPES + "test_live_skips_lines_and_fields_of_another_shape", "UnicodeDecodeError"),
    ("23 live: a line that is no object kept", FIXTURE, "        if isinstance(record, dict):\n            found.append(record)",
     "        if record is not None:\n            found.append(record)",
     SHAPES + "test_live_skips_lines_and_fields_of_another_shape", "AttributeError"),
    ("23 live: a line that is no JSON read", FIXTURE,
     "        try:\n            record = json.loads(line)\n        except ValueError:\n            record = None\n",
     "        record = json.loads(line)\n", SHAPES + "test_live_skips_lines_and_fields_of_another_shape", "JSONDecodeError"),
    ("23 live: a time of another type compared", FIXTURE, 'at = numeric(event.get("at"))', 'at = event.get("at")',
     SHAPES + "test_live_skips_lines_and_fields_of_another_shape", "TypeError"),
    ("23 fixture: an idea of another shape kept", FIXTURE, "kept = [idea for idea in ideas if whole(idea)]",
     "kept = list(ideas)", SHAPES + "test_fixture_skips_ideas_of_another_shape_and_says_so", "KeyError"),
    ("23 seed: an idea without number, end or route seeded", FIXTURE,
     '        if not (whole(idea) and isinstance(idea.get("result"), str)', '        if not (isinstance(idea.get("result"), str)',
     SHAPES + "test_seed_answers_and_report_count_a_fixture_of_another_shape_as_missing", "0 != 1"),
    ("23 seed, answers, report: best.json that is no JSON read", FIXTURE,
     '    try:\n        best = json.loads(read(folder / "best.json") or "null")\n    except ValueError:\n        best = None\n',
     '    best = json.loads(read(folder / "best.json") or "null")\n',
     SHAPES + "test_seed_answers_and_report_count_a_fixture_of_another_shape_as_missing", "JSONDecodeError"),
    ("23 answers: no wall", FIXTURE, '    if not wall:\n        print("the fixture has no wall; no answers are written")\n        return 1\n',
     "", SHAPES + "test_answers_and_report_on_a_fixture_with_no_wall_or_a_route_that_cannot_be_read", "TypeError"),
    ("23 answers: a route that cannot be read", FIXTURE,
     "    try:\n        return agent.route_text(agent.read_route(route)).splitlines()\n    except ValueError:\n        return None\n",
     "    return agent.route_text(agent.read_route(route)).splitlines()\n",
     SHAPES + "test_answers_and_report_on_a_fixture_with_no_wall_or_a_route_that_cannot_be_read", "ValueError"),
    ("23 report: no wall", FIXTURE, "if stop and wall else None", "if stop else None",
     SHAPES + "test_answers_and_report_on_a_fixture_with_no_wall_or_a_route_that_cannot_be_read", "TypeError"),
    ("23 report: an idea without number read (the decider's crash)", FIXTURE,
     "    mine = [idea for idea in mine if idea not in odd]\n", "",
     SHAPES + "test_report_skips_results_of_another_shape_and_says_so", "KeyError: 'number'"),
    ("23 report: counts that are no JSON read", FIXTURE,
     '    try:\n        counts = json.loads(results_file(results, "stand-in-counts.json") or "null")\n    except ValueError:\n'
     "        counts = None\n", '    counts = json.loads(results_file(results, "stand-in-counts.json") or "null")\n',
     SHAPES + "test_report_skips_results_of_another_shape_and_says_so", "JSONDecodeError"),
    ("23 stand-in: the answers opened plainly", STAND_IN, 'text = read(os.environ.get("STAND_IN_ANSWERS", ""))',
     'text = open(os.environ.get("STAND_IN_ANSWERS", ""), encoding="utf-8").read()', ODD_FILES, "IsADirectoryError"),
    ("23 stand-in: a pipe waited for", STAND_IN, "os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK", "os.O_RDONLY | os.O_NOFOLLOW",
     ODD_FILES, "pipe'?: the reading waited"),
    ("23 stand-in: bytes decoded strictly", STAND_IN, '.decode("utf-8", errors="replace")', '.decode("utf-8")',
     ODD_FILES, "UnicodeDecodeError"),
    ("23 stand-in: an answer that is no object given", STAND_IN, "        if isinstance(answer, dict):\n",
     "        if answer is not None:\n", ODD_FILES, "\\(0, '\\{"),
    ("23 stand-in: counts of another shape used", STAND_IN,
     '    if not isinstance(counts, dict):\n        say("the counts are of another shape: counted as missing")\n        counts = {}\n',
     "", ODD_FILES, "AttributeError"),
    ("23 stand-in: a count of another type added to", STAND_IN,
     "    counts = {key: value for key, value in counts.items() if isinstance(value, int) and not isinstance(value, bool)}\n",
     "    counts = dict(counts)\n", ODD_FILES, "TypeError"),
    ("23 stand-in: the counts written through a link", STAND_IN, "os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK",
     "os.O_WRONLY | os.O_CREAT | os.O_NONBLOCK", ODD_FILES, "'the counts cannot be written' not found"),
    ("23 stand-in: the counts written into a pipe that waits", STAND_IN,
     "os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK", "os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW",
     ODD_FILES, "counts 'pipe': the reading waited"),
]


# The broken replay of condition 11: the rotation off, the merged measure kept. Applied to a clone of its own that
# runs the replay, never to this checkout: python3 -B services/runner/seen_to_fail_stuck.py --rotation-off <clone>
ROTATION_OFF = (AGENT, "            plan = self.situation(kept)\n", "            plan = None\n")


def rotation_off(clone):
    path, old, new = ROTATION_OFF
    target = Path(clone) / path
    if target.resolve() == (REPO / path).resolve():
        sys.exit("only in a clone of its own")
    text = target.read_text(encoding="utf-8")
    if text.count(old) != 1:
        sys.exit(f"the text to replace occurs {text.count(old)} times")
    target.write_text(text.replace(old, new), encoding="utf-8")
    print("rotation off in", target.name)
    return 0


def tests(root, names):
    done = subprocess.run([sys.executable, "-B", str(root / "services/runner/test_show.py"), *names], cwd=root,
                          capture_output=True, text=True, timeout=600, env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"})
    return done.returncode, done.stderr


def main():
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


if __name__ == "__main__":
    sys.exit(rotation_off(sys.argv[2]) if sys.argv[1:2] == ["--rotation-off"] and len(sys.argv) == 3 else main())
