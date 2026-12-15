#!/usr/bin/env python3
"""The human's own words across every session since a date, one JSON line each, for a retro to read for corrections.

    python3 -I corrections.py 2026-12-01 [--until 2026-12-15] > human.jsonl

Transcripts are mostly not the human: skill bodies, command expansions, task notifications, peer messages and the
watcher's wakes all arrive as user turns. About 40% of user text is theirs. This keeps that 40%:

1. `type == "user"`, not `isMeta`, not `isCompactSummary`, with no `toolUseResult`
2. text from a plain string or from text blocks
3. drops machine-shaped openings (below)
4. strips pasted content
5. skips the watcher's own project, which has no human text
6. keeps the voice sessions (`entrypoint == "sdk-cli"`), which are all theirs
7. keeps the arguments typed after a slash command
8. filters on each entry's `timestamp`, not the file's modification time
"""

import argparse
import json
import re
import sys
from pathlib import Path

PROJECTS = Path.home() / ".claude" / "projects"
SKIPPED_PROJECT = re.compile(r"-config-workflow$")
MACHINE_OPENINGS = (
    "<command-",
    "<task-notification",
    "<local-command",
    "<bash-",
    "<system-reminder",
    "<cross-session-message",
    "<agent-message",
    "Use SendMessage",
    "[Request interrupted",
    "Finish this review",
    "Caveat:",
    "Base directory for this skill",
)
PASTED = re.compile(r"<pasted_content[^>]*>.*?</pasted_content[^>]*>", re.DOTALL)
COMMAND_ARGS = re.compile(r"<command-args>(.*?)</command-args>", re.DOTALL)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("since")
    parser.add_argument("--until", default="9999")
    arguments = parser.parse_args()

    for transcript in sorted(PROJECTS.glob("*/*.jsonl")):
        if SKIPPED_PROJECT.search(transcript.parent.name):
            continue
        for entry in entries(transcript):
            if not arguments.since <= entry.get("timestamp", "") < arguments.until:
                continue
            text = human_text(entry)
            if text:
                print(json.dumps({
                    "timestamp": entry["timestamp"],
                    "project": transcript.parent.name,
                    "session": transcript.stem,
                    "text": text,
                }))


def entries(transcript: Path):
    with transcript.open() as lines:
        for line in lines:
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def human_text(entry: dict) -> str:
    if entry.get("type") != "user" or entry.get("isMeta") or entry.get("isCompactSummary"):
        return ""
    if entry.get("toolUseResult") is not None:
        return ""

    text = message_text(entry.get("message", {}).get("content"))
    arguments = COMMAND_ARGS.search(text)
    if arguments:
        return arguments.group(1).strip()
    if text.lstrip().startswith(MACHINE_OPENINGS):
        return ""
    return PASTED.sub("", text).strip()


def message_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(block.get("text", "") for block in content if block.get("type") == "text")
    return ""


if __name__ == "__main__":
    sys.exit(main())
