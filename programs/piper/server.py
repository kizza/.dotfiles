"""Speak text posted to it, one utterance at a time, with the voice already loaded.

POST / with the text as the body; `?voice=<name>` picks another voice from the voices directory,
`?speed=<factor>` says it faster (above 1) or slower (below 1), and `?speaker=<name or index>` picks
a speaker of a multi-speaker voice. It answers 202 straight away and speaks in the background, so
callers never wait on the audio.

POST /stop silences it: the current utterance is cut off and anything queued is dropped. It answers
`speaking` or `idle`, for what it was doing when the stop arrived.

A line can come with a face for the pixel clock: `?emote=<word>` from EMOTES and `?colour=<name or #rrggbb>`.
The clock is told as that line starts to play, and again when nothing is left to say. POST /emote with the
same two shows a face with nothing said, and GET /emotes lists the words. `?hold=true` on /emote makes it
the face the eyes rest on between lines, which `?hold=false` lets go of: a conversation's, start to end.
The clock's publisher on this machine takes each face and knows where the clock is; without it running,
none of this does anything.
"""

import argparse
import json
import logging
import queue
import threading
import urllib.request
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import sounddevice
from piper import PiperVoice, SynthesisConfig

IDLE_SECONDS_BEFORE_RELEASING_AUDIO = 10  # Reopening costs ~0.1s; holding it keeps the device awake
FRAMES_PER_WRITE = 2048  # ~0.1s of audio, so a stop lands within that
CLOCK_URL = "http://127.0.0.1:5218/emote"  # The pixel clock's publisher, which passes a face on to the clock
CLOCK_TIMEOUT_SECONDS = 1

# The clock shows a neutral face for a word it doesn't know, so a word can be added here before it is drawn
EMOTES = (
    "yes", "no",  # Answers
    "happy", "delighted", "sad", "worried", "frustrated",  # Emotional
    "curious", "skeptical",  # Cognitive
    "surprised", "confused", "unimpressed",  # Reactive
    "listening", "thinking",  # Held by a conversation, between its lines
)

_LOGGER = logging.getLogger("piper-server")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--voices-directory", type=Path, required=True)
    parser.add_argument("--default-voice", required=True)
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    voices = Voices(arguments.voices_directory, arguments.default_voice)
    clock = Clock()
    speaker = Speaker(clock)

    threading.Thread(target=clock.show_forever, daemon=True).start()
    threading.Thread(target=speaker.speak_forever, daemon=True).start()

    server = ThreadingHTTPServer(("127.0.0.1", arguments.port), handler_for(voices, speaker, clock))
    _LOGGER.info("Listening on %s with %s", arguments.port, arguments.default_voice)
    server.serve_forever()


class Voices:
    """Loads each voice once, on first use; the default up front so the first line is quick."""

    def __init__(self, directory: Path, default_name: str) -> None:
        self.directory = directory
        self.default_name = default_name
        self.loaded: dict[str, PiperVoice] = {}
        self.lock = threading.Lock()
        self.get(default_name)

    def get(self, name: str) -> PiperVoice:
        with self.lock:
            if name not in self.loaded:
                self.loaded[name] = PiperVoice.load(self.directory / f"{name}.onnx")
            return self.loaded[name]


@dataclass
class Face:
    emote: str | None = None
    colour: str | None = None
    speaking: bool | None = None  # True as a line starts, False when nothing is left to say
    hold: bool | None = None  # True to rest on this face between lines, False to let go. Never sent with speaking


class Clock:
    """Shows a face on the pixel clock. Speech never waits on it: faces go from a thread of their own, and a
    publisher that is not running, or slow, is ignored."""

    def __init__(self) -> None:
        self.faces: "queue.Queue[Face]" = queue.Queue()

    def show(self, face: Face) -> None:
        self.faces.put(face)

    def show_forever(self) -> None:
        while True:
            waiting = [self.faces.get()]
            while not self.faces.empty():
                waiting.append(self.faces.get())

            for face in newest_of(waiting):
                try:
                    self.send(face)
                except (OSError, ValueError):
                    pass

    def send(self, face: Face) -> None:
        body = {key: value for key, value in vars(face).items() if value is not None}
        request = urllib.request.Request(
            CLOCK_URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
        )
        urllib.request.urlopen(request, timeout=CLOCK_TIMEOUT_SECONDS).close()


def newest_of(faces: list[Face]) -> list[Face]:
    """A slow clock skips the start of a line that another line, or the end of speaking, has since replaced.
    Everything else is sent: a dropped end would leave the eyes up."""
    return [
        face
        for index, face in enumerate(faces)
        if not (face.speaking and any(later.speaking is not None for later in faces[index + 1 :]))
    ]


@dataclass
class Utterance:
    generation: int
    voice: PiperVoice
    synthesis: SynthesisConfig
    text: str
    emote: str | None
    colour: str | None


class Speaker:
    """Plays queued utterances in turn; a stop bumps the generation, which everything older gives way to."""

    def __init__(self, clock: Clock) -> None:
        self.clock = clock
        self.utterances: "queue.Queue[Utterance]" = queue.Queue()
        self.generation = 0
        self.speaking = False
        self.clock_is_speaking = False
        self.stream = None

    def say(self, voice: PiperVoice, synthesis: SynthesisConfig, text: str, emote: str | None, colour: str | None) -> None:
        self.utterances.put(Utterance(self.generation, voice, synthesis, text, emote, colour))

    def stop(self) -> bool:
        was_speaking = self.speaking or not self.utterances.empty()
        self.generation += 1
        return was_speaking

    def speak_forever(self) -> None:
        while True:
            try:
                utterance = self.utterances.get(timeout=IDLE_SECONDS_BEFORE_RELEASING_AUDIO)
            except queue.Empty:
                self.release()
                continue

            if utterance.generation == self.generation:
                self.speak_with_face(utterance)
            if self.clock_is_speaking and self.utterances.empty():  # Said, or dropped by a stop
                self.clock.show(Face(speaking=False))
                self.clock_is_speaking = False

    def speak_with_face(self, utterance: Utterance) -> None:
        self.speaking = True
        self.clock_is_speaking = True
        self.clock.show(Face(utterance.emote, utterance.colour, speaking=True))
        try:
            self.speak(utterance)
        except Exception:
            _LOGGER.exception("Couldn't speak %r", utterance.text)
            self.release()
        finally:
            self.speaking = False

    def speak(self, utterance: Utterance) -> None:
        stream = self.stream_for(utterance.voice.config.sample_rate)

        # One chunk per sentence, so long text starts speaking early
        for chunk in utterance.voice.synthesize(utterance.text, utterance.synthesis):
            audio = chunk.audio_float_array.reshape(-1, 1)
            for start in range(0, len(audio), FRAMES_PER_WRITE):
                if utterance.generation != self.generation:
                    return
                stream.write(audio[start : start + FRAMES_PER_WRITE])

    def stream_for(self, sample_rate: int) -> sounddevice.OutputStream:
        if self.stream is not None and self.stream.samplerate == sample_rate:
            return self.stream

        self.release()
        sounddevice._terminate()  # PortAudio reads the default output once, at init, so re-init to follow the Mac's
        sounddevice._initialize()
        self.stream = sounddevice.OutputStream(samplerate=sample_rate, channels=1, dtype="float32")
        self.stream.start()
        return self.stream

    def release(self) -> None:
        if self.stream is not None:
            self.stream.close()
            self.stream = None


def handler_for(voices: Voices, speaker: Speaker, clock: Clock):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if urlparse(self.path).path == "/emotes":
                return self.respond(200, "\n".join(EMOTES))
            self.respond(404, "")

        def do_POST(self) -> None:
            url = urlparse(self.path)
            if url.path == "/stop":
                return self.respond(200, "speaking" if speaker.stop() else "idle")

            text = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode().strip()
            query = parse_qs(url.query)
            emote = query.get("emote", [None])[0]
            colour = query.get("colour", [None])[0]
            unknown = f"No emote {emote}, so a neutral face; one of: {', '.join(EMOTES)}" if emote not in (None, *EMOTES) else ""

            if url.path == "/emote":
                hold = query.get("hold", [None])[0]
                clock.show(Face(emote, colour, hold=hold == "true" if hold is not None else None))
                return self.respond(202, unknown)

            voice_name = query.get("voice", [voices.default_name])[0]

            if not text:
                return self.respond(400, "No text to speak")

            try:
                voice = voices.get(voice_name)
            except Exception as error:
                return self.respond(404, f"No voice {voice_name}: {error}")

            try:
                synthesis = synthesis_from(voice, query)
            except ValueError as error:
                return self.respond(400, f"Bad speed or speaker: {error}")

            speaker.say(voice, synthesis, text, emote, colour)
            self.respond(202, unknown)

        def respond(self, status: int, message: str) -> None:
            self.send_response(status)
            self.end_headers()
            self.wfile.write(message.encode())

        def log_message(self, *args) -> None:
            pass  # One line per utterance is noise; failures are logged where they happen

    return Handler


def synthesis_from(voice: PiperVoice, query: dict) -> SynthesisConfig:
    speed = float(query.get("speed", ["1"])[0])
    speaker = query.get("speaker", [None])[0]
    if speed <= 0:
        raise ValueError(f"speed must be above zero, not {speed}")
    return SynthesisConfig(
        length_scale=voice.config.length_scale / speed,  # Piper scales phoneme length, so twice the speed is half of it
        speaker_id=speaker_id_of(voice, speaker) if speaker is not None else None,
    )


def speaker_id_of(voice: PiperVoice, speaker: str) -> int:
    """A speaker by the name its voice gives it, or by index."""
    names = voice.config.speaker_id_map
    if speaker in names:
        return names[speaker]
    if speaker.isdigit() and int(speaker) < voice.config.num_speakers:
        return int(speaker)
    raise ValueError(f"no speaker {speaker}; this voice has {', '.join(names) or voice.config.num_speakers}")


if __name__ == "__main__":
    main()
