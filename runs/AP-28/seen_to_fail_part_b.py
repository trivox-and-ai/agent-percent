"""Run from anywhere: the checkout is two folders above this file. Applies each broken version (exact text, occurs once), runs the named test classes, prints the first failure line, restores,
and runs again to show the pass. Usage: broken_b.py [name-substring]"""
import re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
SERVE, INDEX, CHECK, TESTS = "services/web/live/serve.py", "services/web/live/index.html", "services/web/live/check.py", "services/runner/test_show.py"
LAB = "LabPage Screens BoardPath"
CASES = [
 ("board branch before the host check", SERVE, "        # A page of another site that points its name at this computer does not get in.\n",
  "        if urlsplit(self.path).path == \"/board\":\n            return self.answer(b'{\"items\": []}', \"application/json\")\n        # A page of another site that points its name at this computer does not get in.\n", "BoardPath"),
 ("board branch wakes the lab (presence.story)", SERVE, "            status, answer = board_page.board_answer(address.query, time.monotonic())\n",
  "            self.presence.story()\n            status, answer = board_page.board_answer(address.query, time.monotonic())\n", "BoardPath"),
 ("/board/ answered too", SERVE, 'elif address.path == "/board":', 'elif address.path.rstrip("/") == "/board":', "BoardPath"),
 ("errors answered 200", SERVE, "                self.send_error(status)\n", "                self.answer(json.dumps(answer).encode(), \"application/json\")\n", "BoardPath"),
 ("root is the page's folder, not the checkout", SERVE, "board_page.ROOT = CHECKOUT\n", "board_page.ROOT = HERE\n", "BoardPath"),
 ("module name clashes with tools/board.py", SERVE, 'spec_from_file_location("board_page", HERE / "board.py")', 'spec_from_file_location("board", HERE / "board.py")', "BoardPath"),
 ("check.py without /board", CHECK, 'KNOWN_PATHS = ("/", "/level", "/story", "/lab", "/cv", "/board")', 'KNOWN_PATHS = ("/", "/level", "/story", "/lab", "/cv")', "BoardPath"),
 ("check.py without the look-alikes", CHECK, '"/board/", "/BOARD", "/board.json", "/dist/board.json")', '"/board/")', "BoardPath"),
 ("innerHTML in labEl", INDEX, "  if (text !== undefined) part.textContent = String(text);\n", "  if (text !== undefined) part.innerHTML = String(text);\n", LAB),
 ("link from an unchecked file", INDEX, 'typeof item.file === "string" && LAB_FILE.test(item.file)', 'typeof item.file === "string"', LAB),
 ("list cleared on an error", INDEX, "    if (usable) labRender(answer);\n", "    labRender(usable ? answer : { items: [] });\n", LAB),
 ("done tickets always asked for", INDEX, '"/board" + (lab.done ? "?done=1" : "")', '"/board?done=1"', LAB),
 ("switch checked in the markup", INDEX, 'id="board-done">', 'id="board-done" checked>', LAB),
 ("the page sorts the list", INDEX, "answer.items.map(item => [item,", "answer.items.slice().sort((a, b) => a.key < b.key ? -1 : 1).map(item => [item,", LAB),
 ("every open-ish ticket marked in work", INDEX, 'if (item.status === "in-progress" || item.status === "in-review") words.push("in work");', 'if (item.status !== "done") words.push("in work");', LAB),
 ("poll every 60 s", INDEX, "const LAB_POLL = 30000;", "const LAB_POLL = 60000;", LAB),
 ("polls once, no loop", INDEX, "labRead(); loop(); }, LAB_POLL);", "labRead(); }, LAB_POLL);", LAB),
 ("reads while the tab is hidden", INDEX, "if (!document.hidden && labShown()) labRead(); loop();", "labRead(); loop();", LAB),
 ("location.reload in the Lab block", INDEX, "function labNow() { return Date.now(); }\n", "function labNow() { return Date.now(); }\nfunction labBad() { location.reload(); }\n", LAB),
 (".sort( in the Lab block", INDEX, "function labNow() { return Date.now(); }\n", "function labNow() { return Date.now(); }\nfunction labBad(x) { return x.sort(); }\n", LAB),
 ("innerHTML in the main block", INDEX, "function say(kind, text, why = \"\", busy = false) {\n", "function say(kind, text, why = \"\", busy = false) {\n  document.body.insertAdjacentHTML('beforeend', text);\n", LAB),
 ("show() does not start the Lab", INDEX, '  if (name === "lab") startLab();\n', "", LAB),
 ("a list rule not under #board", INDEX, "  #board .b-key { font-weight: 600; }\n", "  .b-key { font-weight: 600; }\n", "Screens"),
 ("the scan is given nothing (test broken)", TESTS, 'scan.text("/board?key=AP-77", body.decode())', 'scan.text("/board?key=AP-77", "")', "BoardPath"),
]
def run(classes):
    done = subprocess.run([sys.executable, "services/runner/test_show.py", *classes.split()], cwd=ROOT, capture_output=True, text=True)
    out = done.stderr + done.stdout
    first = next((l for l in out.splitlines() if re.match(r"(FAIL|ERROR): ", l)), "")
    last = [l for l in out.splitlines() if l.strip()][-1]
    return first, last
want = sys.argv[1] if len(sys.argv) > 1 else ""
for name, rel, old, new, classes in CASES:
    if want not in name:
        continue
    path = ROOT / rel; text = path.read_text()
    assert text.count(old) == 1, (name, text.count(old))
    path.write_text(text.replace(old, new))
    try:
        first, last = run(classes)
    finally:
        path.write_text(text)
    after = run(classes)[1]
    print(f"- {name}\n    broken: {first[:170] or 'NOT SEEN TO FAIL: ' + last}\n    restored: {after}", flush=True)
