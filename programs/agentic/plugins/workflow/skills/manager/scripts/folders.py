"""workflow-folders: the reviewed pull requests, laid out as standing folders in Zen.

    workflow-folders reviewed <number>...   marks each review done, then syncs
    workflow-folders sync                   rebuilds every folder's contents from the annotations

A review's stage is `progress.label` on its paddck annotation, `~/.config/paddck/annotations/pr-<number>.json`:
`reviewed` once its reviewer has briefed and settled the pending review. Only those reach the browser, so a tab
there is always one ready for the human: pending comments to read, or nothing, and approve.

Each folder is synced, never rebuilt: it stays wherever the human has moved it, its tabs in the order they would
merge in. The folder a pull request belongs in comes from the review session the manager filed it in and its
author: see `folder_for`.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPOSITORY = Path.home() / "Code" / "lookout"
ANNOTATIONS = Path.home() / ".config" / "paddck" / "annotations"

# Who the project's authors are is the human's, kept out of this repository: {"project_authors": {"<login>": "<name>"}}
SETTINGS = Path.home() / ".config" / "workflow" / "folders.json"
PROJECT_AUTHORS = json.loads(SETTINGS.read_text())["project_authors"] if SETTINGS.exists() else {}
CODE_HEALTH = "Code health PRs"
ENGINEERING = "Engineering PRs"
FOLDERS = [*(f"Project PRs · {name}" for name in PROJECT_AUTHORS.values()), ENGINEERING, CODE_HEALTH]


def main(arguments: list[str]) -> None:
    command, *numbers = arguments or ["sync"]
    if command == "reviewed":
        for number in numbers:
            mark_reviewed(int(number))
    elif command != "sync":
        sys.exit("usage: workflow-folders reviewed <number>... | sync")
    sync()


def mark_reviewed(number: int) -> None:
    path = ANNOTATIONS / f"pr-{number}.json"
    if not path.exists():
        sys.exit(f"no review annotation for #{number}: open it with workflow-review first")
    annotation = json.loads(path.read_text())
    annotation["progress"] = {"label": "reviewed"}
    annotation["updatedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    path.write_text(json.dumps(annotation, indent=2) + "\n")


def sync() -> None:
    reviewed = reviewed_numbers()
    pull_requests = [pull_request for pull_request in open_pull_requests() if pull_request["number"] in reviewed]
    sessions = review_sessions()
    members = {folder: [] for folder in FOLDERS}
    for pull_request in pull_requests:
        members[folder_for(pull_request, sessions.get(pull_request["number"], "Review"))].append(pull_request)

    for folder, folder_members in members.items():
        urls = [pull_request["url"] for pull_request in in_merge_order(folder_members)]
        run("zen-folder", "--sync", folder, *urls)
        print(f"{folder}: {len(urls)}")


def reviewed_numbers() -> set[int]:
    numbers = set()
    for path in ANNOTATIONS.glob("pr-*.json"):
        annotation = json.loads(path.read_text())
        if (annotation.get("progress") or {}).get("label") == "reviewed":
            numbers.add(int(path.stem.removeprefix("pr-")))
    return numbers


def open_pull_requests() -> list[dict]:
    listing = run(
        "gh", "pr", "list", "--state", "open", "--limit", "300",
        "--json", "number,title,url,author,baseRefName,headRefName", cwd=REPOSITORY,
    )
    return [
        {**pull_request, "author": (pull_request.get("author") or {}).get("login")}
        for pull_request in json.loads(listing)
    ]


def review_sessions() -> dict[int, str]:
    """The review session each pull request's window sits in, read off the window's `pr-<number>` worktree."""
    windows = run("tmux", "list-windows", "-a", "-F", "#{session_name}\t#{pane_current_path}")
    sessions = {}
    for line in windows.splitlines():
        session, _, path = line.partition("\t")
        found = re.search(r"/pr-(\d+)$", path)
        if session.startswith("Review") and found:
            sessions[int(found.group(1))] = session
    return sessions


def folder_for(pull_request: dict, session: str) -> str:
    """Code health by its session. A project author's pull request is the project's when the manager filed it in a
    stack of its own, `Review · <stack>`; one left in plain `Review` is off the project, like everyone else's."""
    if session == "Review · Code health":
        return CODE_HEALTH
    name = PROJECT_AUTHORS.get(pull_request["author"])
    if name and session != "Review":
        return f"Project PRs · {name}"
    return ENGINEERING


def in_merge_order(pull_requests: list[dict]) -> list[dict]:
    """A chain's base before whatever is stacked on it; chains, and lone pull requests, oldest first, and the ones
    the author has titled `[Wait]` last."""
    heads = {pull_request["headRefName"] for pull_request in pull_requests}
    stacked_on = {}
    for pull_request in pull_requests:
        stacked_on.setdefault(pull_request["baseRefName"], []).append(pull_request)

    def chain(pull_request: dict) -> list[dict]:
        above = sorted(stacked_on.get(pull_request["headRefName"], []), key=lambda each: each["number"])
        return [pull_request, *(member for each in above for member in chain(each))]

    roots = sorted(
        (each for each in pull_requests if each["baseRefName"] not in heads),
        key=lambda each: (each["title"].startswith("[Wait]"), each["number"]),
    )
    return [member for root in roots for member in chain(root)]


def run(*command: str, cwd: Path | None = None) -> str:
    return subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True).stdout


if __name__ == "__main__":
    main(sys.argv[1:])
