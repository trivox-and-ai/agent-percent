"""The CV screen's data (AP-33): the CV as plain fields and the email address drawn as a picture, both read from the
server's private folder when asked. Nothing is kept: an edit of the files shows on the next request.

The folder is named by one setting, AGENT_PERCENT_CV (an absolute path). It has no default, because a default would name
the folder in this public repository. Two files are read and nothing else: `cv.json` (the format below) and `email.txt`
(one line, the address). There is no field for a phone number and none for a picture.

`cv.json`, UTF-8, at most 64 KiB, every key as listed and no other (a typo hides the whole CV instead of publishing a
field that nobody has looked at):
  format 1, name, headline (text); approach {title, paragraphs, points}; summary [text]; sections [{title, paragraphs,
  points, entries [{what, where, when, paragraphs, points}]}]
Every text is one line with no control or invisible character, no email form, and no phone form (see `phone_form`).

A fault is told by its kind and its place ("wrong length at sections[2].entries[0].when"), never by a value, a path or
the text of an exception: this output goes to a log that can end up on the stream.

`python3 cv.py check [folder]` tells the maintainer which file or field is wrong, by the same code as the server.
"""
import errno
import importlib.util
import json
import os
import re
import stat
import struct
import sys
import unicodedata
import zlib
from pathlib import Path

SETTING = "AGENT_PERCENT_CV"
ROOT = Path(__file__).resolve().parents[3]
CAP = {"cv.json": 64 * 1024, "email.txt": 66}  # bytes; the address is at most 64 characters and a newline
NONE = {"state": "none", "email": False}
ADDRESS_FORM = re.compile(r"[a-z0-9._+-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+")
SEPARATORS = "[\\d ().\\-/–— ]"
RUN = re.compile(rf"\d(?:{SEPARATORS}*\d)?")
YEAR = re.compile(r"(?:19|20)[0-9]{2}")

try:  # the patterns of the private-data scan, imported and not copied; a missing tool means no CV, not a crash
    _made = importlib.util.spec_from_file_location("check_private_for_cv", ROOT / "tools" / "check_private.py")
    scan = importlib.util.module_from_spec(_made)
    _made.loader.exec_module(scan)
except (OSError, ImportError, SyntaxError):
    scan = None


class Bad(Exception):
    """A rule of the format that a file breaks; its text is fixed words and a place."""


def say(line):
    print(line, file=sys.stderr, flush=True)


def folder():
    """The folder named by the setting, or None when it is not set, empty, has a NUL or is not an absolute path."""
    text = os.environ.get(SETTING, "")
    return text if text and "\0" not in text and os.path.isabs(text) else None


def read(where, name):
    """(bytes, None) or (None, the kind of fault). Nothing raises. A link is refused, a pipe never blocks, and a file over
    the cap is not read past one byte more than the cap."""
    cap = CAP[name]
    try:
        handle = os.open(os.path.join(where, name), os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    except (FileNotFoundError, NotADirectoryError):
        return None, "missing"
    except OSError as error:
        return None, "not a file" if error.errno == errno.ELOOP else "unreadable"
    try:
        if not stat.S_ISREG(os.fstat(handle).st_mode):
            return None, "not a file"
        data = b""
        while len(data) <= cap:
            more = os.read(handle, cap + 1 - len(data))
            if not more:
                break
            data += more
        return (None, "too large") if len(data) > cap else (data, None)
    except OSError:
        return None, "unreadable"
    finally:
        os.close(handle)


def phone_form(value):
    """True when a text holds a phone number. The scan's own pattern finds the numbers that start with a plus. Any other
    run of digits and separators (space, dot, dash, slash, brackets) with 7 or more digits is a phone unless it is a
    date: groups that are years (1900 to 2099) or one or two digits, never three small groups in a row. So
    `2021 - 2026`, `03.2021 - 05.2026` and `2026-12-15` pass; `123 45 67`, `(030) 123-4567` and `0301234567` do not."""
    if scan.PHONE.search(value):
        return True
    for run in RUN.finditer(value):
        groups = re.findall(r"\d+", run[0])
        if sum(map(len, groups)) < 7:
            continue
        small = 0
        for group in groups:
            if YEAR.fullmatch(group):
                small = 0
            elif len(group) <= 2:
                small += 1
                if small > 2:
                    return True
            else:
                return True
    return False


def text(value, place, high, low=1):
    if type(value) is not str:
        raise Bad(f"not text at {place}")
    if not low <= len(value) <= high:
        raise Bad(f"wrong length at {place}")
    if not value.strip():
        raise Bad(f"blank text at {place}")
    if scan is None:
        raise Bad(f"the contact check is not available at {place}")
    if scan.INVISIBLE.search(value) or any(unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp") for c in value):
        raise Bad(f"control or invisible character at {place}")
    # Every form of an address is refused, an example's too (the scan's HARMLESS list is not applied here).
    if scan.ADDRESS.search(value) or re.search(r"mailto:|tel:", value, re.I):
        raise Bad(f"email form at {place}")
    if phone_form(value):
        raise Bad(f"phone form at {place}")
    return value


def things(value, place, most, kind):
    if type(value) is not kind:
        raise Bad(f"not {'a list' if kind is list else 'an object'} at {place}")
    if kind is list and len(value) > most:
        raise Bad(f"too many items at {place}")
    return value


def strings(value, place, most, high):
    return [text(item, f"{place}[{n}]", high) for n, item in enumerate(things(value, place, most, list))]


def fields(obj, place, allowed, required=()):
    things(obj, place, 0, dict)
    if any(key not in allowed for key in obj):
        raise Bad(f"unknown field in {place}")
    for key in required:
        if key not in obj:
            raise Bad(f"missing {key} in {place}")


def lines(obj, place, out):
    if "paragraphs" in obj:
        out["paragraphs"] = strings(obj["paragraphs"], f"{place}.paragraphs", 10, 1500)
    if "points" in obj:
        out["points"] = strings(obj["points"], f"{place}.points", 30, 300)
    return out


def entry(obj, place):
    fields(obj, place, ("what", "where", "when", "paragraphs", "points"), ("what",))
    out = {"what": text(obj["what"], f"{place}.what", 160)}
    for key in ("where", "when"):
        if key in obj:
            out[key] = text(obj[key], f"{place}.{key}", 120)
    return lines(obj, place, out)


def section(obj, place):
    fields(obj, place, ("title", "entries", "paragraphs", "points"), ("title",))
    if not any(key in obj for key in ("entries", "paragraphs", "points")):
        raise Bad(f"empty section at {place}")
    out = {"title": text(obj["title"], f"{place}.title", 80)}
    if "entries" in obj:
        out["entries"] = [entry(item, f"{place}.entries[{n}]")
                          for n, item in enumerate(things(obj["entries"], f"{place}.entries", 40, list))]
    return lines(obj, place, out)


def build(raw):
    """The CV rebuilt field by field from the rules: the parsed object itself is never passed on."""
    fields(raw, "the top level", ("format", "name", "headline", "approach", "summary", "sections"),
           ("format", "name", "headline"))
    if type(raw["format"]) is not int or raw["format"] != 1:
        raise Bad("wrong format number")
    out = {"name": text(raw["name"], "name", 120), "headline": text(raw["headline"], "headline", 120)}
    if "approach" in raw:
        fields(raw["approach"], "approach", ("title", "paragraphs", "points"), ("title",))
        out["approach"] = lines(raw["approach"], "approach", {"title": text(raw["approach"]["title"], "approach.title", 80)})
    if "summary" in raw:
        out["summary"] = strings(raw["summary"], "summary", 10, 1500)
    if "sections" in raw:
        out["sections"] = [section(item, f"sections[{n}]")
                           for n, item in enumerate(things(raw["sections"], "sections", 12, list))]
    return out


def content(where):
    """(the CV, None) or (None, a fault line)."""
    data, fault = read(where, "cv.json")
    if fault:
        return None, f"cv.json: {fault}"
    try:
        raw = json.loads(data.decode("utf-8"))
    except UnicodeDecodeError:
        return None, "cv.json: not utf-8"
    except (ValueError, RecursionError):
        return None, "cv.json: not json"
    try:
        return build(raw), None
    except Bad as error:
        return None, f"cv.json: {error}"


def email(where):
    """(the address, None) or (None, a fault line)."""
    data, fault = read(where, "email.txt")
    if fault:
        return None, f"email.txt: {fault}"
    try:
        value = data.decode("ascii")
    except UnicodeDecodeError:
        return None, "email.txt: not ascii"
    value = (value[:-1] if value.endswith("\n") else value).lower()
    if len(value) > 64 or not ADDRESS_FORM.fullmatch(value):
        return None, "email.txt: not one address"
    return value, None


def answer():
    """What /cv/text sends: the neutral answer for every bad state, else the CV and whether there is an address."""
    where = folder()
    if where is None:
        say("cv: the setting is missing or not an absolute path")
        return dict(NONE)
    cv, fault = content(where)
    if fault:
        say(f"cv: {fault}")
        return dict(NONE)
    address, fault = email(where)
    if fault:
        say(f"cv: {fault}")
    return {"state": "ready", "cv": cv, "email": address is not None}


def picture():
    """The PNG bytes of the address, or None."""
    where = folder()
    if where is None:
        return None
    address, fault = email(where)
    if fault:
        say(f"cv: {fault}")
    return None if address is None else png(address)


# A 5 by 7 bitmap letter shape for each character an address can hold, drawn for this project from scratch. Each entry is
# the row where the shape starts (rows 0 to 8; 0 and 1 are for tall letters, 7 and 8 for tails) and then its rows.
GLYPHS = {
    "a": "2 .###. ....# .#### #...# .####", "b": "0 #.... #.... ####. #...# #...# #...# ####.",
    "c": "2 .###. #...# #.... #...# .###.", "d": "0 ....# ....# .#### #...# #...# #...# .####",
    "e": "2 .###. #...# ##### #.... .###.", "f": "0 ..##. .#..# .#... ###.. .#... .#... .#...",
    "g": "2 .#### #...# #...# #...# .#### ....# .###.", "h": "0 #.... #.... ####. #...# #...# #...# #...#",
    "i": "0 ..#.. ..... .##.. ..#.. ..#.. ..#.. .###.", "j": "0 ...#. ..... ..##. ...#. ...#. ...#. ...#. #..#. .##..",
    "k": "0 #.... #.... #..#. #.#.. ##... #.#.. #..#.", "l": "0 .##.. ..#.. ..#.. ..#.. ..#.. ..#.. .###.",
    "m": "2 ##.#. #.#.# #.#.# #.#.# #.#.#", "n": "2 ####. #...# #...# #...# #...#",
    "o": "2 .###. #...# #...# #...# .###.", "p": "2 ####. #...# #...# #...# ####. #.... #....",
    "q": "2 .#### #...# #...# #...# .#### ....# ....#", "r": "2 #.##. ##..# #.... #.... #....",
    "s": "2 .#### #.... .###. ....# ####.", "t": "0 .#... .#... ####. .#... .#... .#..# ..##.",
    "u": "2 #...# #...# #...# #...# .####", "v": "2 #...# #...# #...# .#.#. ..#..",
    "w": "2 #...# #...# #.#.# #.#.# .#.#.", "x": "2 #...# .#.#. ..#.. .#.#. #...#",
    "y": "2 #...# #...# #...# .#### ....# #...# .###.", "z": "2 ##### ...#. ..#.. .#... #####",
    "0": "0 .###. #...# #..## #.#.# ##..# #...# .###.", "1": "0 ..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.",
    "2": "0 .###. #...# ....# ...#. ..#.. .#... #####", "3": "0 .###. #...# ....# ..##. ....# #...# .###.",
    "4": "0 ...#. ..##. .#.#. #..#. ##### ...#. ...#.", "5": "0 ##### #.... ####. ....# ....# #...# .###.",
    "6": "0 .###. #.... #.... ####. #...# #...# .###.", "7": "0 ##### ....# ...#. ..#.. .#... .#... .#...",
    "8": "0 .###. #...# #...# .###. #...# #...# .###.", "9": "0 .###. #...# #...# .#### ....# ....# .###.",
    ".": "5 .##.. .##..", "_": "8 #####", "+": "2 ..#.. ..#.. ##### ..#.. ..#..", "-": "4 .###.",
    "@": "0 .###. #...# #.### #.#.# #.### #.... .####",
}
DRAWN = 6  # pixels of the picture for each pixel of a letter; the page shows it at half the size
GROUND, INK = (29, 25, 22), (239, 230, 218)  # the page's panel and text colours


def png(address):
    """The address as a PNG: light letters on the page's panel colour, written with zlib and struct only. The file holds
    the chunks IHDR, IDAT and IEND and no other, so no text chunk can carry the address."""
    rows = [[0] * (4 + 6 * len(address) - 1) for _ in range(9 + 4)]
    for place, char in enumerate(address):
        start, *shape = GLYPHS[char].split()
        for down, line in enumerate(shape):
            for across, mark in enumerate(line):
                if mark == "#":
                    rows[2 + int(start) + down][2 + 6 * place + across] = 1
    width, height = len(rows[0]) * DRAWN, len(rows) * DRAWN
    raw = b""
    for row in rows:
        line = b"\0" + b"".join(bytes(INK if mark else GROUND) * DRAWN for mark in row)
        raw += line * DRAWN

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main(arguments):
    if not arguments or arguments[0] != "check" or len(arguments) > 2:
        print("usage: cv.py check [folder]   (the folder defaults to the one the setting AGENT_PERCENT_CV names)")
        return 2
    where = arguments[1] if len(arguments) == 2 else folder()
    if not where:
        print("the setting AGENT_PERCENT_CV is missing or not an absolute path")
        return 1
    cv, fault = content(where)
    sections = len((cv or {}).get("sections", []))
    entries = sum(len(item.get("entries", [])) for item in (cv or {}).get("sections", []))
    print(f"cv.json: {fault[len('cv.json: '):]}" if fault else f"cv.json: good ({sections} sections, {entries} entries)")
    address, other = email(where)
    print(f"email.txt: {other[len('email.txt: '):]}" if other else "email.txt: good")
    return 0 if not fault and not other else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
