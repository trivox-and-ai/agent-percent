"""Tests of .claude/hooks/usage_guard.py with a stand-in for the `claude` command."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
HOOK = ROOT / ".claude" / "hooks" / "usage_guard.py"
FAKE = """#!/bin/sh
echo x >> "{folder}/calls"
[ -z "$AGENT_PERCENT_PROBE" ] && echo unmarked >> "{folder}/unmarked"
cat "{folder}/answer"
"""


class UsageGuardTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        command = self.folder / "claude"
        command.write_text(FAKE.format(folder=self.folder))
        command.chmod(0o755)
        self.cache = self.folder / "cache" / "agent-percent" / "usage.json"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("AGENT_PERCENT")}
        self.env.update(PATH=f"{self.folder}:{self.env['PATH']}", XDG_CACHE_HOME=str(self.folder / "cache"))

    def windows(self, five_hour, seven_day, resets_in=3600):
        reset = int(time.time() + resets_in)
        return {"five_hour": {"utilization": five_hour, "resetsAt": reset},
                "seven_day": {"utilization": seven_day, "resetsAt": reset + 86400}}

    def answer(self, *args, **more):
        event = {"type": "rate_limit_event", "rate_limit_info": {"unifiedWindows": self.windows(*args, **more)}}
        (self.folder / "answer").write_text('{"type":"system"}\n' + json.dumps(event) + '\n{"type":"result"}\n')

    def known(self, *args, age=0, **more):
        self.cache.parent.mkdir(parents=True, exist_ok=True)
        self.cache.write_text(json.dumps({"asked": time.time() - age, "windows": self.windows(*args, **more)}))

    def calls(self):
        path = self.folder / "calls"
        return len(path.read_text().split()) if path.exists() else 0

    def run_hook(self, **env):
        return subprocess.run([sys.executable, str(HOOK)], input='{"tool_name":"Read"}', capture_output=True,
                              text=True, env={**self.env, **env})

    def test_below_the_limit_work_goes_on(self):
        self.answer(0.799, 0.1)
        self.assertEqual(self.run_hook().returncode, 0)

    def test_at_the_limit_either_window_stops_work(self):
        for five_hour, seven_day, name in ((0.8, 0.1, "5-hour"), (0.1, 0.8, "weekly"), (1.02, 0.1, "5-hour")):
            with self.subTest(window=name, used=five_hour):
                self.cache.unlink(missing_ok=True)
                self.answer(five_hour, seven_day)
                result = self.run_hook()
                self.assertEqual(result.returncode, 2)
                for part in (name, "%", "resets at"):
                    self.assertIn(part, result.stderr)

    def test_usage_is_asked_again_only_after_five_minutes(self):
        self.answer(0.9, 0.1)
        self.known(0.1, 0.1, age=290)
        self.assertEqual((self.run_hook().returncode, self.calls()), (0, 0))
        self.known(0.1, 0.1, age=310)
        self.assertEqual((self.run_hook().returncode, self.calls()), (2, 1))

    def test_a_clock_set_back_does_not_keep_an_old_answer(self):
        self.answer(0.9, 0.1)
        self.known(0.1, 0.1, age=-1000)
        self.assertEqual(self.run_hook().returncode, 2)

    def test_over_the_limit_nothing_is_asked_until_the_reset(self):
        self.answer(0.1, 0.1)
        self.known(0.85, 0.1, age=4000)
        self.assertEqual((self.run_hook().returncode, self.calls()), (2, 0))
        self.known(0.85, 0.1, age=10, resets_in=-5)
        self.assertEqual((self.run_hook().returncode, self.calls()), (0, 1))

    def test_unreadable_usage_stops_work(self):
        good = json.dumps({"type": "rate_limit_event", "rate_limit_info": {"unifiedWindows": self.windows(0.1, 0.1)}})
        for text in ("", "not json", '{"type":"result"}', "{broken", good.replace("seven_day", "other"),
                     good.replace("0.1", '"low"'), good.replace("0.1", "-1"), good.replace("0.1", "55"),
                     good.replace("0.1", "null"), good.replace("0.1", "NaN")):
            with self.subTest(answer=text[:60]):
                (self.folder / "answer").write_text(text)
                result = self.run_hook()
                self.assertEqual(result.returncode, 2)
                self.assertIn("AGENT_PERCENT_USAGE_OVERRIDE", result.stderr)

    def test_a_missing_command_stops_work(self):
        (self.folder / "claude").unlink()
        self.assertEqual(self.run_hook(PATH=str(self.folder)).returncode, 2)

    def test_a_damaged_memory_is_asked_for_again(self):
        self.answer(0.1, 0.1)
        for text in ("", "[]", "{}", '{"asked": 1}'):
            with self.subTest(text=text):
                self.known(0.1, 0.1)
                self.cache.write_text(text)
                self.assertEqual(self.run_hook().returncode, 0)

    def test_the_threshold_can_only_be_lowered(self):
        self.known(0.5, 0.1)
        self.assertEqual(self.run_hook(AGENT_PERCENT_USAGE_LIMIT="40").returncode, 2)
        self.known(0.85, 0.1)
        self.assertEqual(self.run_hook(AGENT_PERCENT_USAGE_LIMIT="99").returncode, 2)
        self.known(0.1, 0.1)
        self.assertEqual(self.run_hook(AGENT_PERCENT_USAGE_LIMIT="much").returncode, 2)
        self.assertEqual(self.run_hook(AGENT_PERCENT_USAGE_LIMIT="nan").returncode, 0)
        self.known(0.85, 0.1)
        self.assertEqual(self.run_hook(AGENT_PERCENT_USAGE_LIMIT="nan").returncode, 2)

    def test_the_question_does_not_ask_itself_and_the_maintainer_can_override(self):
        self.answer(0.1, 0.1)
        self.run_hook()
        self.assertEqual(self.calls(), 1)
        self.assertFalse((self.folder / "unmarked").exists(), "the question was not marked as one")
        self.known(0.9, 0.9)
        self.assertEqual(self.run_hook(AGENT_PERCENT_PROBE="1").returncode, 0)
        self.assertEqual(self.run_hook(AGENT_PERCENT_USAGE_OVERRIDE="1").returncode, 0)

    def test_a_command_cannot_switch_the_guard_off(self):
        self.known(0.1, 0.1)
        for command, code in (("AGENT_PERCENT_USAGE_OVERRIDE=1 claude -p x", 2), ("env AGENT_PERCENT_PROBE=1 claude", 2),
                              ("export AGENT_PERCENT_USAGE_OVERRIDE=1\nclaude", 2),
                              ("AGENT_PERCENT_USAGE_LIMIT=5 claude -p x", 0), ("claude -p x", 0)):
            with self.subTest(command=command):
                text = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
                result = subprocess.run([sys.executable, str(HOOK)], input=text, capture_output=True, text=True,
                                        env=self.env)
                self.assertEqual(result.returncode, code)

    def test_the_cost_of_each_question_is_recorded(self):
        self.answer(0.1, 0.2)
        with open(self.folder / "answer", "a") as file:
            file.write('{"type":"result","total_cost_usd":0.0006}\n')
        self.run_hook()
        self.run_hook()
        lines = (self.cache.parent / "usage-log.jsonl").read_text().splitlines()
        self.assertEqual(len(lines), 1)
        entry = json.loads(lines[0])
        self.assertEqual((entry["cost_usd"], entry["five_hour"], entry["seven_day"]), (0.0006, 10, 20))

    def test_sessions_at_the_same_time_ask_once(self):
        self.answer(0.1, 0.1)
        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(lambda _: self.run_hook().returncode, range(8)))
        self.assertEqual((results, self.calls()), ([0] * 8, 1))

    def test_calls_that_wait_for_a_hanging_question_are_denied_in_time(self):
        (self.folder / "claude").write_text("#!/bin/sh\nexec sleep 30\n")
        # The real waits are 40 seconds each; here they are 2, so every call must be denied after about 4.
        code = ("import importlib.util, sys; spec = importlib.util.spec_from_file_location('guard', sys.argv[1]); "
                "guard = importlib.util.module_from_spec(spec); spec.loader.exec_module(guard); "
                "guard.PROBE_TIMEOUT = guard.LOCK_TIMEOUT = 2; sys.exit(guard.main())")

        def call(_):
            start = time.monotonic()
            result = subprocess.run([sys.executable, "-c", code, str(HOOK)], input='{"tool_name":"Read"}',
                                    capture_output=True, text=True, env=self.env)
            return result.returncode, time.monotonic() - start

        with ThreadPoolExecutor(5) as pool:
            results = list(pool.map(call, range(5)))
        self.assertEqual([code for code, _ in results], [2] * 5)
        self.assertLess(max(seconds for _, seconds in results), 6)

    def test_both_waits_together_are_shorter_than_the_timeout_of_the_hook(self):
        spec = importlib.util.spec_from_file_location("guard", HOOK)
        guard = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(guard)
        hooks = json.loads((ROOT / ".claude" / "settings.json").read_text())["hooks"]["PreToolUse"]
        timeout = next(item["hooks"][0]["timeout"] for item in hooks if "usage_guard" in item["hooks"][0]["command"])
        self.assertLessEqual(guard.LOCK_TIMEOUT + guard.PROBE_TIMEOUT + 5, timeout)

    def test_the_hook_is_installed_for_every_tool_with_enough_time(self):
        hooks = json.loads((ROOT / ".claude" / "settings.json").read_text())["hooks"]["PreToolUse"]
        entry = next(item for item in hooks if "usage_guard.py" in item["hooks"][0]["command"])
        self.assertEqual(entry["matcher"], "*")
        self.assertGreaterEqual(entry["hooks"][0]["timeout"], 60)


if __name__ == "__main__":
    unittest.main()
