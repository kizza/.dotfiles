"""Talk with a running Claude session, out loud.

Pick a session, or name one, and this window becomes its voice: type, or hold Right Option and dictate.
`--about` says what it is about, a pull request or a question, so the session has it before the first word.
Karabiner runs `conversation-listen`, which brings this window forward and signals us, so the dictation
VoiceInk pastes here sends itself and focus goes back to where it came from. Each line is typed into the
session's tmux pane as if at its prompt, and the session answers for itself through `piper_say`, as the
`speaking` skill's conversation section says. Right Option or Ctrl-C mid-reply silences it and interrupts
its turn. Ctrl-D ends the conversation and tells the session to write again.

The session can show as well as say: whatever it pipes to `conversation-show` is printed in this window,
colours and all, while the words go over the top. It is a FIFO rather than the pane's tty only so the text
lands above the prompt instead of through it. The window shows what it is shown, never a transcript.

The pixel clock's eyes stay up for the whole conversation, in the session's colour: listening while Right
Option is held, thinking while the session works, and a neutral face while it waits on him. The speech
server passes each one on, and the session's own lines and emotes play over the top.

The keys go into the pane because they are Keiran's own words, typed from another window. Sessions still
message each other; nothing here is for one session to drive another.
"""

import argparse
import asyncio
import json
import os
import signal
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from prompt_toolkit import PromptSession, print_formatted_text
from prompt_toolkit.formatted_text import ANSI, FormattedText
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.keys import Keys
from prompt_toolkit.patch_stdout import patch_stdout

STATE_DIRECTORY = Path.home() / ".local/state/conversation"
SESSIONS = Path.home() / ".claude/sessions"

OPENING = (
    "Keiran is talking with you out loud through the conversation window. Load the speaking skill and reply as "
    "its conversation section says: speak the answer with piper_say, with an --emote on the lines that have a feeling to them, pipe anything "
    "better seen than heard to conversation-show, then stop, until he says the conversation is over."
)
SHOW = STATE_DIRECTORY / "show"  # A FIFO: whatever a session writes to it is printed here
CLOSING = "The conversation is over. Reply in writing again."
SECONDS_FOR_A_TURN_TO_START = 2  # A session is not busy the moment its prompt is typed


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--piper-url", required=True)
    parser.add_argument("--about", help="What the conversation is about, said first: a pull request, a branch, a question")
    parser.add_argument("session", nargs="*", help="The session's name, as ListAgents shows it; none lists them")
    arguments = parser.parse_args()

    session = choose(" ".join(arguments.session))
    if session is None:
        return
    asyncio.run(Conversation(session, arguments.piper_url, arguments.about).run())


def choose(name: str) -> dict | None:
    """The live session matched by name, or picked from a list of those a key can reach."""
    candidates = sessions()
    if not candidates:
        say("error", "No session is sitting in a tmux pane.")
        return None

    matched = [session for session in candidates if session["name"].casefold() == name.casefold()]
    if name and len(matched) == 1:
        return matched[0]
    if name:
        say("conversation", f"No one session is called {name!r}; pick one.")

    rows = [f"{session['name']}\t{session['status']}\t{short(session['cwd'])}" for session in candidates]
    picked = subprocess.run(
        ["fzf", "--delimiter", "\t", "--with-nth", "1,2,3", "--tabstop", "4", "--prompt", "talk with › ", "--height", "40%", "--reverse"],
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
        found.append({"file": file, "identifier": session.get("sessionId", ""), "name": session["name"], "status": session.get("status", "?"), "cwd": session["cwd"], "pane": session["tmux"].rsplit(".", 1)[-1]})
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


class Conversation:
    def __init__(self, session: dict, piper_url: str, about: str | None) -> None:
        self.session = session
        self.piper_url = piper_url
        self.about = about
        self.listening = False  # Right Option was pressed, so the dictation pasted next sends itself
        self.interrupted = False
        self.colour = colour_of(session)
        self.answering: asyncio.Task | None = None

    async def run(self) -> None:
        self.claim_push_to_talk()
        loop = asyncio.get_running_loop()
        loop.add_signal_handler(signal.SIGUSR1, self.listen)
        self.open_show(loop)

        say("conversation", f"Talking with {self.session['name']} in {short(self.session['cwd'])}. Type, or hold Right Option to talk. Ctrl-C interrupts, Ctrl-D ends.")
        self.type_into_pane(OPENING if not self.about else f"{OPENING} It is about: {self.about}")
        self.hold("thinking")
        self.rest_once_answered()

        await self.converse()

        self.stop_speaking()
        self.face(hold="false")
        self.type_into_pane(CLOSING)
        self.release_push_to_talk()

    def open_show(self, loop: asyncio.AbstractEventLoop) -> None:
        SHOW.unlink(missing_ok=True)
        os.mkfifo(SHOW)
        # Read and write ends both ours, so the FIFO never sees end-of-file between one show and the next
        self.show_reader = os.fdopen(os.open(SHOW, os.O_RDONLY | os.O_NONBLOCK), "rb")
        self.show_writer = os.open(SHOW, os.O_WRONLY)
        loop.add_reader(self.show_reader.fileno(), self.show)

    def show(self) -> None:
        text = self.show_reader.read()
        if text:
            print_formatted_text(ANSI("\n" + text.decode(errors="replace").rstrip()))

    def claim_push_to_talk(self) -> None:
        STATE_DIRECTORY.mkdir(parents=True, exist_ok=True)
        (STATE_DIRECTORY / "pid").write_text(str(os.getpid()))
        (STATE_DIRECTORY / "window").write_text(aerospace("list-windows", "--focused", "--format", "%{window-id}"))

    def listen(self) -> None:
        self.listening = True
        self.interrupt()
        self.hold("listening")

    def interrupt(self) -> None:
        was_speaking = self.stop_speaking()
        busy = self.busy()
        if busy:
            tmux("send-keys", "-t", self.session["pane"], "Escape")  # Interrupts the turn; sent only mid-turn, since idle it would clear the prompt
        self.interrupted = was_speaking or busy
        self.hold()

    def hold(self, emote: str = "") -> None:
        """The face the clock's eyes rest on between the session's lines; neutral while it waits on him."""
        if self.answering:
            self.answering.cancel()
        self.face(emote=emote, colour=self.colour, hold="true")

    def face(self, **face: str) -> None:
        query = urllib.parse.urlencode({key: value for key, value in face.items() if value})
        try:
            request = urllib.request.Request(f"{self.piper_url}/emote?{query}", data=b"", method="POST")
            urllib.request.urlopen(request, timeout=0.5).close()
        except OSError:
            pass

    def rest_once_answered(self) -> None:
        self.answering = asyncio.get_running_loop().create_task(self.wait_for_the_answer())

    async def wait_for_the_answer(self) -> None:
        await asyncio.sleep(SECONDS_FOR_A_TURN_TO_START)
        while self.busy():
            await asyncio.sleep(0.5)
        self.answering = None
        self.hold()

    def busy(self) -> bool:
        try:
            return json.loads(self.session["file"].read_text()).get("status") == "busy"
        except (OSError, ValueError):
            return False

    def stop_speaking(self) -> bool:
        try:
            request = urllib.request.Request(f"{self.piper_url}/stop", method="POST")
            with urllib.request.urlopen(request, timeout=0.5) as response:
                return response.read() == b"speaking"
        except OSError:
            return False

    def send(self, text: str) -> None:
        if self.interrupted:
            text = f"[Interrupted] {text}"
            self.interrupted = False
        self.type_into_pane(text)
        self.hold("thinking")
        self.rest_once_answered()

    def type_into_pane(self, text: str) -> None:
        # One line: a newline at the session's prompt would send half a thought
        tmux("send-keys", "-t", self.session["pane"], "-l", " ".join(text.split()))
        tmux("send-keys", "-t", self.session["pane"], "Enter")

    async def converse(self) -> None:
        session = PromptSession(key_bindings=self.key_bindings())

        with patch_stdout(raw=True):
            while True:
                try:
                    text = await session.prompt_async("you › ")
                except KeyboardInterrupt:
                    self.interrupt()
                    continue
                except EOFError:
                    return

                if text.strip():
                    self.send(text.strip())
                if self.listening:
                    self.listening = False
                    return_focus()

    def key_bindings(self) -> KeyBindings:
        bindings = KeyBindings()

        @bindings.add(Keys.BracketedPaste)
        def paste(event) -> None:
            event.current_buffer.insert_text(event.data.replace("\r\n", "\n").replace("\r", "\n"))
            if self.listening:  # Dictation, rather than a paste of his own
                event.current_buffer.validate_and_handle()

        return bindings

    def release_push_to_talk(self) -> None:
        for name in ("pid", "window", "return-to", "show"):
            (STATE_DIRECTORY / name).unlink(missing_ok=True)


STYLES = {
    "error": ("ansired", "error › "),
    "conversation": ("ansibrightblack", ""),
}


def say(kind: str, text: str) -> None:
    style, prefix = STYLES[kind]
    print_formatted_text(FormattedText([(style, prefix + text.strip())]))


def colour_of(session: dict) -> str:
    """The colour paddck shows for the session, which the eyes take; many have none."""
    try:
        environment = {**os.environ, "CLAUDE_CODE_SESSION_ID": session["identifier"]}
        return subprocess.run(["agent_colour"], env=environment, capture_output=True, text=True, timeout=2).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def return_focus() -> None:
    return_to = STATE_DIRECTORY / "return-to"
    if not return_to.exists():
        return

    aerospace("focus", "--window-id", return_to.read_text().strip())
    return_to.unlink()


def aerospace(*arguments: str) -> str:
    return subprocess.run(["aerospace", *arguments], capture_output=True, text=True).stdout.strip()


def tmux(*arguments: str) -> None:
    subprocess.run(["tmux", *arguments], check=False)


if __name__ == "__main__":
    sys.exit(main())
