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
SHOW, PAGE = "services/runner/show", "services/web/live/index.html"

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
    ("lab: an attempt without versions", LAB, '"versions": self.versions, "withdrawn": gone}', '"withdrawn": gone}'),
    ("check: addresses read in the wrong byte order", "services/web/live/check.py",
     '            data = b"".join(data[i:i + 4][::-1] for i in range(0, size, 4))', "            pass"),
    # Round 3 (15-build.md): waiting by the lab's own bounds, ideas recorded however they end, safe limits by default.
    ("agent: a silent lab is waited for", AGENT, 'if now - max(began, beat["at"] if beat else 0) > STALL:', "if False:"),
    ("agent: an attempt without progress is waited for", AGENT,
     'if now - moved > STALL or beat.get("runs", 0) > beat.get("most", math.inf):',
     'if beat.get("runs", 0) > beat.get("most", math.inf):'),
    ("agent: an attempt past its own bound is waited for", AGENT,
     'if now - moved > STALL or beat.get("runs", 0) > beat.get("most", math.inf):', "if now - moved > STALL:"),
    ("agent: a search past its end is waited for", AGENT, 'if now > beat.get("until", 0) + STALL:', "if False:"),
    ("agent: an order given up is not withdrawn", AGENT, '(self.results / "in" / f"{number}.withdrawn").touch()', "pass"),
    ("agent: numbers told in the story are not recovered", AGENT, 'and event["number"] not in kept}', "and False}"),
    ("agent: an idea is not saved when it ends", AGENT, "            finally:\n                self.save()\n",
     "            finally:\n                pass\n"),
    ("agent: tokens of a failed thought are lost", AGENT,
     '            if stop.tokens is None:\n                idea["uncounted"] += 1\n            else:\n'
     '                idea["tokens"] += stop.tokens\n', "            pass\n"),
    ("agent: a thought that failed does not report its tokens", AGENT,
     'raise Stop("The agent stops: it got no answer to its thought.", tokens=tokens)',
     'raise Stop("The agent stops: it got no answer to its thought.")'),
    ("agent: the lesson goes to the last line of the notes", AGENT,
     '            self.tried["lesson"] = shown(answer["lesson"])', '            self.ideas[-1]["lesson"] = shown(answer["lesson"])'),
    ("agent: an idea left open stays open", AGENT,
     '            idea |= {"end": "abandoned", "why": "Cut off: the agent ended before it could close this idea."}',
     "            pass"),
    ("lab: better than whatever the lab tried last", LAB,
     'better = not gone and (order.get("against") is None or score > order["against"])',
     'better = not gone and (getattr(self, "seen", None) is None or score > self.seen)\n        self.seen = score'),
    ("lab: a withdrawn order is begun", LAB, '    if path.with_suffix(".withdrawn").exists():\n        return',
     "    if False:\n        return"),
    ("lab: a withdrawn attempt is judged", LAB, "if withdrawn.exists() or attempt.reason == HALTED:  # nobody",
     "if False:  # nobody"),
    ("lab: search workers from the computer, not the container", LAB,
     "        return max(1, int(int(quota) / int(period)))", "        return max(1, (count or 2) - 2)"),
    ("pilot: the halt is not asked", PILOT, "        if halt():\n            raise Halted", "        if False:\n            raise Halted"),
    ("film: a story that cannot be written ends the projector", FILM,
     '            self.tell("stopped", why=why)\n        except Exception as error:',
     '            self.tell("stopped", why=why)\n        except KeyError as error:'),
    ("film: the screen is waited for 50 times", FILM, "    while time.time() < end and screen.poll() is None:",
     "    for _ in range(50):"),
    ("page: the lab's answer is the idea's result", PAGE, "    if (e.withdrawn) return;",
     '    if (ideas.length && !ideas[ideas.length - 1].outcome) ideas[ideas.length - 1].outcome = "Further than ever.";\n'
     "    if (e.withdrawn) return;"),
    ("page: a withdrawn attempt counts", PAGE, "    if (e.withdrawn) return;", "    if (false) return;"),
    ("page: a death further on is not called a death", PAGE, '"Got further than ever, then died."', '"Further than ever."'),
    ("page: the count is the length of the list", PAGE, "  at(\"count\").textContent = count;",
     "  at(\"count\").textContent = ideas.length;"),
    ("show: any number of processors", SHOW,
     "    awk -v c=\"$cpus\" -v r=\"$raise\" 'BEGIN { exit !(c <= 1 || r == \"yes\") }' \\\n"
     "        || refuse \"LAB_CPUS above 1 only with LAB_RAISE=yes\"", "    true"),
    ("show: any memory", SHOW, '    [ "$mib" -le 1024 ] || [ "$raise" = yes ] || refuse "LAB_MEMORY above 1g only with LAB_RAISE=yes"',
     "    true"),
    ("show: 4 GB when nothing is set", SHOW, "memory=${LAB_MEMORY-1g}", "memory=${LAB_MEMORY-4g}"),
    ("page server: any number of viewers", SERVE, "1 <= int(text) <= MOST_VIEWERS", "1 <= int(text)"),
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
    if path.suffix == ".py":
        compile(path.read_text(), str(path), "exec")  # the broken check must still be a program
    code, total, failed = run(target)
    print(f"{name}: exit {code}, failed {len(failed)}: {', '.join(failed) or 'NONE - the check did not fail'}")
shutil.rmtree(target)
copy(target)
code, total, failed = run(target)
print(f"restored tree: {total} tests, exit {code}, failed {len(failed)}")
shutil.rmtree(target)
