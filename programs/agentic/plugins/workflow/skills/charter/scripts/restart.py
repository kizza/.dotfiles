"""Kill a session and start it again where it was: the same tmux pane, the same name, the same arguments.

    workflow-restart                 # pick from the live sessions
    workflow-restart architect       # by the name ListAgents shows, in any case

A session keeps nothing that its notes, its brief and its worktree do not, so a restart loses only the turn
in progress, and is how one takes in a skill that changed since it started. The pane keeps its shell, so the
new session gets the same environment the old one had, and its paddck note, keyed by the name, stays with it.
"""

import ctypes
import ctypes.util
import json
import os
import shlex
import struct
import subprocess
import sys
import time
from pathlib import Path

SESSIONS = Path.home() / ".claude/sessions"
CLAUDE = "claude"


def main() -> int:
    session = choose(" ".join(sys.argv[1:]))
    if session is None:
        return 1

    arguments = argv(session["pid"])
    if not arguments or "claude" not in Path(arguments[0]).name:
        print(f"{session['name']!r} is not a claude process I can restart", file=sys.stderr)
        return 1
    arguments = named(arguments[1:], session["name"])

    os.kill(session["pid"], 15)
    if not wait_for_shell(session["pane"]):
        print(f"the pane {session['pane']} did not return to a shell; start it by hand:\n  {CLAUDE} {shlex.join(arguments)}", file=sys.stderr)
        return 1

    tmux("send-keys", "-t", session["pane"], "-l", f"{CLAUDE} {shlex.join(arguments)}")
    tmux("send-keys", "-t", session["pane"], "Enter")
    print(f"restarted {session['name']!r} in {session['tmux']}\n  {CLAUDE} {shlex.join(arguments)}")
    return 0


def choose(name: str) -> dict | None:
    candidates = sessions()
    if not candidates:
        print("no session is sitting in a tmux pane", file=sys.stderr)
        return None

    matched = [session for session in candidates if session["name"].casefold() == name.casefold()]
    if name and len(matched) == 1:
        return matched[0]
    if name:
        print(f"no one session is called {name!r}; pick one", file=sys.stderr)

    rows = [f"{session['name']}\t{session['status']}\t{short(session['cwd'])}" for session in candidates]
    picked = subprocess.run(
        ["fzf", "--delimiter", "\t", "--tabstop", "4", "--prompt", "restart › ", "--height", "40%", "--reverse"],
        input="\n".join(rows), capture_output=True, text=True,
    ).stdout.strip()
    if not picked:
        return None
    return next(session for session in candidates if session["name"] == picked.split("\t")[0])


def sessions() -> list[dict]:
    """Live interactive sessions in a tmux pane, the team's roles first."""
    found = []
    for file in SESSIONS.glob("*.json"):
        session = json.loads(file.read_text())
        if session.get("kind") != "interactive" or not session.get("tmux") or not alive(session["pid"]):
            continue
        found.append({
            "pid": session["pid"], "name": session["name"], "status": session.get("status", "?"), "cwd": session["cwd"],
            "tmux": session["tmux"], "pane": session["tmux"].rsplit(".", 1)[-1],
        })
    return sorted(found, key=lambda session: (not is_role(session["name"]), session["name"].casefold()))


def is_role(name: str) -> bool:
    lowered = name.casefold()
    return lowered in ("manager", "architect") or "lead" in lowered


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def short(path: str) -> str:
    return path.replace(str(Path.home()), "~")


def argv(pid: int) -> list[str]:
    """The process's arguments as it was given them, byte for byte: ps would mangle a path with an emoji in it."""
    libc = ctypes.CDLL(ctypes.util.find_library("c"))
    mib = (ctypes.c_int * 3)(1, 49, pid)  # CTL_KERN, KERN_PROCARGS2
    size = ctypes.c_size_t(0)
    if libc.sysctl(mib, 3, None, ctypes.byref(size), None, 0) != 0:
        return []
    buffer = ctypes.create_string_buffer(size.value)
    if libc.sysctl(mib, 3, buffer, ctypes.byref(size), None, 0) != 0:
        return []

    raw = buffer.raw[: size.value]
    count = struct.unpack("i", raw[:4])[0]
    parts = [part for part in raw[4:].split(b"\0") if part]  # the executable's path, then argv, then the environment
    return [os.fsdecode(part) for part in parts[1 : 1 + count]]


def named(arguments: list[str], name: str) -> list[str]:
    """The arguments with `--name` set to the name the session has now, which may not be the one it started with."""
    arguments = list(arguments)
    for flag in ("--name", "-n"):
        if flag in arguments:
            arguments[arguments.index(flag) + 1] = name
            return arguments
    return ["--name", name, *arguments]


def wait_for_shell(pane: str, seconds: float = 10) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        command = subprocess.run(["tmux", "display", "-p", "-t", pane, "#{pane_current_command}"], capture_output=True, text=True).stdout.strip()
        if command in ("zsh", "bash", "fish", "sh"):
            return True
        time.sleep(0.2)
    return False


def tmux(*arguments: str) -> None:
    subprocess.run(["tmux", *arguments], check=False)


if __name__ == "__main__":
    sys.exit(main())
