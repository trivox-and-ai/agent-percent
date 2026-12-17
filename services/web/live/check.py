"""Checks a running page server from outside, as the Definition of Done of AP-18 asks, and prints only counts.

    python3 services/web/live/check.py [PID]     (default: the number in services/runner/results/page.pid)

It passes when the process listens on one port and only on the loopback address, that port cannot be reached on any
other address of this computer, the six known paths answer under 127.0.0.1 and under each public name set for the
process (AGENT_PERCENT_HOST), and an unknown host name or any other path does not get in. No address, name or port is
printed: the screen may be on air.
"""
import http.client
import ipaddress
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

PIDFILE = Path(__file__).resolve().parents[2] / "runner" / "results" / "page.pid"
UNKNOWN = "unknown.example.org"
KNOWN_PATHS = ("/", "/level", "/story", "/lab", "/cv", "/board", "/cv/text")
OTHER_PATHS = ("/agent.log", "/../agent.log", "/%2e%2e/serve.py", "/ideas.jsonl", "/serve.py", "/check.py",
               "/lab/", "/cv/", "/LAB", "/labs", "/cv.html", "/index.html", "/lab%2f..%2fserve.py",
               "/board/", "/BOARD", "/board.json", "/dist/board.json", "/cv/text/", "/CV/text", "/cv/email",
               "/cv/cv.json", "/cv/email.txt", "/cv/../cv/text", "/cv/cv.py")


def listening(pid):
    """(address, port) of every TCP socket on which the process listens."""
    inodes = set()
    for fd in Path(f"/proc/{pid}/fd").iterdir():
        try:
            target = os.readlink(fd)
        except OSError:
            continue
        if target.startswith("socket:["):
            inodes.add(target[8:-1])
    found = []
    for table, size in (("/proc/net/tcp", 4), ("/proc/net/tcp6", 16)):
        for line in Path(table).read_text().splitlines()[1:]:
            fields = line.split()
            local, state, inode = fields[1], fields[3], fields[9]
            if state != "0A" or inode not in inodes:  # 0A: listening
                continue
            raw, port = local.split(":")
            data = bytes.fromhex(raw)
            # The kernel writes each 32-bit word in the order of this machine (little-endian here).
            data = b"".join(data[i:i + 4][::-1] for i in range(0, size, 4))
            found.append((ipaddress.ip_address(data), int(port, 16)))
    return found


def other_addresses():
    """The addresses of this computer that are not loopback."""
    shown = json.loads(subprocess.run(["ip", "-j", "addr", "show"], capture_output=True, text=True, check=True).stdout)
    return [ipaddress.ip_address(info["local"]) for link in shown for info in link.get("addr_info", [])
            if not ipaddress.ip_address(info["local"]).is_loopback and not ipaddress.ip_address(info["local"]).is_link_local]


def answers(address, port):
    try:
        with socket.create_connection((str(address), port), timeout=2):
            return True
    except OSError:
        return False


def status(port, path, host):
    """The status of an answer; 0 when the server dropped the connection without one."""
    line = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        line.request("GET", path, headers={"Host": host})
        return line.getresponse().status
    except (OSError, http.client.HTTPException):
        return 0
    finally:
        line.close()


def public_names(pid):
    try:
        environment = Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
    except OSError:
        return []
    for entry in environment:
        if entry.startswith(b"AGENT_PERCENT_HOST="):
            return [name for name in entry[19:].decode().split(",") if name]
    return []


def check(pid):
    problems = []
    ports = listening(pid)
    loopback = [port for address, port in ports if address == ipaddress.ip_address("127.0.0.1")]
    print(f"listening sockets of the page server: {len(ports)}, on 127.0.0.1: {len(loopback)}, "
          f"elsewhere: {len(ports) - len(loopback)}")
    if len(ports) != 1 or len(loopback) != 1:
        problems.append("it must listen on exactly one port, on 127.0.0.1 only")
    for port in {port for _, port in ports}:
        others = other_addresses()
        reached = sum(answers(address, port) for address in others)
        print(f"other addresses of this computer tried: {len(others)}, answered: {reached}")
        if reached:
            problems.append("the port answers on an address that is not loopback")
    if not loopback:
        return problems
    port = loopback[0]
    names = public_names(pid)
    for host in ["127.0.0.1", "localhost", *names]:
        got = [status(port, path, host) for path in KNOWN_PATHS]
        if got != [200] * len(KNOWN_PATHS):
            problems.append("a known path does not answer under a known name")
    print(f"public names set for the process: {len(names)}; the known paths answered under 2 local names and those")
    picture = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    picture.request("GET", "/picture", headers={"Host": "127.0.0.1"})
    seen = picture.getresponse().status
    picture.close()
    print(f"the picture: {'answers' if seen in (200, 503) else 'does not answer'}")
    if seen not in (200, 503):
        problems.append("the picture does not answer")
    strangers = [status(port, path, UNKNOWN) for path in KNOWN_PATHS + ("/picture",)]
    print(f"requests under an unknown host name: {len(strangers)}, refused with 403: {strangers.count(403)}")
    if strangers != [403] * len(strangers):
        problems.append("an unknown host name gets in")
    others = [status(port, path, "127.0.0.1") for path in OTHER_PATHS]
    print(f"other paths tried: {len(others)}, answered 404: {others.count(404)}")
    if others != [404] * len(others):
        problems.append("a path other than the six known ones answers")
    return problems


def main(arguments):
    pid = int(arguments[0]) if arguments else int(PIDFILE.read_text())
    problems = check(pid)
    print("PASS" if not problems else "FAIL: " + "; ".join(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
