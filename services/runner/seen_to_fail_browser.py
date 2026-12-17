"""Seen to fail (RULES.md section 3) for the browser run of AP-21, page_layout_browser.mjs: each break of condition 6 of
runs/AP-21/06-plan-decision.md is put into the page served from a copy, after asserting that the text it replaces occurs
exactly once, and the case named with it must fail. Last, the unchanged page goes back into the copy and every case
must pass. Heavy: it needs a headless Chrome and a page server of a copy of services/web/live, both on loopback ports
that the caller started (never the show's port); it starts and stops nothing itself.

Run: python3 services/runner/seen_to_fail_browser.py <devtools port> <port of the copy's server> <the copy's index.html>
with the headless Chrome and the page server of the copy already running.
Exit 1 when a break is not caught or the unchanged page fails; exit 2 when there is no page server on that port."""
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = HERE.parent / "web" / "live" / "index.html"
DRIVER = HERE / "page_layout_browser.mjs"
STYLE_END = "</style>"
STATEMENT_START = '  <div id="statement" data-only="live">\n'
NAV_START = '  <nav aria-label="Screens">\n'

# (case, sizes and addresses where it must fail, [(old text, new text), ...])
BREAKS = [
    ("nav centred", ["1440 /"], [("  nav { display: flex; gap: 8px; justify-self: center; }",
                                  "  nav { display: flex; gap: 8px; justify-self: start; }")]),
    ("all three links inside the window", ["390 /"],
     [(STYLE_END, "  @media (max-width: 500px) { nav a { white-space: nowrap; padding: 8px 120px; } }\n" + STYLE_END)]),
    ("nav at the top", ["1440 /"], "move the statement above the nav"),
    ("nav above the content", ["1440 /", "1440 /lab"], [(STYLE_END, "  nav { position: absolute; top: 40vh; }\n" + STYLE_END)]),
    ("the current screen marked", ["1440 /lab"], [(' else link.removeAttribute("aria-current");', ";")]),
    ("statement visible", ["1440 /", "390 /"], [(STYLE_END, "  #statement { margin-top: 100vh; }\n" + STYLE_END)]),
    ("picture on the first screen at 1440", ["1440 /"], [("<main>", '<main style="padding-top: 700px">')]),
    ("statement only on the live screen", ["1440 /lab", "390 /cv"], [(STATEMENT_START, '  <div id="statement">\n')]),
]


def once(text, old, new):
    assert text.count(old) == 1, f"{old!r} occurs {text.count(old)} times"
    return text.replace(old, new)


def broken(text, edits):
    if edits == "move the statement above the nav":
        start = text.index(STATEMENT_START)
        block = text[start:text.index("  </div>\n", start) + len("  </div>\n")]
        return once(once(text, block, ""), NAV_START, block + NAV_START)
    for old, new in edits:
        text = once(text, old, new)
    return text


def drive(devtools, port):
    done = subprocess.run(["node", str(DRIVER), devtools, port], capture_output=True, text=True, timeout=180)
    return done.returncode, done.stdout.splitlines()


def serving(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as answer:
            return answer.status == 200
    except OSError:
        return False


def main(devtools, port, copy):
    if not serving(port):
        print(f"no page server on 127.0.0.1:{port}", file=sys.stderr)
        return 2
    copy, page, missed = Path(copy), PAGE.read_text(), 0
    try:
        for case, where, edits in BREAKS:
            copy.write_text(broken(page, edits))
            code, lines = drive(devtools, port)
            fails = [line for line in lines if line.startswith("FAIL") and f"| {case} |" in line]
            seen = [w for w in where if any(line.startswith(f"FAIL {w} |") for line in fails)]
            missed += len(seen) != len(where)
            print(f"{'fails' if len(seen) == len(where) else 'NOT CAUGHT'}  {case}  (expected at {', '.join(where)})")
            for line in fails:
                print("    " + line)
    finally:
        copy.write_text(page)
    code, lines = drive(devtools, port)
    print(f"unchanged page: {lines[-1] if lines else code}")
    print(f"{len(BREAKS) - missed} of {len(BREAKS)} breaks fail where expected")
    return 0 if not missed and code == 0 else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
