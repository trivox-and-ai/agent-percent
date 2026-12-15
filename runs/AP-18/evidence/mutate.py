"""Mutation runs for AP-18: break one check in a copy of the tree, run the show tests, report what failed.

Usage: python3 mutate.py <repository> <work folder>
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO, WORK = Path(sys.argv[1]), Path(sys.argv[2])
AGENT, SERVE = "services/runner/agent/agent.py", "services/web/live/serve.py"
FILM, PILOT, LAB = "services/runner/lab/film.py", "services/runner/lab/pilot.py", "services/runner/lab/lab.py"

MUTATIONS = [
    ("usage guard not asked in think", AGENT, "    usage_left()\n    with tempfile", "    pass\n    with tempfile"),
    ("unsafe prompt check removed in think", AGENT, "    if unsafe(prompt):\n        raise Stop",
     "    if False:\n        raise Stop"),
    ("viewer limit not kept", SERVE, "        if not viewers.acquire(blocking=False):",
     "        if not viewers.acquire(blocking=False) and False:"),
    ("host check removed", SERVE, 'if (self.headers.get("Host") or "").rsplit(":", 1)[0] not in HOSTS:', "if False:"),
    ("a fifth route: any file of the results", SERVE, "        else:\n            self.send_error(404)",
     '        else:\n            self.answer((self.results / address.path.lstrip("/")).read_bytes(), "text/plain")'),
    ("listens on every address", SERVE, "ThreadingHTTPServer((ADDRESS, port), page)",
     'ThreadingHTTPServer(("0.0.0.0", port), page)'),
    ("picture: a frame with a stranger is published", FILM, "        if self.strangers():\n            return False",
     "        if False:\n            return False"),
    ("picture: any window naming the game counts as the game", FILM,
     """OURS = re.compile(r': \\("dsda-doom" "dsda-doom"\\)  \\d+x\\d+\\S*  \\S+$')""", 'OURS = re.compile(r"dsda-doom")'),
    ("viewer slot: leaving not noticed", SERVE, "                    if self.gone():", "                    if False:"),
    ("silent client: no timeout", SERVE, "    timeout = 10  #", "    timeout = None  #"),
    ("story: offset inside a line not moved to a line start", SERVE, "    if after:  # begin at a line: the byte before `after` must end one", "    if False:"),
    ("story: damaged line not skipped", SERVE, "        except ValueError:\n            event = None\n",
     "        except KeyError:\n            event = None\n"),
    ("agent text: plain characters not required", AGENT, "if not PLAIN.fullmatch(text) or leaks(text):",
     "if leaks(text):"),
    ("agent text: words the rules publish count as private", AGENT, " and name.lower() not in KNOWN]", "]"),
    ("agent ideas: a damaged line is not skipped", AGENT, "            except ValueError:\n                record = None",
     "            except KeyError:\n                record = None"),
    ("agent ideas: stored text not checked again", AGENT, "idea[field] = shown(idea[field])", "pass"),
    ("agent: numbers of the model not checked", AGENT, " or not math.isfinite(value) or abs(value) > 32768:", ":"),
    ("route: closeness of 0 or less accepted", PILOT, "if not 0 < order[3] <= 1024:", "if False:"),
    ("route: any float accepted", PILOT, "NUMBER.fullmatch(value) and ", ""),
    ("lab: a damaged order ends the lab", LAB, "    except (ValueError, KeyError,", "    except (KeyError,"),
    ("lab: an attempt without versions", LAB, ', "versions": self.versions}', "}"),
    ("check: addresses read in the wrong byte order", "services/web/live/check.py",
     '            data = b"".join(data[i:i + 4][::-1] for i in range(0, size, 4))', "            pass"),
]


def copy(target):
    if target.exists():
        shutil.rmtree(target)
    ignore = shutil.ignore_patterns("results", "results-*", "__pycache__", "proof")
    for part in ("services", "tools", ".claude/hooks"):
        shutil.copytree(REPO / part, target / part, ignore=ignore)


def run(target):
    done = subprocess.run([sys.executable, "services/runner/test_show.py"], cwd=target, capture_output=True, text=True,
                          timeout=600)
    failed = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+)", done.stderr, re.M)))
    total = re.search(r"Ran (\d+) test", done.stderr)
    return done.returncode, total[1] if total else "?", failed


target = WORK / "tree"
copy(target)
code, total, failed = run(target)
print(f"unchanged tree: {total} tests, exit {code}, failed {len(failed)}")
for name, file, old, new in MUTATIONS:
    copy(target)
    path = target / file
    text = path.read_text()
    assert text.count(old) == 1, f"{name}: the place to break is not found once"
    path.write_text(text.replace(old, new))
    compile(path.read_text(), str(path), "exec")  # the broken check must still be a program
    code, total, failed = run(target)
    print(f"{name}: exit {code}, failed {len(failed)}: {', '.join(failed) or 'NONE - the check did not fail'}")
shutil.rmtree(target)
copy(target)
code, total, failed = run(target)
print(f"restored tree: {total} tests, exit {code}, failed {len(failed)}")
shutil.rmtree(target)
